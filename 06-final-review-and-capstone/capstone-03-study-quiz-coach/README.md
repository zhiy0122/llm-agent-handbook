# 阶段 6 终极总成品 D：个人「错题本 / 知识卡片」智能出题与费曼复盘教练

> **本课耗时预估**：120~150 分钟 | **前置要求**：阶段 0~5 全部完成 | **本课目标**：交付一个带到期选题、费曼复述评分、追问、艾宾浩斯间隔与记忆更新的本地学习教练。

你的错题本越记越厚，但从不回头看：周一错了 MCP 三大原语，周三又错；上周说不清 Workflow 和 Agent 的区别，这周还是含糊。
真正的问题不是「没记」，而是**没有复盘节奏**：不知道哪张卡最薄弱、什么时候该重练、复述到底达没达标。
本课交付一个本地教练：按薄弱点选题，让你用自己的话讲一遍；讲不清就追问，讲清了才延长复习间隔，并把结果写回记忆。

## 1. 本课学习目标

- [ ] 交付一个可离线运行的错题本教练：选题 → 提问 → 复述评分 → 追问 → 间隔计算 → 记忆更新
- [ ] 用 FastMCP 管理题目与掌握度记录，且题目库对工作流只读
- [ ] 用 `ebbinghaus-planner` Skill 计算下次复习日期
- [ ] 实现有状态多轮循环：第一轮失败进入追问，最多两轮
- [ ] 用 Pydantic 校验卡片 id、日期、掌握度范围与状态枚举
- [ ] 默认 dry-run 不写记录；人工确认后通过 MCP 更新记忆
- [ ] 用 15 条测试与 4 条 Eval 防止回归
- [ ] 说清为什么「答得差」要缩短间隔而不是假装通过

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Knowledge Card（知识卡片）`**，指的是：一道可以被复述、被打分、被安排复习的小知识点。本项目的 `cards.json` 里每条就是一张卡。
- **`Mastery（掌握度）`**，指的是：0~100 的熟悉程度分数。分数越低，选题时越靠前。
- **`Streak（连续答对次数）`**，指的是：连续多少次复述达到 good 或 excellent。达到三次以上，间隔才会加长。
- **`Feynman Technique（费曼学习法）`**，指的是：用自己的话把概念讲清楚；讲不清就说明没懂。本项目用关键词覆盖、清晰度与含糊度近似判断。
- **`Spaced Repetition（间隔重复）`**，指的是：按遗忘曲线安排复习时间，答得越好间隔越长，答得越差间隔越短。
- **`Ebbinghaus Schedule（艾宾浩斯复习计划）`**，指的是：本项目的具体间隔表：poor 1 天、fair 3 天、good 7 天、excellent 14 天。
- **`Due Card（到期卡片）`**，指的是：`next_review` 早于或等于今天的卡片；没有记录的新卡也算到期。
- **`Follow-up（追问）`**，指的是：第一轮复述不通过时，针对缺口再问一次。本项目最多两轮。
- **`Memory Update（记忆更新）`**，指的是：把掌握度、连续答对次数、尝试次数与下次复习日期写回 `records.json`。
- **`HITL（Human-in-the-loop，人在回路）`**，指的是：写回记忆前必须由人确认，防止错误评分污染学习记录。
- **`Trace（链路追踪）`**，指的是：记录选题、每轮评分、间隔计算、确认与更新，方便复盘学习过程本身。
- **`Eval（自动化评测）`**，指的是：用固定样本检查选题顺序、追问逻辑、间隔结果与掌握度变化。

## 3. 架构与安全边界

### 3.1 全景图

```text
用户 / CLI
  → prompt.md（本次日期、数量、输出契约）
  → AGENTS.md（长期规则：先评分、再算间隔、确认后写回）
  → workflow.py
       ├─ mcp_client.py      due_cards / update_record
       ├─ evaluator.py       coverage / clarity / focus
       ├─ ebbinghaus Skill   计算下次复习日期
       └─ HITL              人工确认记忆更新
  → FastMCP Server
       ├─ list_cards / read_card / list_records
       ├─ due_cards
       └─ update_record
  → traces/run.jsonl
