# 阶段 0 实战：搭建一个「不会坑你」的个人 AI 练习工作区

> **本课耗时预估**：60~90 分钟（含动手与验收） | **前置要求**：第 0.1 ~ 0.3 课 | **本课目标**：交付一个可复制、可版本化、自带环境体检与离线测试的个人 AI 工作区，作为后续全部阶段的统一落脚点。

凌晨一点，你终于把教程里的示例代码跑通了。第二天再打开，满屏 `ModuleNotFoundError`；
你花了两小时重装依赖，结果把系统 Python 搞坏，连终端里的工具都开始报错。
更惨的是，上周你为了「先跑起来」，把 API Key 直接写进了 `demo.py`，然后顺手 `git add .` 推到了公开仓库。

这些事故有一个共同点：**它们都不是能力问题，而是工作区没有骨架**。
本课要做的，就是一次性把骨架搭好，让后面六个月的学习不再重复踩坑。

## 1. 本课学习目标

- [ ] 搭出一个职责清晰的目录结构：沙盒、笔记、项目、数据、产物各归其位
- [ ] 配好「三层配置防线 + 一层运行时校验」：`.gitignore` → `.env.example` → 环境变量读取 → `Pydantic` 占位值校验
- [ ] 写一个只读的 `check_env.py`：检查 Python 版本、虚拟环境、配置、目录与外部命令
- [ ] 用 `--dry-run` 先演练再落盘，理解「幂等」为什么是自动化脚本的底线
- [ ] 用 `pytest` 跑通 10 条离线测试，并完成 3 次破坏性验证
- [ ] 拿到一份可复现的验收清单，以后换电脑照着重建只要 10 分钟

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Workbench（工作区）`**，指的是：一个专门用来做某类事情的项目根目录。它不是「随便建个文件夹」，而是有固定结构、固定入口脚本、固定配置来源的最小工程单元。
- **`Sandbox（沙盒）`**，指的是：被显式划定「只允许在这里操作」的目录。后续阶段让 AI 整理文件时，我们只把 `sandbox/` 交给它，系统其他目录一律不授权。
- **`Fail-fast（快速失败）`**，指的是：配置不对就立刻报错退出，而不是带着错误配置继续跑。深夜跑了两小时才失败，是最贵的失败方式。
- **`Idempotent（幂等）`**，指的是：同一个操作执行一次和执行十次，结果一样。`--init` 重复执行不会报错、不会重复建目录，这就叫幂等。
- **`Dry-run（演练模式）`**，指的是：只计算并打印「我打算做什么」，不真正落盘。它是所有会改动磁盘的脚本的标配。
- **`Exit Code（退出码）`**，指的是：进程结束时返回的数字，`0` 成功、非 `0` 失败。它让「体检结果」可以被别的程序判断，而不只是被人眼看。
- **`Unit Test（单元测试）`**，指的是：针对单个函数或小模块写的自动检查，用 `assert` 表达期望。它让你改代码时不用靠记忆确认「别的地方没坏」。
- **`Fixture（测试夹具）`**，指的是：测试前准备好的临时环境，例如一个临时目录。`pytest` 用参数名 `tmp_path` 自动注入。
- **`Editable Install（可编辑安装）`**，指的是：`pip install -e .`，把当前项目以「开发模式」装进环境，改源码立即生效，不用反复重装。
- **`dataclass（数据类）`**，指的是：Python 标准库 `dataclasses` 提供的语法糖，用 `@dataclass` 装饰一个类，自动生成 `__init__`、`__repr__` 等方法，专门用来装「一组字段」。它让「一个检查结果」从裸字典变成有名字、可补全的对象。
- **`argparse（命令行参数解析器）`**，指的是：Python 标准库中负责读取 `--init`、`--dry-run` 这类命令行开关、自动生成 `--help`、并在参数写错时报错的模块。
- **`monkeypatch（测试打桩工具）`**，指的是：`pytest` 提供的夹具，用来在单条测试内临时修改环境变量或替换函数，测试结束自动还原。`monkeypatch.setenv("APP_ENV", "test")` 就是典型用法。
- **`egg-info（安装元数据目录）`**，指的是：`pip install -e .` 之后生成的 `项目名.egg-info/` 目录，记录包名、版本、依赖。它是构建产物，应该被 `.gitignore` 忽略。

## 3. 架构设计与关键决策（先想清楚再动手）

### 3.1 目录结构：用空间换清晰

```text
ai-workbench/
├── check_env.py              # 唯一入口：环境体检
├── pyproject.toml            # 项目元数据与依赖声明
├── .env.example              # 配置模板（可提交）
├── .env                      # 真实配置（不提交）
├── .gitignore                # 密钥防线的第一层
├── tests/
│   └── test_check_env.py     # 10 条离线测试
├── sandbox/                  # 只允许 AI 操作的区域
├── notes/                    # 笔记与草稿
├── projects/                 # 各阶段代码项目
├── data/                     # 输入数据
└── out/                      # 脚本产物与日志（不提交）
```

**为什么把 `sandbox/`、`data/`、`out/` 分开**：

| 目录 | 内容性质 | 能不能随便删 | 给不给 AI 写权限 |
| :--- | :--- | :---: | :---: |
| `sandbox/` | 可丢弃的试验文件 | 能 | 给（这是它的职责） |
| `data/` | 原始输入，删了要重新找 | **不能** | 只读 |
| `out/` | 脚本生成物，随时可重建 | 能 | 给 |
| `notes/`、`projects/` | 你的劳动成果 | 不能 | 谨慎 |

如果所有文件混在一个目录里，你就只能做一道选择题：要么全给 AI 写权限（危险），要么全不给（没法用）。
**分开之后，权限才能分级**——这正是阶段 4 讲最小权限原则时要用到的地基。

### 3.2 密钥的三层配置防线 + 一层运行时校验

```text
第 1 层  .gitignore        拦住 Git，不让 .env 进版本库
第 2 层  .env.example      给协作者一份「要配哪些键」的清单，不含真值
第 3 层  os.environ 读取    代码里只出现键名，不出现值
第 4 层  Pydantic 校验      开工时检查 Key 是否还是占位值
```

前三层管「密钥别流出去」，第四层管「密钥别是假的」。
四层加起来，才叫「就算你手滑，也不会把密钥送出去，更不会带着假密钥跑到半夜」。

❌ 菜鸟写法：

```python
API_KEY = "sk-真实密钥"
client = OpenAI(api_key=API_KEY)
```

✅ 老手写法：

```python
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
```

**为什么不能只靠「我记得别提交」**：人会疲劳、会赶时间、会在深夜复制粘贴。安全机制的价值，恰恰在于它不依赖你的状态。
**不这么做会引起什么错误**：密钥进 Git 历史后，删除文件无效，必须重写历史 + 吊销密钥；公开仓库从泄露到被盗刷，通常在分钟级。

### 3.3 为什么体检脚本必须「默认只读」

设想两个版本：

| 版本 | 行为 | 风险 |
| :--- | :--- | :--- |
| A | 一运行就建目录、写默认配置、顺手修权限 | 你只想看看状态，结果磁盘被改了 |
| B | 默认只读，写操作要 `--init`，落盘前还能 `--dry-run` | 多敲几个字符，换来可预测 |

选 B。**可预测性比便利性重要**，尤其当这个脚本以后会被 AI 调用时——AI 可不会先问你「我要不要建目录」。

### 3.4 幂等：自动化脚本的及格线

`ensure_dirs()` 的关键判断有两条：目录已存在就跳过；同名文件占位就跳过并在输出里提示。
这样 `python check_env.py --init` 跑十次，结果和跑一次完全一样，不会报 `FileExistsError`，也不会强行覆盖你已有的文件。

**为什么幂等这么重要**：后续阶段的工作流会重试、会断点续跑、会被定时任务反复触发。如果「建目录」这一步不幂等，第二次运行就崩，整个流水线报废。

### 3.5 一次完整的决策对照

| 场景 | ❌ 错误做法 | ✅ 正确做法 | 后果差异 |
| :--- | :--- | :--- | :--- |
| 装依赖 | 直接 `pip install` 到系统 | `uv venv` + `uv pip install` | 系统 Python 被污染，难恢复 |
| 存密钥 | 写进 `config.py` | `.env` + 环境变量 + 校验 | 泄露风险从「必然」降到「需人为破坏四层」 |
| 建目录 | `mkdir a b c` 记在脑子里 | `check_env.py --init` | 换机器漏建目录，脚本半夜报错 |
| 判断成败 | 用眼睛看输出 | 退出码 `0/1` | 无法接入 CI 与自动化 |
| 改脚本 | 改完直接跑真实数据 | 先 `pytest`，再 `--dry-run` | 一次手滑毁掉原始数据 |

### 3.6 把 `root` 做成参数：可测试性的起点

注意 `main(argv=None, root=None)` 这两个参数，它们不是为了好看：

- `argv` 让测试可以模拟命令行输入（`main(["--init"], root=tmp_path)`），不必真的起一个子进程。
- `root` 让测试把「工作区根目录」指向临时目录，绝不碰你的真实文件。

**为什么这么做**：如果脚本内部到处写死 `Path.cwd()`，测试就只能 `chdir` 到临时目录再切回来，一旦测试中途失败，你就被困在错误目录里。
**好处在哪里**：所有文件操作都基于一个显式传入的根，测试隔离是天然的，并行跑测试也不会互相干扰。
**不这么做会引起什么错误**：测试跑一次，把你真实的 `data/` 目录建了一堆垃圾文件；或者更糟，测试里的清理逻辑误删了真实数据。

这个习惯会一直沿用到阶段 5、6 的工作流脚本：**凡是会碰文件系统的模块，都把根目录作为参数注入**。

### 3.7 为什么用 `dataclass` 承载检查结果，而不是返回字典

```python
@dataclass
class CheckResult:
    name: str
    status: Literal["PASS", "WARN", "FAIL"]
    detail: str
