# AI Intel MVP — 产品更新文档 v0.3

> 版本：v0.3  
> 日期：2026-04-02  
> 状态：架构升级——从"AI 日报"进化为"个人多主题周刊"

---

## 一、核心转变

```
v0.2 (已完成)                    v0.3 (本轮)
─────────────                   ─────────────
AI 论文雷达                      个人信息中枢
5 个数据源 (全是 AI)              20+ 数据源 (多主题)
每日 50 条平铺                   每周 ~30 条精选 + 主题综合叙述
条目级摘要                       主题级综合分析 → 点击看细节
固定每日出刊                     按需出刊 ("看看上周发生了什么")
```

---

## 二、主题板块（9 个）

| # | 板块 | 关键词 | 每期精选条数 |
|---|------|--------|-------------|
| 1 | **AI & 智能体** | agent, LLM, tool use, coding agent, workflow | 5 |
| 2 | **科技产品** | 新产品发布、工具更新、开发者生态 | 3 |
| 3 | **经济 & 投资** | RWA, 黄金, 加密, 宏观经济 | 3 |
| 4 | **时政要闻** | 国内外重大政策、地缘政治 | 3 |
| 5 | **武汉本地** | 本地政策、活动、城市动态 | 3 |
| 6 | **深度阅读** | 长文、深度分析、值得精读 | 2 |
| 7 | **开源 & 开发者工具** | GitHub trending, 新框架, CLI 工具 | 3 |
| 8 | **创业 & 商业** | 商业模式、融资、AI 落地案例 | 2 |
| 9 | **认知 & 效率** | 知识管理、思维模型、工作流 | 2 |

**总计**：每期约 **26-30 条精选** + **9 段主题综合叙述**

---

## 三、数据源规划

### AI & 智能体
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| arXiv cs.AI | RSS | `https://rss.arxiv.org/rss/cs.AI` | 10 |
| arXiv cs.CL | RSS | `https://rss.arxiv.org/rss/cs.CL` | 9 |
| HuggingFace Blog | RSS | `https://huggingface.co/blog/feed.xml` | 8 |
| Simon Willison's Blog | RSS | `https://simonwillison.net/atom/everything/` | 9 |
| Lilian Weng's Blog | RSS | `https://lilianweng.github.io/index.xml` | 9 |
| The Batch (Andrew Ng) | RSS | `https://www.deeplearning.ai/the-batch/feed/` | 8 |
| Latent Space | RSS | `https://www.latent.space/feed` | 7 |
| GitHub Releases (5 repos) | API | claude-code, langgraph, openhands, autogen, crewAI | 8 |
| Anthropic News | RSS | (需确认有效 URL) | 9 |

### 科技产品
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| Hacker News (Top) | RSS | `https://hnrss.org/best?count=30` | 9 |
| Product Hunt | RSS | `https://www.producthunt.com/feed` | 7 |
| The Verge | RSS | `https://www.theverge.com/rss/index.xml` | 7 |

### 经济 & 投资
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| 华尔街见闻 | RSS | `https://wallstreetcn.com/rss` | 9 |
| 金十数据 | RSS | `https://rsshub.app/jin10` (需 RSSHub) | 8 |
| Foresight News (RWA/Crypto) | RSS | `https://foresightnews.pro/feed` | 8 |
| 36氪 | RSS | `https://36kr.com/feed` | 7 |

### 时政要闻
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| BBC 中文 | RSS | `https://feeds.bbci.co.uk/zhongwen/simp/rss.xml` | 9 |
| 路透中文 | RSS | (需 RSSHub 代理) | 8 |
| 澎湃新闻 | RSS | `https://rsshub.app/thepaper/featured` (需 RSSHub) | 8 |
| FT 中文网 | RSS | `https://www.ftchinese.com/rss/feed` | 8 |

### 武汉本地
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| 长江日报 | RSS | `https://rsshub.app/changjiang` (需 RSSHub) | 8 |
| 湖北发布 | RSS | (需 RSSHub / 爬虫) | 7 |
| 武汉交通/天气 | API | 备选 | 5 |

