# 阶段 6 终极总成品 C：个人本地笔记库整理与周报自动生成助手

> **本课耗时预估**：120~150 分钟 | **前置要求**：阶段 0~5 全部完成 | **本课目标**：交付一条「MCP 检索笔记 → Skill 统计 → 链式生成 → 事实核查回炉 → 人工确认 → 归档」的本地周报流水线。

你的一周散落在十几个笔记里：周一的架构拆分、周二的 MCP 服务、周三的统计脚本、周四的评测补齐、周五的流程确认。
周五晚上你想写周报，打开笔记却不知道该引用哪几篇；更麻烦的是，AI 写出来的周报常带一句「下周将上线全新版本」，可你的笔记里根本没有这句话。
这不是文笔问题，而是**没有事实锚定**。本课交付一条流水线：结论必须能指回原笔记，指不回去就自动移除；人工确认后才允许归档。

## 1. 本课学习目标

- [ ] 交付一个可离线运行的笔记周报项目：检索 → 统计 → 生成 → 核查 → 确认 → 归档
- [ ] 用 FastMCP 提供笔记检索与周报保存能力，且不修改原始笔记
- [ ] 用 `note-stats` Skill 只读统计标签、字数与行数
- [ ] 实现 Prompt Chaining：每篇笔记先摘一条要点，再汇总成周报
- [ ] 实现 Evaluator-Optimizer：第一轮故意包含一条无依据结论，评估器判失败，第二轮移除
- [ ] 每条结论都带 `[note-id]` 引用，引用文本必须存在于原笔记
- [ ] 默认 dry-run 不写文件；确认后通过 MCP 保存，且拒绝覆盖
- [ ] 用 15 条测试与 3 条 Eval 防止回归

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Prompt Chaining（提示词链）`**，指的是：把大任务拆成多个小步骤，上一步输出作为下一步输入。本课先为每篇笔记生成摘要，再把摘要汇总成周报。
- **`Evaluator-Optimizer（评估者-优化者）`**，指的是：一个角色生成，另一个角色按标准打分，不合格就带着反馈重写。本课最多两轮。
- **`Grounding（事实锚定）`**，指的是：每条结论都能指回原始依据，不能凭空发挥。这是本项目的硬条件。
- **`Citation（引用）`**，指的是：在结论末尾标注 `[note-id]`，让读者能回查原文。
- **`Frontmatter（前置元数据）`**，指的是：Markdown 文件顶部用 `---` 包起来的 YAML，本项目的笔记用它声明 id、标题、日期与标签。
- **`Note ID（笔记标识）`**，指的是：`note-001` 这类唯一标识。MCP 只允许通过它读取笔记，禁止拼路径。
- **`HITL（Human-in-the-loop，人在回路）`**，指的是：归档前必须由人确认。本项目确认的是整份周报，而不是逐条结论。
- **`Dry-run（演练模式）`**，指的是：只生成草稿、不写任何文件。默认模式必须是 dry-run。
- **`Trace（链路追踪）`**，指的是：把检索、统计、生成、评估、确认、归档写成 JSONL，方便复盘。
- **`Eval（自动化评测）`**，指的是：用固定样本检查笔记数、结论数、轮次、过滤与引用。
- **`Resource（MCP 资源）`**，指的是：服务端可读取的数据。本项目提供笔记索引与已归档周报列表。
- **`Prompt（MCP 提示词模板）`**，指的是：服务端预置的任务模板，宿主可以主动选用。

## 3. 架构与安全边界

### 3.1 全景图

```text
用户 / CLI
  → prompt.md（本次周报范围与验收）
  → AGENTS.md（长期规则：只读笔记、必须引用、先确认）
  → workflow.py
       ├─ mcp_client.py    list_notes / read_note
       ├─ note-stats Skill 只读统计标签与字数
       ├─ generator.py     每篇笔记摘要点，汇总成草稿
       ├─ evaluator.py     核查引用、覆盖、统计与篇幅
       └─ HITL             人工确认
  → FastMCP Server
       ├─ list_notes / read_note / search_notes
       └─ save_report（拒绝覆盖与无引用内容）
  → traces/run.jsonl