```

字典当然也能用：`{"name": ..., "status": ..., "detail": ...}`。但字典有三个问题：

1. **键名靠记忆**。三个月后你写 `item["stauts"]`，运行到那一行才报 `KeyError`；`dataclass` 在编辑器里就能补全、能查错。
2. **类型没约束**。字典里 `status` 可以塞 `"ok"`、`"通过"`、`True`，下游统计失败数时全部漏掉。`Literal` 把它锁死成三个值。
3. **职责不清**。一个「检查结果」应该有哪些字段，是设计决策；把它写成一个类，等于把决策固化下来，别人一看就懂。

**代价是什么**：多写六行。**换回来什么**：所有检查项的输出格式强制统一，`print_report` 里不用为每种检查写一套打印逻辑。这正是「用一点点结构，换长期可维护」的典型取舍。

### 3.8 为什么用 `argparse` 而不是读 `sys.argv[1]`

```python
parser = argparse.ArgumentParser(description="AI 练习工作区环境体检")
parser.add_argument("--init", action="store_true", help="创建缺失的标准目录")
parser.add_argument("--dry-run", action="store_true", help="只打印将要执行的动作，不落盘")
args = parser.parse_args(argv)
```

手写 `if "--init" in sys.argv` 也能跑，但你会陆续失去三样东西：

1. **`--help` 自动生成**。别人（包括三个月后的你）不用翻源码就知道有哪些参数。
2. **错误提示**。敲成 `--dryrun` 时，`argparse` 立刻报 `unrecognized arguments` 并以退出码 `2` 结束；手写版本只会静默忽略，让你以为「演练成功」，实际什么都没做。
3. **参数解析与业务逻辑解耦**。`parse_args(argv)` 接收一个列表，测试可以直接传 `["--init"]`，不需要真的启动进程。

**给 AI 用的脚本尤其要重视第 1 点**：后续阶段我们会让 Agent 调用命令行工具，它会先读 `--help` 来理解用法。帮助文本写得清楚，Agent 的调用正确率就高；写得含糊，它就开始猜参数名。

## 4. 里程碑 1：建立工作区骨架

### 4.1 复制模板而不是从零手打

本阶段的完整可运行模板就在仓库的 `00-prerequisites/workspace-template/` 目录。先复制到你的家目录：

```bash
mkdir -p ~/ai-workbench
cp -r 00-prerequisites/workspace-template/. ~/ai-workbench/
cd ~/ai-workbench
ls -a
```

上面的复制命令假定你当前停在**仓库根目录**；若你停在 `00-prerequisites/` 目录里，把第二条命令换成 `cp -r workspace-template/. ~/ai-workbench/` 即可（模板自带的 `README.md` 就是按这个位置写的）。

注意 `cp` 源路径末尾的 `/.`：它表示「复制目录里的内容」，而不是「把整个目录塞进去」。
如果写成 `cp -r 00-prerequisites/workspace-template ~/ai-workbench`，你会在 `~/ai-workbench/workspace-template/` 里再套一层，后面的命令全都找不到 `check_env.py`。

预期输出（节选，只列文件名；前面加 `-l` 会多出权限、大小与时间列）：

```text
.
..
.env.example
.gitignore
README.md
check_env.py
pyproject.toml
tests
```

如果你之前跑过质检脚本，可能会看到多出一个 `__pycache__` 目录——那是 Python 的编译缓存，Copy 过来无妨，`.gitignore` 已经忽略它，也可以直接 `rm -rf __pycache__` 清掉。

**为什么用复制而不是手敲**：手敲长脚本会引入拼写错误，而本课的重点是理解结构与护栏，不是练打字。复制之后我们逐段拆解，确保你知道每一行为什么存在。

### 4.2 建隔离环境

```bash
uv venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

