# AI Intel MVP — 产品更新文档

> 版本：v0.2  
> 日期：2026-04-02  
> 状态：MVP 迭代中

---

## 一、当前产品现状

### 已实现

| 模块 | 状态 | 说明 |
|------|------|------|
| 多源 RSS 抓取 | ✅ 完成 | arXiv(AI/NLP)、Anthropic、HuggingFace Blog、GitHub(5 repos) |
| Feed 解析 & 标准化 | ✅ 完成 | feedparser 解析 → items_raw.json |
| 关键词过滤 & 去重 | ✅ 完成 | 单日内按 title+url 去重，include/exclude 关键词 |
| 启发式评分 | ✅ 完成 | 关键词匹配数 × 1.2 + 类别加权，5 维度结构 |
| 日报生成 | ✅ 完成 | Jinja2 模板渲染 → Obsidian daily brief |
| Obsidian 笔记导出 | ✅ 完成 | 按类别（paper/project/inbox）分目录输出 |

### 未完成 / 占位

| 模块 | 状态 | 影响 |
|------|------|------|
| LLM 智能评分 | ⬜ 占位 | **核心价值缺失**：评分靠关键词计数，无法判断内容质量 |
| LLM 摘要生成 | ⬜ 未接入 | 摘要直接截取 summary_raw 前 280 字，无结构化提炼 |
| 跨日去重 | ⬜ 未实现 | 同一条目多日重复出现 |
| 一键运行 | ⬜ 未实现 | 需手动依次执行 5 个脚本 |
| GitHub API | ⬜ 未实现 | GitHub 源数据不完整（缺 star/commit 等元信息） |

---

## 二、LLM 模型选型

### 需求特征

- **调用频率**：每日 1 次批量处理，约 50-100 条目
- **单条 prompt**：~500 tokens input，~200 tokens output（JSON）
- **日均消耗**：约 50K-70K tokens
- **关键能力**：中文结构化输出、JSON 格式遵循、评分一致性
- **非关键能力**：超长上下文、多轮对话、代码生成

### 候选模型对比

| 维度 | DeepSeek-V3 | 智谱 GLM-4-Flash | Kimi (moonshot-v1) | 豆包 (doubao-pro) |
|------|-------------|-------------------|--------------------|--------------------|
| **输入价格** | ¥1/百万 token | **免费** | ¥12/百万 token | ¥0.8/百万 token |
| **输出价格** | ¥2/百万 token | **免费** | ¥12/百万 token | ¥2/百万 token |
| **日均成本** | ~¥0.1 | **¥0** | ~¥1.2 | ~¥0.1 |
| **中文能力** | 优秀 | 优秀 | 优秀 | 良好 |
| **JSON 遵循** | 优秀 | 良好 | 优秀 | 良好 |
| **API 稳定性** | 中等（偶有波动） | 稳定 | 稳定 | 稳定 |
| **SDK 兼容** | OpenAI 兼容 | OpenAI 兼容 | OpenAI 兼容 | 自有 SDK |
| **速率限制** | 宽松 | 免费版有 QPM 限制 | 中等 | 宽松 |

### 推荐方案

```
主力模型：DeepSeek-V3（deepseek-chat）
备选模型：GLM-4-Flash（免费兜底）
```

**理由**：
1. **DeepSeek-V3** 性价比最高，JSON 结构化输出能力强，日均成本 < ¥0.1
2. **GLM-4-Flash** 作为 fallback——免费、稳定，当 DeepSeek API 不可用时自动切换
3. Kimi 虽质量好但单价高 12 倍，对日批量任务不划算
4. 豆包 SDK 不兼容 OpenAI 格式，接入成本高于前两者

> 如果你更倾向 DeepSeek，直接用即可，价格和质量都是最优选。GLM-4-Flash 免费版作为保底。

---

## 三、本轮更新计划

### P0：LLM 评分接入（核心）

**目标**：将 `rank_items.py` 中的 `score_with_claude()` 占位函数替换为真实 LLM 调用

**改动范围**：

```
ai-intel-mvp/
├── config.yaml              # 新增 llm 配置段
├── requirements.txt          # 新增 openai 依赖
├── .env.example              # 新增 API Key 模板
├── scripts/
│   ├── rank_items.py         # 核心改动：接入 LLM 评分
│   └── llm_client.py         # 新增：统一 LLM 调用封装
└── prompts/
    └── score_item.md         # 已有，微调格式约束
```

**config.yaml 新增配置**：

```yaml
llm:
  provider: "deepseek"          # deepseek | glm
  model: "deepseek-chat"        # 模型 ID
  fallback_provider: "glm"
  fallback_model: "glm-4-flash"
  temperature: 0.3              # 低温度保证评分一致性
  max_tokens: 300
  batch_size: 5                 # 每批并发条目数
  retry_count: 2
  timeout: 30
```

**llm_client.py 设计**：

```python
# 统一封装，DeepSeek 和 GLM 都兼容 OpenAI SDK
# 主力调用 → 失败 → 自动 fallback 到备选模型
# 输入：item dict + prompt 模板
# 输出：scoring dict (JSON parsed)
```

**评分流程变更**：

```
Before:  关键词匹配 → 硬编码加分 → 返回 scoring dict
After:   关键词预筛 → LLM 逐条评分(JSON) → 解析 → 合并权重 → 排序
```

### P0：一键运行脚本

**新增 `run_pipeline.py`**：

```python
# 串联 5 步 pipeline
# 每步记录状态（成功/失败/条目数/耗时）
# 部分源失败不阻塞后续步骤
# 输出 pipeline_status.json
```