### 深度阅读
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| Stratechery | RSS | `https://stratechery.com/feed/` | 9 |
| Dense Discovery | RSS | `https://www.densediscovery.com/feed/` | 7 |
| 少数派 | RSS | `https://sspai.com/feed` | 8 |

### 开源 & 开发者工具
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| GitHub Trending | API | `https://rsshub.app/github/trending/daily` | 8 |
| Changelog | RSS | `https://changelog.com/feed` | 7 |

### 创业 & 商业
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| 36氪 创投 | RSS | `https://36kr.com/feed/chuangye` | 7 |
| Y Combinator Blog | RSS | `https://www.ycombinator.com/blog/rss/` | 7 |

### 认知 & 效率
| 来源 | 类型 | URL / 获取方式 | 优先级 |
|------|------|----------------|--------|
| 少数派 | RSS | (同上，按主题分类) | 8 |
| Ness Labs | RSS | `https://nesslabs.com/feed` | 7 |

> **备注**：标注"需 RSSHub"的源依赖 RSSHub 实例。建议用公共实例 `rsshub.app` 先跑通，后续按需自建。

---

## 四、输出格式（周刊模板）

### 4.1 整体结构

```
周刊文件
├── weekly_digest_2026-W14.md    ← 主文件（综合叙述 + 精选链接）
└── items/                       ← 细节文件夹（可选展开）
    ├── ai_001_mimosa_framework.md
    ├── econ_001_gold_breakout.md
    └── ...
```

### 4.2 周刊主文件模板

```markdown
---
type: weekly_digest
week: "2026-W14"
period: "2026-03-30 ~ 2026-04-05"
topics: [ai, tech, economy, politics, wuhan, reading, opensource, startup, productivity]
total_items: 28
---

# AI Intel 周刊 — 2026 W14

> 覆盖时间：03.30 - 04.05

## 本周速览

本周最值得关注的 3 件事：xxx、xxx、xxx。

---

## AI & 智能体

本周 AI 领域最值得关注的进展是多智能体协作框架 Mimosa 的发布，
该框架提出了可进化的研究自动化方案，与此前 AutoGen 的静态流程
编排形成对比。此外，Claude Code 更新至 v1.x，新增 xxx 功能...
整体来看，本周 Agent 方向的趋势是 xxx。

**精选：**
1. [Mimosa Framework: Evolving Multi-Agent Systems](url) ⭐8.9
2. [Multi-Layered Memory for LLM Agents](url) ⭐8.7
3. [Simon Willison: Building agents that actually work](url) ⭐8.5

---

## 经济 & 投资

本周黄金价格突破 xxx 美元/盎司，主要受 xxx 驱动。RWA 赛道方面，
xxx 协议宣布 xxx。宏观层面，美联储 xxx...

**精选：**
1. [标题](url) ⭐8.2
2. [标题](url) ⭐7.8

---

## 武汉本地

...

---

## 本周推荐行动
1. 精读 xxx
2. 关注 xxx 政策
3. 试用 xxx 工具
```

### 4.3 关键设计原则

- **综合叙述在先**：每个板块先给一段 LLM 生成的 200-300 字连贯分析，**不是条目罗列**
- **精选链接在后**：只放 2-5 条最值得看的，附评分和一句话
- **本周速览**：开头 3 句话概括全局，30 秒扫完
- **按需出刊**：`python run_pipeline.py --week 2026-W13` 即可回看任意一周

---

## 五、架构调整

### 5.1 Pipeline 变化

```
v0.2 Pipeline (Daily)              v0.3 Pipeline (Weekly)
─────────────────────              ──────────────────────
fetch_feeds.py                     fetch_feeds.py (扩展到 20+ 源)
    ↓                                 ↓
normalize_items.py                 normalize_items.py (新增 topic 分类)
    ↓                                 ↓
rank_items.py                      classify_and_score.py (主题分类 + LLM 评分)
    ↓                                 ↓
build_daily_brief.py               build_weekly_digest.py (主题综合叙述)
    ↓                                 ↓
export_to_obsidian.py              export_to_obsidian.py (按主题分目录)
```

