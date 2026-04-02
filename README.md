<p align="center">
  <img src="output/ai_intel_logo.png" alt="AI Intel" width="720" />
</p>

<h3 align="center">个人多主题信息周刊系统</h3>

<p align="center"><i>精选即自由：你的注意力，值得更好的去处。</i></p>

<p align="center">
  从 22+ RSS 源自动抓取 → 关键词过滤 → LLM 评分 → 主题综合叙述 → 输出 Obsidian / HTML 周刊
</p>

---

## 核心特性

- **9 大主题板块**：AI & 智能体、科技产品、经济投资、时政要闻、本地生活、深度阅读、开源工具、创业商业、认知效率
- **用户画像驱动**：通过 `user_profile.yaml` 配置个人背景、兴趣关键词和关注方向，LLM 按板块动态调整评分视角
- **LLM 智能评分**：DeepSeek 主力 + GLM 备选，5 维度加权评分（主题相关性 / 可操作性 / 新颖度 / 可信度 / 个人匹配）
- **主题综合叙述**：每个板块由 LLM 生成 200-300 字连贯分析，不是条目罗列
- **按需出刊**：`--week W14` / `--from --to` / `--days 30` 灵活选择时间范围
- **双格式输出**：Obsidian Markdown（可折叠精选来源）+ 独立 HTML（含交互折叠）
- **一键 Pipeline**：`python run_pipeline.py` 完成 fetch → score → digest 全流程
- **极低成本**：每周 ~45K token，DeepSeek 周成本 < ¥0.1

## 效果演示

<p align="center">
  <img src="sample-image.jpeg" alt="周刊样例" width="600" />
</p>

## 快速上手

### 前提条件