```

图中的 **FastMCP Server** 是泛称：Python SDK 2.x 的类名已经改为 `MCPServer`（阶段 4 讲过这次改名），本项目的 `server/server.py` 实际导入并使用 `MCPServer`。

这条链路唯一会生成新文件的是 `save_report`（写 `reports/week_YYYY-MM-DD.md`）；Trace 审计文件只增不改，原始笔记永远是只读。

### 3.2 目录结构

```text
capstone-02-notes-reporter/
├── README.md
├── AGENTS.md                  # 项目级长期规则
├── prompt.md                  # 本次周报任务模板
├── workflow.py                # 主流程 + CLI
├── models.py                  # Pydantic 数据结构
├── generator.py               # 链式生成与报告渲染
├── evaluator.py               # 事实核查评分
├── mcp_client.py              # stdio MCP 客户端
├── server/
│   └── server.py              # FastMCP Server
├── skills/
│   └── note-stats/
│       ├── SKILL.md
│       ├── scripts/stats.py
│       └── references/counting-rules.md
├── sample_data/
│   ├── notes/                 # 6 篇笔记（1 篇在周报范围外）
│   └── reports/               # 归档目录（默认为空，由 .gitkeep 占位）
├── evals/
│   ├── cases.json
│   └── run_evals.py
├── tests/test_notes_reporter.py
├── traces/                    # 运行产物（gitignore）
├── pyproject.toml
└── .gitignore
```

### 3.3 四层职责

| 层 | 负责 | 不负责 | 为什么 |
| :--- | :--- | :--- | :--- |
| Skill | 统计标签、字数、行数 | 改笔记 | 规则确定、可单测 |
| MCP | 检索笔记、保存周报 | 判断内容真假 | 权限收口，便于审计 |
| Workflow | 日期过滤、链式生成、核查、确认 | 直接读写文件 | 每步可记录 |
| 人 | 最终归档确认 | 手工核对每条引用 | 副作用由人负责 |

**为什么不让工作流直接读文件**：读笔记与保存周报都是外部能力，收口到 MCP 后，所有访问都经过同一套校验，Inspector 与宿主看到的行为一致。
**好处在哪里**：换笔记存储位置只改 MCP；换统计规则只改 Skill；换周报格式只改 generator。
**不这么做会引起什么错误**：工作流里散落多个 `open()`，某天路径拼错，就会读到沙盒外的文件。

### 3.4 事实核查规则

评估器检查五件事：

| 维度 | 看什么 | 硬条件 |
| :--- | :--- | :--- |
| `grounding` | 结论引用的笔记是否存在、依据文本是否在原文中 | 有一条无依据就 0 分 |
| `citation` | 结论末尾是否有 `[note-id]` | 缺引用就 0 分 |
| `coverage` | 每篇范围内笔记是否有摘要与结论 | 缺摘要 0 分 |
| `stats` | 统计结果是否覆盖全部范围内笔记且元数据一致 | 不一致扣分 |
| `length` | 摘要与结论数量是否合理 | 越界扣分 |

第一轮草稿会包含一条固定示例：

```text
团队计划在下周发布全新版本并立即全员推广 [note-999]
```

这条结论在样本笔记中不存在，评估器会返回：

```text
无原文依据的结论：note-999（笔记不在本周范围）
```

第二轮生成会移除它，只保留能回查原文的内容。

**为什么故意放一条错结论**：只有让失败真实发生，才能证明评估器不是摆设。演示永远全绿，回归就无从谈起。
**为什么不移交给人工修改**：这条错误是「无依据」这类机器可判定的问题，交给代码更稳定；真正需要人判断的是「结论是否值得写进周报」。

### 3.5 日期过滤与统计是两层

样本有 6 篇笔记，但默认周报只包含 5 篇：`note-006` 的日期是 `2026-11-28`，不在 `2026-11-30 ~ 2026-12-06` 内。

| 动作 | 是否包含 note-006 | 原因 |
| :--- | :--- | :--- |
| Skill 统计 | 包含 | 统计面向整个笔记库 |
| 周报草稿 | 不包含 | 日期过滤属于本次任务范围 |

**为什么不把过滤写进 Skill**：Skill 是可复用的统计能力，不应该知道某次周报的范围；范围是任务参数，放在 `prompt.md` 与工作流里。
**不这么做会引起什么错误**：统计和周报数量对不上，你会以为是脚本漏了文件，其实是两层职责混在一起。

### 3.6 人工确认怎么设计

确认时展示四块信息：

| 信息 | 例子 | 作用 |
| :--- | :--- | :--- |
| 标题 | `个人笔记周报（2026-11-30 ~ 2026-12-06）` | 确认范围没拿错 |
| 数量 | 笔记 5 篇、结论 5 条 | 快速判断是否异常 |
| 关注点 | `agent（1）、eval（1）` | 看本周重心是否符合直觉 |
| 目标动作 | 是否调用 `save_report` | 明确副作用 |

**为什么确认整份报告而不是逐条结论**：每条结论已被机器核对过引用；人需要把关的是「这份报告是否值得归档」，而不是重复做机器已经完成的子串检查。
**为什么默认拒绝**：非交互环境里误触 `--apply` 会直接写文件；默认不通过，最多多一步确认。

### 3.7 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 读笔记 | 自己拼 `notes/note.md` 路径 | 调 `read_note(note_id)` |
| 结论 | 「下周将上线新版本」 | 「完成路由与评分拆分 [note-001]」 |
| 统计 | 让模型自己数字数 | Skill 脚本统计 |
| 保存 | 直接 `write_text` | MCP `save_report`，检查引用与覆盖 |
| 失败 | 把 8 分当通过 | `grounding` 必须满分 |
| 归档 | 默认写文件 | 默认 dry-run，确认后写 |

### 3.8 为什么这个项目不接外部模型

样本笔记内容有限，规则提取已经足够稳定；接入外部模型会带来三个问题：需要密钥、输出不可复现、离线演示失效。本项目刻意用「第一条要点 + 引用」作为生成策略，让教学质量集中在链路本身。

| 需求 | 本项目做法 | 什么时候才值得接模型 |
| :--- | :--- | :--- |
| 摘要 | 取第一条要点行 | 需要改写语气或合并多条要点时 |
| 结论 | 复用要点行并加引用 | 需要跨笔记归纳时 |
| 标签统计 | Skill 脚本 | 永远不需要模型 |
| 事实核查 | 子串与引用检查 | 需要语义级判断时再升级 |

**为什么先不接**：一旦模型参与生成，评测就要处理采样波动；本项目先把「检索、统计、核查、确认」跑稳。等需要接模型时，只需替换 `generator.py`，评估器与 Trace 不用动。

### 3.9 一次运行的完整时序

以 `python3 workflow.py --apply --yes` 为例：

1. CLI 解析日期范围，校验格式与先后顺序。
2. 通过 MCP `list_notes` 获取全部笔记元数据。
3. 对每篇笔记调用 `read_note`，拿到正文。
4. 按 `start` 与 `end` 过滤，样本中 6 篇保留 5 篇。
5. 调用 Skill 统计脚本，得到字数、行数与标签。
6. 第一轮链式生成：每篇笔记取一条要点，追加一条无依据示例结论。
7. 评估器打分，`grounding=0`，整体不通过。
8. 第二轮优化：移除无依据结论，保留全部可回查内容。
9. 再次评估通过，渲染 Markdown。
10. 人工确认通过后调用 `save_report`，写入 `reports/week_2026-12-06.md`。
11. 每一步写入 `traces/run.jsonl`。

**为什么第一轮要真实失败**：如果演示永远成功，你就无法确认评估器真的在工作。让错误可控地出现一次，比事后口头解释「它会拦」更有说服力。

**为什么保存走 MCP 而不是工作流直接写**：保存是有副作用的动作，收口到 MCP 后，可以被 Inspector 单独验证，也可以被宿主复用，而不是藏在某个 Python 函数里。

### 3.10 样本笔记说明

| 笔记 | 日期 | 标签 | 作用 |
| :--- | :--- | :--- | :--- |
| `note-001` | 2026-11-30 | agent、workflow | 工作流拆分结论 |
| `note-002` | 2026-12-01 | mcp、server | 笔记服务结论 |
| `note-003` | 2026-12-02 | skill、stats | 统计脚本结论 |
| `note-004` | 2026-12-03 | eval、quality | 回归评测结论 |
| `note-005` | 2026-12-04 | plan、meeting | 周报流程结论 |
| `note-006` | 2026-11-28 | legacy、plan | 范围外样本，验证日期过滤 |

前五篇在默认周报范围内；`note-006` 故意放在范围外。统计脚本能看到它，周报生成时必须过滤它。这组样本同时验证了「统计覆盖全库」与「周报只看本周」两层职责。

### 3.11 为什么第一版不做向量检索

六篇笔记用标签和日期就能筛出来，向量检索反而会引入嵌入模型、索引文件与相似度阈值。第一版的检索能力刻意保持简单：

| 检索需求 | 本项目做法 | 触发升级的信号 |
| :--- | :--- | :--- |
| 本周写了什么 | 日期过滤 | 永远够用 |
| 关注哪个主题 | 标签搜索 | 标签失控或同义标签太多 |
| 语义相近的笔记 | 暂不支持 | 笔记超过几百篇且标签难维护 |

**为什么不提前上索引**：向量检索解决的是「找不到」的问题，不是「不可信」的问题。这个项目的核心风险是幻觉与覆盖，先用引用和评分解决它们；等笔记规模真的让查找变慢，再按触发信号升级。

**升级时保持什么不变**：MCP 工具名与返回字段尽量不变，让宿主与工作流少改；Skill 继续只做统计；评估器的引用规则不因检索方式改变。这条边界让后续升级不至于推倒重来。

## 4. 里程碑 1：准备环境并跑通测试

### 4.1 安装

```bash
cd 06-final-review-and-capstone/capstone-02-notes-reporter
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

