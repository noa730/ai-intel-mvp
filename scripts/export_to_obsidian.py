from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
from typing import Any, Dict, List

import yaml
from jinja2 import Template


ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.yaml"
PROCESSED_DIR = ROOT / "data" / "processed"
TEMPLATES_DIR = ROOT / "templates"


def today_str() -> str:
    return dt.date.today().isoformat()


def load_yaml(path: pathlib.Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: pathlib.Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dir(path: pathlib.Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    return text[:100] if text else "untitled"


def read_template(path: pathlib.Path) -> Template:
    content = path.read_text(encoding="utf-8")
    return Template(content)


def summarize_for_export(item: Dict[str, Any]) -> Dict[str, Any]:
    summary_raw = item.get("summary_raw", "")
    summary_short = summary_raw[:280] + "..." if len(summary_raw) > 280 else summary_raw

    return {
        "title": item.get("title", ""),
        "source": item.get("source", ""),
        "url": item.get("url", ""),
        "date": item.get("published_at", "") or today_str(),
        "authors": item.get("authors", []),
        "topics": item.get("topics", []),
        "score": item.get("final_score", 0.0),
        "one_liner": summary_short or "暂无摘要",
        "why_it_matters": item.get("scoring", {}).get("reason", "与当前关注方向相关"),
        "point_1": summary_short[:90] if summary_short else "待补充",
        "point_2": f"分类：{item.get('category', 'unknown')}",
        "point_3": f"主题：{', '.join(item.get('topics', [])) or '未标注'}",
        "personal_fit": "与 AI agent / LLM 跟踪方向相关",
        "action": "精读" if item.get("final_score", 0) >= 8 else "收藏观察",
        "category": item.get("category", "news"),
    }


def choose_output_dir(item: Dict[str, Any], obsidian_cfg: Dict[str, Any], vault_path: pathlib.Path) -> pathlib.Path:
    category = item.get("category", "")
    if category == "paper":
        return vault_path / obsidian_cfg["papers_dir"]
    if category == "project":
        return vault_path / obsidian_cfg["projects_dir"]
    return vault_path / obsidian_cfg["inbox_dir"]


def main() -> int:
    try:
        config = load_yaml(CONFIG_FILE)
        obsidian_cfg = config["obsidian"]

        vault_raw = obsidian_cfg["vault_path"]
        vault_path = pathlib.Path(vault_raw)
        if not vault_path.is_absolute():
            vault_path = ROOT / vault_path
        vault_path = vault_path.resolve()
        date_dir = PROCESSED_DIR / today_str()
        scored_file = date_dir / "items_scored.json"
        if not scored_file.exists():
            raise FileNotFoundError(f"Missing file: {scored_file}")

        items = load_json(scored_file)

        paper_template = read_template(TEMPLATES_DIR / "note_paper.md")
        news_template = read_template(TEMPLATES_DIR / "note_news.md")

        exported = 0

        for item in items:
            context = summarize_for_export(item)

            if item.get("category") == "paper":
                md = paper_template.render(**context)
            else:
                md = news_template.render(**context)

            out_dir = choose_output_dir(item, obsidian_cfg, vault_path)
            ensure_dir(out_dir)

            filename = f"{today_str()}-{slugify(item.get('title', 'untitled'))}.md"
            out_file = out_dir / filename
            out_file.write_text(md, encoding="utf-8")
            exported += 1

        print(f"[OK] Exported {exported} notes to Obsidian vault: {vault_path}")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())