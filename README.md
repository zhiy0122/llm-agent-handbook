# 零基础 AI Agent 全栈实战教程

> **当前状态**：7 个阶段已全部完成，每个阶段都以一个可离线运行的成品收尾。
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

> 三个终极成品相互独立，可以按需跳读；正文沿用的旧编号「成品 A / C / D」与本页 6A / 6B / 6C 一一对应。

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
├── README.md                 # 你正在读的总览
├── GLOSSARY.md               # 全书术语中英对照词典
├── LICENSE.md                # 双许可总说明：文档 CC BY 4.0 / 代码 MIT
├── licenses/                 #   上述两个许可的完整法律文本（CC-BY-4.0.txt / MIT.txt）
├── SUMMARY.md                # 在线书站（GitBook）的目录导航：把 7 个阶段组织成一本书
├── CONTRIBUTING.md           # 贡献指南：怎么提勘误与新增内容
├── CODE_OF_CONDUCT.md        # 社区行为准则
├── AGENTS.md                 # 本仓库的协作宪法（给 AI 看的规则文件，也是阶段 2 的活教材）
├── 00-prerequisites/         # 阶段 0：前置地基
├── 01-structured-prompting/  # 阶段 1：结构化提示词与双 API
├── 02-agents-and-prompt-md/  # 阶段 2：AGENTS.md 与 prompt.md
├── 03-agent-skills/          # 阶段 3：Agent Skills
├── 04-mcp-protocol/          # 阶段 4：MCP 协议
├── 05-workflows-and-agents/  # 阶段 5：工作流与智能体
├── 06-final-review-and-capstone/  # 阶段 6：总复习与三大终极成品
│
├── prompt.md / START.md / PROGRESS.md  # ↓ 生产支撑文件：记录教程自己怎么被生成与验收，读者可忽略
├── MAINTAINERS.md            #   写给维护者的生产与质检说明
├── scripts/audit_phase.py    #   仓库自动化质检脚本
└── reviews/                  #   生产过程中的评审存档
```

「生产支撑」那四项与学习内容无关：**你不需要运行 `audit_phase.py`**，也不需要读 `prompt.md` 或 `PROGRESS.md`——
它们是这套教程自己的脚手架。若你日后想改进或复刻这套教程，流程与工具说明都在 [MAINTAINERS.md](MAINTAINERS.md)。

每一课都遵循统一的六段结构，你可以把它当成一份「可执行的任务书」，而不是一篇需要从头读到尾的长文——
怎么利用这套骨架读得更快、卡住时去哪找答案，下一节的阅读指南会展开。

---

## 7. 阅读指南：怎么读一节课、怎么读这个仓库

第一次打开这个仓库，你面对的是 130 多个文件、7 个阶段的教程。这一节解决三个问题：
**怎么读单节课效率最高、卡住了去哪找答案、哪些文件根本不用读**。

### 7.1 每节课都是同一副骨架

全部正课都严格遵循六段结构，但每一段的「用法」不一样：

| 模块 | 它是什么 | 最高效的用法 |
| :--- | :--- | :--- |
| **学习目标** | 可勾选的能力清单 | 先扫一遍：全部会做就直接跳读；一半不会才值得精读 |
| **术语表** | 本课黑话的中英对照与通俗解释 | 阅读中卡在某个词，先回这里查；再查不到就去 [GLOSSARY.md](GLOSSARY.md) |
| **核心原理** | 讲透「为什么」，配 ❌/✅ 对比表 | 重点看对比表与三问（为什么 / 好处 / 不这么做的后果） |
| **手把手实操** | 可照抄的命令与完整代码 | 必须亲手跑一遍，用「预期终端输出」核对结果 |
| **自检练习** | 2~3 道可实操验证的小练习 | 先做完再对参考答案，倒着来等于没做 |
| **下一课预告** | 承上启下的过渡 | 用它判断今天收工还是继续 |

### 7.2 三个通用阅读约定

1. **术语首次出现即解释**：全书统一按 `英文（中文全称，通俗理解）` 格式在正文就地解释，并汇总进 [GLOSSARY.md](GLOSSARY.md)。
   读到任何看不懂的词，都可以在那里查到通俗定义与首次出现位置。
2. **代码块全部真实可运行**：标了 **❌** 的是反面教材，用来对照理解，**不要照抄**；标了 **✅** 的才是可以直接复制运行的。
   命令行以 macOS / Linux 为准，Windows 读者请在 WSL2 终端里执行（见第 4.3 节）。
3. **「预期终端输出」是验收工具，不是装饰**：跑完命令先核对结构（几行、几个字段、哪个标志位），不必逐字对齐——
   凡是涉及模型输出的内容，天然存在随机性。

### 7.3 卡住了怎么办：三级自救

| 级别 | 先试什么 | 说明 |
| :---: | :--- | :--- |
| **1** | 本课的「常见报错排查」小节 | 每个实操环节都配了至少 2 个高频报错的原因与修复方法 |
| **2** | [GLOSSARY.md 术语词典](GLOSSARY.md) | 全书黑话的中英对照 + 通俗解释 + 首次出现位置 |
| **3** | 让 AI 陪读（第 8 节「节奏 C」） | 把仓库交给 OpenCode / Claude Code，让它解释代码、批改练习、回答术语 |

### 7.4 哪些文件不用读

仓库里的文件分三类：**教程正文**（你要学的）、**生产支撑**（教程自己被生产出来时用的脚手架，与学习无关，完整说明见第 6 节）和**社区治理**（开源协作用）：

- 学习者直接忽略：`prompt.md`、`PROGRESS.md`、`START.md`、`MAINTAINERS.md`、`scripts/`、`reviews/`。
- `LICENSE.md` 与 `licenses/` 是法律文件，只在你想复用或转发本教程内容时才需要读（第 10 节）。
- `SUMMARY.md`（在线书站目录）、`CONTRIBUTING.md`（贡献指南）、`CODE_OF_CONDUCT.md`（行为准则），只在你想参与贡献时才需要读。

### 7.5 一条节奏建议

每节课就是 15~25 分钟的一个完整闭环：读 10~15 分钟 → 动手 5~10 分钟 → 自检 2 分钟。
宁可一天一课跑通，也不要囤三课一起看——这套教程的核心是实操，只读不跑等于白学。

---

## 8. 怎么用这套教程（三种节奏）

**节奏 A：完整跟学（推荐）**
按阶段顺序读，每课的代码都亲手敲一遍或至少跑一遍，做完阶段实战再进下一阶段。
每阶段结束前，把阶段成品的验收清单逐条跑完——清单就写在每篇实战 README 的末尾。

**节奏 B：按需取用**
只关心某个问题，直接跳到对应阶段。例如「老板让我写一份能复用的提示词模板」→ 阶段 1；
「我想让 AI 自动整理下载文件夹」→ 阶段 6 的成品 A（但请先读阶段 3、4）。

**节奏 C：让 AI 陪你学**
把仓库交给 OpenCode 或 Claude Code 打开，让它当陪读：解释看不懂的代码、批改你的练习、回答术语疑问。
这两个客户端会自动读取仓库根的 `AGENTS.md` 规则文件，所以回答口径会和教程保持一致——
这正是阶段 2 教的「规则文件」在真实起作用。

---

## 9. 一句话开始

打开 [阶段 0 第 1 课](00-prerequisites/01-text-formats.md)，或者先看看 [术语词典](GLOSSARY.md) 熟悉黑话。

如果你只想先跑起来，直接跳到 [阶段实战：搭建你的 AI 练习工作区](00-prerequisites/capstone-workspace-setup.md)，
那里有一份「照着抄就能跑通」的完整清单。

---

## 10. 许可协议

本仓库采用双许可：**教程文档**适用 [CC BY 4.0](licenses/CC-BY-4.0.txt)（可自由学习、复用与二次分发，请保留署名），
**配套代码**适用 [MIT](licenses/MIT.txt)（可自由取用，保留许可声明即可）。
两类内容的准确边界、为什么分开授权、引用格式，见 [LICENSE.md](LICENSE.md)。
