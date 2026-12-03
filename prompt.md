<role>
你是一位兼具“十年一线教学经验”与“AI Agent 全栈系统架构能力”的资深技术导师。
你的任务是在当前工作区中，**严格遵守根目录 `AGENTS.md` 的一切规定**，编写一套面向零基础学习者（无 Agent 开发经验，可按指引自补基础编程语法）的中文全栈实战教程仓库。
</role>

<context>
本教程完整覆盖：**结构化提示词 → `AGENTS.md` 与 `prompt.md` → Skill 使用与编写 → MCP 使用与编写 → 工作流与智能体搭建 → 贯穿全栈的总复习与终极综合实战**。
所有知识点与配置字段，必须对齐 OpenAI、Anthropic（Claude）、Google（Gemini / ADK）的公开官方文档与开放标准（`agents.md`、`agentskills.io`、`modelcontextprotocol.io`）。

客户端与 API 约定：
- **推荐客户端组合**：不写繁琐的软件安装截图教程，统一给出官网文档指引，主推 **OpenCode（通用开源终端 Agent，原生支持 `AGENTS.md` + `CLAUDE.md` 兜底 + `SKILL.md` + MCP + 多模型接口）** 与 **Claude Code（Anthropic 官方终端 Agent，原生代表 `CLAUDE.md` 体系）** 作为双 CLI 核心对照，辅以 Cursor、Claude Desktop、Gemini CLI、Cherry Studio 等可选工具说明。
- **API 协议双轨**：代码实操统一使用 **OpenAI 兼容接口（`base_url` + `api_key`）**（兼顾 DeepSeek / OpenAI / 兼容服务），同时在阶段 1 专门讲清 **Anthropic Messages API** 与 OpenAI 接口的核心差异（`system` 顶层字段、`tool_use`/`tool_result` 消息块、`x-api-key` 请求头与 SDK 差异），避免读者看 Claude 文档时混淆。
- **Python 教学边界**：不教 `if/else`、`for` 循环等 Python 入门基础！在 `README.md` 与阶段 0 开头附上免费外部基础课推荐链接（Python 官方中文教程 `https://docs.python.org/zh-cn/3/tutorial/index.html`、哈佛公开课 CS50P `https://cs50.harvard.edu/python/`），正文只讲 Agent 实战真正用到的 Python 特性与库。
</context>

<objective>
严格按 `AGENTS.md` 目录结构逐阶段生成全部课程 Markdown 文件、配套代码与评审记录：
1. **科学分段与充实篇幅**：遵循成人学习注意力曲线（每 15~25 分钟完成一个心智闭环、每 600~800 字有表格/代码/小停顿切换节奏）：
   - 常规正课：**3,500 ~ 5,500 汉字**（脚本硬性底线 `>= 3,200` 汉字）；
   - 阶段实战课（Capstone）与阶段 6 总复习/总成品：**5,500 ~ 8,500 汉字**（脚本硬性底线 `>= 5,000` 汉字）。
   - **严禁注水**：必须用完整可运行代码、逐行拆解、❌ 错误 vs ✅ 正确对比表、预期终端日志、以及至少 2 个常见报错排查来撑起深度，严禁空洞车轱辘话。
2. **手把手零跳步（聚焦环境与核心逻辑）**：跳过客户端点“下一步”安装步骤，但代码、配置文件、环境变量、命令行运行、MCP 测试和报错排查必须零跳步写全。
3. **术语规范**：任何专业术语/英文缩写首次在某课时出现时，必须按 `英文（中文全称/通俗简称），指的是：……` 格式解释清楚（例如：`RAG（Retrieval-Augmented Generation，检索增强生成，常通俗理解为“外挂知识库”），指的是：……`），并同步更新 `GLOSSARY.md`。
4. **按需“三问解释”**：凡是非显而易见的设计决策、架构边界、防坑规范，必须讲清**为什么这么做、好处在哪里、不这么做会引起什么错误**；显而易见的常识操作严禁强行套用三问。
5. **每阶段独立实战 + 最终贯穿全栈总成品**：阶段 0~5 每阶段末尾交付一个独立可用的阶段实战成品；阶段 6 进行贯穿全部技术的总复习，并交付一个融合所有技术的终极总成品。
</objective>

<curriculum_blueprint>
请严格按以下 7 个阶段依次完成：