国内网络卡在 `mcp` 下载时，先换镜像源重试；仍失败时检查代理与 DNS，不要跳过依赖继续跑。

### 4.2 跑测试

```bash
python3 -m pytest -q
```

预期：

```text
...............                                                          [100%]
15 passed
```

15 条测试覆盖：统计覆盖、标签小写化、MCP 列表与读取、非法 id 拒绝、标签搜索、保存与拒绝覆盖、无引用拒绝、周报过滤旧笔记、dry-run 不写文件、无依据结论判失败、优化后引用齐全、拒绝确认不归档、确认后归档、Eval 脚本、CLI dry-run。

### 4.3 验收点 1

- [ ] 15 条测试全部通过
- [ ] `sample_data/reports/` 没有任何新增文件
- [ ] 六篇原始笔记内容不变

## 5. 里程碑 2：默认 dry-run 生成周报

```bash
python3 workflow.py
```

预期输出较长，先看开头（节选）：

```text
# 个人笔记周报（2026-11-30 ~ 2026-12-06）

## 本周关注点

agent（1）、eval（1）、mcp（1）、meeting（1）、plan（1）、quality（1）、server（1）、skill（1）、stats（1）、workflow（1）

## 每篇笔记摘要

### Agent 工作流拆分 [note-001]

- 完成路由与评分的模块拆分，路由只负责分类，评分只负责质量判断。 [note-001]
```