```

图中的 **FastMCP Server** 是泛称：Python SDK 2.x 的类名已经改为 `MCPServer`（阶段 4 讲过这次改名），本项目的 `server/server.py` 实际导入并使用 `MCPServer`。

题目库 `cards.json` 只读；唯一会写的是 `records.json`，且必须经过确认。

### 3.2 目录结构

```text
capstone-03-study-quiz-coach/
├── README.md
├── AGENTS.md                  # 项目级长期规则
├── prompt.md                  # 本次会话模板
├── workflow.py                # 主流程 + CLI
├── models.py                  # Pydantic 数据结构
├── evaluator.py               # 复述评分
├── mcp_client.py              # stdio MCP 客户端
├── server/
│   └── server.py              # FastMCP Server
├── skills/
│   └── ebbinghaus-planner/
│       ├── SKILL.md
│       ├── scripts/next_review.py
│       └── references/interval-table.md
├── sample_data/
│   ├── cards.json             # 6 张知识卡
│   ├── records.json           # 5 条已有记忆记录
│   └── responses.json         # 模拟复述与追问样本
├── evals/
│   ├── cases.json
│   └── run_evals.py
├── tests/test_quiz_coach.py   # 15 条测试
├── traces/                    # 运行产物（gitignore）
├── pyproject.toml
└── .gitignore
```

### 3.3 四层职责

| 层 | 负责 | 不负责 | 为什么 |
| :--- | :--- | :--- | :--- |
| Skill | 计算复习间隔 | 写记录 | 规则确定、可单测 |
| MCP | 读写记忆记录 | 判断答得好不好 | 权限收口，便于审计 |
| Workflow | 选题、多轮追问、确认 | 直接改 JSON | 每步可记录 |
| 评估器 | 给复述打分 | 决定下次日期 | 职责分离，评分可独立回归 |

**为什么间隔不用模型来定**：日期计算是确定性任务，脚本可测试；模型「估一个日期」会让同一次回答今天和明天得到不同安排。
**好处在哪里**：换间隔表只改 Skill；换存储只改 MCP；换评分维度只改 evaluator。
**不这么做会引起什么错误**：评分函数顺手写记录，测试时很难单独验证「分数算得对不对」。

### 3.4 评分规则

评估器只看三件事：

| 维度 | 看什么 | 满分条件 |
| :--- | :--- | :--- |
| `coverage` | 必须覆盖的关键词 | 全部命中才 10 分 |
| `clarity` | 长度与句子数量 | 20~300 字，最多 4 句 |
| `focus` | 是否含糊 | 不出现「不知道」「差不多」等表述 |

质量映射：

```text
total >= 9.5 -> excellent
total >= 8.0 -> good
total >= 6.0 -> fair
其他        -> poor
```

**为什么 coverage 必须全部命中才算通过**：关键词是这张卡的最低事实集。只讲了一半就给 good，会让「差不多懂了」被误记成掌握。
**不这么做的后果**：记忆记录看起来在进步，实际下一轮还是答不全。

### 3.5 有状态多轮循环

每张卡最多两轮：

```text
选题
  → 第一轮提问：学习者复述
  → 评估
      ├─ 通过 → 计算间隔 → 更新记忆
      └─ 不通过 → 追问
                  → 第二轮复述
                  → 评估
                      ├─ 通过 → 计算间隔 → 更新记忆
                      └─ 仍不通过 → quality=poor → 1 天后重练