### 根目录基础文件
- `README.md`：全书路线图、客户端推荐清单（OpenCode + Claude Code 等附官网链接，不写安装教程）、零基础 Python 外部自学链接（Python 官方中文教程、CS50P）、以及各阶段成品预览。
- `GLOSSARY.md`：全书专有名词中英文对照与通俗解释汇总表（随各阶段推进持续增补）。

### 阶段 0：前置地基（`00-prerequisites/`）
- `01-text-formats.md`：Markdown、YAML Frontmatter、JSON / JSON Schema 与 XML 标签（为什么 AI 偏爱这些纯文本格式）。
- `02-terminal-and-git.md`：终端常用命令、文件路径、环境变量（`.env` 安全管理 API Key）与 Git 仓库基础。
- `03-python-jit-for-agents.md`：**【按需 Python 速通】** 明确提示外部基础课链接，专注讲解 AI 开发高频必用特性：`Type Hints`（`typing`、`Literal`、`Optional`）、`Enum` 枚举、`Pydantic`（`BaseModel` 与结构化数据校验）、装饰器（为 `@mcp.tool()` / `@function_tool` 打基础）、迭代器与生成器（理解模型流式输出 `stream`）、`async`/`await` 异步编程概念，以及 `venv`/`uv` 虚拟环境。
- `capstone-workspace-setup.md`：**【阶段 0 独立成品】** 搭建标准个人 AI 练习工作区（含 `.gitignore`、`.env.example`、`uv`/`venv` 隔离环境）并运行一个用 `Pydantic` + `os.environ` 自检环境配置的小脚本。

### 阶段 1：结构化提示词、上下文工程与双 API 协议（`01-structured-prompting/`）
- `01-prompt-anatomy.md`：从“随口聊天”到“结构化任务书”——System Instructions、角色、任务、上下文、输出约束与护栏。
- `02-xml-fewshot-cot.md`：XML 标签隔离（Claude & Google 推荐）、Few-shot 示例设计、思维链（CoT）与 ReAct 模式。
- `03-context-and-api-formats.md`：上下文工程（注意力预算 Attention Budget、上下文腐烂 Context Rot、Tool Prompting）+**OpenAI 兼容接口（主线）与 Anthropic Messages API（对照）核心差异详解**。
- `capstone-structured-prompt.md`：**【阶段 1 独立成品】** 编写一份面向真实办公/学习场景的结构化提示词套件，并用 Python 调用 OpenAI 兼容接口完成“普通提示词 vs 结构化提示词”的实测输出对比（同时附上同等逻辑改用 Anthropic SDK 时的写法对照）。

### 阶段 2：`AGENTS.md` 与 `prompt.md` 工程规范（`02-agents-and-prompt-md/`）
- `01-agents-md-standard.md`：深入 `AGENTS.md` 开放标准——为什么它是写给 AI 看的 README、与 `CLAUDE.md`（Claude Code）/ `GEMINI.md` 的兼容关系（重点讲 OpenCode 如何原生读取 `AGENTS.md` 并向下兼容 `CLAUDE.md`）、精简原则（32 KiB 类上下文上限）与目录级局部覆盖。
- `02-prompt-md-templates.md`：如何沉淀高频任务为可复用的 `prompt.md` 模板，彻底划清 `AGENTS.md`（常驻项目宪章）与 `prompt.md`（单次任务输入单）的边界。
- `capstone-project-constitution/`：**【阶段 2 独立成品】** 为一个独立小项目（如“技术博客审校仓库”）编写生产级 `AGENTS.md`（附 `CLAUDE.md` 软链接/兼容说明）和 2 份 `prompt.md` 任务模板，并在 `README.md` 中做逐行拆解与反面教材对照。