中间依次是另外四篇笔记的摘要与五条「本周结论」。真实末尾输出是：

```text
## 下一步

- 保留原始笔记，复盘时按引用回查原文。


评估：10.0/10 scores={'grounding': 10, 'citation': 10, 'coverage': 10, 'stats': 10, 'length': 10} passed=True
状态：drafted；轮次：2；归档：未归档；Trace：.../traces/run.jsonl
```

注意「轮次：2」：第一轮包含无依据结论，被评估器打回；第二轮移除后通过。这正是 Evaluator-Optimizer 的效果。

### 5.1 验收点 2

- [ ] 周报只包含 5 篇范围内笔记
- [ ] `note-006` 不出现在摘要与结论中
- [ ] 每条结论末尾都有 `[note-id]`
- [ ] `sample_data/reports/` 仍没有周报文件

## 6. 里程碑 3：只读统计 Skill

```bash
python3 skills/note-stats/scripts/stats.py --root sample_data/notes
```

输出包含每篇笔记的日期、字数、行数与标签，以及标签统计。例如 `plan` 出现 2 次，`agent` 出现 1 次。

加 `--json` 会得到结构化输出：

```bash
python3 skills/note-stats/scripts/stats.py --root sample_data/notes --json
```

输出较长，下面是节选（完整结果包含 6 篇笔记与 11 个标签；周报环节只统计本周范围内的 10 个）：