**国内网络提示**：下载卡住或超时时，给上面这条装包命令临时加清华镜像源即可：`uv pip install -e ".[dev]" --index-url https://pypi.tuna.tsinghua.edu.cn/simple`；也可以先执行 `export UV_DEFAULT_INDEX=https://pypi.tuna.tsinghua.edu.cn/simple`，让本次会话内 `uv` 的下载都走镜像。仍然失败就先检查代理设置，不要反复重装。

`-e ".[dev]"` 的意思是：以可编辑模式安装当前项目，并额外装上 `dev` 组里的 `pytest`。预期输出（版本号与包数量会随日期变化，重点看有没有报错）：

```text
Using CPython 3.13.5 interpreter at: /usr/bin/python3
Creating virtual environment at: .venv
Activate with: source .venv/bin/activate
Resolved 12 packages in 0.42s
Installed 12 packages in 0.08s
 + ai-workbench==0.1.0 (from file:///home/zhiy/ai-workbench)
 + pydantic==2.14.4
 + python-dotenv==1.2.1
 + pytest==9.0.1
```

传递依赖（如 `pydantic-core`、`typing-extensions`、`pluggy`）也会一起装上，所以总数不是 3。下面只展示部分直接依赖，`+` 行数少于 `Installed` 总数是正常的。
可编辑安装还会生成 `ai_workbench.egg-info/`，它已经在 `.gitignore` 里，不会进仓库。

验证：

```bash
which python
python -c "import pydantic, dotenv; print('依赖就绪')"
```

预期：

```text
/home/zhiy/ai-workbench/.venv/bin/python
依赖就绪
```

### 4.3 验收点 1

- [ ] `pwd` 显示你在 `~/ai-workbench`，不是模板目录
- [ ] `which python` 指向 `.venv/bin/python`
- [ ] `python -c "import pydantic"` 无报错
- [ ] `ls -a` 能看到 `.env.example`、`.gitignore`、`pyproject.toml`

## 5. 里程碑 2：配置密钥防线

### 5.1 生成本地配置

```bash
cp .env.example .env
```

