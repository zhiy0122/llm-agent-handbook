# prompt.md：本地笔记周报任务

> 用途：一次具体的周报生成任务。长期规则见 `AGENTS.md`；本文件只描述本次目标、输入与验收。

## 任务

检索 {{NOTES_DIR}} 中日期在 {{START}} 到 {{END}} 之间的 Markdown 笔记，统计标签与字数，生成一份带 `[note-id]` 引用的周报草稿；人工确认后归档到 {{REPORTS_DIR}}。

## 输入

- 笔记目录：`{{NOTES_DIR}}`，默认 `sample_data/notes`
- 周报目录：`{{REPORTS_DIR}}`，默认 `sample_data/reports`
- 起止日期：`{{START}}`、`{{END}}`，默认 `2026-11-30` 到 `2026-12-06`
- 是否归档：`{{APPLY}}`，默认 `false`

## 约束

- 原始笔记只读；不允许为了周报修改笔记。
- 只使用 `list_notes` 返回的 note_id，不猜路径。
- 每条结论必须能指回原笔记；无依据结论必须移除。
- 默认 dry-run；归档必须显式开启并经过确认。
- 不覆盖已有周报文件。

## 输出契约

Markdown 周报固定包含：

```text
# 个人笔记周报（START ~ END）
## 本周关注点
## 每篇笔记摘要
## 本周结论
## 下一步
```

结论行末尾必须有 `[note-id]`。随后输出：

```text
评估：<总分>/10 scores=<各维度> passed=<true/false>
状态：<drafted/pending_confirmation/archived/needs_review>
轮次：<1 或 2>
归档：<路径 或 未归档>
Trace：<路径>
```

## 验收标准

- 范围内 5 篇笔记全部出现在摘要中，范围外 `note-006` 不出现。
- 第一轮草稿暴露无依据结论，第二轮移除并通过评估。
- 默认运行不写任何文件。
- 拒绝确认时 `reports/` 无新增文件。
- 归档后报告存在、原笔记未变，Trace 记录完整。