```

样本里的 `card-001` 就是一个完整案例：第一轮说「差不多就是看心情」，coverage 与 focus 都是 0；追问后能讲清「路径能枚举用 Workflow，不能枚举才用 Agent」，第二轮通过。

**为什么最多两轮**：学习会话不能无限追问。两轮后仍不清楚，说明这张卡需要拆小或回看原文，而不是继续耗时间。
**好处在哪里**：状态有边界，成本可预估，Trace 也能清楚记录「哪一轮开始变好」。

### 3.6 记忆更新规则

| 质量 | 掌握度变化 | 连续答对 | 下次间隔 |
| :--- | :--- | :--- | :--- |
| excellent | +25 | +1 | 14 天，连续 3 次以上 +3 |
| good | +15 | +1 | 7 天，连续 3 次以上 +3 |
| fair | +5 | 归零 | 3 天 |
| poor | -10 | 归零 | 1 天 |

掌握度限制在 0~100。`mastery >= 80` 且质量为 good/excellent 时状态才变为 `mastered`，否则保持 `learning`。

**为什么 poor 要降分并归零 streak**：刚刚没讲清，就应该尽快重练；如果还保留连续答对奖励，会掩盖退步。
**不这么做会引起什么错误**：记录永远上升，下次选题却还是不会，学习者会对系统失去信任。

### 3.7 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 选题 | 按文件顺序取前四张 | 按掌握度升序取到期卡片 |
| 评分 | 「感觉讲得不错」 | coverage/clarity/focus 逐项打分 |
| 追问 | 不通过也直接记 good | 第二轮追问，仍差就 poor |
| 间隔 | 让模型估日期 | Skill 固定间隔表 |
| 写回 | 直接改 records.json | MCP `update_record`，先确认 |
| 失败 | 两轮不通过也标 mastered | 照实记 poor，一天后重练 |

### 3.8 为什么这个项目不接外部模型

复述样本和关键词都在本地，规则评分已经足够稳定。接入外部模型会带来三个问题：需要密钥、输出不可复现、离线演示失效。本项目刻意把「理解」拆成可计算的三个维度，让教学质量集中在状态循环本身。

| 需求 | 本项目做法 | 什么时候才值得接模型 |
| :--- | :--- | :--- |
| 判断关键词覆盖 | 子串匹配 | 需要同义词或语义近似时 |
| 判断是否含糊 | 固定含糊词表 | 需要理解语气和逻辑跳跃时 |
| 追问内容 | 固定第二问 | 需要针对不同错误生成不同追问时 |
| 计算间隔 | Skill 脚本 | 永远不需要模型 |

**为什么先不接**：一旦模型参与评分，同一段复述可能得到不同分数，记忆更新就变成概率事件。先把选题、追问、间隔、写回跑稳；等要接模型时，只替换评估器输入，不动 MCP 与记忆结构。

与总复习课（`01-full-stack-review.md`）的口径对齐：那边把本成品归类为**确定性多轮循环**，而不是 Agent——出题顺序按掌握度排序、追问文本固定、评分与间隔由规则计算，路径全部可枚举。「让模型动态出题与追问」留作升级方向，等固定追问覆盖不了真实错误类型时再接。

### 3.9 一次会话的完整时序

以 `python3 workflow.py --apply --yes` 为例：

1. CLI 解析日期、数量与文件路径，校验 `limit` 范围。
2. 通过 MCP `due_cards` 获取到期卡片，服务端已按掌握度升序排序。
3. 工作流取前四张，新卡 `card-006` 排最前。
4. 读取本地复述样本，第一轮先使用 `explanation`。
5. 评估器给出 coverage / clarity / focus 与总分。
6. 未通过的卡进入第二轮，读取 `followup` 再评一次。
7. 根据最终总分映射质量。
8. 调用艾宾浩斯 Skill，得到下次复习日期。
9. 人工确认后逐条调用 MCP `update_record`。
10. 每一步写入 `traces/run.jsonl`。

**为什么先选题再读复述**：选题决定了本次会话的范围；如果先读全部样本，再发现卡片未到期，就会浪费计算并让 Trace 记录无效步骤。
**为什么确认放在 Skill 之后**：人需要看到「下次复习是哪天」再决定是否接受。确认太早，等于批准一个未知结果。

### 3.10 样本卡片说明

| 卡片 | 主题 | 初始掌握度 | 是否到期 | 用途 |
| :--- | :--- | ---: | :---: | :--- |
| card-001 | Workflow 与 Agent | 35 | 是 | 演示第一轮失败、追问后通过 |
| card-002 | MCP 三大原语 | 55 | 是 | 演示一轮通过并升到 mastered |
| card-003 | Skill 渐进式披露 | 20 | 是 | 演示概念讲错后追问纠正 |
| card-004 | 护栏与确认 | 70 | 否 | 演示未到期不入选 |
| card-005 | 注意力预算 | 82 | 否 | 演示已掌握不入选 |
| card-006 | Eval 与回归 | 无记录 | 是 | 演示新卡进入循环 |

`card-006` 没有记录，`due_cards` 把它当作最需要关注的新卡排在第一位。这正是「按薄弱点路由」的第一条规则：没有记忆的卡优先练。

### 3.11 记录字段与状态迁移

`records.json` 的每条记录有七个字段，全部受 Pydantic 约束：

| 字段 | 类型与范围 | 含义 |
| :--- | :--- | :--- |
| `card_id` | `card-xxx` | 关联的知识卡 |
| `mastery` | 0~100 | 当前掌握度 |
| `streak` | ≥0 | 连续 good/excellent 次数 |
| `last_review` | YYYY-MM-DD | 最近一次会话日期 |
| `next_review` | YYYY-MM-DD | 下次应复习日期 |
| `attempts` | ≥0 | 累计尝试次数 |
| `status` | new/learning/mastered | 学习状态 |

状态迁移有三条：

```text
new --(首次复盘未达 mastered)--> learning
new / learning --(mastery>=80 且 quality 为 good/excellent)--> mastered
mastered --(quality 为 poor/fair)--> learning
```

样本里的 `card-006` 走的就是第一条：新卡第一次复盘掌握度只到 25，状态从 `new` 变为 `learning`，下一轮继续排队。

**为什么 `mastered` 不是永久标签**：一旦复述变差，必须降回 learning。永久标签会让「已掌握」变成一种安慰，而不是事实。
**不这么做会引起什么错误**：卡片一旦标成 mastered 就再也不进到期队列，遗忘曲线被人为切断。

### 3.12 它与 6B 笔记周报的不同

6B 的重点是「把已有信息整理成可追溯的输出」，本课的重点是「根据历史状态决定下一步学什么」。一个是内容生产，一个是状态调度。

| 维度 | 笔记周报 | 错题教练 |
| :--- | :--- | :--- |
| 输入 | 本周笔记 | 题库、记忆记录、复述 |
| 输出 | 周报文件 | 更新后的掌握度与复习日期 |
| 循环 | 最多两轮生成 | 每张卡最多两轮追问 |
| 状态 | 报告是快照 | 记录持续演进 |
| 失败 | 结论无依据 | 复述不达标 |
| 归档 | 保存报告 | 写回下次复习时间 |

**为什么不能把两者做成一个模板**：周报关注「这次写了什么」，教练关注「下次该练什么」。把状态调度塞进内容生产，会让两边都变得难测。

## 4. 里程碑 1：准备环境并跑通测试

### 4.1 安装

```bash
cd 06-final-review-and-capstone/capstone-03-study-quiz-coach
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

