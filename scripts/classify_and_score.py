"""主题分类 + LLM 评分：替代 rank_items.py，为周刊服务"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import time
from typing import Any, Dict, List, Tuple

import feedparser
import yaml

from llm_client import score_item as llm_score_item

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCES_FILE = ROOT / "sources.yaml"
CONFIG_FILE = ROOT / "config.yaml"
PROFILE_FILE = ROOT / "user_profile.yaml"


def load_yaml(path: pathlib.Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def parse_date_range(week_str: str | None, from_str: str | None, to_str: str | None, lookback: int) -> Tuple[dt.date, dt.date]:
    """解析日期范围参数"""
    today = dt.date.today()

    if week_str:
        # 格式: 2026-W14 或 W14
        if week_str.startswith("W"):
            week_str = f"{today.year}-{week_str}"
        year, week = week_str.split("-W")
        # ISO week: Monday of that week
        start = dt.date.fromisocalendar(int(year), int(week), 1)
        end = start + dt.timedelta(days=6)
        return start, min(end, today)

    if from_str:
        start = dt.date.fromisoformat(from_str)
        end = dt.date.fromisoformat(to_str) if to_str else today
        return start, end

    # 默认: 过去 N 天
    return today - dt.timedelta(days=lookback - 1), today


def collect_raw_feeds(date_start: dt.date, date_end: dt.date) -> List[pathlib.Path]:
    """收集日期范围内的所有原始 feed 文件"""
    files = []
    d = date_start
    while d <= date_end:
        day_dir = RAW_DIR / d.isoformat()
        if day_dir.exists():
            files.extend(day_dir.glob("*.xml"))
        d += dt.timedelta(days=1)
    return files


def parse_feed_file(feed_path: pathlib.Path) -> List[Dict[str, Any]]:
    """解析单个 feed 文件"""
    source_id = feed_path.stem
    date_str = feed_path.parent.name
    parsed = feedparser.parse(str(feed_path))
    items = []

    for idx, entry in enumerate(parsed.entries, start=1):
        title = getattr(entry, "title", "").strip()
        url = getattr(entry, "link", "").strip()
        if not title or not url:
            continue

        summary = ""
        if hasattr(entry, "summary"):
            summary = strip_html(entry.summary)
        elif hasattr(entry, "description"):
            summary = strip_html(entry.description)

        authors = []
        if hasattr(entry, "authors"):
            authors = [a.get("name", "") for a in entry.authors if a.get("name")]
        elif hasattr(entry, "author"):
            authors = [entry.author]

        pub_date = ""
        for attr in ["published", "updated", "created"]:
            val = getattr(entry, attr, None)
            if val:
                pub_date = str(val)
                break

        items.append({
            "id": f"{date_str}_{source_id}_{idx:03d}",
            "title": title,
            "url": url,
            "source": source_id,
            "fetch_date": date_str,
            "published_at": pub_date,
            "summary_raw": summary,
            "authors": authors,
        })

    return items


def dedupe_items(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """按 title+url 去重"""
    seen: set = set()
    result = []
    for item in items:
        key = (normalize_text(item["title"]), item["url"].strip().rstrip("/"))
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def build_source_topic_map(sources_cfg: Dict[str, Any]) -> Dict[str, str]:
    """构建 source_id → topic_id 映射"""
    return {s["id"]: s.get("topic", "uncategorized") for s in sources_cfg.get("sources", [])}


def build_topic_keywords(profile: Dict[str, Any]) -> Dict[str, List[str]]:
    """从 user_profile 构建 topic_id → include_keywords 映射"""
    interests = profile.get("topic_interests", {})
    return {
        topic_id: [kw.lower() for kw in info.get("keywords", []) or []]
        for topic_id, info in interests.items()
    }


def classify_items(
    items: List[Dict[str, Any]],
    source_topic_map: Dict[str, str],
    topic_keywords: Dict[str, List[str]],
    exclude_keywords: List[str],
) -> Dict[str, List[Dict[str, Any]]]:
    """将条目按主题分类，并做关键词过滤"""
    classified: Dict[str, List[Dict[str, Any]]] = {}

    for item in items:
        topic_id = source_topic_map.get(item["source"], "uncategorized")
        text = f"{item['title']} {item['summary_raw']}".lower()

        # 全局排除
        if any(kw in text for kw in exclude_keywords):
            continue

        # 主题关键词过滤（如果该主题有关键词要求）
        keywords = topic_keywords.get(topic_id, [])
        if keywords:
            matched = [kw for kw in keywords if kw in text]
            if not matched:
                continue
            item["matched_keywords"] = matched
        else:
            item["matched_keywords"] = []

        item["topic"] = topic_id
        classified.setdefault(topic_id, []).append(item)

    return classified


def score_topic_items(
    items: List[Dict[str, Any]],
    top_n: int,
    batch_size: int,
    topic_context: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    """对单个主题的条目进行 LLM 评分，返回 top_n"""
    # 先按关键词匹配数粗排，取前 top_n*3 送 LLM（控制成本）
    for item in items:
        item["candidate_score"] = len(item.get("matched_keywords", []))
    items.sort(key=lambda x: x["candidate_score"], reverse=True)
    candidates = items[:max(top_n * 3, 10)]

    for i, item in enumerate(candidates):
        try:
            scoring = llm_score_item(item, topic_context=topic_context)
            item["scoring"] = scoring
            item["final_score"] = scoring["total_score"]
        except Exception as e:
            print(f"    [WARN] 评分失败: {e}")
            item["scoring"] = {"total_score": 5.0, "reason": "评分异常"}
            item["final_score"] = 5.0

        if (i + 1) % batch_size == 0 and i + 1 < len(candidates):
            time.sleep(0.5)

    candidates.sort(key=lambda x: x.get("final_score", 0), reverse=True)
    return candidates[:top_n]


def main(week: str = None, from_date: str = None, to_date: str = None) -> int:
    try:
        sources_cfg = load_yaml(SOURCES_FILE)
        config = load_yaml(CONFIG_FILE)
        profile = load_yaml(PROFILE_FILE) if PROFILE_FILE.exists() else {}
        user_about = profile.get("about", "")
        user_location = profile.get("location", "")
        topic_interests = profile.get("topic_interests", {})
        lookback = profile.get("default_lookback_days",
                    config.get("weekly", {}).get("lookback_days", 7))
        batch_size = config.get("llm", {}).get("batch_size", 5)

        # 1. 确定日期范围
        date_start, date_end = parse_date_range(week, from_date, to_date, lookback)
        print(f"[INFO] 日期范围: {date_start} ~ {date_end}")

        # 2. 收集并解析所有 feed
        feed_files = collect_raw_feeds(date_start, date_end)
        if not feed_files:
            print("[WARN] 没有找到原始 feed 文件，请先运行 fetch_feeds.py")
            return 1

        print(f"[INFO] 找到 {len(feed_files)} 个 feed 文件")
        all_items = []
        for f in feed_files:
            all_items.extend(parse_feed_file(f))
        print(f"[INFO] 解析出 {len(all_items)} 条原始条目")

        # 3. 去重
        all_items = dedupe_items(all_items)
        print(f"[INFO] 去重后 {len(all_items)} 条")

        # 4. 按主题分类（关键词从 user_profile 读取）
        source_topic_map = build_source_topic_map(sources_cfg)
        topic_keywords = build_topic_keywords(profile)
        exclude_kws = [kw.lower() for kw in sources_cfg.get("filters", {}).get("exclude_keywords", [])]

        classified = classify_items(all_items, source_topic_map, topic_keywords, exclude_kws)

        # 5. 按日期范围创建输出目录
        week_id = f"{date_start.isocalendar()[0]}-W{date_start.isocalendar()[1]:02d}"
        out_dir = PROCESSED_DIR / week_id
        out_dir.mkdir(parents=True, exist_ok=True)

        # 6. 每主题评分
        topics_cfg = {t["id"]: t for t in sources_cfg.get("topics", [])}
        scored_by_topic: Dict[str, List[Dict[str, Any]]] = {}
        total_scored = 0

        for topic_id, items in classified.items():
            topic_name = topics_cfg.get(topic_id, {}).get("name", topic_id)
            # 本地生活板块动态拼接城市名
            if topic_id == "local_life" and user_location:
                topic_name = f"本地生活 · {user_location}"
            top_n = topics_cfg.get(topic_id, {}).get("top_n", 3)
            topic_focus = topic_interests.get(topic_id, {}).get("focus", "")
            print(f"\n[TOPIC] {topic_name}: {len(items)} 条, 取 Top {top_n}")

            topic_context = {
                "topic_name": topic_name,
                "topic_focus": topic_focus,
                "user_about": user_about,
            }
            scored = score_topic_items(items, top_n, batch_size, topic_context=topic_context)
            scored_by_topic[topic_id] = scored
            total_scored += len(scored)

            for item in scored:
                s = item.get("scoring", {})
                print(f"  [{s.get('total_score', 0):.1f}] {item['title'][:55]}")

        # 7. 保存结果
        output = {
            "week": week_id,
            "period": f"{date_start} ~ {date_end}",
            "total_items": total_scored,
            "topics": {},
        }
        for topic_id, items in scored_by_topic.items():
            cfg = topics_cfg.get(topic_id, {})
            name = cfg.get("name", topic_id)
            if topic_id == "local_life" and user_location:
                name = f"本地生活 · {user_location}"
            output["topics"][topic_id] = {
                "name": name,
                "icon": cfg.get("icon", "📌"),
                "items": items,
            }

        out_file = out_dir / "scored_by_topic.json"
        out_file.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[OK] 分类评分完成: {total_scored} 条 -> {out_file}")

        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", default=None, help="周次，如 2026-W14 或 W14")
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    args = parser.parse_args()
    sys.exit(main(week=args.week, from_date=args.from_date, to_date=args.to_date))
