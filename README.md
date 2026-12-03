# 零基础 AI Agent 全栈实战教程

> **当前状态**：阶段 0~6 已全部交付并通过三方评审；全仓库 `python3 scripts/audit_phase.py --all` 为 **134 个文件、0 错误、0 警告**。
> 从「会跟聊天框说话」到「能独立做出带技能、工具与工作流的智能体」的完整中文教程。
> 全部内容可离线复现、逐行可运行，不依赖任何付费账号也能跑通核心练习。

这套教程解决一个很具体的问题：网上讲大模型的文章很多，但绝大多数停在「提示词怎么写得更顺口」。
一旦你想让模型**稳定地替你干活**——读你的文件、按你的规矩改稿、每天自动总结笔记——就会发现缺的不是某个神奇提示词，
而是一整套工程方法：**结构化提示词 → 项目规则文件 → 技能包 → 工具协议 → 工作流编排**。

本仓库就是把这五层拆开、逐层讲透，最后用三个「真能天天用」的全栈成品把它们串起来。

---

## 1. 这套教程适合谁

| 你的情况 | 是否适合 | 建议 |
| :--- | :---: | :--- |
| 用过 ChatGPT / DeepSeek / 豆包聊天，但没写过代码 | ✅ 适合 | 先补 Python 基础（见第 3 节链接），再进阶段 0 |
| 会写一点 Python，想让 AI 帮自己处理本地文件 | ✅ 非常适合 | 可直接从阶段 0 的 Python 速通课开始 |
| 产品/运营/教师，想把重复文案工作流程化 | ✅ 适合 | 阶段 1~3 就能立刻用上，代码部分照抄可跑 |
| 想系统学习 MCP、Skill、多智能体编排的开发者 | ✅ 适合 | 阶段 2~6 是主线 |
| 完全没接触过命令行，也暂时不想学 | ⚠️ 需先补课 | 阶段 0 第 2 课会带你补，但需要你愿意动手敲命令 |

**一个诚实的提醒**：本教程**不讲**变量、`if/else`、`for` 循环这类通用编程入门知识。
不是它们不重要，而是市面上已有更好的免费课程，把篇幅花在这里会浪费你的注意力。
我们只讲 AI Agent 开发中**真正高频、新手最容易卡住**的那部分 Python（类型标注、`Pydantic`、装饰器、生成器、`async`）。

---

## 2. 学习路线图

七个阶段，每个阶段都以一个**能独立运行、能拿去用**的成品收尾，而不是一堆看完就忘的知识点。

| 阶段 | 主题 | 你会做出的东西 | 预计投入 |
| :---: | :--- | :--- | :---: |
| **0** | 前置地基：文本格式、终端与 Git、Agent 所需 Python | 标准个人 AI 练习工作区 + 环境体检脚本 | 3~4 天 |
| **1** | 结构化提示词、上下文工程、双 API 协议 | 多场景结构化提示词套件 + 普通 vs 结构化实测对比 | 3~4 天 |
| **2** | `AGENTS.md` 与 `prompt.md` 工程规范 | 一个项目的「宪法包」：常驻规则 + 任务模板 | 2~3 天 |
| **3** | Agent Skills（`SKILL.md`）使用与编写 | 一个含脚本与参考手册的完整技能包 | 3~4 天 |
| **4** | MCP 协议：使用与编写 | 可被 MCP Inspector 测通的 Python MCP Server | 4~5 天 |
| **5** | 工作流与智能体编排 | 带护栏、追踪与评测的文章审校流水线 | 4~5 天 |
| **6** | 全栈总复习 + 三个终极成品 | 文件夹管家 / 笔记周报助手 / 错题复盘教练 | 7~10 天 |

**阶段 0：前置地基**：
[01 文本格式](00-prerequisites/01-text-formats.md) ·
[02 终端与 Git](00-prerequisites/02-terminal-and-git.md) ·
[03 Python 速通](00-prerequisites/03-python-jit-for-agents.md) ·
[阶段实战：搭建工作区](00-prerequisites/capstone-workspace-setup.md)