- Python 3.10+
- [DeepSeek API Key](https://platform.deepseek.com/)（主力 LLM）
- [GLM API Key](https://open.bigmodel.cn/)（备选，免费）

### 安装

```bash
git clone https://github.com/noa730/ai-intel-mvp.git
cd ai-intel-mvp
pip install -r requirements.txt
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

### 个性化配置

编辑 `user_profile.yaml`，设置你的个人画像：

```yaml
# 所在城市（影响"本地生活"板块）
location: "Hawaii"

# 个人背景（喂给 LLM 做评分参考）
about: |
  坐标Honolulu，关注 AI 智能体落地、宏观经济趋势...

# 各板块兴趣关键词 & 关注方向（随时更新）
topic_interests:
  economy:
    keywords: [黄金, 美联储, 关税, ...]
    focus: "关注对个人资产配置有参考价值的宏观信号"
  # ...

# 默认时间范围
default_lookback_days: 7
```

- **关键词**随兴趣变化随时更新，下次生成自动生效
- **location** 决定"本地生活"板块的城市视角（Shenzhen / Seattle / 任意城市）

### 运行

```bash
# 一键生成本周周刊
python scripts/run_pipeline.py

# 指定周次
python scripts/run_pipeline.py --week 2026-W14

# 指定日期范围
python scripts/run_pipeline.py --from 2026-03-25 --to 2026-04-01

# 近一个月
python scripts/run_pipeline.py --days 30

# 只运行某一步
python scripts/run_pipeline.py --step fetch    # 仅抓取
python scripts/run_pipeline.py --step score    # 仅评分
python scripts/run_pipeline.py --step digest   # 仅生成周刊
```

输出位置：
- Markdown → `output/vault/00_Weekly_Digest/2026-W14.md`
- HTML → `output/vault/00_Weekly_Digest/2026-W14.html`

## 使用指南

### Pipeline 流程

```
fetch_feeds.py          抓取 22+ RSS 源 → data/raw/<date>/
        ↓
classify_and_score.py   按主题分类 + LLM 5 维度评分 → data/processed/<week>/scored_by_topic.json
        ↓
build_weekly_digest.py  LLM 主题综合叙述 + 模板渲染 → output/vault/00_Weekly_Digest/
```

### 配置文件

| 文件 | 说明 |
|------|------|
| `user_profile.yaml` | 个人背景、所在城市、各板块兴趣关键词 & 关注方向 |
| `sources.yaml` | 22 个数据源定义 + 9 个主题板块 |
| `config.yaml` | LLM 模型选择、评分权重、每板块 top_n 等 |
| `.env` | API Key（DeepSeek / GLM） |
| `prompts/` | LLM 提示词（评分、摘要、主题综合叙述） |
| `templates/` | 周刊 Jinja2 模板（Markdown / HTML） |

### 数据源覆盖

| 板块 | 来源示例 |
|------|----------|
| AI & 智能体 | arXiv cs.AI/CL, HuggingFace Blog, Simon Willison, Lilian Weng, Latent Space |
| 科技产品 | Hacker News, Product Hunt, The Verge |
| 经济 & 投资 | 华尔街见闻, Foresight News, 36氪 |
| 时政要闻 | BBC 中文, FT 中文网 |
| 本地生活 | 按 `user_profile.location` 适配 |
| 深度阅读 | Stratechery, 少数派 |
| 开源工具 | GitHub Trending, Changelog |
| 创业 & 商业 | Y Combinator Blog |
| 认知 & 效率 | Ness Labs |

## 项目结构

```
ai-intel-mvp/
├── scripts/
│   ├── run_pipeline.py          # 一键 Pipeline 入口
│   ├── fetch_feeds.py           # RSS 抓取
│   ├── classify_and_score.py    # 主题分类 + LLM 评分
│   ├── build_weekly_digest.py   # 周刊生成（叙述 + 渲染）
│   └── llm_client.py            # LLM 统一客户端（DeepSeek / GLM）
├── prompts/
│   ├── score_item.md            # 评分 prompt（按板块动态渲染）
│   └── synthesize_topic.md      # 主题综合叙述 prompt
├── templates/
│   └── weekly_digest.md         # 周刊 Jinja2 模板
├── output/
│   └── vault/                   # Obsidian Vault 输出
│       ├── 00_Weekly_Digest/    # 周刊主文件
│       ├── 01_AI_Agent/
│       ├── 02_Tech_Product/
│       ├── 05_Local_Life/       # 按 location 适配
│       └── ...                  # 共 9 个主题目录
├── data/
│   ├── raw/                     # 抓取原始数据（按日期）
│   └── processed/               # 评分结果（按周次）
├── user_profile.yaml            # 用户画像 & 兴趣偏好
├── sources.yaml                 # 数据源 & 主题定义
├── config.yaml                  # 全局配置
├── .env.example                 # API Key 模板
└── requirements.txt
```

## 路线图

- [x] v0.2 — AI 论文日报（5 源 → 每日简报）
- [x] v0.3 — 多主题周刊（22 源 → 9 板块 → LLM 综合叙述）
- [x] 用户画像驱动评分（`user_profile.yaml` + 按板块动态 prompt）
- [x] 灵活时间范围（`--days 30` 近一个月）
- [x] 本地生活板块通用化（`location` 驱动，不绑定特定城市）
- [ ] 修复 3 个失效 RSS 源（the_batch 404, RSSHub 403）
- [ ] 建议行动由 LLM 动态生成
- [ ] 跨周去重（seen_items.json）
- [ ] 按主题导出 Obsidian 单条笔记

## 技术栈

- **语言**：Python 3.10+
- **LLM**：DeepSeek (主力) / GLM-4-Flash (备选)，通过 OpenAI SDK 调用
- **数据源**：feedparser (RSS)
- **模板**：Jinja2
- **笔记**：Obsidian
- **依赖**：feedparser, pyyaml, requests, python-dateutil, jinja2, openai, python-dotenv

## 许可证

MIT

## 致谢

- [DeepSeek](https://www.deepseek.com/) — 主力 LLM 评分与综合叙述
- [RSSHub](https://docs.rsshub.app/) — 部分数据源 RSS 代理
- [Obsidian](https://obsidian.md/) — 知识管理与阅读终端