**使用方式**：

```bash
# 一键运行完整流水线
python run_pipeline.py

# 只运行评分+输出（调试用）
python run_pipeline.py --from rank
```

### P1：跨日增量去重

**新增 `data/seen_items.json`**：

```json
{
  "https://arxiv.org/abs/2026.12345": {
    "title": "...",
    "first_seen": "2026-04-01",
    "last_seen": "2026-04-02"
  }
}
```

- `normalize_items.py` 在输出前检查 seen_items
- 已见条目跳过，新条目写入 seen_items
- 保留最近 30 天记录，自动清理过期条目

### P1：配置修正

| 项目 | 当前值 | 修正为 | 原因 |
|------|--------|--------|------|
| timezone | America/Los_Angeles | Asia/Shanghai | 用户在中国 |
| vault_path | /Users/yourname/... | 环境变量 `$OBSIDIAN_VAULT` | 跨机器兼容 |

### P2：LLM 摘要生成

将 `export_to_obsidian.py` 中截取 raw summary 的方式，替换为 LLM 结构化摘要：

- 复用 `llm_client.py`
- 使用已有的 `prompts/summarize_item.md` 模板
- 输出：one_liner / why_it_matters / key_points / action

### P2：日志 & 可观测性

- 每步脚本输出结构化日志 → `logs/<date>.log`
- `pipeline_status.json` 记录每步状态
- 错误不中断流水线，最终汇总报告

---

## 四、数据流（更新后）

```
                          ┌──────────────┐
  arXiv ──┐               │ sources.yaml │
  GitHub ─┤  fetch_feeds  │ config.yaml  │
  HF Blog─┤──────────────>│              │
  Anthro ─┘               └──────┬───────┘
                                 │
                    data/raw/<date>/*.xml
                                 │
                         normalize_items
                                 │
                    ┌────────────┤
                    │  seen_items.json (跨日去重)
                    │            │
                    └────────────┤
                                 │
                    items_deduped.json
                                 │
                           rank_items
                                 │
              ┌──────────────────┤
              │   DeepSeek API   │  ← 主力评分
              │   (fallback GLM) │
              └──────────────────┤
                                 │
                    items_scored.json
                                 │
               ┌─────────────────┼─────────────────┐
               │                 │                  │
        build_daily_brief   export_to_obsidian   (future)
               │                 │              邮件/飞书推送
               ▼                 ▼
        01_Daily_Briefs/   02_Papers/
                           03_Tools_Projects/
                           00_Inbox/
```

---

## 五、文件变更清单

| 操作 | 文件 | 说明 |
|------|------|------|
| **新增** | `scripts/llm_client.py` | 统一 LLM 调用封装（DeepSeek + GLM fallback） |
| **新增** | `scripts/run_pipeline.py` | 一键运行完整流水线 |
| **新增** | `.env.example` | API Key 模板 |
| **新增** | `data/seen_items.json` | 跨日去重记录 |
| **修改** | `config.yaml` | 新增 llm 配置段、修正 timezone 和 vault_path |
| **修改** | `sources.yaml` | timezone 改为 Asia/Shanghai |
| **修改** | `requirements.txt` | 新增 `openai`（DeepSeek/GLM 兼容） |
| **修改** | `scripts/rank_items.py` | 接入 llm_client 替换占位评分 |
| **修改** | `scripts/normalize_items.py` | 接入 seen_items 跨日去重 |
| **修改** | `prompts/score_item.md` | 微调：强制 JSON 输出格式 |

---

## 六、实施顺序

```
Week 1 (P0)
├── Day 1-2: llm_client.py + .env + config.yaml llm 段
├── Day 3-4: rank_items.py 接入真实评分 + 测试
└── Day 5:   run_pipeline.py 一键运行

Week 2 (P1)
├── Day 1-2: 跨日去重（seen_items.json）
├── Day 3:   timezone / vault_path 配置修正
└── Day 4-5: 端到端测试 + 首次真实日报输出

Week 3 (P2)
├── LLM 摘要生成（复用 llm_client）
└── 日志系统 + pipeline_status.json
```

---

## 七、成本估算

| 项目 | 月成本 |
|------|--------|
| DeepSeek API（日均 70K tokens × 30 天） | ~¥3 |
| GLM fallback（偶尔触发） | ¥0 |
| 服务器/定时任务 | ¥0（本地运行） |
| **总计** | **~¥3/月** |

---

## 八、风险与待确认

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| DeepSeek API 偶发不可用 | 当日评分失败 | GLM-4-Flash 自动 fallback |
| LLM 评分一致性不稳定 | 同类条目分数波动 | temperature=0.3 + few-shot 示例 |
| arXiv RSS 条目过多 | 超出 LLM 调用预算 | 关键词预筛后再送 LLM（已有） |
| .env 文件泄露 API Key | 安全风险 | .gitignore 已排除 |
| 网络环境需代理访问部分源 | 抓取失败 | 按源独立失败，不阻塞 pipeline |

---

## 九、后续展望（不在本轮范围）

- **新数据源**：Twitter/X Lists、Reddit、微信公众号（RSS 桥）
- **Web Dashboard**：可视化日报 + 趋势图
- **推送通道**：飞书/邮件/微信自动推送
- **周报/月报**：自动生成周度趋势总结
- **多 Profile**：不同关注方向的用户配置

---

> **Bottom Line**: 本轮核心是把"假肢"换成"真手"——接入 DeepSeek 完成 LLM 评分闭环，加上一键运行和跨日去重，让 MVP 从"能跑"变成"能用"。
