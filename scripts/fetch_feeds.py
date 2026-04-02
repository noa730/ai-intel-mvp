"""抓取 RSS 原始数据，支持单日和多日模式"""
from __future__ import annotations

import datetime as dt
import pathlib
import sys
from typing import Any, Dict, List

import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "sources.yaml"
RAW_DIR = ROOT / "data" / "raw"


def load_yaml(path: pathlib.Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"YAML file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def today_str() -> str:
    return dt.date.today().isoformat()


def ensure_dir(path: pathlib.Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def sanitize_filename(name: str) -> str:
    return "".join(c if c.isalnum() or c in ("-", "_", ".") else "_" for c in name)


def fetch_url(url: str, timeout: int = 30) -> str:
    headers = {
        "User-Agent": "ai-intel-mvp/0.3 (+local personal research pipeline)"
    }
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def save_feed_text(source_id: str, content: str, output_dir: pathlib.Path) -> pathlib.Path:
    filename = sanitize_filename(source_id) + ".xml"
    out_path = output_dir / filename
    out_path.write_text(content, encoding="utf-8")
    return out_path


def fetch_sources(sources: List[Dict[str, Any]], output_dir: pathlib.Path) -> Dict[str, str]:
    """抓取所有源，返回 {source_id: status}"""
    results = {}
    for source in sources:
        if not source.get("enabled", True):
            continue

        source_id = source.get("id", "unknown_source")
        source_type = source.get("type", "")
        url = source.get("url")

        if source_type not in {"rss", "github_feed"}:
            results[source_id] = "skipped_unsupported"
            continue

        if not url:
            results[source_id] = "skipped_no_url"
            print(f"[SKIP] {source_id}: no url")
            continue

        try:
            print(f"[INFO] Fetching {source_id} ...")
            content = fetch_url(url)
            out_path = save_feed_text(source_id, content, output_dir)
            print(f"[OK] {source_id} -> {out_path.name}")
            results[source_id] = "ok"
        except Exception as e:
            print(f"[ERROR] {source_id}: {e}")
            results[source_id] = f"error: {e}"

    return results


def main() -> int:
    try:
        sources_config = load_yaml(SOURCES_FILE)
        sources = sources_config.get("sources", [])
        date_dir = RAW_DIR / today_str()
        ensure_dir(date_dir)

        results = fetch_sources(sources, date_dir)
        ok = sum(1 for v in results.values() if v == "ok")
        fail = sum(1 for v in results.values() if v.startswith("error"))
        print(f"\n[DONE] {ok} 成功, {fail} 失败, {len(results) - ok - fail} 跳过")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
