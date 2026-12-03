# AGENTS.md

> 本文件既是本仓库的**持久化 AI 协作规范**（`AGENTS.md` 标准示范），也是后续驱动模型（如 `deepseek v4.1 flash`）生成整套《零基础 AI Agent 全栈实战教程》时必须严格遵守的**全局宪章**。

---

## 0. 口令自动启动协议（Boot Protocol）

当用户在新会话或续传会话中输入简短口令（如 **`继续下一阶段`**、**`开工`** 或 **`按 START.md 继续`**）时，你**必须**自动执行以下无跳步流程，无需用户重复粘贴长提示词：

1. **读取三件套**：先读取根目录 `PROGRESS.md`、`prompt.md` 与本文件 `AGENTS.md`。
2. **锁定唯一任务单元（防贪多偷懒刹车闸）**：
   - 若 `PROGRESS.md` 首个 `[ ]` 为 `初始化`，则完成 `README.md`、`GLOSSARY.md` 初版后继续完成 `阶段 0`；
   - 其余情况**每次会话只执行 `PROGRESS.md` 中的下一个未勾选阶段**（阶段 6 按 `6.0` → `6A` → `6B` → `6C` 每次只做 1 个子目标）。**严禁擅自连跑多个阶段！**
3. **执行与质量闭环**：按 `prompt.md` 编写全部产物 → 运行 `python3 scripts/audit_phase.py --phase <阶段目录>`（阶段 6 在 `6C` 完成后统一跑）→ 启动 3 个独立子代理完成三方评审并写入 `reviews/phase-<N>-review.md` → 仅当全票 `PASS`（且 ≥ 90 分）时才在 `PROGRESS.md` 打 `[x]`。
4. **停下汇报**：输出本阶段产出清单、`audit_phase.py` 结果摘要与三方评分，然后**停止并等待用户下一句口令**。

---

## 1. 项目定位与目标结构

本项目旨在为**完全零基础（无 Agent 开发经验，可按指引自补基础语法）的学习者**构建一套系统、可实操、不跳步的中文开源教程仓库，完整覆盖：
**结构化提示词 → `AGENTS.md` 与 `prompt.md` → Skill 使用与编写 → MCP 使用与编写 → 工作流与智能体搭建 → 贯穿全栈的总复习与终极实战**。

### 约定目录结构

执行教程生成任务时，所有成品必须按以下目录树组织，禁止把多节课时杂糅进单个超大文件：

