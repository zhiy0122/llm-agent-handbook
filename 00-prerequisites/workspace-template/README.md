# AI 练习工作区模板（ai-workbench）

这是《零基础 AI Agent 全栈实战教程》阶段 0 的实战成品：一个**可直接复制使用**的个人 AI 练习工作区骨架。
它做三件事：隔离依赖、隔离密钥、在每次开工前用一条命令确认「环境没有坏」。

## 快速开始

```bash
# 1. 在仓库的 00-prerequisites/ 目录下执行：复制模板内容到自己的工作区
mkdir -p ~/ai-workbench && cp -r workspace-template/. ~/ai-workbench/ && cd ~/ai-workbench

# 2. 建独立环境并装依赖
uv venv && source .venv/bin/activate && uv pip install -e ".[dev]"

# 3. 从模板生成真实配置，并替换成你自己的值
cp .env.example .env
# 编辑 .env，把 OPENAI_API_KEY 换成真实密钥或本地假值

# 4. 先演练，再真正创建目录
python check_env.py --init --dry-run
python check_env.py --init

# 5. 跑测试，确认脚本本身没坏
pytest
```

## 目录说明

| 路径 | 用途 | 是否提交 |
| :--- | :--- | :---: |
| `check_env.py` | 环境体检脚本，只读检查 + 可选建目录 | ✅ |
| `tests/test_check_env.py` | 10 条离线单元测试，不消耗 API 额度 | ✅ |
| `.env.example` | 配置模板，只有占位值 | ✅ |
| `.env` | 你的真实密钥，被 `.gitignore` 挡住 | ❌ |
| `.venv/` | 项目独立依赖 | ❌ |
| `ai_workbench.egg-info/` | 可编辑安装生成的元数据 | ❌ |
| `sandbox/` | 后续阶段所有「允许 AI 操作」的文件都放这里 | ✅（内容自行决定） |
| `notes/`、`projects/`、`data/` | 笔记、代码、临时数据 | ✅ |
| `out/`、`*.log` | 运行产物与日志 | ❌（目录由 `--init` 创建，内容不提交） |

## 设计约束（有意为之，不要随手改掉）

1. **默认只读**：`python check_env.py` 不创建、不修改任何文件，适合放进每次开工的第一条命令。
2. **写操作要显式开关**：只有加 `--init` 才会建目录，加 `--dry-run` 则只打印计划。这防止「本来只想体检，结果手滑改了磁盘」。
3. **失败必须可见**：存在阻塞项时退出码为 `1`，CI 或脚本可以直接用 `if` 判断，不依赖人眼看输出。
4. **占位值必须失败**：如果 `.env` 里还是 `sk-replace-me`，配置校验会直接报错。宁可开工前失败，也不要带着假密钥跑到半夜才发现。
5. **测试不碰网络**：`pytest` 全程只操作临时目录，不需要 API Key，不花钱。

## 体检项一览

| 检查项 | PASS 条件 | 失败后果 |
| :--- | :--- | :--- |
| Python 版本 | >= 3.10 | 语法与类型标注可能不兼容 |
| 虚拟环境 | 当前解释器在 `.venv` 内 | 依赖污染系统 Python |
| `.env` 文件 | 存在 | 无配置可用 |
| 配置校验 | Key 非占位、URL 有协议头 | 调用必失败 |
| 标准目录 | 五个目录存在且可写 | 后续脚本无处落盘 |
| 外部命令 | `git` 可用 | 无法版本化管理 |

## 边界与安全

- 脚本只读写**本目录内**的路径，不碰系统目录，不需要 `sudo`。
- 不打印完整密钥，只输出状态与字段名。
- 不包含任何真实凭证；`.env` 永远不进 Git。
- 删除本工作区不会影响系统环境，因为依赖全在 `.venv` 里。

## 验证它真的能用

```bash
pytest -q
python check_env.py; echo "exit=$?"
```

预期：`10 passed`，且体检报告最后一行是 `结果：0 个阻塞项`、`exit=0`。
故意把 `.env` 里的 Key 改回 `sk-replace-me`，再跑一次，应当看到 `[FAIL] 配置校验` 与 `exit=1`——这条「破坏性验证」比顺利跑通更能证明护栏有效。
