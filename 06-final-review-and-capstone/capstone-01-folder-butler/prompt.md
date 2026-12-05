# prompt.md：文件夹体检与归档任务

> 用途：一次具体的文件夹整理任务。长期规则见 `AGENTS.md`；本文件只描述这一次的目标、输入与验收。

## 任务

对 {{SANDBOX_DIR}} 做一次体检，找出命名问题，按类型生成归档计划，并在人工逐项确认后把文件移动到 `archive/` 下。

## 输入

- 沙盒目录：`{{SANDBOX_DIR}}`，默认 `sample_data/`
- 是否执行归档：`{{APPLY}}`，默认 `false`
- 输出目录：`{{OUT_DIR}}`，默认 `traces/`

## 约束

- 只处理沙盒内普通文件；跳过符号链接与 `archive/` 下的文件。
- 不删除、不覆盖、不改目录名。
- 命名问题必须交给 `folder-naming-auditor` 技能判断，不要凭感觉猜。
- 归档前必须逐项确认；未确认动作不得调用 MCP。
- 目标路径必须是 `archive/<category>/<safe_name>`。

## 输出契约

用 Markdown 表格输出：

| 源文件 | 分类 | 目标 | 原因 |
| :--- | :--- | :--- | :--- |

然后输出：

```text
评估：<总分>/10 scores=<各维度> passed=<true/false>
状态：<planned/pending_confirmation/applied/partial/blocked/nothing_to_do>
已归档：<数量>
Trace：<路径>
```

## 验收标准

- 默认 dry-run 不改动文件。
- 计划覆盖所有普通文件；未知扩展名必须进入「跳过」并写明原因。
- 所有目标在 `archive/` 下，扩展名保持不变。
- 人工拒绝时文件原位不动。
- 归档后原文件不存在、目标存在，Trace 记录完整。