```json
{
  "notes": [
    {
      "id": "note-001",
      "title": "Agent 工作流拆分",
      "date": "2026-11-30",
      "tags": ["agent", "workflow"],
      "words": 385,
      "lines": 9
    }
  ],
  "tag_counts": {"agent": 1, "workflow": 1}
}
```

**为什么统计交给脚本而不是模型**：数字数、数标签是确定性任务，脚本的输出可复现、可测试；让模型「估一下」会漂移。
**为什么只统计正文**：frontmatter 是元数据，不是本周写下的内容；把它算进字数会误导篇幅判断。

### 6.1 验收点 3

- [ ] 六篇笔记全部被统计到
- [ ] 标签统一小写
- [ ] 字数与行数大于 0
- [ ] 运行后笔记文件不变

## 7. 里程碑 4：最小权限 MCP Server

Server 提供四个工具、两个资源、一个提示词：

| 类型 | 名称 | 作用 | 边界 |
| :--- | :--- | :--- | :--- |
| Tool | `list_notes` | 列出笔记元数据 | 只读 |
| Tool | `read_note` | 读取指定笔记正文 | id 必须合法且存在 |
| Tool | `search_notes` | 按标签搜索 | 只读 |
| Tool | `save_report` | 保存周报 | 必须有引用，拒绝覆盖 |
| Resource | `notes://index` | 笔记索引 | 只读 |
| Resource | `reports://list` | 已归档周报列表 | 只读 |
| Prompt | `weekly_report_prompt` | 周报任务模板 | 可复用 |

### 7.1 用 MCP Inspector 验证

```bash
npx -y @modelcontextprotocol/inspector python3 server/server.py
```

国内网络卡在 `npx` 时可先配置：

```bash
npm config set registry https://registry.npmmirror.com
```

依次测试：

1. 调 `list_notes`，应返回 6 篇笔记。
2. 调 `read_note`，`note_id="note-001"`，应返回正文。
3. 调 `read_note`，`note_id="../secret"`，应被拒绝。
4. 调 `search_notes`，`tag="mcp"`，应返回 `note-002`。
5. 调 `save_report`，内容里没有 `[note-`，应被拒绝。
6. 在临时目录里再调一次合法 `save_report`，应创建文件；重复调用应拒绝覆盖。

第 6 步会写文件，建议先复制沙盒：

```bash
cp -r sample_data /tmp/notes-inspector
NOTES_REPORTER_NOTES_DIR=/tmp/notes-inspector/notes \
NOTES_REPORTER_REPORTS_DIR=/tmp/notes-inspector/reports \
npx -y @modelcontextprotocol/inspector python3 server/server.py
```

### 7.2 验收点 4

- [ ] 四个工具、两个资源、一个提示词都能列出
- [ ] 非法 id 与无引用内容被拒绝
- [ ] 合法保存成功，重复保存被拒绝
- [ ] 原始笔记未被修改

## 8. 里程碑 5：人工确认后归档

先复制沙盒，不要直接在真实笔记库上试：