国内网络卡在 `mcp` 下载时先换镜像源重试；仍失败时检查代理与 DNS，不要跳过依赖继续跑。

### 4.2 跑测试

```bash
python3 -m pytest -q
```

预期：

```text
...............                                                          [100%]
15 passed
```

15 条测试覆盖：间隔计算、非法日期拒绝、含糊复述拒绝、完整复述通过、MCP 列卡片、到期选题、未知卡片拒绝、记录更新、dry-run 不写记录、追问生效、拒绝确认不写、确认后写回、CLI dry-run、Eval 脚本。

### 4.3 验收点 1

- [ ] 15 条测试全部通过
- [ ] `sample_data/records.json` 未被修改
- [ ] `sample_data/cards.json` 未被修改

### 4.4 为什么要带模拟复述样本

真实学习时，复述来自学习者本人；离线演示与回归测试需要稳定输入，因此 `responses.json` 提供两组文本：

- `explanation`：第一轮复述，故意有强有弱。
- `followup`：追问后的补充，用来验证第二轮评分。

这些样本不是「标准答案」，而是测试夹具。换一批样本可以模拟不同学习者状态，但卡片关键词和记忆规则不变。

**为什么不直接内置在代码里**：样本属于数据，代码属于逻辑。把样本放 JSON 里，可以在不改代码的情况下测试不同学习表现。

## 5. 里程碑 2：默认 dry-run 安排一次复盘

```bash
python3 workflow.py
```

预期：

```text
卡片            轮次  质量             掌握度  下次复习
card-006       1  excellent       25  2026-12-18
card-003       2  excellent       45  2026-12-18
card-001       2  excellent       60  2026-12-18
card-002       1  excellent       80  2026-12-18

状态：planned；已更新：0；Trace：.../traces/run.jsonl
```

默认选出四张最薄弱的到期卡：新卡 `card-006`、掌握度 20 的 `card-003`、35 的 `card-001`、55 的 `card-002`。未到期的 `card-004` 与 `card-005` 不出现。

#### 怎么读这张输出表