### 5.2 新增/改动文件清单

| 操作 | 文件 | 说明 |
|------|------|------|
| **大改** | `sources.yaml` | 从 5 源扩展到 20+ 源，每源标注 `topic` 归属 |
| **大改** | `config.yaml` | 新增 `topics` 定义、周刊参数、每板块 top_n |
| **新增** | `scripts/classify_and_score.py` | 替代 rank_items.py，先按 topic 分类再评分 |
| **新增** | `scripts/build_weekly_digest.py` | 替代 daily_brief，调用 LLM 生成主题综合叙述 |
| **新增** | `prompts/synthesize_topic.md` | 主题综合叙述 prompt |
| **修改** | `scripts/run_pipeline.py` | 支持 `--week W14` 和 `--from/--to` 日期参数 |
| **修改** | `templates/` | 新增 `weekly_digest.md` 模板 |
| **修改** | `scripts/fetch_feeds.py` | 支持多日数据聚合 |

### 5.3 sources.yaml 新结构（示例）

```yaml
timezone: Asia/Shanghai
language: zh
max_items_per_source: 30

topics:
  - id: ai_agent
    name: "AI & 智能体"
    top_n: 5
  - id: tech_product
    name: "科技产品"
    top_n: 3
  - id: economy
    name: "经济 & 投资"
    top_n: 3
  # ...

sources:
  - id: arxiv_cs_ai
    type: rss
    topic: ai_agent          # ← 新增：归属板块
    url: "https://rss.arxiv.org/rss/cs.AI"
    priority: 10
    include_keywords: [agent, tool use, planning, ...]

  - id: hacker_news
    type: rss
    topic: tech_product
    url: "https://hnrss.org/best?count=30"
    priority: 9

  - id: wallstreetcn
    type: rss
    topic: economy
    url: "https://wallstreetcn.com/rss"
    priority: 9
    include_keywords: [黄金, RWA, 美联储, GDP, ...]
```

### 5.4 主题综合叙述 Prompt

```
你是一位专业的信息分析师。请根据以下 {{topic_name}} 板块的
{{item_count}} 条精选资讯，撰写一段 200-300 字的中文综合分析。

要求：
1. 连贯叙述，不要逐条罗列
2. 提炼本周趋势和关键事件
3. 如有关联，指出不同事件之间的联系
4. 风格客观，像一位资深编辑的周度回顾
5. 只基于输入内容，不编造事实
```

### 5.5 run_pipeline.py 新参数

```bash
# 默认：收集过去 7 天数据，生成本周周刊
python run_pipeline.py

# 指定周次
python run_pipeline.py --week 2026-W13

# 指定日期范围
python run_pipeline.py --from 2026-03-25 --to 2026-04-01

# 只跑某一步
python run_pipeline.py --step fetch
python run_pipeline.py --step digest
```

---

## 六、LLM 调用量估算

| 环节 | 调用次数/周 | Token/次 | 周总 Token |
|------|------------|----------|-----------|
| 条目评分 | ~50 条（每主题精选后） | ~500 | 25K |
| 主题综合叙述 | 9 个板块 | ~2000 | 18K |
| 本周速览 | 1 次 | ~1500 | 1.5K |
| **总计** | | | **~45K/周** |

**DeepSeek 周成本**：~¥0.07（约等于免费）

---

## 七、实施计划

