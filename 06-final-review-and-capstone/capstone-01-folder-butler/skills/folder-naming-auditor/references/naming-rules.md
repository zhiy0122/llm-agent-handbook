# 命名规则速查

## 允许

- `notes.md`
- `2026-01-03_screenshot.png`
- `backup_2026.zip`
- `data_export.csv`

## 不允许

| 例子 | 问题 | 建议 |
| :--- | :--- | :--- |
| `2026 Q1 项目计划.md` | 空格、中文、大写 | `2026_q1.md` |
| `Final-Report-V2.PDF` | 大写、扩展名大写 | `final-report-v2.pdf` |
| `screenshot 2026-01-03.png` | 空格 | `screenshot_2026-01-03.png` |
| `project alpha/final notes.txt` | 目录与文件名含空格 | `final_notes.txt` |
| `.secret.txt` | 隐藏文件 | 由人工决定是否处理 |
| `link -> ../outside` | 符号链接可能越界 | 不跟随，转人工 |

## 大小写与扩展名

统一小写。扩展名也小写，例如 `.PDF` 改成 `.pdf`。归档时按扩展名分类，大小写不一致会导致同一类文件被分到不同目录。

## 为什么不让脚本自动改名

脚本只能判断「形式是否合规」，不能判断业务含义。`2026 Q1 项目计划.md` 里的中文可能包含项目名，直接音译或删除会丢信息。正确做法是给出建议，由人确认后再归档。