**先不要改里面的值。** 我们故意留着占位值，好在 6.3 亲眼看到体检脚本把它拦下来——这条「破坏性验证」比一路绿灯更能说明护栏有效。

此时 `.env` 的内容应当是：

```text
OPENAI_API_KEY=sk-replace-me
OPENAI_BASE_URL=https://api.deepseek.com/v1
APP_ENV=dev
WORKSPACE_DIR=sandbox
```

到 6.4 我们才把它换成假值 `sk-local-demo-0001`。注意它同样是假值，只用于本地演示；真正接入模型时，换成服务商给你的真实 Key，并确保它只存在于 `.env`。

### 5.2 检查忽略规则是否生效

```bash
git init -b main
git check-ignore -v .env
git check-ignore .env.example; echo "模板的退出码：$?"
```

预期输出：

```text
.gitignore:2:.env	.env
模板的退出码：1
```

第一行说明 `.env` 被 `.gitignore` 第 2 行命中——它不会进 Git，这是正确结果。

第二行没有输出、退出码为 `1`，意思是「`.env.example` **没有被忽略**」——模板必须能提交，这也是正确结果。

> **一个容易踩的坑**：如果你写成 `git check-ignore -v .env.example`，Git 会把「反忽略」规则也打印出来（`.gitignore:4:!.env.example`），并且退出码是 **0**。带 `-v` 时它回答的是「哪条规则匹配了」，而不是「这个文件会不会被忽略」。判断后者，用不带 `-v` 的版本最稳。

如果你看到 `.env.example` 真的被忽略了（不带 `-v` 时退出码为 0），检查 `.gitignore` 里有没有 `!.env.example` 这一行。

**为什么 `!.env.example` 要放在 `.env.*` 之后**：Git 的规则按顺序匹配，后面的规则覆盖前面的。先忽略全部 `.env.*`，再单独放行模板，顺序不能反。

### 5.3 验收点 2

- [ ] `.env` 存在（占位值暂时保留，6.4 再改成假值）
- [ ] `git check-ignore -v .env` 有输出（说明被 `.env` 规则命中）
- [ ] `git check-ignore .env.example; echo $?` 无输出且退出码为 `1`
- [ ] `git status` 的未跟踪列表里**有** `.env.example`、**没有** `.env`

## 6. 里程碑 3：读懂并运行环境体检脚本

### 6.1 完整源码

下面是 `check_env.py` 的完整内容（与模板文件一致）。不要急着一次看完，先扫结构，再对照后面的逐段解析。

