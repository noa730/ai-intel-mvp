"""统一 LLM 调用封装：DeepSeek 主力 + GLM-4-Flash 备选"""
from __future__ import annotations

import json
import os
import pathlib
import time
from typing import Any, Dict, Optional

import yaml
from dotenv import load_dotenv
from openai import OpenAI

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.yaml"

# 加载 .env
load_dotenv(ROOT / ".env")


def _load_llm_config() -> Dict[str, Any]:
    with CONFIG_FILE.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f).get("llm", {})


def _build_client(provider: str, base_url: str) -> Optional[OpenAI]:
    """根据 provider 构建 OpenAI 兼容客户端"""
    key_map = {
        "deepseek": "DEEPSEEK_API_KEY",
        "glm": "GLM_API_KEY",
    }
    env_key = key_map.get(provider)
    if not env_key:
        return None
    api_key = os.getenv(env_key)
    if not api_key:
        return None
    return OpenAI(api_key=api_key, base_url=base_url)


def _call_llm(
    client: OpenAI,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float,
    max_tokens: int,
    timeout: int,
) -> str:
    """调用 LLM 并返回原始文本响应"""
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
        timeout=timeout,
    )
    return resp.choices[0].message.content.strip()


def _parse_json(text: str) -> Dict[str, Any]:
    """从 LLM 响应中提取 JSON，兼容 markdown code block"""
    # 去除 ```json ... ``` 包裹
    if "```" in text:
        start = text.find("```")
        end = text.rfind("```")
        inner = text[start:end + 3]
        inner = inner.strip("`").strip()
        if inner.startswith("json"):
            inner = inner[4:].strip()
        text = inner
    return json.loads(text)


def score_item(item: Dict[str, Any], topic_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    对单条资讯进行 LLM 评分。
    topic_context: {"topic_name": str, "topic_focus": str, "user_about": str}
    流程：DeepSeek 评分 → 失败则 fallback 到 GLM → 都失败返回启发式兜底分。
    """
    cfg = _load_llm_config()

    ctx = topic_context or {}
    topic_name = ctx.get("topic_name", "AI & 智能体")
    system_prompt = (
        f"你是一个专业的【{topic_name}】领域资讯筛选器。"
        "请对条目按 0-10 分评分，只输出 JSON，不要输出任何其他文字。"
    )

    user_prompt = _build_score_prompt(item, topic_context)

    # 构建主力 + 备选客户端
    providers = [
        (cfg.get("provider", "deepseek"), cfg.get("model", "deepseek-chat"), cfg.get("base_url", "")),
        (cfg.get("fallback_provider", "glm"), cfg.get("fallback_model", "glm-4-flash"), cfg.get("fallback_base_url", "")),
    ]

    retry_count = cfg.get("retry_count", 2)
    temperature = cfg.get("temperature", 0.3)
    max_tokens = cfg.get("max_tokens", 300)
    timeout = cfg.get("timeout", 30)

    last_error = None

    for provider, model, base_url in providers:
        client = _build_client(provider, base_url)
        if not client:
            continue

        for attempt in range(retry_count):
            try:
                raw = _call_llm(client, model, system_prompt, user_prompt, temperature, max_tokens, timeout)
                result = _parse_json(raw)
                result["_provider"] = provider
                result["_model"] = model
                return _validate_scoring(result)
            except Exception as e:
                last_error = e
                if attempt < retry_count - 1:
                    time.sleep(1)

    # 全部失败：返回启发式兜底分
    print(f"  [WARN] LLM 评分全部失败 ({last_error})，使用启发式兜底")
    return _fallback_score(item)


def _build_score_prompt(item: Dict[str, Any], topic_context: Optional[Dict[str, Any]] = None) -> str:
    """构建评分 prompt，根据板块动态调整评分视角"""
    title = item.get("title", "")
    source = item.get("source", "")
    url = item.get("url", "")
    content = item.get("summary_raw", "")[:500]

    ctx = topic_context or {}
    topic_name = ctx.get("topic_name", "AI & 智能体")
    topic_focus = ctx.get("topic_focus", "")
    user_about = ctx.get("user_about", "")

    # 动态构建用户背景段落
    user_section = ""
    if user_about:
        user_section = f"\n用户背景：{user_about.strip()}"

    # 动态构建板块关注方向
    focus_section = ""
    if topic_focus:
        focus_section = f"\n本板块关注方向：{topic_focus}"

    return f"""请对以下条目评分，输出严格 JSON 格式（无其他文字）：

{{
  "relevance": <0-10>,
  "actionability": <0-10>,
  "novelty": <0-10>,
  "credibility": <0-10>,
  "personal_fit": <0-10>,
  "total_score": <加权总分>,
  "reason": "<不超过60字>"
}}

当前评分板块：【{topic_name}】
{user_section}{focus_section}

评分维度说明：
- relevance: 与【{topic_name}】板块主题的相关性
- actionability: 对该用户的实际工作和决策有没有行动价值
- novelty: 是否有新信息（非转述、非旧闻）
- credibility: 来源可信度
- personal_fit: 结合用户背景，该条目对用户的个人价值匹配度

加权公式：total_score = relevance*0.35 + actionability*0.25 + novelty*0.15 + credibility*0.15 + personal_fit*0.10

额外规则：
- 转述、营销、低信息密度内容，各维度降分
- reason 用中文，不超过60字

---
待评分条目：

TITLE: {title}
SOURCE: {source}
URL: {url}
CONTENT:
{content}"""


def _validate_scoring(result: Dict[str, Any]) -> Dict[str, Any]:
    """校验并修正评分结果"""
    fields = ["relevance", "actionability", "novelty", "credibility", "personal_fit", "total_score"]
    for f in fields:
        val = result.get(f)
        if not isinstance(val, (int, float)):
            result[f] = 5.0
        else:
            result[f] = max(0.0, min(10.0, round(float(val), 2)))

    if not result.get("reason"):
        result["reason"] = "LLM 评分"

    # 重新计算加权分以确保一致性
    result["total_score"] = round(
        result["relevance"] * 0.35
        + result["actionability"] * 0.25
        + result["novelty"] * 0.15
        + result["credibility"] * 0.15
        + result["personal_fit"] * 0.10,
        2,
    )
    return result


def _fallback_score(item: Dict[str, Any]) -> Dict[str, Any]:
    """启发式兜底评分（LLM 全部不可用时）"""
    base = item.get("candidate_score", 5.0)
    title = item.get("title", "").lower()
    category = item.get("category", "")

    if "survey" in title:
        base += 0.8
    if category == "paper":
        base += 0.7
    elif category == "project":
        base += 0.5

    base = min(10.0, round(base, 2))

    return {
        "relevance": base,
        "actionability": round(base * 0.9, 2),
        "novelty": round(base * 0.85, 2),
        "credibility": 7.5 if category in {"paper", "project"} else 6.0,
        "personal_fit": base,
        "total_score": base,
        "reason": "启发式兜底评分（LLM 不可用）",
        "_provider": "fallback",
        "_model": "heuristic",
    }