- **轮次为 1**：第一轮就通过，不需要追问，如 `card-006` 与 `card-002`。
- **轮次为 2**：第一轮没讲清，追问后通过，如 `card-003` 与 `card-001`。
- **掌握度**：是「如果现在写回」会得到的分数；dry-run 下不会落盘。
- **下次复习**：来自艾宾浩斯 Skill，不是随便排的日期。

**为什么 dry-run 也显示掌握度**：人需要先看到将要写入的记忆，再决定是否确认。隐藏这个值会让确认变成盲签。

### 5.1 验收点 2

- [ ] 顺序为 card-006 → card-003 → card-001 → card-002
- [ ] `card-001` 与 `card-003` 都是两轮
- [ ] `records.json` 未变化
- [ ] Trace 有 select / round / next_review / done

## 6. 里程碑 3：艾宾浩斯间隔 Skill

```bash
python3 skills/ebbinghaus-planner/scripts/next_review.py \
  --last 2026-12-04 --quality good --streak 3 --json
```

预期：

```json
{
  "last_review": "2026-12-04",
  "quality": "good",
  "streak": 3,
  "interval_days": 10,
  "next_review": "2026-12-14"
}
```

**为什么连续答对要满三次才加分**：一次答对可能只是运气或短期记忆；三次连续通过才说明这条知识开始稳定。
**为什么 poor 永远 1 天**：失败是最高优先级信号，必须尽快重练，任何奖励都会稀释这个信号。

### 6.1 验收点 3

- [ ] poor 永远 1 天
- [ ] good + streak 3 是 10 天
- [ ] excellent + streak 0 是 14 天
- [ ] 脚本不写任何文件

## 7. 里程碑 4：最小权限 MCP Server

Server 提供五个工具、两个资源、一个提示词：

| 类型 | 名称 | 作用 | 边界 |
| :--- | :--- | :--- | :--- |
| Tool | `list_cards` | 列出题目 | 只读 |
| Tool | `read_card` | 读取一张卡 | id 必须存在 |
| Tool | `list_records` | 列出记忆记录 | 只读 |
| Tool | `due_cards` | 列出到期卡片 | 按掌握度升序 |
| Tool | `update_record` | 更新记忆 | 必须有合法卡片与日期 |
| Resource | `cards://all` | 题目快照 | 只读 |
| Resource | `records://all` | 记录快照 | 只读 |
| Prompt | `study_session_prompt` | 会话任务模板 | 可复用 |

### 7.1 用 MCP Inspector 验证

```bash
npx -y @modelcontextprotocol/inspector python3 server/server.py
```

国内网络卡在 `npx` 时可先配置：

```bash
npm config set registry https://registry.npmmirror.com
```

依次测试：

1. 调 `list_cards`，应返回 6 张卡。
2. 调 `due_cards`，`today="2026-12-04"`，应返回 4 张。
3. 调 `read_card`，`card_id="card-001"`，应返回题目与关键词。
4. 调 `update_record`，`card_id="card-999"`，应被拒绝。
5. 在临时副本里调一次合法 `update_record`，确认记录被更新。

第 5 步会写文件，建议先复制样本：

```bash
mkdir -p /tmp/quiz-inspector
cp sample_data/cards.json sample_data/records.json /tmp/quiz-inspector/
QUIZ_CARDS_FILE=/tmp/quiz-inspector/cards.json \
QUIZ_RECORDS_FILE=/tmp/quiz-inspector/records.json \
npx -y @modelcontextprotocol/inspector python3 server/server.py
```

### 7.2 验收点 4

- [ ] 五个工具、两个资源、一个提示词都能列出
- [ ] 未知卡片被拒绝
- [ ] 合法更新能写入临时副本
- [ ] 仓库内的 `records.json` 未变化

### 7.3 工具描述为什么这样写

`due_cards` 的 docstring 明确写了「include_new=True 时包含还没有记录的新卡片」。这句话决定了模型会不会正确传参：

| 写法 | 结果 |
| :--- | :--- |
| `due_cards(today)` | 只看名字，不知道新卡是否包含 |
| `due_cards(today, include_new=True)` | 一眼知道新卡会入选 |
| `update_record(...)` 描述「更新记忆」 | 不知道参数必须来自评估与间隔技能 |
| 描述「参数必须来自评估器与艾宾浩斯技能」 | 降低凭空填写的概率 |

