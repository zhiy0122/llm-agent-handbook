---
name: ebbinghaus-planner
description: Calculate the next review date for a knowledge card using an Ebbinghaus-style spaced repetition schedule. Use after scoring a learner's explanation; read-only and never updates memory by itself.
---

# Ebbinghaus Planner

## 什么时候用

当你已经给学习者的复述打完分，需要决定「这张知识卡片下次什么时候复习」时，使用本技能。

典型触发词：复习间隔、艾宾浩斯、下次复习时间、记忆曲线、间隔重复。

## 输入与输出

- 输入：最近一次复习日期、本次质量（poor/fair/good/excellent）、连续答对次数。
- 输出：JSON，包含 `interval_days` 与 `next_review`。
- 只读：不写卡片，不写掌握度记录。

## 执行步骤

1. 先由评估器给出质量，不要用模型凭感觉定间隔。
2. 运行脚本：

   ```bash
   python3 scripts/next_review.py --last 2026-12-04 --quality good --streak 2 --json
   ```

3. 把返回的 `next_review` 交给记忆更新 MCP，由它写回记录。
4. 质量为 `poor` 时间隔固定 1 天，连续答对次数不加分。

## 间隔表

| 质量 | 基础间隔 | 连续 3 次以上 |
| :--- | ---: | :--- |
| poor | 1 天 | 不加分 |
| fair | 3 天 | 不加分 |
| good | 7 天 | +3 天 |
| excellent | 14 天 | +3 天 |

完整说明见 `references/interval-table.md`。

## 边界与失败处理

- 日期格式错误：退出码 `2`。
- 质量不在四个枚举内：退出码 `2`。
- 脚本失败时不要猜测下次日期，应停止记忆更新并转人工。

## 验收

- poor 永远返回 1 天后。
- good 与 streak=3 返回 10 天后。
- excellent 与 streak=0 返回 14 天后。
- 运行前后不修改任何文件。