```
Phase 1 — 数据源扩展 (2-3 天)
├── 更新 sources.yaml（20+ 源，带 topic 标注）
├── 验证每个 RSS URL 可达性
└── fetch_feeds.py 支持多日聚合

Phase 2 — 分类与评分 (2 天)
├── classify_and_score.py（topic 分类 + LLM 评分）
└── 每 topic 取 top_n

Phase 3 — 周刊生成 (2 天)
├── synthesize_topic.md prompt
├── build_weekly_digest.py（主题综合叙述）
└── weekly_digest.md 模板

Phase 4 — 整合 (1 天)
├── run_pipeline.py 支持 --week / --from / --to
├── Obsidian 目录结构调整
└── 端到端测试
```

---

## 八、Obsidian 目录调整

```
vault/
├── 00_Weekly_Digest/         ← 周刊主文件
│   ├── 2026-W14.md
│   └── 2026-W13.md
├── 01_AI_Agent/              ← 按主题分目录
├── 02_Tech_Product/
├── 03_Economy/
├── 04_Politics/
├── 05_Wuhan/
├── 06_Deep_Reading/
├── 07_OpenSource/
├── 08_Startup/
└── 09_Productivity/
```

---

## 九、已知问题 & 待优化项

> 以下为 v0.3 首次端到端测试（2026-04-02）中发现的问题，按优先级排序。

### P1：数据源 URL 修复

| 源 | 问题 | 修复方案 |
|---|------|----------|
| `the_batch` (Andrew Ng) | 404 Not Found | 确认最新 RSS URL，可能已迁移 |
| `changjiang_daily` (长江日报) | RSSHub 403 Forbidden | 换用自建 RSSHub 实例，或替换为其他武汉本地源 |
| `github_trending` | RSSHub 403 Forbidden | 换用 GitHub API 直接获取，或替换 RSSHub 实例 |

### P1：非 AI 板块评分 prompt 适配

**问题**：当前评分 prompt（`score_item.md`）以 AI agent/LLM 为评分锚点，导致时政、经济、武汉本地等板块的条目评分普遍偏低（2-3 分），评分理由出现"与 AI agent 无关"等不合理描述。

**修复方案**：
- 为每个 topic 定义独立的评分视角（`personal_fit` 维度按主题调整）
- 或在 `classify_and_score.py` 中按 topic 切换不同的 scoring prompt
- 非 AI 板块的 `personal_fit` 改为"对用户整体信息需求的匹配度"

### P2：建议行动由 LLM 动态生成

**现状**：周刊末尾的"本周建议行动"目前是固定文案。

**修复方案**：
- 在 `build_weekly_digest.py` 中新增一次 LLM 调用
- 输入：各板块综合叙述 + Top 3 高分条目
- 输出：3 条具体的、基于本周内容的个性化行动建议

### P2：跨周去重

**问题**：同一条目（如 arXiv 长期置顶论文）可能在多周重复出现。

**修复方案**：
- 维护 `data/seen_items.json`，记录已收录条目的 URL hash
- `classify_and_score.py` 在分类前检查，跳过已见条目
- 保留 90 天记录，自动清理

### P3：Windows 编码兼容

**问题**：Windows 终端默认 GBK 编码，无法显示 emoji（如板块图标 🤖💰📰），导致 `build_weekly_digest.py` 的 `print()` 报错。

**现状**：已通过 `io.TextIOWrapper` 强制 UTF-8 输出修复，但 `run_pipeline.py` 的 subprocess 捕获也需要 `encoding="utf-8"`（已修复）。后续新增脚本需注意同样问题。

### P3：Obsidian 按主题导出单条笔记

**现状**：v0.3 只输出周刊主文件，未按主题导出单条笔记到 `01_AI_Agent/` 等子目录。

**修复方案**：
- 复用 v0.2 的 `export_to_obsidian.py` 逻辑
- 读取 `scored_by_topic.json`，按 topic 输出到对应目录
- 在周刊 pipeline 中作为可选步骤（`--step export`）

---

> **Bottom Line**: 产品从"AI 论文日报"升级为"个人多主题周刊"，核心变化是 9 个主题板块 + 20 多个数据源 + LLM 综合叙述（而非条目罗列）+ 按需出刊，周成本 < ¥0.1。