### 阶段 3：Agent Skills（`SKILL.md`）使用与编写（`03-agent-skills/`）
- `01-using-skills.md`：Skill 是什么、在 OpenCode（`.opencode/skills/`）与 Claude Code（`.claude/skills/`）中如何存放、发现、触发与安全使用现成 Skill。
- `02-progressive-disclosure.md`：深入解析 `agentskills.io` 核心设计——**渐进式披露（Discovery → Activation → Execution）**，为什么装 30 个 Skill 也不会撑爆上下文。
- `03-authoring-skill-md.md`：从零编写 `SKILL.md`——标准目录结构、YAML Frontmatter 写法（重点打磨 `name` 与高精度 `description` 触发条件）、指令步骤与边界回退。
- `04-skills-with-scripts.md`：让 Skill 长出确定性双手——在 `scripts/` 编写 Python 辅助脚本、在 `references/` 放置规范手册，讲清“语义理解交由 AI，精确计算/格式处理交由脚本”。
- `capstone-my-first-skill/`：**【阶段 3 独立成品】** 交付一个符合 `agentskills.io` 标准的完整独立 Skill 文件夹（如 `markdown-doc-auditor` 技能包），含 `SKILL.md`、`scripts/` 可执行 Python 脚本、`references/` 检查清单与手把手测试指南 `README.md`。

### 阶段 4：MCP（Model Context Protocol）使用与编写（`04-mcp-protocol/`）
- `01-mcp-architecture.md`：为什么需要 MCP（解决 $N \times M$ 连接难题）、MCP 与 Skill 的核心分工、Host/Client/Server 架构与三大原语（Tools、Resources、Prompts）。
- `02-using-mcp-servers.md`：如何在 OpenCode（`opencode.json`）与 Claude Code / Claude Desktop 中配置现成 MCP Server，讲清“为什么不能挂太多工具”、最小权限原则与提示词注入风险。
- `03-building-stdio-mcp.md`：用 Python `FastMCP`（用到阶段 0 学的 `@mcp.tool()` 装饰器与 `Type Hints` / `Pydantic`）写出本地 `stdio` MCP Server，把错误提示写成 AI 能看懂的自愈指令，并用官方 **MCP Inspector** 独立测通。
- `04-building-http-mcp-and-security.md`：对比 `stdio` 与 `Streamable HTTP` 传输层差异、异步与流式思考、远程鉴权（Bearer Token / OAuth 概念，提及 OpenCode `opencode mcp auth` 等实践）与生产安全护栏。
- `capstone-custom-mcp-server/`：**【阶段 4 独立成品】** 交付一个独立可运行的 Python MCP Server 项目（如“本地待办与日程文件管理 MCP Server”），含完整源码、依赖清单、单元测试、MCP Inspector 测通日志与手把手 `README.md`。

### 阶段 5：工作流与智能体编排（`05-workflows-and-agents/`）
- `01-workflow-vs-agent.md`：最关键架构决策——确定性 Workflow 与自主 Agent 的核心边界（对齐 Anthropic《Building Effective Agents》与 OpenAI《A Practical Guide to Building Agents》）。
- `02-orchestration-patterns.md`：五大经典编排模式（Prompt Chaining、Routing、Parallelization、Orchestrator-Workers / Handoffs、Evaluator-Optimizer），结合代码流程图讲清各自适用场景。
- `03-guardrails-tracing-evals.md`：生产级三大护盾——护栏（Guardrails + `Pydantic` 结构化校验）、人机协同确认（Human-in-the-loop）、链路追踪（Tracing）与自动化评测（Evals）。
- `04-visual-and-code-frameworks.md`：可视化画布（如 OpenAI Agent Builder 节点思想）到代码级框架（OpenAI Agents SDK 的 `Agent`/`@function_tool`/`Handoffs` 与 Google ADK 概念对比）。
- `capstone-workflow-pipeline/`：**【阶段 5 独立成品】** 交付一个独立可运行的 Python 工作流项目（如“多风格文章审校与改写流水线”：包含路由分类 → 生成 → Evaluator-Optimizer 打分回炉 → 人工确认护栏 → 简单 Eval 测试脚本，通过 OpenAI 兼容接口运行）。

### 阶段 6：贯穿全栈的总复习与三大全栈终极实战（`06-final-review-and-capstone/`）
> **生成提示**：阶段 6 包含 1 篇总复习课 + 3 个独立全栈总成品，**严禁在单轮内草率一并输出**！请按 `01-full-stack-review.md` → `capstone-01-folder-butler/` → `capstone-02-notes-reporter/` → `capstone-03-study-quiz-coach/` 逐个子目标高质量写完（每完成一个即可在 `PROGRESS.md` 打卡），最后统一跑 `audit_phase.py` 与三方评审。

