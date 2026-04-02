from __future__ import annotations

import datetime as dt
import json
import pathlib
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


def read_template(path: pathlib.Path) -> Template:
    return Template(path.read_text(encoding="utf-8"))


def render_item_block(item: Dict[str, Any], idx: int | None = None) -> str:
    prefix = f"### {idx}. " if idx is not None else "### "
    title = item.get("title", "Untitled")
    url = item.get("url", "")
    one_liner = item.get("summary_raw", "")
    one_liner = one_liner[:160] + "..." if len(one_liner) > 160 else one_liner
    reason = item.get("scoring", {}).get("reason", "与当前关注方向相关")
    score = item.get("final_score", 0.0)

    return (
        f"{prefix}[{title}]({url})\n"
        f"- 分数：{score}\n"
        f"- 一句话：{one_liner or '暂无摘要'}\n"
        f"- 为什么值得看：{reason}\n"
    )


def main() -> int:
    try:
        config = load_yaml(CONFIG_FILE)
        obsidian_cfg = config["obsidian"]
        profile_cfg = config.get("profile", {})

        vault_raw = obsidian_cfg["vault_path"]
        vault_path = pathlib.Path(vault_raw)
        if not vault_path.is_absolute():
            vault_path = ROOT / vault_path
        vault_path = vault_path.resolve()
        brief_dir = vault_path / obsidian_cfg["daily_briefs_dir"]
        ensure_dir(brief_dir)

        scored_file = PROCESSED_DIR / today_str() / "items_scored.json"
        if not scored_file.exists():
            raise FileNotFoundError(f"Missing file: {scored_file}")

        items = load_json(scored_file)
        top_n = profile_cfg.get("daily_top_n", 10)

        top_items = items[:top_n]
        papers = [x for x in items if x.get("category") == "paper"][: profile_cfg.get("paper_top_n", 5)]
        projects = [x for x in items if x.get("category") == "project"][: profile_cfg.get("project_top_n", 5)]
        news = [x for x in items if x.get("category") not in {"paper", "project"}][: top_n]

        top_items_block = "\n\n".join(render_item_block(item, idx + 1) for idx, item in enumerate(top_items))
        papers_block = "\n\n".join(render_item_block(item) for item in papers) or "今天暂无高分论文。"
        projects_block = "\n\n".join(render_item_block(item) for item in projects) or "今天暂无高分项目。"
        news_block = "\n\n".join(render_item_block(item) for item in news) or "今天暂无高分资讯。"

        actions = [
            "先看 Top 3，决定今天是否精读其中 1 篇论文",
            "检查是否有值得试用的新项目或 repo",
            "把最重要的趋势记入本周回顾",
        ]

        template = read_template(TEMPLATES_DIR / "daily_brief.md")
        rendered = template.render(
            date=today_str(),
            papers_count=len(papers),
            projects_count=len(projects),
            news_count=len(news),
            top_n=min(top_n, len(top_items)),
            top_items_block=top_items_block,
            papers_block=papers_block,
            projects_block=projects_block,
            news_block=news_block,
            action_1=actions[0],
            action_2=actions[1],
            action_3=actions[2],
        )

        out_file = brief_dir / f"{today_str()} Brief.md"
        out_file.write_text(rendered, encoding="utf-8")
        print(f"[OK] Daily brief written -> {out_file}")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())