```python
#!/usr/bin/env python3
"""AI 练习工作区环境体检脚本。

用法：
    python check_env.py                # 只体检，不创建任何文件
    python check_env.py --init --dry-run   # 演练：只打印将要创建的目录
    python check_env.py --init         # 真正创建缺失的目录

退出码：0 表示体检通过，1 表示存在阻塞项。
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator

MIN_PYTHON = (3, 10)
ROOT = Path(__file__).resolve().parent

PLACEHOLDER_MARKERS = ("replace-me", "your-key", "changeme")
SUBDIRS = ("sandbox", "notes", "projects", "data", "out")


@dataclass
class CheckResult:
    name: str
    status: Literal["PASS", "WARN", "FAIL"]
    detail: str


class Settings(BaseModel):
    """从环境变量收集到的配置，校验不过就直接抛 ValidationError。"""

    openai_api_key: str = Field(min_length=8)
    openai_base_url: str = "https://api.deepseek.com/v1"
    app_env: Literal["dev", "test", "prod"] = "dev"
    workspace_dir: Path = Path("sandbox")

    @field_validator("openai_api_key")
    @classmethod
    def reject_placeholder(cls, value: str) -> str:
        lowered = value.lower()
        if any(marker in lowered for marker in PLACEHOLDER_MARKERS):
            raise ValueError("仍是模板占位值，请换成真实密钥或本地假值")
        return value

    @field_validator("openai_base_url")
    @classmethod
    def must_be_http(cls, value: str) -> str:
        if not value.startswith(("http://", "https://")):
            raise ValueError("base_url 必须以 http:// 或 https:// 开头")
        return value


def check_python() -> CheckResult:
    current = sys.version_info[:3]
    if sys.version_info >= MIN_PYTHON:
        return CheckResult("Python 版本", "PASS", f"{current[0]}.{current[1]}.{current[2]}")
    return CheckResult(
        "Python 版本",
        "FAIL",
        f"当前 {current[0]}.{current[1]}.{current[2]}，需要 >= {MIN_PYTHON[0]}.{MIN_PYTHON[1]}",
    )


def check_venv() -> CheckResult:
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if in_venv:
        return CheckResult("虚拟环境", "PASS", f"已激活：{sys.prefix}")
    return CheckResult("虚拟环境", "WARN", "未激活，依赖可能装到系统 Python 里")


def load_settings(root: Path) -> Settings:
    load_dotenv(root / ".env", override=False)
    return Settings(
        openai_api_key=os.environ.get("OPENAI_API_KEY", ""),
        openai_base_url=os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1"),
        app_env=os.environ.get("APP_ENV", "dev"),
        workspace_dir=Path(os.environ.get("WORKSPACE_DIR", "sandbox")),
    )


def check_env_file(root: Path) -> CheckResult:
    env_path = root / ".env"
    example_path = root / ".env.example"
    if env_path.exists():
        return CheckResult(".env 文件", "PASS", str(env_path))
    if example_path.exists():
        return CheckResult(".env 文件", "FAIL", "缺失，请执行 cp .env.example .env 后填入假值")
    return CheckResult(".env 文件", "FAIL", "缺失，且没有 .env.example 模板")


def check_settings(root: Path) -> tuple[CheckResult, Settings | None]:
    try:
        settings = load_settings(root)
    except ValidationError as exc:
        first = exc.errors()[0]
        field_name = ".".join(str(part) for part in first["loc"])
        return CheckResult("配置校验", "FAIL", f"{field_name}: {first['msg']}"), None
    return CheckResult("配置校验", "PASS", f"app_env={settings.app_env}"), settings


def check_dirs(root: Path, settings: Settings) -> list[CheckResult]:
    results: list[CheckResult] = []
    for name in SUBDIRS:
        path = root / name
        if path.is_dir():
            writable = os.access(path, os.W_OK)
            results.append(
                CheckResult(f"目录 {name}", "PASS" if writable else "FAIL", "存在" + ("" if writable else "但不可写"))
            )
        elif path.exists():
            results.append(CheckResult(f"目录 {name}", "FAIL", "已存在同名文件，无法作为目录使用"))
        else:
            results.append(CheckResult(f"目录 {name}", "WARN", "不存在，可加 --init 创建"))

    root_resolved = root.resolve()
    sandbox = (root / settings.workspace_dir).resolve()
    if not sandbox.is_relative_to(root_resolved):
        results.append(CheckResult("工作目录", "FAIL", f"{sandbox} 不在工作区 {root_resolved} 内"))
    elif sandbox.is_dir():
        results.append(CheckResult("工作目录", "PASS", str(sandbox)))
    elif sandbox.exists():
        results.append(CheckResult("工作目录", "FAIL", f"{sandbox} 是文件，不是目录"))
    else:
        results.append(CheckResult("工作目录", "WARN", str(sandbox)))
    return results


def check_tools() -> CheckResult:
    missing = [name for name in ("git",) if shutil.which(name) is None]
    if missing:
        return CheckResult("外部命令", "WARN", f"未找到：{', '.join(missing)}")
    return CheckResult("外部命令", "PASS", "git 可用")


def ensure_dirs(root: Path, dry_run: bool) -> list[str]:
    actions: list[str] = []
    for name in SUBDIRS:
        path = root / name
        if path.is_dir():
            continue
        if path.exists():
            actions.append(f"跳过 {path}：已存在同名文件")
            continue
        actions.append(f"创建目录 {path}")
        if not dry_run:
            path.mkdir(parents=True, exist_ok=True)
    return actions


def print_report(results: list[CheckResult]) -> None:
    width = max(len(item.name) for item in results)
    for item in results:
        print(f"[{item.status:^4}] {item.name.ljust(width)}  {item.detail}")


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI 练习工作区环境体检")
    parser.add_argument("--init", action="store_true", help="创建缺失的标准目录")
    parser.add_argument("--dry-run", action="store_true", help="只打印将要执行的动作，不落盘")
    args = parser.parse_args(argv)

    base = root or ROOT

    if args.dry_run and not args.init:
        print("提示：--dry-run 需要与 --init 一起使用；单独运行本来就是只读的。\n")

    if args.init:
        actions = ensure_dirs(base, dry_run=args.dry_run)
        mode = "演练" if args.dry_run else "执行"
        if actions:
            print(f"== 目录初始化（{mode}）==")
            for action in actions:
                print(f"  {action}")
        else:
            print("== 目录初始化 == 已齐全，无需创建")
        print()

    results: list[CheckResult] = [check_python(), check_venv(), check_env_file(base)]

    settings_result, settings = check_settings(base)
    results.append(settings_result)

    if settings is not None:
        results.extend(check_dirs(base, settings))
    results.append(check_tools())

    print("== 环境体检报告 ==")
    print_report(results)

    failures = [item for item in results if item.status == "FAIL"]
    warnings = [item for item in results if item.status == "WARN"]
    print(f"\n结果：{len(failures)} 个阻塞项，{len(warnings)} 个提醒项")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
```

### 6.2 四段关键设计逐条拆解

**第一段：为什么用 `Pydantic` 而不是一串 `if`**

```python
class Settings(BaseModel):
    openai_api_key: str = Field(min_length=8)
    app_env: Literal["dev", "test", "prod"] = "dev"
```

如果用 `if not os.environ.get(...)` 手写检查，你迟早会漏掉一种情况，而且报错信息只能靠 `print`。
用模型有三重收益：字段缺失、长度不足、取值越界都会自动报错；报错带字段路径；以后新增字段只改一行。

**第二段：为什么 `load_dotenv(root / ".env", override=False)`**

`override=False` 意味着「已经存在的环境变量优先，不被文件覆盖」。
这样在 CI 里注入的真实密钥不会被仓库里残留的 `.env` 顶掉，行为更符合生产环境预期。

**第三段：为什么 `check_dirs` 返回 `WARN` 而不是 `FAIL`**