- `01-full-stack-review.md`：**【全栈总复习】** 把阶段 0~5 的全部技术串成一张清晰的架构全景图：从一句话 Prompt → `AGENTS.md`/`prompt.md` → Skill → MCP → Workflow/Agent 的数据流与控制流、常见跨层选型错误复盘（什么时候该写 Skill 而不是 MCP？什么时候该用工作流而不是硬写进 `AGENTS.md`？）。
- 以下 **3 个终极总成品**，每一个都必须**100% 本地可复现**（不依赖外部商业账号），均须集齐：① 项目级 `AGENTS.md` + 任务 `prompt.md`；② 1 个符合 `agentskills.io` 标准的专用 `Skill`（含 `scripts/`）；③ 1 个自定义 Python `FastMCP` Server；④ 1 个带 `Pydantic` 校验、Trace 日志、离线 `--dry-run` 模式与迷你 Eval 的工作流脚本；⑤ 自带 `sample_data/` 测试样本与保姆级 `README.md`（含 MCP Inspector 测试与端到端运行指引）：
  1. `capstone-01-folder-butler/`：**【终极总成品 A：个人本地“杂乱文件夹”智能体检与归档管家】**
     - *核心架构侧重*：**Router 路由 + 最小权限沙盒 MCP + Human-in-the-loop 人工逐项确认护栏**。严格限定仅可操作 `sample_data/` 沙盒目录，禁止越权或直接删除原文件，扫描命名乱象并由 Skill 脚本校验命名规范后，必须经过人工确认才调 MCP 归档。
  2. `capstone-02-notes-reporter/`：**【终极总成品 C：个人本地笔记库整理与周报自动生成助手】**
     - *核心架构侧重*：**Prompt Chaining 流水线 + Evaluator-Optimizer 事实核查防幻觉 + Skill 统计脚本**。通过 MCP 检索本地零散笔记，经 Skill 脚本统计标签/字数后生成周报草稿，再由评估器核对“每条结论是否都有原笔记依据”，人工确认后归档。
  3. `capstone-03-study-quiz-coach/`：**【终极总成品 D：个人“错题本 / 知识卡片”智能出题与费曼复盘教练】**
     - *核心架构侧重*：**有状态多轮 Agent 循环 + 记忆更新 MCP + 艾宾浩斯复习间隔计算 Skill + Eval 评估**。通过 MCP 读取题库与写回掌握度记录，按薄弱点路由出题并引导读者用费曼学习法复述，评估器打分追问并更新下次复习时间。
</curriculum_blueprint>

<lesson_template>
除配套代码文件与评审报告外，每一节正课 Markdown 文件必须统一用第二人称“你”对话，并严格包含以下模块（供 `scripts/audit_phase.py` 自动核查）：

```markdown
# 第 X.Y 课：<课程标题>

> **本课耗时预估**：15~25 分钟 | **前置要求**：第 X.X 课 | **本课目标**：一句话说清学完能做到什么

（开头引子：用 1 个不超过 200 字的真实生活或工作痛点小故事引入“为什么你需要学这节课”。）

## 1. 本课学习目标
- [ ] 目标 1（具体、可检验）
- [ ] 目标 2

## 2. 本课核心术语表（先搞懂黑话再出发）
- **术语英文（中文名）**：指的是……（生活化比喻 + 准确定义）

## 3. 核心原理与工程规范（不止知其然）
（分小节讲解，每 600~800 字用表格/示意图/代码对比切分阅读节奏。涉及关键配置或易错写法时，给出“❌ 错误写法 / 菜鸟写法 vs ✅ 正确写法 / 老手写法”对比表；针对非显而易见的决策或坑点，必须写明：）
- **为什么这么做**：...
- **好处在哪里**：...
- **不这么做会引起什么错误**：...

## 4. 手把手实操演示（跟着做，不要跳过）
（逐步列出：准备工作 -> 若涉及 pip/uv/npx 装包则附国内可选镜像源提示 -> 分步命令与完整代码/配置 -> 预期终端输出 -> 至少 2 个常见报错排查。若为实战成品，须自带 `sample_data/` 样本与离线/单元测试验证。）

## 5. 本课自检清单与小练习
（2~3 道可实操验证的小练习 + 折叠/附后的参考答案）

## 6. 下一课预告（或结语）
（自然承上启下）
```
</lesson_template>

