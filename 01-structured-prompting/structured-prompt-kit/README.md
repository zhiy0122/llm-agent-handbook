# 结构化提示词对比工具

配套《零基础 AI Agent 全栈实战教程》阶段 1 实战课。它做一件事：**用同一份输入，对比普通提示词与结构化提示词的输出结构差异**。

默认离线运行，用 `mock_responses.json` 里的固定样本验证指标与报告流程；`--dry-run` 可显式声明离线模式，加 `--live` 才真正调用模型。

## 快速开始（离线）

```bash
cd structured-prompt-kit
python3 compare.py
```

不需要装任何第三方库，不会联网，不会产生费用。输出：

- `out/report.md`：对比表 + 逐场景差距
- `out/result.json`：每个场景、每个版本的指标明细

只跑一个场景：

```bash
python3 compare.py --scenario contract
```

## 真实调用（可选）

```bash
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install -e ".[live,dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
cp .env.example .env        # 填入真实 Key，.env 已被 .gitignore 忽略
python3 compare.py --live --model deepseek-chat
```

国内网络若安装超时，先换镜像源；仍然失败再检查代理设置，不要反复重装。

`--live` 使用 **OpenAI 兼容接口**，所以 DeepSeek、OpenAI 或任何兼容服务都只需改 `OPENAI_BASE_URL` 与 `OPENAI_MODEL`。一个边界：`compare.py` 固定发送 `temperature=0` 与 `max_tokens`，而 OpenAI o 系列/GPT-5 系推理模型仅接受默认 temperature（=1）并要求改用 `max_completion_tokens`——把 `OPENAI_MODEL` 指向这类推理模型会返回 400，本工具不适用它们。

## 双协议对照

```bash
python3 anthropic_preview.py
```

打印同一份提示词在 OpenAI 兼容接口与 Anthropic Messages API 下的请求体，并给出字段差异表。
加 `--live` 且设置 `ANTHROPIC_API_KEY` 才会真正请求 Claude。

## 测试

```bash
# 只跑测试时，不需要安装 live 依赖
python3 -m pip install pytest -i https://pypi.tuna.tsinghua.edu.cn/simple
python3 -m pytest -q
```

测试全部离线，覆盖：场景文件完整性、指标计算、模板注入、报告生成、双协议字段差异、`tool_use` / `tool_result` 的 ID 配对。

## 文件说明

| 路径 | 用途 |
| :--- | :--- |
| `compare.py` | 对比主程序，默认离线 |
| `anthropic_preview.py` | 双协议请求体对照 |
| `scenarios.json` | 三个场景的输入、提示词与必需章节 |
| `prompts/` | 每个场景的普通版与结构化版提示词 |
| `sample_data/` | 会议记录、合同节选、学习笔记三份样本 |
| `mock_responses.json` | 离线固定样本，**不是真实模型输出** |
| `tests/` | 9 条离线测试 |

## 边界

- 离线模式的「提升」只证明结构化提示词把该有的章节写全了，不证明模型真实回答更好；要看真实差异必须跑 `--live`。
- Token 估算按中文字符比例换算，英文与代码场景偏差更大，不要直接套用。
- 不包含任何真实密钥；`.env` 不提交。
- 样本数据为虚构内容，合同节选不构成法律意见。