目录不存在是「可修复且不阻塞」的状态，加 `--init` 就能解决，所以给提醒；而 `.env` 缺失、配置非法、Python 版本过低属于「继续跑必出错」，给阻塞。
**把严重程度分级，而不是一律报错**，是为了让你的脚本在「部分可用」时仍然能提供信息，而不是一上来就罢工。

**第四段：为什么 `main()` 返回 `int` 而不是直接 `sys.exit()`**

返回整数让测试可以直接断言 `main([], root=tmp_path) == 1`，不必去捕获 `SystemExit`。
只在文件入口处 `raise SystemExit(main())`，把「逻辑」和「进程行为」分开——这是可测试脚本的通用写法。

### 6.3 先演练，再落盘

```bash
python check_env.py --init --dry-run
```

预期输出：

```text
== 目录初始化（演练）==
  创建目录 /home/zhiy/ai-workbench/sandbox
  创建目录 /home/zhiy/ai-workbench/notes
  创建目录 /home/zhiy/ai-workbench/projects
  创建目录 /home/zhiy/ai-workbench/data
  创建目录 /home/zhiy/ai-workbench/out

== 环境体检报告 ==
[PASS] Python 版本  3.13.5
[PASS] 虚拟环境       已激活：/home/zhiy/ai-workbench/.venv
[PASS] .env 文件    /home/zhiy/ai-workbench/.env
[FAIL] 配置校验       openai_api_key: Value error, 仍是模板占位值，请换成真实密钥或本地假值
[PASS] 外部命令       git 可用

结果：1 个阻塞项，0 个提醒项
```

注意最后一行：**退出码此时为 1**，因为 `.env` 里还是占位值。这正是我们想要的行为。
`--dry-run` 下不会真的建目录，你可以用 `ls` 确认五个目录仍然不存在。
（你机器上的 Python 版本号可能不同，这是正常差异；只要不是 `FAIL` 就不影响。）
本课输出里的 `/home/zhiy` 都是作者机器的用户名，你运行时会显示你自己的用户名。

### 6.4 修正配置并真正初始化

把 `.env` 里的值改成 `sk-local-demo-0001`，再执行：

```bash
python check_env.py --init; echo "退出码：$?"
```

预期：

```text
== 目录初始化（执行）==
  创建目录 /home/zhiy/ai-workbench/sandbox
  创建目录 /home/zhiy/ai-workbench/notes
  创建目录 /home/zhiy/ai-workbench/projects
  创建目录 /home/zhiy/ai-workbench/data
  创建目录 /home/zhiy/ai-workbench/out

== 环境体检报告 ==
[PASS] Python 版本    3.13.5
[PASS] 虚拟环境         已激活：/home/zhiy/ai-workbench/.venv
[PASS] .env 文件      /home/zhiy/ai-workbench/.env
[PASS] 配置校验         app_env=dev
[PASS] 目录 sandbox   存在
[PASS] 目录 notes     存在
[PASS] 目录 projects  存在
[PASS] 目录 data      存在
[PASS] 目录 out       存在
[PASS] 工作目录         /home/zhiy/ai-workbench/sandbox
[PASS] 外部命令         git 可用

结果：0 个阻塞项，0 个提醒项
退出码：0
```

再跑一次 `python check_env.py --init`，你会看到 `已齐全，无需创建`——这就是幂等。

### 6.5 验收点 3

- [ ] `--dry-run` 之后五个目录**不存在**（用 `ls` 确认）
- [ ] 占位值状态下脚本退出码为 `1`
- [ ] 改成假值并 `--init` 后，目录全部出现且退出码为 `0`
- [ ] 重复执行 `--init` 不报错、不重复创建

## 7. 里程碑 4：测试与破坏性验证

### 7.1 跑通离线测试

```bash
pytest -q
```

预期输出：

```text
..........                                                               [100%]
10 passed in 0.2s
```

最后那行耗时随机器不同而变化，你看到 `0.1s` 或 `0.5s` 都正常，关键是 `10 passed` 与退出码 `0`。

这 10 条测试分别覆盖下面这些行为。建议你对着表格一条条在源码里找到对应函数，比单纯跑一遍更有收获：

| 测试函数 | 保护的行为 | 如果没有它，可能出什么事 |
| :--- | :--- | :--- |
| `test_valid_settings_pass` | 合法配置能通过 | 校验写得过严，正常值也被拒 |
| `test_placeholder_key_is_rejected` | 占位值必须失败 | 带着假密钥跑到调接口才报 401 |
| `test_bad_base_url_is_rejected` | 非法 URL 必须失败 | 请求发到不存在的域名，排查方向跑偏 |
| `test_dry_run_creates_nothing` | 演练不落盘 | 「我只是想看看」结果建了一堆目录 |
| `test_init_creates_all_dirs` | 初始化建全目录 | 漏建 `out/`，后续脚本无处写文件 |
| `test_main_fails_without_env` | 缺配置返回 1 | 失败被吞掉，CI 显示绿灯 |
| `test_main_passes_with_env` | 齐全时返回 0 | 永远报错，人开始忽略输出 |
| `test_workspace_dir_outside_root_is_rejected` | 工作目录越界必须失败 | 脚本被指到系统目录去检查 |
| `test_ensure_dirs_skips_existing_file` | 同名文件不被强拆 | `mkdir` 直接抛异常，初始化中断 |
| `test_workspace_dir_as_file_is_rejected` | 工作目录是文件时判失败 | 报告自相矛盾：目录 FAIL、工作目录 PASS |