```text
.
├── AGENTS.md                           # 本文件：项目级常驻规则与评审标准（只读，禁止任务模型修改）
├── prompt.md                           # 任务级提示词：驱动教程生成的主指令（只读，禁止任务模型修改）
├── START.md                            # 人类快速启动备忘卡（只读，禁止任务模型修改）
├── scripts/
│   └── audit_phase.py                  # 自动化质检脚本（只读，禁止任务模型修改）
├── README.md                           # 仓库总览、学习路线图、客户端推荐与外部前置链接
├── PROGRESS.md                         # 断点续传进度看板（每完成并通过一个阶段后打勾更新）
├── GLOSSARY.md                         # 全书专有名词中英文对照与通俗词典（汇总索引）
├── 00-prerequisites/                   # 阶段 0：前置地基（文本格式/终端与Git/Agent所需Python特性速通）
│   ├── 01-text-formats.md
│   ├── 02-terminal-and-git.md
│   ├── 03-python-jit-for-agents.md
│   └── capstone-workspace-setup.md     # 阶段 0 独立成品：标准个人 AI 练习工作区与环境体检脚本
├── 01-structured-prompting/            # 阶段 1：结构化提示词、上下文工程与双 API 对比
│   ├── 01-prompt-anatomy.md
│   ├── 02-xml-fewshot-cot.md
│   ├── 03-context-and-api-formats.md   # 含 OpenAI 兼容接口为主 + Anthropic Messages API 对比说明
│   └── capstone-structured-prompt.md   # 阶段 1 独立成品：多场景结构化提示词套件与对比评测记录
├── 02-agents-and-prompt-md/            # 阶段 2：AGENTS.md 与 prompt.md 工程规范
│   ├── 01-agents-md-standard.md        # 含 AGENTS.md 与 CLAUDE.md / GEMINI.md 兼容差异
│   ├── 02-prompt-md-templates.md
│   └── capstone-project-constitution/  # 阶段 2 独立成品：完整项目规范包（AGENTS.md + prompt.md + 拆解指南）
├── 03-agent-skills/                    # 阶段 3：Agent Skills（SKILL.md）使用与编写
│   ├── 01-using-skills.md
│   ├── 02-progressive-disclosure.md
│   ├── 03-authoring-skill-md.md
│   ├── 04-skills-with-scripts.md
│   └── capstone-my-first-skill/        # 阶段 3 独立成品：符合 agentskills.io 标准的完整 Skill 文件夹
├── 04-mcp-protocol/                    # 阶段 4：MCP（Model Context Protocol）使用与编写
│   ├── 01-mcp-architecture.md
│   ├── 02-using-mcp-servers.md
│   ├── 03-building-stdio-mcp.md
│   ├── 04-building-http-mcp-and-security.md
│   └── capstone-custom-mcp-server/     # 阶段 4 独立成品：可被 MCP Inspector 测通的 Python MCP Server
├── 05-workflows-and-agents/            # 阶段 5：工作流与智能体编排
│   ├── 01-workflow-vs-agent.md
│   ├── 02-orchestration-patterns.md
│   ├── 03-guardrails-tracing-evals.md
│   ├── 04-visual-and-code-frameworks.md
│   └── capstone-workflow-pipeline/     # 阶段 5 独立成品：带护栏、追踪与评测的确定性+智能工作流
├── 06-final-review-and-capstone/       # 阶段 6：贯穿全栈的总复习与三大全栈终极实战
│   ├── 01-full-stack-review.md         # 串联 Prompt/AGENTS.md/Skill/MCP/Workflow 的全栈总复习与选型决策树
│   ├── capstone-01-folder-butler/      # 终极总成品 A：个人本地“杂乱文件夹”智能体检与归档管家
│   ├── capstone-02-notes-reporter/     # 终极总成品 C：个人本地笔记库整理与周报自动生成助手
│   └── capstone-03-study-quiz-coach/   # 终极总成品 D：个人“错题本/知识卡片”智能出题与复盘教练
└── reviews/                            # 子代理三方评审记录存档
    └── phase-<N>-review.md
```

---

## 2. 技术标准、客户端与教学范围约定（不可违背）

所有课程内容必须与以下公开官方文档、开放标准及生态组合保持一致，禁止凭空编造字段或过时写法：

1. **客户端选型策略（不写繁琐安装教程）**：
   - 不占用篇幅写“下一步、下一步”的软件安装截图教程，统一在 `README.md` 与对应课时给出**推荐工具清单及官网文档链接**。
   - **主力双 CLI 推荐组合**：以 **OpenCode（开源通用终端 Agent，原生支持 `AGENTS.md` + `CLAUDE.md` 兜底 + `SKILL.md` + MCP + OpenAI 兼容/Anthropic 多模型）** 与 **Claude Code（Anthropic 官方终端 Agent，原生代表 `CLAUDE.md` 体系）** 作为核心对照示范，同时在适当时简要提及 Cursor、Claude Desktop、Gemini CLI、Cherry Studio 等常见替代品。
2. **API 协议双轨说明**：
   - **实操主线**：统一采用 **OpenAI 兼容接口（OpenAI-Compatible Chat Completions / `base_url` + `api_key`）**，确保 DeepSeek、OpenAI 及各类兼容服务可无缝复用同一套代码。
   - **必讲对照**：在阶段 1 专门讲清 **Anthropic Messages API** 与 OpenAI 接口的核心差异（例如 `system` 提示词在顶层独立传入而非放在 `messages` 中、工具调用的 `tool_use` / `tool_result` 消息块结构、`x-api-key` 请求头差异），避免读者翻看 Claude 官方文档或切换协议时混淆。
3. **Python 教学边界（按需速通，不讲基础语法）**：
   - **禁止**在本教程里从头讲授变量、循环、`if/else` 等通用 Python 入门基础。
   - 必须在 `README.md` 及阶段 0 开头明确提示无 Python 基础的读者先去阅读外部免费优质课程（例如 **Python 官方中文教程** `https://docs.python.org/zh-cn/3/tutorial/index.html` 与哈佛大学公开课 **CS50P** `https://cs50.harvard.edu/python/`）。
   - 教程正文中**只讲 AI Agent / Skill / MCP / Workflow 开发真正用到、且新手最容易卡壳的 Python 特性与库**：`Type Hints`（`typing`、`Literal`、`Optional`）、`Enum` 枚举、`Pydantic`（`BaseModel` 与结构化输出/参数校验）、装饰器（如 `@mcp.tool()`、`@function_tool`）、迭代器与生成器（理解大模型流式输出 `stream`）、`async`/`await` 异步编程基础、`os.environ` 与 `venv`/`uv`。