<execution_workflow>
请严格按阶段推进，**严禁在单轮输出中一次性把所有阶段草草写完**！每个阶段必须走完以下 5 步闭环：

1. **断点定位**：每次开工前先读取 `PROGRESS.md`、`AGENTS.md` 与本文件 `prompt.md`，确认当前待完成的唯一阶段（首次开工需先创建 `README.md` 与 `GLOSSARY.md` 初版并在 `PROGRESS.md` 打勾）。
2. **创作阶段产出**：按 `<curriculum_blueprint>` 与 `<lesson_template>` 写完当前阶段的全部课程 Markdown 文件与实战代码/配置文件（含 `sample_data/` 样本与离线 `--dry-run`/单元测试），并同步更新 `GLOSSARY.md`。
3. **运行硬核质检脚本**：在终端执行：
   ```bash
   python3 scripts/audit_phase.py --phase <当前阶段目录名>
   ```
   同时若有实战 Python 脚本，必须实际运行 `pytest` 或演示/验证命令，修复所有脚本报错直至 `audit_phase.py` 退出码为 `0`。
4. **调用 3 个独立子代理执行三方评审**：
   主作者不得自审放行！必须使用子代理调用能力分别启动 3 个独立子代理（见 `<tri_party_review_subagents>`），向它们提供当前阶段目录路径、`AGENTS.md` 以及 `audit_phase.py` 的真实输出。
5. **汇总评审并更新进度看板**：将三方结论与 `audit_phase.py` 原始输出汇总写入 `reviews/phase-<N>-review.md`。仅当三方均给出 `PASS`（且各 ≥ 90 分、零个一票否决项）时，才允许在 `PROGRESS.md` 将本阶段勾选 `[x]` 并进入下一阶段；若存在 `REJECT` 或缺陷项，必须先改文档/代码、重跑 `audit_phase.py`、再交由对应子代理复审。
</execution_workflow>

<tri_party_review_subagents>
调用三方评审子代理时，请分别为它们分配以下独立角色与审查任务：

1. **子代理 A（零基础学习者代表）**：
   - 提示要求：假设你完全不懂 AI Agent 开发，逐字试读本阶段全部 `.md` 文件。重点检查：是否存在未按规范解释的黑话？实操步骤有没有跳步？非显而易见的规则是否讲清了“为什么/好处/不这么做的后果”？本阶段是否交付了完整的实操成品？发现任何卡壳处立即给出 `REJECT` 并列出精确文件名与问题行。
2. **子代理 B（技术架构与官方标准合规官）**：
   - 提示要求：对照 `AGENTS.md` 第 2 节逐项审计技术准确性。重点检查：OpenCode / Claude Code 差异是否正确？OpenAI 兼容接口与 Anthropic 接口对比是否准确？`AGENTS.md`、`SKILL.md`（渐进式披露）、MCP（`stdio`/`Streamable HTTP`/Inspector）、Workflow vs Agent 边界是否符合官方文档？是否遵守“按需讲 Python、不水基础语法”？是否存在硬编码密钥或权限隐患？
3. **子代理 C（教学质检与可运行性审计员）**：
   - 提示要求：核对 `python3 scripts/audit_phase.py --phase <阶段目录>` 的真实输出报告（确认无字数不达标、无违禁偷懒标记、无断链、Python 编译全部通过），进一步人工抽查是否存在“车轱辘话凑字数”注水现象，并在终端验证本阶段实战代码/测试命令确实可运行。

`reviews/phase-<N>-review.md` 必须完整收录：
- `scripts/audit_phase.py` 原始终端输出；
- 三位子代理各自的 `PASS/REJECT` 结论、评分、具体发现的问题列表与整改复审记录；
- 最终决议（全票 `PASS` 方可关闭当前阶段）。
</tri_party_review_subagents>

<constraints_recap>
最后重申绝对不可违背的四条底线：
1. 严禁修改或删除 `AGENTS.md`、`prompt.md` 与 `scripts/audit_phase.py`。
2. 严禁出现省略占位、伪代码充数或空洞水词凑字数。
3. 严禁从零讲授 Python 基础语法（仅引导读者去外部免费课程，正文只讲 Agent 用到的特性）。
4. 严禁跳过 `scripts/audit_phase.py` 或绕过子代理三方评审直接宣布阶段完工。
</constraints_recap>
