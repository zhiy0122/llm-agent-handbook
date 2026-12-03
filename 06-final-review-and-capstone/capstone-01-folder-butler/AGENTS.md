# AGENTS.md：文件夹管家项目规则

> 本文件写给在本目录里工作的 AI Agent。它是长期规则，不是本次任务说明；本次任务写进 `prompt.md`。

## 1. 项目目标

把本地「杂乱文件夹」体检、命名审计、分类规划与归档串成一条可复现的流水线：先扫描，再给出计划，由人逐项确认，最后只通过 MCP 在沙盒内移动文件。

## 2. 硬边界

- 只允许操作 `sample_data/` 沙盒目录；不得读取、写入或移动沙盒外的任何路径。
- 禁止删除、覆盖、重命名目录；归档只能是「移动到 `sample_data/archive/` 下」。
- 禁止跟随符号链接；扫描时跳过符号链接，并在需要时提示转人工处理。
- 禁止在代码、配置、日志中写入真实密钥；本项目不需要任何 API Key。
- 没有人工确认，不得调用 `archive_file` 工具。

## 3. 分层职责

| 层 | 本项目的职责 |
| :--- | :--- |
| `prompt.md` | 本次扫描范围、输出格式、验收标准 |
| Skill `folder-naming-auditor` | 只读扫描命名问题，给出建议名 |
| MCP Server `folder-butler` | 列出沙盒文件、移动文件到 `archive/`、返回沙盒概览 |
| `workflow.py` | 路由分类、构建计划、评分、逐项确认、写 Trace |
| `evals/` | 用固定样本验证计划数量、目标安全与命名规范 |

## 4. 工作流程

1. 扫描 `sample_data/`，跳过 `archive/` 下的文件。
2. 调用 Skill 脚本做命名审计；脚本只读，不修改文件。
3. 按扩展名分类，生成 `archive/<category>/<safe_name>` 计划。
4. 运行评估：目标必须在 `archive/` 下、不得覆盖、命名必须规范。
5. 逐项请求人工确认；未确认的动作不得执行。
6. 只对已确认动作调用 MCP `archive_file`。
7. 把 scan、audit、plan、evaluation、human_gate、apply 写入 `traces/run.jsonl`。

## 5. 验收命令

```bash
python3 -m pytest -q
python3 workflow.py
python3 workflow.py --apply --yes --root /tmp/butler-demo
python3 evals/run_evals.py
```

`--apply --yes` 只允许在临时副本或 `sample_data/` 的演示副本上使用，不得指向真实个人目录。

## 6. 失败处理

- 路径越界：抛 `GuardrailError`，停止该动作，不尝试绕过。
- 目标已存在：拒绝覆盖，交给规划器生成带序号的新目标，或转人工。
- 命名审计脚本失败：停止流程，不要把空结果当成「全部合规」。
- MCP 工具报错：记录错误，保留原文件，不重试越界动作。

## 7. 完成定义

- 单元测试全部通过。
- 默认 dry-run 不改动任何文件。
- 人工拒绝时文件保持原位。
- 归档后原文件不存在、目标存在，且所有目标都在 `archive/` 下。
- Trace 能还原每一步的决定。
