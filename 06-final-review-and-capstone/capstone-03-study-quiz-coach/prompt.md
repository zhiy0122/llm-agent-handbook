# prompt.md：一次费曼复盘会话

> 用途：一次具体的学习会话。长期规则见 `AGENTS.md`；本文件只描述本次日期、数量与验收。

## 任务

在 {{TODAY}} 安排一次复盘：从到期卡片中取 {{LIMIT}} 张最薄弱的知识卡，让学习者用自己的话复述，评分并追问，最后更新掌握度与下次复习时间。

## 输入

- 卡片库：`{{CARDS_FILE}}`，默认 `sample_data/cards.json`
- 记忆记录：`{{RECORDS_FILE}}`，默认 `sample_data/records.json`
- 复述样本：`{{RESPONSES_FILE}}`，默认 `sample_data/responses.json`
- 会话日期：`{{TODAY}}`，默认 `2026-12-04`
- 题目数量：`{{LIMIT}}`，默认 `4`
- 是否写回记忆：`{{APPLY}}`，默认 `false`

## 约束

- 只选题到期或没有记录的卡片；未到期卡片不进入本次会话。
- 先听复述，再追问；最多两轮。
- 评分必须按 coverage/clarity/focus，不允许凭感觉给 excellent。
- 间隔必须来自 `ebbinghaus-planner` 技能。
- 写回记忆前必须人工确认。
- 不修改 `cards.json`。

## 输出契约

终端输出表格：

```text
卡片            轮次  质量             掌握度  下次复习
card-006       1  excellent       25  2026-12-18
```

随后输出：

```text
状态：<planned/pending_confirmation/applied/needs_review>
已更新：<数量>
Trace：<路径>
```

## 验收标准

- 默认选出 4 张到期卡片，顺序为 `card-006`、`card-003`、`card-001`、`card-002`。
- `card-001` 第一轮失败、第二轮追问通过。
- `card-002` 一轮通过，掌握度达到 80 且状态为 mastered。
- 默认 dry-run 不修改 `records.json`。
- 拒绝确认时不写回；确认后四条记录全部更新。
