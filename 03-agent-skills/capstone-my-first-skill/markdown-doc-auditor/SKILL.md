---
name: markdown-doc-auditor
description: Audit Markdown files for heading structure, broken relative links, and placeholder text. Use when the user asks to review, lint, check, or fix a Markdown document, README, or docs folder, especially before publishing or committing documentation.
---

# Markdown 文档审计

## 什么时候用

- 用户要求「检查这篇文档」「审一下 README」「看看链接有没有坏」。
- 文档准备发布、提交或交接前，需要一次结构体检。
- 批量整理 `docs/` 目录，想先拿到问题清单。

## 什么时候不用

- 用户要的是内容改写、翻译或润色，而不是结构检查。
- 文档不是 Markdown（例如纯文本、Word、PDF）。
- 需要判断事实是否正确；本技能只查结构、链接与占位符，不查事实。

## 输入

- 一个 Markdown 文件路径，或一个包含 Markdown 的目录。
- 可选：是否输出 JSON（便于其他脚本消费）。

## 步骤

1. **确认范围**：只处理用户指定的文件或目录，不擅自扩大。
2. **运行脚本**：在技能根目录执行（或使用相对于仓库根的完整路径）。
   ```bash
   python3 scripts/audit_markdown.py <path>
   ```
   需要机器可读结果时：
   ```bash
   python3 scripts/audit_markdown.py <path> --json
   ```
3. **解释结果**：按 `rule` 分类说明，不要只复述报错。
4. **提出修改建议**：每条问题给出「位置 + 现状 + 建议」，等待用户确认后再改文件。
5. **复跑验证**：修改后重新运行脚本，确认退出码为 `0`；若为 `2`，先修路径，不要当成文档问题。

## 输出解读

| 规则 | 含义 | 常见修法 |
| :--- | :--- | :--- |
| `heading-jump` | 标题层级跳级，如 `#` 直接到 `###` | 补一级标题，或把下级标题降级 |
| `multiple-h1` | 出现多个一级标题 | 只保留一个，其余降为二级 |
| `broken-link` | 相对链接指向不存在的文件 | 修正路径，或删除链接 |
| `placeholder` | 留有未完成标记 | 补内容，或明确写出待办 |
| `unclosed-fence` | 代码围栏没有闭合 | 补上结束的三个反引号 |

脚本退出码：`0` 无问题，`1` 发现问题，`2` 路径或参数错误。不要把 `2` 当成「有问题的文档」处理。

## 边界

- 脚本只读文件，不修改、不删除、不联网。
- 不替代内容审校；链接可达不代表内容正确。
- 不处理图片像素、PDF 排版、锚点是否存在（`#section` 只检查文件部分）。
- 修改文件前必须得到用户确认；涉及删除链接时，先说明影响。

## 失败处理

- 路径不存在：让用户确认路径，不要猜。
- 目录太大：先让用户缩小范围，或只检查 `*.md`。
- 脚本报错：原样贴出错误与退出码，不要静默重试。