它们全部在临时目录里跑，不联网、不读你的真实 `.env`，所以可以放心反复执行。

### 7.2 三次破坏性验证（比顺利跑通更重要）

**验证 1：把占位值放回去**

```bash
sed -i 's/sk-local-demo-0001/sk-replace-me/' .env
python check_env.py; echo "退出码：$?"
```

macOS 自带的是 BSD `sed`，原地修改要写成 `sed -i '' 's/旧/新/' .env`；Linux 用上面这行即可。
预期出现 `[FAIL] 配置校验` 且退出码 `1`。验证完记得改回来。

**验证 2：删掉 `.env`**

```bash
mv .env .env.bak
python check_env.py; echo "退出码：$?"
mv .env.bak .env
```

预期出现两条阻塞项：`[FAIL] .env 文件`（提示执行 `cp .env.example .env`）和 `[FAIL] 配置校验`（没有 `.env` 可读，Key 为空）。
第二条是第一条的连带结果，不是脚本重复报错。

**验证 3：在未激活环境里运行**

```bash
deactivate
python check_env.py; echo "退出码：$?"
source .venv/bin/activate
```

这里会出现两种结果，取决于你的系统 Python 有没有装过 `pydantic` 与 `python-dotenv`：

| 结果 | 说明 |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'dotenv'`（若系统装过 dotenv，则可能是 `pydantic`） | **最常见，也最理想**：依赖确实只装在 `.venv` 里，隔离生效了 |
| `[WARN] 虚拟环境 未激活` + 其余检查正常 | 系统 Python 恰好装过这些库，脚本能跑，但会提醒你「现在装包会装错地方」 |
| `zsh: command not found: python` | 你的系统没有 `python` 别名，改用 `python3 check_env.py`，结果等价 |

看到第一种不要慌，它证明的是隔离成功，不是环境坏了。重新 `source .venv/bin/activate` 就恢复。

**为什么要专门做破坏性验证**：护栏的价值不在于「正常情况下不挡路」，而在于「异常情况下真的会挡」。
没被验证过的护栏，和没有护栏差别不大。

### 7.3 验收点 4

- [ ] `pytest -q` 输出 `10 passed`
- [ ] 三次破坏性验证都得到预期结果（验证 3 的两种结果都算通过）
- [ ] 验证结束后工作区恢复原状，`python check_env.py` 退出码回到 `0`

## 8. 里程碑 5：把工作区交给 AI，并做第一次提交

### 8.1 提交前的最后一眼

```bash
git status
git add .
git status
```

第一次 `git status` 里应当只有 `.env.example`、`.gitignore`、`README.md`、`check_env.py`、`pyproject.toml`、`tests/`，**没有** `.env`、`.venv/` 与 `ai_workbench.egg-info/`（后者由可编辑安装生成，已被忽略）。
`git add .` 之后再确认一次暂存列表，这是防「手滑提交密钥」的最后一道人工检查。

```bash
git commit -m "feat: 初始化个人 AI 练习工作区与环境体检脚本"
git log --oneline
```

预期：

```text
9f3c1a2 feat: 初始化个人 AI 练习工作区与环境体检脚本
```

### 8.2 给后续阶段的「开工命令」

以后每次坐到电脑前，只需要两条命令：

```bash
cd ~/ai-workbench && source .venv/bin/activate
python check_env.py
```

第二条的退出码就是今天的「环境红绿灯」。绿灯开工，红灯先修。
这比「凭感觉觉得应该没问题」可靠得多，也是后面让 AI 自动跑工作流之前必须有的前置检查。

### 8.3 验收点 5

- [ ] `git log --oneline` 至少有一条提交
- [ ] `git show --stat HEAD` 的文件列表里没有 `.env`
- [ ] 连续两次运行 `python check_env.py`，输出与退出码完全一致（证明它是只读且稳定的）

### 8.4 这个工作区在后面每一阶段会怎么被用

别把它当成一次性的练习。它会在后面反复出场，而且每次都承担具体职责：

| 阶段 | 工作区里的角色 | 用到的目录 |
| :--- | :--- | :--- |
| 阶段 1 | 存提示词对比实验的输出记录 | `notes/`、`out/` |
| 阶段 2 | 把 `AGENTS.md` 与 `prompt.md` 放进项目根 | 根目录 |
| 阶段 3 | 把技能包放在 `.opencode/skills/` 或 `.claude/skills/` | `projects/` |
| 阶段 4 | MCP Server 的源码、测试与 Inspector 日志 | `projects/`、`out/` |
| 阶段 5 | 工作流脚本与评测用例 | `projects/`、`data/` |
| 阶段 6 | 三个终极成品只在 `sandbox/` 里操作文件 | `sandbox/` |

看到规律了吗？**越往后，权限边界越重要**。阶段 6 的文件夹管家之所以敢让 AI 自动归档，不是因为它更聪明，而是因为从今天起我们就把它关在 `sandbox/` 里。

## 9. 常见报错排查

### 报错 1：`error: externally-managed-environment`

```text
error: externally-managed-environment
× This environment is externally managed
```

**原因**：你在用系统 Python 直接 `pip install`，新版发行版（如 Ubuntu 24.04、Debian 12）明确禁止这么做，防止破坏系统包。
**修复**：先 `uv venv && source .venv/bin/activate`，再装依赖。**不要**用 `--break-system-packages` 绕过，那等于拆掉护栏。

### 报错 2：`ModuleNotFoundError: No module named 'check_env'`（跑测试时）

**原因**：`pytest` 的工作目录或 `sys.path` 不包含项目根目录。这是测试布局变化后最常见的问题；本模板已在测试文件里插入父目录路径，所以直接跑通常不会遇到，但你自己新建测试目录时就可能撞上。
**定位**：

```bash
pwd
python -m pytest -q
```

**修复**：在项目根目录执行 `python -m pytest`（而不是在 `tests/` 里执行 `pytest`）。`python -m` 会把当前目录加入模块搜索路径，这是最稳的跑法。

### 报错 3：`pydantic_core.ValidationError: 1 validation error for Settings`

**原因**：`.env` 缺失关键字段、Key 太短（少于 8 位）、仍是占位值，或 `APP_ENV` 写了 `development` 这种不在允许列表里的值。
**定位**：看报错第一行的字段路径，例如 `openai_api_key`、`app_env`。
**修复**：对照 `.env.example` 补齐；`APP_ENV` 只能取 `dev`、`test`、`prod`。这条限制是故意的——环境名一旦自由发挥，后续按环境切换配置的代码就会失效。

### 报错 4：`[WARN] 目录 sandbox 不存在` 反复出现

**原因**：你只跑了 `python check_env.py`，没加 `--init`；或者 `WORKSPACE_DIR` 指向了别的路径。
**定位**：

```bash
grep WORKSPACE_DIR .env
ls -d sandbox
```

**修复**：执行 `python check_env.py --init`；若 `WORKSPACE_DIR` 被改成绝对路径，确认该路径存在且可写。注意脚本只创建 `SUBDIRS` 里列出的五个标准目录；`WORKSPACE_DIR` 可以自定义，但必须位于工作区根目录之内，越界会直接判 `FAIL`，这是故意的权限边界。另外，若某个标准目录的位置被一个同名文件占着，脚本会判 `FAIL` 而不会强行覆盖。

### 报错 5：`uv: command not found`

```text
zsh: command not found: uv
```

**原因**：`uv` 没装，或者装了但不在 `PATH` 里。
**修复**：先确认是否装过：

```bash
ls ~/.local/bin/uv
```

如果文件存在，说明只是 `PATH` 没包含 `~/.local/bin`，在 `~/.zshrc` 或 `~/.bashrc` 里加一行 `export PATH="$HOME/.local/bin:$PATH"`，然后 `source ~/.zshrc`。
如果文件不存在，按官方文档安装（<https://docs.astral.sh/uv/getting-started/installation/>）。**临时替代方案**：整篇教程里把 `uv venv` 换成 `python3 -m venv .venv`、把 `uv pip install` 换成 `python -m pip install`，功能等价，只是慢一些。

## 10. 本课自检清单与小练习

**练习 1**：给体检脚本增加一项「磁盘剩余空间」检查，低于 1 GB 时给 `WARN`。提示：`shutil.disk_usage(Path.home())` 返回 `total/used/free` 三个值（单位字节）。

**练习 2**：把 `SUBDIRS` 改成从 `.env` 的 `EXTRA_DIRS` 读取（逗号分隔），要求默认值仍为五个标准目录，并补一条测试验证「自定义目录也能被创建」。

**练习 3**：写一份 10 行的 `notes/day-0-checklist.md`，记录你本机的 Python 版本、`uv` 版本、`git` 版本，以及体检报告的最终结论。这份记录在阶段 6 排查「当时明明能跑」时会救命。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1 的核心实现：

```python
def check_disk() -> CheckResult:
    usage = shutil.disk_usage(Path.home())
    free_gb = usage.free / (1024 ** 3)
    status = "PASS" if free_gb >= 1 else "WARN"
    return CheckResult("磁盘空间", status, f"剩余 {free_gb:.1f} GB")
```

练习 2 的关键改动：

```python
def resolve_subdirs(root: Path) -> tuple[str, ...]:
    raw = os.environ.get("EXTRA_DIRS", "")
    extra = tuple(item.strip() for item in raw.split(",") if item.strip())
    return SUBDIRS + extra
```

然后让 `ensure_dirs` 与 `check_dirs` 都接收目录列表参数，而不是直接读全局常量。测试里用 `monkeypatch.setenv("EXTRA_DIRS", "archive,backup")` 再断言两个目录被创建。

练习 3 没有标准答案，但请务必写清版本号与结论，而不是「一切正常」这种三个月后毫无用处的描述。

</details>

## 11. 结语：你已经拥有了后面所有阶段的「地基」

回头看，这个工作区只做了五件小事：分目录、隔离依赖、隔离密钥、快速失败、可被测试。
但正是这五件事，决定了你后面写 MCP Server 时不会把依赖装乱、让 AI 操作文件时不会误删原始数据、换电脑时不用重建三小时。

下一阶段，我们进入提示词工程：从「随口聊天」升级到「结构化任务书」，并亲手对比同一任务在普通提示词与结构化提示词下的输出差异。
你在这个工作区里建的 `notes/`，正好用来存那些对比实验的记录。
