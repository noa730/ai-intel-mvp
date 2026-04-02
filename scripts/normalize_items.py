from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
from typing import Any, Dict, List

import feedparser


ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"


def today_str() -> str:
    return dt.date.today().isoformat()


def ensure_dir(path: pathlib.Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_authors(entry: Any) -> List[str]:
    authors = []
    if hasattr(entry, "authors"):
        for a in entry.authors:
            name = getattr(a, "name", None)
            if name:
                authors.append(name)
    elif hasattr(entry, "author"):
        authors.append(entry.author)
    return authors


def parse_date(entry: Any) -> str:
    for attr in ["published", "updated", "created"]:
        value = getattr(entry, attr, None)
        if value:
            return str(value)
    return ""


def build_item(source_id: str, idx: int, entry: Any) -> Dict[str, Any]:
    title = getattr(entry, "title", "").strip()
    url = getattr(entry, "link", "").strip()

    summary = ""
    if hasattr(entry, "summary"):
        summary = strip_html(entry.summary)
    elif hasattr(entry, "description"):
        summary = strip_html(entry.description)

    item = {
        "id": f"{today_str()}_{source_id}_{idx:03d}",
        "title": title,
        "url": url,
        "source": source_id,
        "published_at": parse_date(entry),
        "summary_raw": summary,
        "authors": parse_authors(entry),
        "topics": [],
        "category": "",
        "candidate_score": 0.0,
    }
    return item


def parse_feed_file(feed_path: pathlib.Path) -> List[Dict[str, Any]]:
    source_id = feed_path.stem
    parsed = feedparser.parse(str(feed_path))
    items: List[Dict[str, Any]] = []

    for idx, entry in enumerate(parsed.entries, start=1):
        item = build_item(source_id, idx, entry)
        if item["title"] and item["url"]:
            items.append(item)

    return items


def main() -> int:
    try:
        date_str = today_str()
        raw_date_dir = RAW_DIR / date_str
        processed_date_dir = PROCESSED_DIR / date_str
        ensure_dir(processed_date_dir)

        if not raw_date_dir.exists():
            raise FileNotFoundError(f"Raw feed directory not found: {raw_date_dir}")

        all_items: List[Dict[str, Any]] = []

        for feed_file in raw_date_dir.glob("*.xml"):
            print(f"[INFO] Parsing {feed_file.name}")
            items = parse_feed_file(feed_file)
            all_items.extend(items)

        out_file = processed_date_dir / "items_raw.json"
        out_file.write_text(
            json.dumps(all_items, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[OK] Wrote {len(all_items)} items -> {out_file}")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())