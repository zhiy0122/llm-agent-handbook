# 教程编写与三方评审进度看板（PROGRESS.md）

> **使用说明**：每次新会话开始执行任务前，必须先读取本文件定位当前进度；**仅当某阶段通过 `scripts/audit_phase.py` 且获得 `reviews/phase-<N>-review.md` 三方全票 `PASS` 后**，才允许将对应阶段勾选为 `[x]` 并推进下一阶段。

- [x] **初始化**：`README.md` 与 `GLOSSARY.md` 初版创建
- [x] **阶段 0**：`00-prerequisites/`（零基础前置地基 + 独立实战成品）→ `reviews/phase-0-review.md`
- [x] **阶段 1**：`01-structured-prompting/`（结构化提示词、上下文工程、双 API 对比 + 独立实战成品）→ `reviews/phase-1-review.md`
- [x] **阶段 2**：`02-agents-and-prompt-md/`（`AGENTS.md` 与 `prompt.md` 工程规范 + 独立实战成品）→ `reviews/phase-2-review.md`
- [x] **阶段 3**：`03-agent-skills/`（Agent Skills 使用与编写 + 独立实战成品）→ `reviews/phase-3-review.md`
- [x] **阶段 4**：`04-mcp-protocol/`（MCP 协议使用与编写 + 独立实战成品）→ `reviews/phase-4-review.md`
- [x] **阶段 5**：`05-workflows-and-agents/`（工作流与智能体编排 + 独立实战成品）→ `reviews/phase-5-review.md`
- [x] **阶段 6（子进度）**：`06-final-review-and-capstone/`（全部完成后统一跑 `audit_phase.py` 与三方评审 → `reviews/phase-6-review.md`）
  - [x] **6.0**：`01-full-stack-review.md`（贯穿全栈总复习与选型决策树）
  - [x] **6A**：`capstone-01-folder-butler/`（终极总成品 A：杂乱文件夹智能体检与归档管家）
  - [x] **6B**：`capstone-02-notes-reporter/`（终极总成品 C：本地笔记库整理与周报自动生成助手）
  - [x] **6C**：`capstone-03-study-quiz-coach/`（终极总成品 D：错题本/知识卡片智能出题与复盘教练）
- [x] **总验收**：全仓库 `python3 scripts/audit_phase.py --all` 零错误通过，更新 `README.md` 全部链接与导览