```bash
cp -r sample_data /tmp/notes-demo
python3 workflow.py \
  --notes /tmp/notes-demo/notes \
  --reports /tmp/notes-demo/reports \
  --apply --yes --out /tmp/notes-demo/traces
```

预期末尾：

```text
评估：10.0/10 scores={'grounding': 10, 'citation': 10, 'coverage': 10, 'stats': 10, 'length': 10} passed=True
状态：archived；轮次：2；归档：/tmp/notes-demo/reports/week_2026-12-06.md；Trace：/tmp/notes-demo/traces/run.jsonl
```

查看 Trace：

```bash
cat /tmp/notes-demo/traces/run.jsonl
```

```text
{"stage": "retrieve", "notes": 6, "week_notes": 5, "elapsed_ms": 1087.8}
{"stage": "stats", "stats": 5, "tags": 10, "elapsed_ms": 1087.8}
{"stage": "draft", "round": 1, "conclusions": 6, "score": 8.0, "passed": false, "elapsed_ms": 1087.8}
{"stage": "optimize", "round": 1, "feedback": ["无原文依据的结论：note-999（笔记不在本周范围）"], "elapsed_ms": 1087.8}
{"stage": "draft", "round": 2, "conclusions": 5, "score": 10.0, "passed": true, "elapsed_ms": 1087.9}
{"stage": "human_gate", "status": "confirmed"}
{"stage": "archive", "week": "2026-12-06", "path": "/tmp/notes-demo/reports/week_2026-12-06.md"}
{"stage": "done", "status": "archived", "rounds": 2, "elapsed_ms": 2007.8}
```

去掉 `--yes`，终端会展示标题、数量与关注点，然后询问是否归档。输入 `N` 时状态为 `pending_confirmation`，`reports/` 不会新增文件。

**为什么 `week` 用结束日期命名**：一周的产物按「所属周期最后一天」命名，方便按日期排序；保存逻辑会拒绝同一天重复归档。
**为什么归档后不再改报告**：报告是快照，改它会破坏「当时确认过什么」的记录。需要修正就生成下一期，或在人工确认前修改草稿。

### 8.1 验收点 5

- [ ] 拒绝确认时不写文件
- [ ] 确认后 `week_2026-12-06.md` 存在
- [ ] 报告包含 `[note-001]` 等引用
- [ ] 原始六篇笔记未变化
- [ ] Trace 能还原两轮生成与确认过程

### 8.2 归档失败怎么办

`save_report` 只有两个失败点：内容缺引用，或目标文件已存在。两种情况都不会写半截文件；`write_text` 前先完成全部校验，失败时 `reports/` 保持原状。

| 失败 | 状态 | 文件 | 处理 |
| :--- | :--- | :--- | :--- |
| 缺引用 | `needs_review` 或保存被拒 | 不写 | 回到生成器补引用或删结论 |
| 目标已存在 | 保存被拒 | 不覆盖 | 人工检查旧报告，改名后再试 |
| 确认被拒绝 | `pending_confirmation` | 不写 | 下一轮重新确认 |
| 范围内没有笔记 | `needs_review` | 不写 | 检查日期参数 |

**为什么不做自动改名重试**：同名文件往往意味着重复运行或日期拿错。自动加后缀会让两份周报并存，读者不知道哪份是确认过的。让错误停下来，由人判断，更安全。

## 9. 里程碑 6：Eval 与回归

```bash
python3 evals/run_evals.py
```

预期：

```text
用例                      笔记  结论  轮次  结果
default-week             5   5   2  PASS
date-filter             5   5   2  PASS
citations-present       5   5   2  PASS

结果：3/3 通过
```

三条用例分别检查：默认数量与状态、范围外笔记被过滤、结论引用齐全且无 `note-999`。它们全部是 dry-run，不写任何文件。

### 9.1 验收点 6

- [ ] Eval 退出码 `0`
- [ ] 3/3 通过
- [ ] `sample_data/reports/` 仍没有周报文件

### 9.2 Eval 失败时先看哪一层

