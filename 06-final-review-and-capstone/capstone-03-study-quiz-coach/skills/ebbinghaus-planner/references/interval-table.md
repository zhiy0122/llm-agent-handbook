# 复习间隔表

## 基础规则

```text
poor      -> 1 天
fair      -> 3 天
good      -> 7 天
excellent -> 14 天
```

## 连续答对奖励

当 `streak >= 3` 且质量为 `good` 或 `excellent` 时，额外加 3 天：

```text
good + streak 3      -> 10 天
excellent + streak 3 -> 17 天
```

`poor` 表示刚才复述失败，必须尽快重练，因此不享受任何奖励；`fair` 表示勉强能复述，但还不够稳，也不加分。

## 示例

```bash
python3 scripts/next_review.py --last 2026-12-04 --quality good --streak 3 --json
```

```json
{
  "last_review": "2026-12-04",
  "quality": "good",
  "streak": 3,
  "interval_days": 10,
  "next_review": "2026-12-14"
}
```

## 为什么不用模型来定间隔

间隔是确定性规则，脚本可测试、可复现；让模型「估一个日期」会造成同一次回答今天明天得到不同安排。模型适合解释和追问，不适合承担这种可计算的调度。
