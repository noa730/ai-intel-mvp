---
type: weekly_digest
week: "{{week}}"
period: "{{period_start}} ~ {{period_end}}"
total_items: {{total_items}}
generated_at: "{{generated_at}}"
tags: [weekly-digest, ai-intel]
---

![AI Intel](ai_intel_logo.png)

<center><code>{{week}}</code> · {{period_start}} ~ {{period_end}} · 共收录 {{total_items}} 条</center>

---

## 本周速览

{{weekly_overview}}

---

{% for topic in topics %}
## {{topic.icon}} {{topic.name}}

{{topic.synthesis}}

> [!tip]- 精选来源（{{topic.entries|length}} 条）
> | # | 标题 | 评分 | 一句话 |
> |---|------|------|--------|
{% for item in topic.entries %}> | {{loop.index}} | [{{item.title}}]({{item.url}}) | ⭐{{item.final_score}} | {{item.scoring.reason|default("—")}} |
{% endfor %}

---

{% endfor %}
## ✅ 本周建议行动

1. {{action_1}}
2. {{action_2}}
3. {{action_3}}

---

<sub>由 AI Intel 自动生成 · DeepSeek 评分</sub>