先看 `default-week`：笔记数错，说明日期过滤或 MCP 检索有问题；结论数错，说明生成器或优化器有问题；轮次不是 2，说明回炉逻辑被改坏。再看 `date-filter`：`note-006` 出现，说明范围过滤失效。最后看 `citations-present`：引用缺失或 `note-999` 出现，说明优化没有生效。

**为什么按这个顺序**：数量是地基，过滤是边界，引用是质量。地基错了，后面的绿灯都不可信；先修地基，再看质量。

## 10. 常见报错排查

### 报错 1：`note_id 只允许小写字母、数字与连字符`

**原因**：传入了 `../secret`、大写 id 或凭空猜的 id。
**修复**：先调 `list_notes`，只使用返回的 id；不要手工拼文件路径。

### 报错 2：`周报缺少 [note-id] 引用，拒绝保存`

**原因**：草稿里没有 `[note-`，或引用格式写错。
**修复**：回到生成器检查结论渲染；不要为了保存临时删掉校验，而是补齐引用或删除该结论。

### 报错 3：`周报已存在，拒绝覆盖`

**原因**：同一个日期已经归档过一次。
**修复**：检查 `reports/` 与 `reports://list`；如需重写，先人工确认并改名旧文件。程序默认不覆盖。

### 报错 4：评估一直 `needs_review`

**原因**：范围内笔记为空，或某篇笔记缺摘要/结论，或统计结果与元数据不一致。
**定位**：看 Trace 的 `optimize.feedback`；先确认日期范围，再确认 frontmatter 的 `id/title/tags`。
**修复**：调整日期范围或补齐笔记元数据；不要直接放宽评分阈值。

### 报错 5：`ModuleNotFoundError: No module named 'mcp'`

**原因**：没有激活虚拟环境，或安装漏了依赖。
**修复**：`source .venv/bin/activate` 后执行 `python3 -m pip install -e ".[dev]"`；用 `which python3` 确认。

### 报错 6：统计字数和肉眼数的不一样

**原因**：计数规则是中文按字符、英文按词，只统计正文。
**修复**：按 `references/counting-rules.md` 手工复核一次；不要边看 frontmatter 边数。

## 11. 本课自检清单与小练习

**练习 1**：给 `save_report` 增加 `title` 参数，要求标题必须以「个人笔记周报」开头，并补一条非法标题测试。

**练习 2**：把 `--start/--end` 改成 `--week 2026-W49`，自动换算起止日期。说明为什么显式日期更适合回归测试。

**练习 3**：为 `search_notes` 增加多标签 AND 查询（`tags=["mcp","server"]`），并评估它应该放在 MCP 还是 Skill。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：在 `save_report` 中校验 `title.startswith("个人笔记周报")`，并把它写进文件首行。测试覆盖合法标题与「随便起的名字」两种情况。标题属于输出契约，应尽早拒绝。

练习 2：ISO 周号（国际标准组织的星期编号，如 2026-W49）可以用 `date.fromisocalendar(year, week, 1)` 计算周一，再加 6 天得到周日。显式起止日期更适合回归测试，因为样本日期固定、结果可复现；动态「最近七天」会让每次运行的输入都不同。

练习 3：多标签 AND 查询是「读取笔记库」的能力，放在 MCP 更合适。Skill 负责统计与规则，不应知道笔记检索的底层细节；宿主与工作流都能复用同一个 MCP 工具。

</details>

## 12. 结语：让周报「敢被引用」

这条流水线的核心不是生成文笔，而是让每句话都能回查。无依据结论在第二轮被移除，人工只确认最终快照，原始笔记不被改动，归档不可覆盖。
同样的骨架可以换成会议纪要、项目日志或学习复盘：换的是笔记格式与评估维度，不变的是「检索 → 统计 → 生成 → 核查 → 确认 → 归档」。先让每句话可回查，再谈写得多漂亮，这条顺序在团队协作里更不要颠倒。

下一课是终极成品 D：**个人「错题本 / 知识卡片」智能出题与费曼复盘教练**。重点从事实核查转向有状态多轮循环与记忆更新：按薄弱点出题、引导复述、评分追问、更新下次复习时间。