**为什么错误信息要带修复提示**：`卡片不存在：card-999；请先调用 list_cards` 能引导调用方下一步做什么；只返回 `error` 则会让宿主反复试错。
**为什么工具不接收完整 JSON 字符串**：显式参数能被 MCP Schema 校验，宿主与 Inspector 都能看到字段类型；字符串会把校验推迟到运行时，错误更难定位。

## 8. 里程碑 5：人工确认后写回记忆

先复制样本，不要直接改真实记录：

```bash
mkdir -p /tmp/quiz-demo
cp sample_data/cards.json sample_data/records.json sample_data/responses.json /tmp/quiz-demo/
python3 workflow.py \
  --cards /tmp/quiz-demo/cards.json \
  --records /tmp/quiz-demo/records.json \
  --responses /tmp/quiz-demo/responses.json \
  --apply --yes --out /tmp/quiz-demo/traces
```

预期末尾：

```text
状态：applied；已更新：4；Trace：/tmp/quiz-demo/traces/run.jsonl
```

查看 Trace：

```bash
cat /tmp/quiz-demo/traces/run.jsonl
```

Trace 共 14 行，下面是节选；完整输出还包含另外 4 条卡的 `next_review` 事件与 `card-002` 的第一轮事件。

```text
{"stage": "select", "today": "2026-12-04", "due": 4, "elapsed_ms": 957.8}
{"stage": "round", "card_id": "card-006", "round": 1, "kind": "question", "score": 10.0, "passed": true, "explanation_len": 43, "elapsed_ms": 997.2}
{"stage": "round", "card_id": "card-003", "round": 1, "kind": "question", "score": 8.7, "passed": false, "explanation_len": 27, "elapsed_ms": 1032.1}
{"stage": "round", "card_id": "card-003", "round": 2, "kind": "followup", "score": 10.0, "passed": true, "explanation_len": 54, "elapsed_ms": 1032.1}
{"stage": "round", "card_id": "card-001", "round": 1, "kind": "question", "score": 3.3, "passed": false, "explanation_len": 23, "elapsed_ms": 1064.9}
{"stage": "round", "card_id": "card-001", "round": 2, "kind": "followup", "score": 10.0, "passed": true, "explanation_len": 58, "elapsed_ms": 1064.9}
{"stage": "human_gate", "status": "confirmed"}
{"stage": "apply", "updated": 4}
{"stage": "done", "status": "applied", "cards": 4, "elapsed_ms": 1101.7}
```

去掉 `--yes`，终端会展示卡片数量与质量分布，再询问是否写回。输入 `N` 时状态为 `pending_confirmation`，记录不变。

### 8.1 验收点 5

- [ ] 拒绝确认时 `records.json` 不变
- [ ] 确认后四条记录更新
- [ ] `card-002` 掌握度达到 80，状态 `mastered`
- [ ] `card-001` 两轮后从失败变为通过
- [ ] Trace 记录每轮分数与最终更新

### 8.2 记录更新没有回滚，怎么保证安全

`update_record` 是覆盖式写入，不做自动回滚。安全靠三件事保证：

1. 默认 dry-run，不写记录。
2. 写入前必须人工确认，确认信息包含卡片数量与质量分布。
3. Trace 记录每张卡的最终 mastery、quality 与 next_review，出错时可以人工恢复。

**为什么不做自动回滚**：学习记录是持续状态，自动恢复旧值可能抹掉这次真实退步。失败应该被看见，而不是被悄悄撤销。

## 9. 里程碑 6：Eval 与回归

```bash
python3 evals/run_evals.py
```

预期：

```text
用例                        卡片  轮次  结果
due-selection              4   2  PASS
weak-answer-followup       4   2  PASS
interval-schedule          4   2  PASS
planned-mastery            4   2  PASS

结果：4/4 通过
```

四条用例分别检查：选题顺序与数量、弱答案触发追问、间隔与掌握度、计划态的四张卡掌握度。它们全部是 dry-run，不修改仓库样本。

输出里的「轮次」列取本次会话各卡的最大轮次：追问正常触发时是 2；如果全表变成 1，说明没有任何卡进入第二轮追问，循环逻辑已被改坏。

### 9.1 验收点 6

- [ ] Eval 退出码 `0`
- [ ] 4/4 通过
- [ ] `sample_data/records.json` 未变化

### 9.2 Eval 失败时先看哪一层