4. **权威技术规范对齐**：
   - **提示词与上下文工程**：对齐 OpenAI Prompt Engineering Guide、Anthropic Claude Prompt Engineering 与 Context Engineering（“注意力预算 / Attention Budget”与“上下文腐烂 / Context Rot”）、Google《Prompt Engineering》白皮书及《System instructions and prompt engineering for agentic AI》。
   - **`AGENTS.md` 与 `CLAUDE.md`**：对齐 `agents.md` 开放标准（Linux Foundation 下 Agentic AI Foundation 托管）、OpenAI Codex（关注如 32 KiB 精简上限与子目录局部覆盖）及 OpenCode / Claude Code 实践。
   - **Agent Skills**：对齐 `agentskills.io` 开放标准与 Anthropic Agent Skills 课程——文件夹形态（`SKILL.md` + 可选 `scripts/`、`references/`、`assets/`）、YAML Frontmatter、以及**渐进式披露（Progressive Disclosure：发现 → 激活 → 执行）**。
   - **MCP**：对齐 `modelcontextprotocol.io` 官方规范——三大原语（Tools、Resources、Prompts）、两种传输层（`stdio` 与 `Streamable HTTP`）、Python `FastMCP` / TypeScript SDK、以及官方 `MCP Inspector` 独立测试。
   - **工作流与 Agent**：对齐 Anthropic《Building Effective Agents》、OpenAI《A Practical Guide to Building Agents》（含 Agent Builder 与 Agents SDK）以及 Google Agent Development Kit（ADK）。

---

## 3. 编写约束（科学认知负荷 + 严禁偷懒注水）

### 3.1 基于注意力曲线的篇幅与分段规范
结合成人技术学习的认知负荷与注意力曲线（单次专注约 15~25 分钟、技术阅读节奏约 300~400 汉字/分钟 + 动手停顿）：
- **常规正课**：建议 **3,500 ~ 5,500 汉字**（脚本硬性底线 `>= 3,200` 汉字），每 600~800 字必须通过小标题、对比表、代码框或小步自检切分节奏，避免大段无呼吸感文字墙。
- **阶段实战课（Capstone）与阶段 6 总复习/总成品**：建议 **5,500 ~ 8,500 汉字**（脚本硬性底线 `>= 5,000` 汉字），拆分为清晰的 Milestone（里程碑 1 → 验收点 1 → 里程碑 2 → 验收点 2）。
- **严禁注水与偷懒**：
  - 篇幅必须靠**完整可运行代码/配置、逐行原理解析、正反对比表（❌ 错误 vs ✅ 正确）、真实终端输出、以及至少 2 个常见报错排查**支撑，严禁用空洞的“众所周知”“非常重要”车轱辘话凑字数。
  - 禁止出现 `TODO`、`TBD`、`FIXME`、`此处省略`、`此处略去`、`略过基础步骤`、`自行百度`、`同理可得`、`其余代码同上`、`省略若干`、`见上文`、`依此类推` 或独立 `...` 占位行。

### 3.2 统一教学文风与实操完备性
- **统一文风锚点**：全书统一使用第二人称 **“你”** 与读者对话；每节正课开头用 **1 个不超过 200 字的真实生活/工作痛点小故事** 引入，避免一上来就抛干硬定义；关键配置项（如提示词、`AGENTS.md`、`SKILL.md` 的 `description`、MCP 工具的 Docstring）须提供 **“❌ 菜鸟写法 vs ✅ 老手写法”** 对比。
- **自带样本数据与离线可测**：凡需要读取输入文件的实战成品，必须在对应实战目录 `sample_data/` 中附带 2~3 份逼真样例文件；代码类实战（阶段 4/5/6）须同时附带无需消耗真实 API 额度的单元测试或 `--dry-run` 演示模式。
- **国内网络防坑提示**：涉及 `pip`、`uv`、`npm`/`npx` 装包或拉取测试工具（如 `MCP Inspector`）时，必须简短附带可选国内镜像源提示与常见网络超时排查，降低零基础读者卡死率。

### 3.3 专有名词与术语规范
- 任何专业术语或英文缩写**首次在某课时出现时**，必须遵循固定格式给出**中英文全称 + 通俗解释**：
  > 格式示例：**`RAG（Retrieval-Augmented Generation，检索增强生成，常通俗理解为“外挂知识库”）`，指的是：……**