**阶段 1：结构化提示词**：
[01 任务书五槽位](01-structured-prompting/01-prompt-anatomy.md) ·
[02 XML / Few-shot / CoT](01-structured-prompting/02-xml-fewshot-cot.md) ·
[03 上下文工程与双 API](01-structured-prompting/03-context-and-api-formats.md) ·
[阶段实战：提示词套件与 A/B 报告](01-structured-prompting/capstone-structured-prompt.md)

**阶段 2：项目规则文件**：
[01 AGENTS.md 标准](02-agents-and-prompt-md/01-agents-md-standard.md) ·
[02 prompt.md 模板](02-agents-and-prompt-md/02-prompt-md-templates.md) ·
[阶段实战：项目宪法包](02-agents-and-prompt-md/capstone-project-constitution/README.md)

**阶段 3：Agent Skills**：
[01 使用技能](03-agent-skills/01-using-skills.md) ·
[02 渐进式披露](03-agent-skills/02-progressive-disclosure.md) ·
[03 编写 SKILL.md](03-agent-skills/03-authoring-skill-md.md) ·
[04 技能与脚本](03-agent-skills/04-skills-with-scripts.md) ·
[阶段实战：Markdown 审计技能](03-agent-skills/capstone-my-first-skill/README.md)

**阶段 4：MCP 协议**：
[01 协议架构](04-mcp-protocol/01-mcp-architecture.md) ·
[02 使用 MCP Server](04-mcp-protocol/02-using-mcp-servers.md) ·
[03 编写 stdio Server](04-mcp-protocol/03-building-stdio-mcp.md) ·
[04 HTTP 与安全](04-mcp-protocol/04-building-http-mcp-and-security.md) ·
[阶段实战：待办与日程 MCP Server](04-mcp-protocol/capstone-custom-mcp-server/README.md)

**阶段 5：工作流与智能体**：
[01 Workflow 还是 Agent](05-workflows-and-agents/01-workflow-vs-agent.md) ·
[02 五种编排模式](05-workflows-and-agents/02-orchestration-patterns.md) ·
[03 护栏、追踪与评测](05-workflows-and-agents/03-guardrails-tracing-evals.md) ·
[04 画布与代码框架](05-workflows-and-agents/04-visual-and-code-frameworks.md) ·
[阶段实战：文章审校流水线](05-workflows-and-agents/capstone-workflow-pipeline/README.md)

**阶段 6：全栈总复习与终极实战**：
[6.0 全栈总复习与选型决策树](06-final-review-and-capstone/01-full-stack-review.md) ·
[6A 文件夹智能体检与归档管家](06-final-review-and-capstone/capstone-01-folder-butler/README.md) ·
[6B 笔记周报自动生成助手](06-final-review-and-capstone/capstone-02-notes-reporter/README.md) ·
[6C 错题本智能出题与复盘教练](06-final-review-and-capstone/capstone-03-study-quiz-coach/README.md)

> 蓝图中的「终极总成品 A / C / D」分别对应本页的 6A / 6B / 6C 目录序号；三者均已交付并通过阶段级评审。
> 每个阶段的产物都要先通过自动化质检脚本，再通过三个独立子代理的三方评审，才会被打勾。

---

## 3. 开课之前：你需要的外部基础

本教程默认你具备两样东西：**能读懂简单 Python 代码**，以及**敢在终端里敲命令**。
如果这两样都还欠缺，请先花 1~2 周补完下面两门免费课，再回来——这不是客套，跳过它们后面会非常痛苦。