先看 `due-selection`：数量或顺序错，说明选题逻辑坏了。再看 `weak-answer-followup`：如果 `card-001` 只有一轮，说明追问没有触发；如果第二轮仍失败，说明复述样本或评分规则被改坏。然后看 `interval-schedule`：日期错，说明 Skill 或质量映射有问题。最后看 `planned-mastery`：分数错，说明掌握度更新公式变了。

**为什么按这个顺序**：选题是入口，追问是核心循环，间隔是调度，掌握度是结果。入口错了，后面的绿灯都不可信。

### 9.3 为什么 Eval 不跑 apply

评测必须可重复、无副作用。四条用例都使用临时副本和 dry-run，检查的是「将要写入什么」，而不是真的改记忆。真正的写入由单元测试里的临时目录覆盖，这样评测不会让样本记录逐渐漂移。

**为什么不追求一次 Eval 覆盖所有路径**：Eval 是端到端回归，不是全量测试。单元测试已经覆盖 MCP 写入与拒绝；Eval 只守住最容易被改坏的四个业务事实：选题、追问、间隔与掌握度。

## 10. 常见报错排查

### 报错 1：`缺少模拟复述样本：card-xxx`

**原因**：新增了卡片，但没有在 `responses.json` 里给它复述样本。
**修复**：补一条 `explanation`；如果需要演示追问，再补 `followup`。不要用空字符串顶替。

### 报错 2：`quality 必须是 poor/fair/good/excellent`

**原因**：调用间隔脚本或记忆更新时传了别的词。
**修复**：质量只能来自评估器映射，不要手填。

### 报错 3：`卡片不存在：card-999`

**原因**：凭空猜了卡片 id。
**修复**：先调 `list_cards` 或 `due_cards`，只使用返回的 id。

### 报错 4：`--limit 必须在 1~10 之间`

**原因**：一次会话要求太少或太多。
**修复**：调整数量；学习会话应该短而聚焦，不要一次刷完整个题库。

### 报错 5：`非交互环境执行 --apply 必须显式加 --yes`

**原因**：CI 或脚本里没有终端可提问。
**修复**：在临时副本上显式加 `--yes`；真实学习记录应使用交互确认。

### 报错 6：两轮都失败但记录仍是 mastered

**原因**：有人手工改了 records 或绕过了评估器。
**修复**：看 Trace 的每轮分数；用测试 `test_apply_updates_memory` 回归检查。不要直接改 JSON。

## 11. 本课自检清单与小练习

**练习 1**：给 `due_cards` 增加 `topic` 过滤参数，只复习指定主题，并补一条测试。

**练习 2**：把 mastery 更新改成按难度加权：easy +10、medium +15、hard +20。说明为什么难度应该影响进步速度。

**练习 3**：为 `update_record` 增加「同一天重复更新同一张卡」的拒绝逻辑，并评估它对真实学习是否友好。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：在 `due_cards` 里先按 `topic` 过滤，再排序取前 N。测试覆盖「有匹配」「无匹配」两种情况。无匹配时工作流应返回 `needs_review`，不要生成空会话。

练习 2：在 `MASTERY_DELTA` 里按 `card.difficulty` 查表。难题本来就更难，一次讲清应给更高进步；简单题反复答对只说明基础还在，不应该快速冲到 mastered。需要同步修改 Eval 中 card-006 的期望值。

练习 3：可以在 MCP 里检查同一天是否已有该卡的更新记录，有则拒绝。对真实学习来说，这能防止重复刷分，但也可能妨碍「同一天两次复盘」；更好的做法是允许更新但记录 attempts，并在 Trace 里标记 repeated，由人决定是否采纳。

</details>

## 12. 结语：让复习有节奏，而不是有焦虑

这个成品把「错题本」从静态清单变成有状态的循环：薄弱先练、含糊追问、通过延长间隔、失败一天后重来。记录不再只反映你写过什么，而反映你最近真的掌握了什么。
同样骨架可以换成单词、面试题、代码片段或概念卡片：换的是评分维度与间隔表，不变的是「选题 → 复述 → 追问 → 记忆更新」。

至此，三个终极成品全部讲完。回头把总复习的选型决策树对照三个成品再走一遍——什么时候只用提示词就够、什么时候该上 Skill / MCP / Workflow——这套骨架就能迁移到你自己的任务上。