- 并同步更新进根目录 `GLOSSARY.md`。

### 3.4 “三问解释原则”（按需触发，拒绝无效废话）
- 凡是**非显而易见**的设计决策、工程规范、架构选择或防坑点，必须明确讲透：
  1. **为什么这么做**
  2. **好处在哪里**
  3. **不这么做会引起什么错误**
- **反啰嗦豁免**：对于显而易见的常识性操作（如“为什么要建文件夹”“为什么要保存文件再运行”），**禁止强行套用这三问模板**。

### 3.5 安全与工程护栏
- 示例代码与配置模板**严禁包含真实或硬编码 API Key / Token**，统一使用环境变量或 `.env.example` 占位，并将 `.env` 写入 `.gitignore`。
- 所有实战脚本与 MCP 示例必须附带**最小权限说明**与**可验证命令**。

---

## 4. 验收标准与子代理三方评审机制（Quality Gates）

每完成一个大阶段（阶段 0 至阶段 6），在进入下一阶段前，**必须依次执行硬核脚本审计与子代理三方独立评审**，并将结果写入 `reviews/phase-<N>-review.md`。

### 4.1 自动化质检门禁（必须先跑通）
必须实际执行以下脚本并贴出真实输出（Exit Code 必须为 `0`）：
```bash
python3 scripts/audit_phase.py --phase <阶段目录名>
```
该脚本自动核查：文件完整性、正课/实战汉字数下限、偷懒占位词/独立省略号扫描、硬编码密钥扫描、正课结构模块与正反对比/报错排查检查、`SKILL.md` Frontmatter 规范校验、`.json` 语法校验、相对路径断链检查、以及目录内全部 `.py` 文件的 `py_compile` 语法检查。

### 4.2 子代理三方独立评审（Subagent Tri-Party Review）
主写作 Agent 完成某阶段编写并跑通 `audit_phase.py` 后，**禁止由主作者自己给自己口头打 PASS**！必须通过子代理工具（如当前环境支持 `invoke_subagent` / subagent）分别启动 **3 个上下文隔离的独立子代理**，各自只阅读该阶段产物、`AGENTS.md` 和 `audit_phase.py` 输出后独立打分：

| 评审子代理 | 关注重点 | 一票否决项（触发即 REJECT） |
| :--- | :--- | :--- |
| **子代理 A：零基础学习者代表** | 门槛平滑度、语言通俗度、术语“中英文+人话解释”、非显而易见决策的三问解释、阶段成品是否真能照着复现 | 出现未解释的黑话；关键实操跳步；缺少阶段完整可交付成品 |
| **子代理 B：技术架构与标准合规官** | 对齐 OpenAI / Claude / Google 官方文档、OpenCode / Claude Code 差异、OpenAI 兼容接口 vs Anthropic 接口对比、Python 按需教学合规性、安全护栏 | 混淆 Skill 与 MCP；混淆 Workflow 与 Agent；教出错误协议字段；从零水 Python 基础语法；存在硬编码密钥 |
| **子代理 C：教学质检与可运行性审计员** | 核对 `scripts/audit_phase.py` 真实输出、检查是否存在车轱辘话注水、验证实操命令/Python代码/MCP 测试步骤的可执行性 | `audit_phase.py` 未通过或未贴出真实日志；存在伪代码/省略占位/注水凑字；代码不可运行 |

**通过标准**：三个子代理均给出 **`PASS`（且综合评分 ≥ 90/100、零个一票否决项）**，方可把总决议记为 `PASS` 并开启下一阶段；只要任意一方为 `REJECT`，必须逐条修改后重新跑 `audit_phase.py` 并由提出异议的子代理复审。
*(注：若极少数运行环境本身不具备子代理功能，则必须在独立全新会话中依次切换上述三个角色严格逐条核查并附完整 `audit_phase.py` 日志，严禁合并简化。)*

---

## 5. 工作区禁区（Boundaries）

- **禁止修改或删除**根目录的 `AGENTS.md`、`prompt.md`、`START.md` 与 `scripts/audit_phase.py`（除非用户本人明确要求迭代）。
- **禁止**把测试用的虚拟环境（如 `.venv/`、`node_modules/`、`__pycache__/`）或密钥文件提交为教程正文产物。
- **禁止**在未经实际执行的情况下虚构 `audit_phase.py` 或命令行输出日志。
