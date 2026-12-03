---
name: note-stats
description: Read-only statistics for markdown notes. Use when you need tag counts, word counts, and line counts before generating a weekly report; never edits or archives notes.
---

# Note Stats

## 什么时候用

当你面对一堆带 YAML frontmatter 的 Markdown 笔记，需要先知道「有哪些标签、每篇多长、日期是否在周报范围内」，再生成周报草稿时，使用本技能。

典型触发词：笔记统计、标签统计、字数统计、周报素材、笔记库整理。

## 输入与输出

- 输入：一个笔记目录。
- 输出：JSON，包含 `notes` 数组与 `tag_counts` 对象。
- 只读：不修改、不移动、不删除任何笔记。

## 执行步骤

1. 确认目录存在，且只包含你要统计的 Markdown 笔记。
2. 运行脚本：

   ```bash
   python3 scripts/stats.py --root <笔记目录> --json
   ```

3. 把 `notes` 交给上层工作流生成周报，把 `tag_counts` 作为「本周关注点」的素材。
4. 缺失字段按规则处理：`id` 回退为文件名，`title` 回退为文件名，`date` 标记 `unknown`，`tags` 为空数组。

## 计数规则

- 中文按字符计数，英文按空白分词计数。
- 只统计正文，不统计 frontmatter。
- 行数只计算非空行。
- 标签统一转小写，重复标签分别计数。

完整示例见 `references/counting-rules.md`。

## 边界与失败处理

- 目录不存在：退出码 `2`，stderr 给出原因。
- 非 Markdown 文件会被忽略。
- 统计失败时不要把空结果当成「没有笔记」，应显式检查路径与文件扩展名。

## 验收

- 六篇样本笔记能全部统计到，`id` 与 frontmatter 一致。
- 标签计数正确，且大小写统一。
- 运行前后笔记文件内容不变。