| 补课目标 | 推荐资源 | 说明 |
| :--- | :--- | :--- |
| Python 语法入门 | [Python 官方中文教程](https://docs.python.org/zh-cn/3/tutorial/index.html) | 官方出品，读到「错误和异常」一章即可 |
| Python 系统入门（含练习） | [哈佛 CS50P](https://cs50.harvard.edu/python/) | 有视频、有作业、有自动批改，英文不好可开字幕 |
| 命令行基础 | [The Missing Semester](https://missing.csail.mit.edu/) | MIT 课程，讲 shell、Git、编辑器，第 1~2 讲足够 |

阶段 0 的第 2、3 课是**为你这种「会一点点但心里没底」的人写的速通版**，不替代上面两门课，只负责把 Agent 开发用到的那一小块讲透。

---

## 4. 推荐客户端与工具清单

本教程**不写「下一步、下一步」的安装截图教程**——软件界面几个月就变一次，写了很快过期。
这里只给推荐组合和官方文档入口，装的时候照着官方文档走，遇到问题优先看官方 Troubleshooting。

### 4.1 主力双 CLI（教程全程对照讲解）

| 工具 | 定位 | 关键能力 | 官方入口 |
| :--- | :--- | :--- | :--- |
| **OpenCode** | 开源通用终端 Agent | 原生读取 `AGENTS.md`，兼容 `CLAUDE.md`；支持 `SKILL.md`、MCP、多 provider（OpenAI 兼容 / Anthropic） | <https://opencode.ai/docs/> |
| **Claude Code** | Anthropic 官方终端 Agent | `CLAUDE.md` 体系的原生代表；Skill、MCP、子代理能力完整 | <https://docs.claude.com/en/docs/claude-code/overview> |

为什么主推这两个？因为它们把本教程的五个层次**全都原生支持**，而且是「文件即配置」——
规则写在仓库里、技能放在目录里、工具接在配置里，可版本化、可评审、可迁移。
这正是本教程反复强调的工程习惯。

> **为什么不用网页版聊天窗口做主战场**：网页版无法稳定读取你的项目文件、无法执行脚本、无法把规则固化进仓库。
> 学 Agent 工程，必须有一个能读写本地文件的宿主环境。

### 4.2 可选替代品

| 工具 | 适合谁 | 官方入口 |
| :--- | :--- | :--- |
| **Cursor** | 习惯图形化 IDE、想要内联补全与对话 | <https://docs.cursor.com/> |
| **Claude Desktop** | 想一键接 MCP Server 的非程序员 | <https://claude.ai/download> |
| **Gemini CLI** | 想用 Google 生态、`GEMINI.md` 体系 | <https://github.com/google-gemini/gemini-cli> |
| **Cherry Studio** | 想要桌面端多模型聚合、可视化配置 | <https://docs.cherry-ai.com/> |

### 4.3 本机环境要求

| 依赖 | 版本建议 | 检查命令 |
| :--- | :--- | :--- |
| Python | 3.10 及以上（推荐 3.11/3.12） | `python3 --version` |
| uv（推荐）或 venv | 最新版 | `uv --version` |
| Git | 2.30 及以上 | `git --version` |
| 一个趁手的编辑器 | VS Code / Cursor / Vim 均可 | —— |

**操作系统说明**：本教程的命令以 **macOS / Linux** 为准（`source`、`~/`、`sed -i` 等都是 Unix 写法）。
Windows 读者请使用 **WSL2（Windows Subsystem for Linux，Windows 上的 Linux 子系统）**，在里面的 Ubuntu 终端按本教程操作；
直接在 PowerShell 或 CMD 里照抄，`source`、`chmod`、路径分隔符都会对不上。

国内网络环境下装包可能很慢，阶段 0 会给出镜像源与超时排查的具体做法。

---

## 5. API 协议：一条主线，一条对照线

| 线路 | 用途 | 你会看到什么 |
| :--- | :--- | :--- |
| **主线：OpenAI 兼容接口** | 全部代码实操 | `base_url` + `api_key` + `chat.completions.create`，DeepSeek、OpenAI、各类兼容服务通用一套代码 |
| **对照线：Anthropic Messages API** | 阶段 1 专讲差异 | `system` 是顶层字段、工具调用是 `tool_use` / `tool_result` 消息块、请求头用 `x-api-key` |

**为什么双轨讲**：你迟早会同时看两家的官方文档。如果不提前把「同一个概念在两套协议里长什么样」对齐，
就会出现「照着 Claude 文档写 OpenAI 代码」这种低级但极耗时间的错误。

> 安全底线：本仓库**任何文件都不允许出现真实 API Key**。一律用环境变量 + `.env.example` 占位，`.env` 必须写进 `.gitignore`。

---

## 6. 仓库结构

```text
.
├── AGENTS.md                 # 本仓库的协作宪法（给 AI 看的规则文件）
├── prompt.md                 # 生成教程的主任务提示词
├── START.md                  # 一句话口令启动备忘卡
├── README.md                 # 你正在读的总览
├── PROGRESS.md               # 断点续传进度看板
├── GLOSSARY.md               # 全书术语中英对照词典
├── scripts/
│   └── audit_phase.py        # 自动化质检脚本
├── 00-prerequisites/         # 阶段 0：前置地基
├── 01-structured-prompting/  # 阶段 1：结构化提示词与双 API
├── 02-agents-and-prompt-md/  # 阶段 2：AGENTS.md 与 prompt.md
├── 03-agent-skills/          # 阶段 3：Agent Skills
├── 04-mcp-protocol/          # 阶段 4：MCP 协议
├── 05-workflows-and-agents/  # 阶段 5：工作流与智能体
├── 06-final-review-and-capstone/  # 阶段 6：总复习与三大终极成品
└── reviews/                  # 每个阶段的三方评审记录
```

每一课都遵循同样的六段结构：**学习目标 → 术语表 → 核心原理 → 手把手实操 → 自检练习 → 下一课预告**。
你可以把它当成一份「可执行的任务书」，而不是一篇需要从头读到尾的长文。

---

## 7. 怎么用这套教程（三种节奏）

**节奏 A：完整跟学（推荐）**
按阶段顺序读，每课的代码都亲手敲一遍或至少跑一遍，做完阶段实战再进下一阶段。
每阶段结束前，用 `python3 scripts/audit_phase.py --phase <目录>` 自检。

**节奏 B：按需取用**
只关心某个问题，直接跳到对应阶段。例如「老板让我写一份能复用的提示词模板」→ 阶段 1；
「我想让 AI 自动整理下载文件夹」→ 阶段 6 的成品 A（但请先读阶段 3、4）。

**节奏 C：用 AI 带你学**
把仓库交给 OpenCode 或 Claude Code，输入口令 `继续下一阶段`，它会读取 `PROGRESS.md` 定位进度。
这也是本教程在示范的东西：**规则文件 + 进度看板 + 质检脚本**，就是让 AI 稳定干活的最小工程骨架。

---

## 8. 质量如何保证

每个阶段交付后必须通过两道关卡：

1. **自动化质检**：`scripts/audit_phase.py` 检查文件完整性、汉字数下限、偷懒占位词、硬编码密钥、
   `SKILL.md` Frontmatter、JSON 语法、相对链接断链、Python 语法编译。
2. **三方独立评审**：零基础学习者代表、技术标准合规官、教学质检员三个隔离上下文的子代理各自打分，
   全票 `PASS` 且均 ≥ 90 分才允许打勾。

评审记录全部公开在 `reviews/` 目录，包含质检脚本的原始输出。你可以直接去看某个阶段为什么被打了回来——
那些返工记录往往比正文更有信息量。

---

## 9. 一句话开始

打开 [阶段 0 第 1 课](00-prerequisites/01-text-formats.md)，或者先看看 [术语词典](GLOSSARY.md) 熟悉黑话。

如果你只想先跑起来，直接跳到 [阶段实战：搭建你的 AI 练习工作区](00-prerequisites/capstone-workspace-setup.md)，
那里有一份「照着抄就能跑通」的完整清单。
