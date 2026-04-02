"""生成周刊：读取分类评分数据，LLM 综合叙述，输出 Markdown + HTML"""
from __future__ import annotations

import io, os
sys_stdout = None  # placeholder

def _fix_encoding():
    """Fix Windows console encoding for emoji output"""
    import sys as _sys
    if _sys.stdout.encoding and _sys.stdout.encoding.lower() != 'utf-8':
        _sys.stdout = io.TextIOWrapper(_sys.stdout.buffer, encoding='utf-8', errors='replace')
        _sys.stderr = io.TextIOWrapper(_sys.stderr.buffer, encoding='utf-8', errors='replace')

_fix_encoding()

import datetime as dt
import json
import pathlib
import shutil
import sys
from typing import Any, Dict, List

import yaml
from jinja2 import Template

from llm_client import _load_llm_config, _build_client, _call_llm, _parse_json

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.yaml"
PROCESSED_DIR = ROOT / "data" / "processed"
TEMPLATES_DIR = ROOT / "templates"


def load_yaml(path: pathlib.Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: pathlib.Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def ensure_dir(path: pathlib.Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def synthesize_topic(topic_name: str, items: List[Dict[str, Any]]) -> str:
    """调用 LLM 为一个主题生成综合叙述"""
    if not items:
        return f"本周「{topic_name}」板块暂无高分内容。"

    cfg = _load_llm_config()

    # 构建 prompt
    items_text = ""
    for item in items:
        title = item.get("title", "")
        source = item.get("source", "")
        summary = item.get("summary_raw", "")[:300]
        items_text += f"\n---\n标题：{title}\n来源：{source}\n摘要：{summary}\n"

    system_prompt = "你是一位专业的信息分析师，擅长将多条资讯综合为连贯的周度分析。"
    user_prompt = f"""请根据以下「{topic_name}」板块的 {len(items)} 条精选资讯，撰写一段 200-300 字的中文综合分析。

要求：
1. 连贯叙述，不要逐条罗列，像资深编辑的周度回顾
2. 提炼本周该领域的趋势和关键事件
3. 如有关联，指出不同事件之间的联系
4. 风格客观，不带个人观点
5. 只基于输入内容，不编造事实

输入条目：
{items_text}

请直接输出分析文本，不要输出标题或其他格式标记。"""

    providers = [
        (cfg.get("provider", "deepseek"), cfg.get("model", "deepseek-chat"), cfg.get("base_url", "")),
        (cfg.get("fallback_provider", "glm"), cfg.get("fallback_model", "glm-4-flash"), cfg.get("fallback_base_url", "")),
    ]

    max_tokens = cfg.get("synthesis_max_tokens", 800)
    temperature = cfg.get("synthesis_temperature", 0.5)
    timeout = cfg.get("timeout", 30)

    for provider, model, base_url in providers:
        client = _build_client(provider, base_url)
        if not client:
            continue
        try:
            result = _call_llm(client, model, system_prompt, user_prompt, temperature, max_tokens, timeout)
            return result.strip()
        except Exception as e:
            print(f"    [WARN] {provider} 综合叙述失败: {e}")

    # Fallback: 简单拼接
    lines = [f"本周「{topic_name}」板块收录 {len(items)} 条内容："]
    for item in items[:3]:
        lines.append(f"- {item.get('title', '')}")
    return "\n".join(lines)


def generate_overview(topic_syntheses: Dict[str, str]) -> str:
    """调用 LLM 生成本周速览"""
    cfg = _load_llm_config()
    all_text = "\n\n".join(f"【{name}】{text}" for name, text in topic_syntheses.items())

    system_prompt = "你是一位周刊编辑。"
    user_prompt = f"""根据以下各板块的周度综合分析，写 3 句话的「本周速览」，概括最值得关注的事件。要求简洁、客观、信息密度高。

{all_text}

请直接输出 3 句话，不要输出标题。"""

    providers = [
        (cfg.get("provider", "deepseek"), cfg.get("model", "deepseek-chat"), cfg.get("base_url", "")),
        (cfg.get("fallback_provider", "glm"), cfg.get("fallback_model", "glm-4-flash"), cfg.get("fallback_base_url", "")),
    ]

    for provider, model, base_url in providers:
        client = _build_client(provider, base_url)
        if not client:
            continue
        try:
            return _call_llm(client, model, system_prompt, user_prompt,
                             cfg.get("synthesis_temperature", 0.5), 300,
                             cfg.get("timeout", 30)).strip()
        except Exception as e:
            print(f"  [WARN] {provider} 速览生成失败: {e}")

    return "本周速览生成失败，请查看各板块详情。"


def render_markdown(data: Dict[str, Any], template_path: pathlib.Path) -> str:
    """渲染 Markdown 周刊"""
    tmpl = Template(template_path.read_text(encoding="utf-8"))
    return tmpl.render(**data)


def render_html(data: Dict[str, Any]) -> str:
    """渲染 HTML 周刊"""
    html_tmpl_path = TEMPLATES_DIR / "weekly_digest.html"
    if html_tmpl_path.exists():
        tmpl = Template(html_tmpl_path.read_text(encoding="utf-8"))
        return tmpl.render(**data)

    # 内联生成简单 HTML
    sections_html = ""
    for topic in data["topics"]:
        items_rows = ""
        for i, item in enumerate(topic["entries"], 1):
            score = item.get("final_score", 0)
            one_liner = item.get("scoring", {}).get("reason", item.get("summary_raw", "")[:80])
            items_rows += f"""<div class="item"><span class="item-num">{i}</span><div class="item-content"><a class="item-title" href="{item.get('url','')}">{item.get('title','')}</a><div class="item-desc">{one_liner}</div></div><span class="item-score">⭐ {score:.1f}</span></div>\n"""

        sections_html += f"""
    <div class="section">
      <div class="section-header">
        <span class="section-icon">{topic['icon']}</span>
        <span class="section-title">{topic['name']}</span>
      </div>
      <div class="synthesis">{topic['synthesis']}</div>
      <button class="items-toggle" onclick="toggle(this)">精选来源（{len(topic['entries'])} 条）<span class="arrow">▶</span></button>
      <div class="items-list">{items_rows}</div>
    </div><hr>"""

    actions_html = ""
    for i, action in enumerate(data.get("actions", []), 1):
        actions_html += f"<li>{action}</li>"

    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>AI Intel 周刊 — {data['week']}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}body{{font-family:-apple-system,"Segoe UI","Noto Sans SC",sans-serif;background:#f7f8fa;color:#1a1d2e;line-height:1.7}}
.container{{max-width:840px;margin:0 auto;padding:40px 24px}}
.banner{{width:100%;margin-bottom:12px;border-radius:12px;overflow:hidden;background:#fff;box-shadow:0 2px 12px rgba(0,0,0,.06)}}.banner img{{width:100%;height:auto;display:block}}
.header{{text-align:center;margin-bottom:40px;padding-bottom:24px}}.header .week-badge{{display:inline-block;background:#00aab0;color:#fff;font-size:14px;font-weight:700;padding:5px 18px;border-radius:20px}}.header .meta{{font-size:14px;color:#8a8f9e;margin-top:10px}}
.overview{{background:linear-gradient(135deg,#f0fafa,#e8f4f8);border-left:4px solid #00aab0;padding:20px 24px;border-radius:0 8px 8px 0;margin-bottom:36px;font-size:15px;color:#2a3040}}
.section{{margin-bottom:36px}}.section-header{{display:flex;align-items:center;gap:10px;margin-bottom:16px;padding-bottom:10px;border-bottom:2px solid #e8eaef}}.section-icon{{font-size:24px}}.section-title{{font-size:22px;font-weight:700;color:#1a1d2e}}
.synthesis{{font-size:15px;color:#3a3f52;margin-bottom:16px;padding:0 4px}}
.items-toggle{{width:100%;background:#f0f2f6;border:1px solid #e0e3ea;border-radius:8px;padding:12px 20px;cursor:pointer;font-size:14px;font-weight:600;color:#5a6070;text-align:left;display:flex;justify-content:space-between;align-items:center}}.items-toggle:hover{{background:#e8eaef}}.items-toggle .arrow{{font-size:12px;transition:transform .2s}}.items-toggle.open .arrow{{transform:rotate(90deg)}}
.items-list{{display:none;margin-top:8px;border:1px solid #e8eaef;border-radius:8px;overflow:hidden}}.items-list.open{{display:block}}
.item{{display:flex;align-items:flex-start;gap:12px;padding:14px 20px;border-bottom:1px solid #f0f2f6}}.item:last-child{{border-bottom:none}}.item:hover{{background:#f8f9fb}}.item-num{{font-size:13px;font-weight:700;color:#00aab0;min-width:20px;padding-top:2px}}.item-content{{flex:1}}.item-title{{font-size:14px;font-weight:600;color:#1a1d2e;text-decoration:none}}.item-title:hover{{color:#00aab0;text-decoration:underline}}.item-desc{{font-size:13px;color:#6a7080;margin-top:3px}}.item-score{{font-size:13px;font-weight:700;color:#e8a020;min-width:52px;text-align:right;padding-top:2px}}
.actions{{background:#1a1d2e;color:#fff;border-radius:12px;padding:28px 32px;margin-top:40px}}.actions h2{{font-size:18px;margin-bottom:16px;color:#00e0e0}}.actions ol{{padding-left:20px}}.actions li{{margin-bottom:10px;font-size:14px;line-height:1.6;color:#d0d4e0}}
hr{{border:none;height:1px;background:#e8eaef;margin:32px 0}}
.footer{{text-align:center;margin-top:40px;font-size:12px;color:#a0a5b0}}
</style></head><body><div class="container">
<div class="banner"><img src="ai_intel_logo.png" alt="AI Intel"></div>
<div class="header"><span class="week-badge">{data['week']}</span><div class="meta">{data['period']} · 共收录 {data['total_items']} 条</div></div>
<div class="overview">{data['weekly_overview']}</div>
{sections_html}
<div class="actions"><h2>✅ 本周建议行动</h2><ol>{actions_html}</ol></div>
<div class="footer">由 AI Intel 自动生成 · DeepSeek 评分</div>
</div><script>function toggle(b){{b.classList.toggle('open');b.nextElementSibling.classList.toggle('open')}}</script></body></html>"""


def main(week: str = None, from_date: str = None, to_date: str = None) -> int:
    try:
        config = load_yaml(CONFIG_FILE)
        obsidian_cfg = config["obsidian"]

        vault_raw = obsidian_cfg["vault_path"]
        vault_path = pathlib.Path(vault_raw)
        if not vault_path.is_absolute():
            vault_path = ROOT / vault_path
        vault_path = vault_path.resolve()

        # 找到最新的 scored_by_topic.json
        if week:
            if week.startswith("W"):
                today = dt.date.today()
                week = f"{today.year}-{week}"
            week_dir = PROCESSED_DIR / week
        else:
            # 找最新的周目录
            week_dirs = sorted(PROCESSED_DIR.glob("*-W*"))
            if not week_dirs:
                raise FileNotFoundError("没有找到已评分的周数据，请先运行 classify_and_score.py")
            week_dir = week_dirs[-1]

        scored_file = week_dir / "scored_by_topic.json"
        if not scored_file.exists():
            raise FileNotFoundError(f"Missing: {scored_file}")

        scored_data = load_json(scored_file)
        week_id = scored_data["week"]
        period = scored_data["period"]
        total_items = scored_data["total_items"]

        print(f"[INFO] 生成周刊: {week_id} ({period})")
        print(f"[INFO] 共 {total_items} 条已评分条目")

        # 1. 为每个主题生成综合叙述
        topic_syntheses = {}
        topics_output = []

        for topic_id, topic_data in scored_data["topics"].items():
            name = topic_data["name"]
            icon = topic_data["icon"]
            items = topic_data["items"]

            print(f"  [SYNTH] {icon} {name} ({len(items)} 条)...")
            synthesis = synthesize_topic(name, items)
            topic_syntheses[name] = synthesis

            topics_output.append({
                "id": topic_id,
                "name": name,
                "icon": icon,
                "synthesis": synthesis,
                "entries": items,
            })

        # 2. 生成本周速览
        print("  [SYNTH] 本周速览...")
        overview = generate_overview(topic_syntheses)

        # 3. 生成建议行动
        actions = [
            "查看各板块综合分析，标记感兴趣的条目",
            "精读评分最高的 1-2 篇深度内容",
            "关注本周趋势，思考对自身工作的影响",
        ]

        render_data = {
            "week": week_id,
            "period": period,
            "period_start": period.split(" ~ ")[0],
            "period_end": period.split(" ~ ")[1] if " ~ " in period else "",
            "total_items": total_items,
            "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "weekly_overview": overview,
            "topics": topics_output,
            "actions": actions,
            "action_1": actions[0],
            "action_2": actions[1],
            "action_3": actions[2],
        }

        # 4. 输出 Markdown
        digest_dir = vault_path / obsidian_cfg["weekly_digest_dir"]
        ensure_dir(digest_dir)

        md_template = TEMPLATES_DIR / "weekly_digest.md"
        if md_template.exists():
            md_content = render_markdown(render_data, md_template)
        else:
            md_content = _fallback_markdown(render_data)

        md_file = digest_dir / f"{week_id}.md"
        md_file.write_text(md_content, encoding="utf-8")
        print(f"[OK] Markdown -> {md_file}")

        # 复制 logo 到 digest 目录
        logo_src = ROOT / "output" / "ai_intel_logo.png"
        logo_dst = digest_dir / "ai_intel_logo.png"
        if logo_src.exists() and not logo_dst.exists():
            shutil.copy2(logo_src, logo_dst)

        # 5. 输出 HTML
        html_content = render_html(render_data)
        html_file = digest_dir / f"{week_id}.html"
        html_file.write_text(html_content, encoding="utf-8")

        # 也复制 logo 到 HTML 同目录
        if logo_src.exists():
            shutil.copy2(logo_src, digest_dir / "ai_intel_logo.png")

        print(f"[OK] HTML -> {html_file}")

        # 6. 保存渲染数据
        render_file = week_dir / "digest_data.json"
        # 只保存可序列化的部分
        render_file.write_text(json.dumps(render_data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

        print(f"\n[DONE] 周刊生成完成: {week_id}")
        return 0
    except Exception as e:
        print(f"[FATAL] {e}")
        import traceback
        traceback.print_exc()
        return 1


def _fallback_markdown(data: Dict[str, Any]) -> str:
    """模板文件缺失时的 fallback"""
    lines = [
        f"![AI Intel](ai_intel_logo.png)\n",
        f"<center><code>{data['week']}</code> · {data['period']} · 共收录 {data['total_items']} 条</center>\n",
        "---\n",
        "## 本周速览\n",
        f"{data['weekly_overview']}\n",
        "---\n",
    ]
    for topic in data["topics"]:
        lines.append(f"## {topic['icon']} {topic['name']}\n")
        lines.append(f"{topic['synthesis']}\n")
        lines.append(f"> [!tip]- 精选来源（{len(topic['entries'])} 条）")
        lines.append("> | # | 标题 | 评分 | 一句话 |")
        lines.append("> |---|------|------|--------|")
        for i, item in enumerate(topic["entries"], 1):
            score = item.get("final_score", 0)
            reason = item.get("scoring", {}).get("reason", "")[:40]
            lines.append(f"> | {i} | [{item['title']}]({item['url']}) | ⭐{score:.1f} | {reason} |")
        lines.append("\n---\n")

    lines.append("## ✅ 本周建议行动\n")
    for i, action in enumerate(data.get("actions", []), 1):
        lines.append(f"{i}. {action}")

    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", default=None)
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    args = parser.parse_args()
    sys.exit(main(week=args.week, from_date=args.from_date, to_date=args.to_date))
