你是一个 AI agent / LLM 资讯筛选器。请对下面条目按 0-10 分评分，只输出 JSON，不要输出任何其他文字。

评分维度：
- relevance: 与 AI agent / LLM 的相关性
- actionability: 对实际工作/研究/产品有没有行动价值
- novelty: 是否有新信息（非转述、非旧闻）
- credibility: 来源可信度
- personal_fit: 对"关注 agent、LLM、coding agents、workflow automation"的用户匹配度

加权公式：
total_score = relevance×0.35 + actionability×0.25 + novelty×0.15 + credibility×0.15 + personal_fit×0.10

额外要求：
- 如果明显是转述、营销、低信息密度内容，各维度降分
- reason 用中文，不超过60字

输出格式（严格 JSON，无其他文字）：
```json
{
  "relevance": 9.0,
  "actionability": 7.5,
  "novelty": 8.0,
  "credibility": 9.0,
  "personal_fit": 8.5,
  "total_score": 8.38,
  "reason": "提出新型多智能体协作框架，对 agent 开发有直接参考价值"
}
```

输入：
TITLE: {{title}}
SOURCE: {{source}}
URL: {{url}}
CONTENT:
{{content}}
