# AGENTS.md：错题本复盘教练项目规则

> 本文件是长期规则，写给在本目录里工作的 AI Agent；一次会话的日期、数量与输出格式写在 `prompt.md`。

## 1. 项目目标

把个人错题本与知识卡片变成一个费曼复盘教练：按薄弱点和到期时间选题，让学习者用自己的话复述，评估器打分并追问，最后通过艾宾浩斯间隔规则更新下次复习时间。

## 2. 硬边界

- 只允许读写 `sample_data/cards.json` 与 `sample_data/records.json`。
- 不修改题目内容；`cards.json` 对本项目只读。
- 记忆更新必须来自真实评分结果，不允许凭空填 mastery、quality 或日期。
- 质量为 `poor` 时间隔固定 1 天，不得因为连续答对而放宽。
- 没有人工确认，不得调用 `update_record`。
- 本项目不联网、不需要 API Key，也不调用商业模型。

## 3. 分层职责

| 层 | 职责 | 禁止事项 |
| :--- | :--- | :--- |
| `prompt.md` | 本次会话日期、题目数量、输出契约 | 不写长期规则 |
| Skill `ebbinghaus-planner` | 计算复习间隔与下次日期 | 不写记录 |
| MCP Server `study-quiz-coach` | 读卡片、读记录、更新记忆 | 不做评分 |
| `evaluator.py` | 评估复述的关键词覆盖、清晰度与含糊度 | 不直接改记录 |
| `workflow.py` | 选题、多轮追问、确认、Trace | 不绕过 MCP 读写 |

## 4. 工作流程

1. 调用 MCP `due_cards`，按掌握度升序取指定数量的到期卡片。
2. 对每张卡先提问，读取学习者的复述样本。
3. 评估器打分：coverage、clarity、focus。
4. 未通过时进入第二轮追问，最多两轮。
5. 根据最终评分映射质量：poor/fair/good/excellent。
6. 调用艾宾浩斯 Skill 计算下次复习日期。
7. 人工确认后调用 MCP `update_record` 写回掌握度、连续答对次数与下次日期。
8. 全过程写入 `traces/run.jsonl`。

## 5. 验收命令

```bash
python3 -m pytest -q
python3 workflow.py
python3 workflow.py --apply --yes --cards /tmp/demo/cards.json --records /tmp/demo/records.json
python3 evals/run_evals.py
```

`--apply --yes` 只允许在临时副本或沙盒演示中使用，不得直接指向真实学习记录。

## 6. 失败处理

- 缺少复述样本：停止会话，不要用空字符串代替。
- 评分不通过：进入追问；两轮仍不通过也照实记录 poor，不要伪装成 good。
- 间隔脚本失败：停止记忆更新，不要手工猜日期。
- MCP 更新失败：保留原记录并显式报错，不要静默跳过。
- 没有到期卡片：状态 `needs_review`，不写任何记录。

## 7. 完成定义

- 15 条测试全部通过，Eval 4/4 通过。
- 默认 dry-run 不修改 `records.json`。
- 弱答案会触发追问，追问后评分有变化。
- 记忆更新包含 mastery、streak、attempts、quality 与 next_review。
- Trace 能还原选题、每轮评分、间隔计算、确认与更新。
