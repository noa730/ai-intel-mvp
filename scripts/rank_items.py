from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time
from typing import Any, Dict, List, Tuple

import yaml

from llm_client import score_item as llm_score_item


ROOT = pathlib.Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCES_FILE = ROOT / "sources.yaml"
CONFIG_FILE = ROOT / "config.yaml"


def today_str() -> str:
    return dt.date.today().isoformat()


def load_yaml(path: pathlib.Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_items(path: pathlib.Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def dedupe_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen: set[Tuple[str, str]] = set()
    deduped: List[Dict[str, Any]] = []

    for item in items:
        key = (normalize_text(item.get("title", "")), item.get("url", "").strip())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)

    return deduped


def collect_include_keywords(sources_cfg: Dict[str, Any]) -> List[str]:
    keywords: List[str] = []
    for source in sources_cfg.get("sources", []):
        for kw in source.get("include_keywords", []) or []:
            keywords.append(kw.lower())
    return sorted(set(keywords))


def collect_exclude_keywords(sources_cfg: Dict[str, Any]) -> List[str]:
    return [kw.lower() for kw in sources_cfg.get("filters", {}).get("exclude_keywords", [])]


def keyword_filter_and_score(
    item: Dict[str, Any],
    include_keywords: List[str],
    exclude_keywords: List[str],
) -> Tuple[bool, float, List[str]]:
    """关键词预筛：排除垃圾条目，只有通过的才送 LLM 评分"""
    text = f"{item.get('title', '')} {item.get('summary_raw', '')}".lower()

    for bad_kw in exclude_keywords:
        if bad_kw in text:
            return False, 0.0, []

    matched = [kw for kw in include_keywords if kw in text]
    if not matched:
        return False, 0.0, []

    score = min(10.0, 3.0 + len(matched) * 1.2)
    return True, score, matched


def infer_category_and_topics(item: Dict[str, Any], matched_keywords: List[str]) -> None:
    source = item.get("source", "").lower()
    text = f"{item.get('title', '')} {item.get('summary_raw', '')}".lower()

    topics = set()

    for kw in matched_keywords:
        if "agent" in kw:
            topics.add("agent")
        if "llm" in kw or "language model" in kw:
            topics.add("llm")
        if "tool" in kw:
            topics.add("tool-use")
        if "reasoning" in kw:
            topics.add("reasoning")
        if "workflow" in kw:
            topics.add("workflow")
        if "browser" in kw or "computer use" in kw:
            topics.add("computer-use")

    if "arxiv" in source:
        category = "paper"
    elif "github" in source:
        category = "project"
    elif "blog" in source:
        category = "blog"
    else:
        category = "news"

    if "benchmark" in text:
        topics.add("benchmark")
    if "multi-agent" in text:
        topics.add("multi-agent")

    item["category"] = category
    item["topics"] = sorted(topics)


def main() -> int:
    try:
        date_str = today_str()
        processed_date_dir = PROCESSED_DIR / date_str
        raw_items_file = processed_date_dir / "items_raw.json"

        if not raw_items_file.exists():
            raise FileNotFoundError(f"Missing file: {raw_items_file}")

        items = load_items(raw_items_file)
        print(f"[INFO] 加载 {len(items)} 条原始条目")

        items = dedupe_items(items)
        print(f"[INFO] 去重后 {len(items)} 条")

        sources_cfg = load_yaml(SOURCES_FILE)
        _config = load_yaml(CONFIG_FILE)
        batch_size = _config.get("llm", {}).get("batch_size", 5)

        include_keywords = collect_include_keywords(sources_cfg)
        exclude_keywords = collect_exclude_keywords(sources_cfg)

        # 第一步：关键词预筛（不花钱）
        candidates: List[Dict[str, Any]] = []
        for item in items:
            keep, keyword_score, matched_keywords = keyword_filter_and_score(
                item, include_keywords, exclude_keywords
            )
            if not keep:
                continue
            item["candidate_score"] = keyword_score
            infer_category_and_topics(item, matched_keywords)
            candidates.append(item)

        # 按关键词得分排序，只取 Top N 送 LLM（控制成本和耗时）
        max_llm_items = _config.get("llm", {}).get("max_score_items", 50)
        candidates.sort(key=lambda x: x.get("candidate_score", 0), reverse=True)
        if len(candidates) > max_llm_items:
            print(f"[INFO] 关键词预筛通过 {len(candidates)} 条，取 Top {max_llm_items} 送 LLM 评分")
            candidates = candidates[:max_llm_items]
        else:
            print(f"[INFO] 关键词预筛通过 {len(candidates)} 条，全部送 LLM 评分")

        # 第二步：LLM 评分（只对预筛通过的条目）
        scored_count = 0
        failed_count = 0

        for i, item in enumerate(candidates):
            print(f"  [{i+1}/{len(candidates)}] 评分: {item.get('title', '')[:60]}...")
            try:
                scoring = llm_score_item(item)
                item["scoring"] = scoring
                item["final_score"] = scoring["total_score"]
                scored_count += 1
            except Exception as e:
                print(f"  [ERROR] 评分失败: {e}")
                item["scoring"] = {
                    "relevance": 5.0, "actionability": 5.0, "novelty": 5.0,
                    "credibility": 5.0, "personal_fit": 5.0,
                    "total_score": 5.0, "reason": "评分异常，使用默认分",
                }
                item["final_score"] = 5.0
                failed_count += 1

            # 批次间短暂间隔，避免触发限流
            if (i + 1) % batch_size == 0 and i + 1 < len(candidates):
                time.sleep(0.5)

        candidates.sort(key=lambda x: x.get("final_score", 0.0), reverse=True)

        # 保存去重结果
        deduped_file = processed_date_dir / "items_deduped.json"
        deduped_file.write_text(
            json.dumps(candidates, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # 保存评分结果
        out_file = processed_date_dir / "items_scored.json"
        out_file.write_text(
            json.dumps(candidates, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print(f"[OK] 评分完成: {scored_count} 成功, {failed_count} 失败")
        print(f"[OK] 输出 {len(candidates)} 条 -> {out_file}")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
