# 第 0.2 课：终端、环境变量与 Git——Agent 开发者的操作台

> **本课耗时预估**：25 分钟 | **前置要求**：第 0.1 课，能在编辑器里新建并保存文件 | **本课目标**：能在终端里自由定位文件、安全存放 API Key，并用 Git 给自己的工作留下可回退的版本。

你照着某篇教程复制了一行命令，回车之后满屏红字；你想改，却连自己现在站在哪个目录都不知道。
更糟的是，你把代码发给朋友帮忙看，他第一句话是：「你的 API Key 怎么在代码里？」——那一刻你才意识到，密钥已经跟着文件传出去了。

这两件事，全都属于终端基本功。它不难，但没人系统讲过，于是每个人都要被坑一次。

## 1. 本课学习目标

- [ ] 能说清「当前目录」「绝对路径」「相对路径」的区别，并用 `cd`、`ls`、`pwd` 在任意层级来回移动
- [ ] 能用 `grep`、`find` 在项目里快速定位一段文字或一个文件
- [ ] 理解环境变量的作用，能把 API Key 放进 `.env`，并让 Python 正确读取
- [ ] 从第一次 `git init` 开始就配好 `.gitignore`，确保密钥与虚拟环境永远不会被提交
- [ ] 遇到 `command not found`、`fatal: not a git repository` 时能自己定位原因

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Terminal（终端）`**，指的是：你输入命令的那个窗口。它本身不执行命令，只是把命令交给 Shell。
- **`Shell（命令解释器）`**，指的是：真正读懂并执行命令的程序，常见的有 `bash`、`zsh`、`fish`。你可以把它理解成「终端里的翻译官」。
- **`CWD（Current Working Directory，当前工作目录）`**，指的是：你此刻站的位置。所有相对路径都从这里算起。`pwd` 就是「打印当前工作目录」。
- **`PATH（可执行文件搜索路径）`**，指的是：一串目录清单。你敲 `python3` 时，Shell 会按这个清单挨个找，找不到就报 `command not found`。
- **`Environment Variable（环境变量）`**，指的是：存在操作系统里的键值对配置，程序运行时能读。它是密钥最合适的存放处——不进代码、不进 Git。
- **`.env`**，指的是：项目根目录下存环境变量的文本文件，一行一个 `KEY=VALUE`。**它必须被 Git 忽略**，只提交不含真实值的 `.env.example`。
- **`Git（分布式版本控制系统）`**，指的是：给文件拍快照的工具。每次 `commit` 就是一张可回退的照片，改坏了随时能回到上一张。
- **`Commit（提交）`**，指的是：一次带说明的快照。好的提交信息能让你三个月后还看得懂当时改了什么。
- **`.gitignore`**，指的是：告诉 Git「这些文件假装不存在」的清单。密钥、虚拟环境、缓存目录都应该在里面。
- **`Exit Code（退出码）`**，指的是：命令结束时返回的数字。`0` 代表成功，非 `0` 代表失败。脚本和 **`CI（Continuous Integration，持续集成，指的是：每次提交后由机器自动跑测试与检查的流水线）`** 全靠它判断「这一步到底过没过」。
- **`Pipe（管道，符号 |）`**，指的是：把上一条命令的输出直接喂给下一条命令。`cat app.log | grep ERROR` 就是「先取出日志，再筛出错误行」。
- **`API Key（Application Programming Interface Key，接口密钥）`**，指的是：调用模型服务时证明「这是我的账号、费用记我头上」的一长串字符。它等于钱包密码，绝不能写进代码或提交到仓库。
- **`Remote（远程仓库）`**，指的是：放在 GitHub、Gitee 等服务器上的那份仓库副本。`git push` 把本地快照推上去，`git pull` 把别人的改动拉下来。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 路径：一切混乱的源头

有三种写法，必须分清：

| 写法 | 例子 | 含义 |
| :--- | :--- | :--- |
| 绝对路径 | `/home/你的用户名/ai-lab/note.md` | 从根目录 `/` 开始，在哪执行都一样 |
| 相对路径 | `./note.md`、`../data/x.json` | 从当前目录算起，换个目录就失效 |
| 家目录简写 | `~/ai-lab` | `~` 展开成你的用户主目录 |

三个高频命令，先背下来：

```bash
pwd          # 我在哪
ls -la       # 这里有什么（含隐藏文件）
cd ..        # 去上一层
cd ~/ai-lab  # 去指定目录
```

**为什么必须先 `pwd`**：90% 的「文件不存在」报错，不是文件真的不存在，而是你站错了地方。先确认位置，再怀疑文件。

`ls` 加 `-a` 能看到以 `.` 开头的隐藏文件——`.env`、`.gitignore`、`.git` 都是隐藏的。新手常犯的错是「我明明建了 `.env`，怎么 `ls` 看不到」，答案就在这个 `-a`。

### 3.2 环境变量：密钥的唯一正确住处

对比两种写法：

❌ 菜鸟写法（密钥写死在代码里）：

```python
from openai import OpenAI

client = OpenAI(
    api_key="sk-你的真实密钥写在这里",
    base_url="https://api.deepseek.com/v1",
)
```

✅ 老手写法（从环境变量读）：

```python
import os

from openai import OpenAI

client = OpenAI(
    api_key=os.environ["OPENAI_API_KEY"],
    base_url=os.environ.get("OPENAI_BASE_URL", "https://api.deepseek.com/v1"),
)
```

**为什么这么做**：代码会被提交、被分享、被截图、被上传到云端备份；环境变量不会。
**好处在哪里**：同一份代码，换一台机器只改 `.env`，不用改一行源码；密钥泄露时只需换掉环境变量，不必翻遍仓库。
**不这么做会引起什么错误**：密钥进了 Git 历史后，即使你后来删掉文件，历史里依然能翻出来。GitHub 上有大量爬虫专门扫公开仓库里的 `sk-` 开头字符串（OpenAI 系密钥的固定前缀，因此被爬虫重点扫描），从提交到被盗刷通常只有几分钟。

### 3.3 `.env` 与 `.env.example`：一对必须同时存在的文件

`.env.example` 是模板，只写键名和占位值，可以提交；`.env` 是真值，绝不提交。

```text
# .env.example
OPENAI_API_KEY=sk-replace-me
OPENAI_BASE_URL=https://api.deepseek.com/v1
```

```text
# .env（真实文件，不提交）
OPENAI_API_KEY=sk-真实的一长串字符
OPENAI_BASE_URL=https://api.deepseek.com/v1
```

配好 `.gitignore`：

```text
.env
.env.*
!.env.example
.venv/
__pycache__/
*.pyc
```

注意第三行 `!.env.example` 是「反忽略」：先忽略所有 `.env.*`，再把模板单独放行。没有这一行，你的模板也会被忽略，别人克隆仓库后不知道要配哪些变量。

### 3.4 Git 的最小工作流

日常只需要四条命令：

```bash
git status              # 现在有哪些改动
git add <文件>          # 把改动放进暂存区
git commit -m "说明"    # 拍一张快照
git log --oneline       # 看历史
```

**为什么要在写第一行代码前就 `git init`**：因为「先写后管」的人，几乎都会在某个时刻把不该提交的东西提交进去。一开始就建仓库、先写 `.gitignore`，是成本最低的顺序。

一个非常实用的习惯：**先 `git status`，再 `git add .`**。`git add .` 会把当前目录所有改动一锅端，如果你刚生成了一个 200MB 的数据文件，它也会被塞进去。看清状态再加，能省掉很多麻烦。

### 3.5 一条命令的组合技：`grep` 与重定向

```bash
grep -rn "OPENAI_API_KEY" .        # 递归搜索，显示行号
python3 check.py > out.txt 2>&1    # 标准输出与标准错误都写入文件
python3 check.py; echo "退出码：$?" # 看命令成功与否
```

`2>&1` 的意思是「把 2 号通道（标准错误）也指向 1 号通道（标准输出）」。听起来绕，实际用途很直接：让报错也一起进日志文件，否则你只能看到正常输出，报错全打在屏幕上丢了。

**为什么 Agent 开发特别需要这个**：你后面写的 MCP Server 和批处理脚本会长时间运行，出问题时如果没有日志文件，只能靠回忆。把输出落盘，是排障的第一块基石。

### 3.6 环境变量的三种作用域：别把临时设置当永久

新手最常问的一句话是：「我明明 `export` 过了，为什么新开一个终端又没了？」
答案是环境变量有不同的生命周期：

| 作用域 | 写法 | 生效范围 | 典型用途 |
| :--- | :--- | :--- | :--- |
| 单条命令 | `APP_ENV=test python run.py` | 只对这一条命令生效 | 临时切换测试环境 |
| 当前会话 | `export APP_ENV=test` | 当前终端窗口，关掉就失效 | 调试时快速试错 |
| 写入配置文件 | `.env` + `load_dotenv()` | 由程序主动加载，与终端无关 | 项目正式配置 |

**为什么推荐 `.env` 而不是 `export`**：`export` 只活在你当前那个终端窗口里。你换个窗口、重启编辑器、让 AI 帮你跑命令，环境就变了。
`.env` 是项目的一部分，谁在什么终端里跑，读到的都是同一份配置。这就是「配置随项目走」。
**不这么做会引起什么错误**：你在终端 A 里配好了密钥，兴冲冲地在终端 B 里运行，得到 `KeyError: 'OPENAI_API_KEY'`，然后开始怀疑代码。

顺带提醒一个安全细节：`export` 过的变量会出现在子进程环境里，任何由这个终端启动的程序都能读到。调试完记得 `unset OPENAI_API_KEY`，别让它在你不知情时被别的脚本继承。

### 3.7 路径里的空格与中文：加引号，别硬扛

```bash
cd ~/My Projects        # 错：被当成两个参数
cd ~/"My Projects"      # 对：引号把它变成一个参数
cd ~/我的项目            # 一般可行，但老旧工具可能乱码
```

**为什么中文路径要谨慎**：Git、Python 3 本身没问题，但一些老命令行工具、压缩包、跨平台同步盘对非 ASCII 路径支持不佳，容易出现「文件名变成问号」「解压后乱码」。
**实用建议**：项目目录用英文加连字符（`ai-workbench`），中文留给文档内容。这不是崇洋，是减少不必要的故障面。

### 3.8 权限与「最小惊讶」

终端里有两类权限问题最常见：

| 现象 | 原因 | 正确做法 |
| :--- | :--- | :--- |
| `Permission denied` 执行脚本 | 文件没有执行位 | `chmod +x script.sh` |
| `Permission denied` 写文件 | 目录属主不是你 | 改回自己的目录操作，别动系统目录 |

**不要**遇事就 `sudo`。`sudo` 是「以管理员身份执行」，用错一次可能改坏系统文件。判断标准很简单：操作的是你自己的项目目录，就不需要 `sudo`；需要 `sudo` 才能写，说明你站错地方了。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备工作

```bash
mkdir -p ~/ai-lab/env-lab && cd ~/ai-lab/env-lab
pwd
```

预期输出（你的用户名会不同）：

```text
/home/zhiy/ai-lab/env-lab
```

先建一个隔离环境，再往里装读取 `.env` 的库。这样即使你以后把练习目录删掉，系统 Python 也毫发无损：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install python-dotenv -i https://pypi.tuna.tsinghua.edu.cn/simple
```

如果 `python3 -m venv .venv` 报 `ensurepip is not available`，先装系统包 `sudo apt install -y python3-venv`，或改用 `uv venv`（第 0.1 课报错 4 有完整说明）。

看到 `Successfully installed python-dotenv-x.x.x` 即可。若网络超时，先换镜像源重试；仍然失败就检查代理设置，而不是反复重装。
装完确认一下解释器位置：

```bash
which python
```

预期输出类似：

```text
/home/zhiy/ai-lab/env-lab/.venv/bin/python
```

如果你用的是 `uv`，把上面三步换成 `uv venv && source .venv/bin/activate && uv pip install python-dotenv` 即可。

### 4.2 第一步：写出三个文件

`.env.example`：

```text
OPENAI_API_KEY=sk-replace-me
OPENAI_BASE_URL=https://api.deepseek.com/v1
APP_ENV=dev
```

`.env`（把值换成任意假值即可，本课不真的调 API）：

```text
OPENAI_API_KEY=sk-local-demo-not-a-real-key
OPENAI_BASE_URL=https://api.deepseek.com/v1
APP_ENV=dev
```

`.gitignore`：

```text
.env
.env.*
!.env.example
.venv/
__pycache__/
*.pyc
*.log
```

### 4.3 第二步：写一个配置自检脚本

新建 `check_env.py`：

```python
import os
import sys
from pathlib import Path

from dotenv import load_dotenv


def mask(value: str) -> str:
    """只显示前 6 位和后 4 位，避免把密钥打到屏幕上。"""
    if len(value) <= 12:
        return "*" * len(value)
    return f"{value[:6]}...{value[-4:]}"


def main() -> int:
    env_file = Path(".env")
    if not env_file.exists():
        print("[FAIL] 找不到 .env，请先复制 .env.example 并填入假值")
        return 1

    load_dotenv(env_file)

    required = ["OPENAI_API_KEY", "OPENAI_BASE_URL"]
    missing = [key for key in required if not os.environ.get(key)]

    if missing:
        print(f"[FAIL] 缺少环境变量：{', '.join(missing)}")
        return 1

    print("[OK] 环境变量齐全")
    print(f"  OPENAI_API_KEY  = {mask(os.environ['OPENAI_API_KEY'])}")
    print(f"  OPENAI_BASE_URL = {os.environ['OPENAI_BASE_URL']}")
    print(f"  APP_ENV         = {os.environ.get('APP_ENV', '(未设置)')}")

    if os.environ["OPENAI_API_KEY"].startswith("sk-replace-me"):
        print("[WARN] 你还在使用模板占位值，真正调用 API 前必须替换")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

运行：

```bash
python check_env.py; echo "退出码：$?"
```

预期输出：

```text
[OK] 环境变量齐全
  OPENAI_API_KEY  = sk-loc...-key
  OPENAI_BASE_URL = https://api.deepseek.com/v1
  APP_ENV         = dev
退出码：0
```

请特别留意最后那行退出码。`sys.exit(main())` 把 `main()` 的返回值变成进程退出码，这样其他脚本或 CI 就能用 `if` 判断成败。这是「可被自动化调用」的脚本与「只能人肉看」的脚本的分水岭。

### 4.4 第三步：初始化 Git 并验证密钥没被跟踪

```bash
git init -b main
git status
```

预期输出（节选）：

```text
Initialized empty Git repository in /home/zhiy/ai-lab/env-lab/.git/
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
	.env.example
	.gitignore
	check_env.py

nothing added to commit but untracked files present (use "git add" to track)
```

**关键验证**：`.env` 不在未跟踪列表里，说明被忽略规则挡住了。再确认一次：

```bash
git check-ignore -v .env
```

预期输出：

```text
.gitignore:1:.env	.env
```

这行的含义是：`.env` 被 `.gitignore` 第 1 行的规则命中。看到它，你就可以放心提交了。

```bash
git add .
git commit -m "chore: 初始化环境自检脚本与密钥模板"
git log --oneline
```

预期输出类似：

```text
a1b2c3d chore: 初始化环境自检脚本与密钥模板
```

### 4.5 第四步：体验一次「回退」

改动 `check_env.py` 里的提示文字，然后：

```bash
git diff
git restore check_env.py   # 丢弃未提交的改动
git status
```

预期 `git status` 显示 `nothing to commit, working tree clean`。这就是版本控制最朴素的价值：**改坏了能退回去**。

### 4.6 排错三步法：先定位，再假设，最后才动手

终端报错时，新手最常见的反应是「凭感觉乱试」：换个命令、重装一遍、加个 `sudo`。这套动作偶尔能蒙对，但会让你永远学不会。
更可靠的做法固定成三步：

1. **定位**：报错第一行通常告诉你「什么错了」，最后一行通常告诉你「错在哪」。先读这两行，再读中间。
2. **假设**：用一条只读命令验证你的猜测。怀疑路径不对就 `pwd`，怀疑解释器不对就 `which python`，怀疑变量没配上就 `printenv | grep 变量名`。
3. **动手**：只改你验证过的那一处，改完立刻重跑同一条命令。

**为什么强调「只读命令先上」**：`rm`、`mv`、`sudo` 这类动作会改变现场，一旦改错，你连「原始报错」都复现不了了。先用 `pwd`、`ls`、`which`、`grep` 看清事实，再决定动不动手。

**一个具体例子**：看到 `ModuleNotFoundError`，先别急着重装。用 `which python` 和 `python -m pip --version` 确认两者是不是同一个解释器。八成情况下，问题不是「没装」，而是「装到了另一个 Python 里」。

### 4.7 常见报错排查

#### 报错 1：`zsh: command not found: python`

```text
zsh: command not found: python
```

**原因**：很多系统只提供 `python3`，没有 `python` 这个别名；或者 Python 根本没装。
**定位**：

```bash
which python3
python3 --version
```

**修复**：命令统一用 `python3`。如果 `which python3` 也没有输出，说明没安装，去 python.org 装一个 3.11 以上版本。**不要**为了省事去改系统自带的 Python，容易把系统工具搞坏。

#### 报错 2：`fatal: not a git repository (or any of the parent directories): .git`

```text
fatal: not a git repository (or any of the parent directories): .git
```

**原因**：你不在仓库目录里，或者这个目录还没 `git init`。
**定位**：

```bash
pwd
test -d .git && echo "这里是一个 Git 仓库"
```

**修复**：`cd` 到正确目录；如果确实没初始化，执行 `git init`。注意：**不要在 home 目录直接 `git init`**，那会把整个主目录变成仓库，后续 `git add .` 可能把密钥、下载文件全加进去。

#### 报错 3：`ModuleNotFoundError: No module named 'dotenv'`

**原因**：装包时用的 Python 和运行脚本时用的 Python 不是同一个。
**定位**：

```bash
which python3
python3 -m pip --version
```

两行输出里的路径应当指向同一个 Python。如果 `pip` 指向 `/usr/bin/python3` 而你用的是虚拟环境里的解释器，就会装错地方。
**修复**：始终用 `python3 -m pip install ...` 而不是裸 `pip install ...`，这样装包的解释器与运行脚本的解释器保持一致。

#### 报错 4：`Author identity unknown`（提交时被拦下）

```text
Author identity unknown

*** Please tell me who you are.

Run

  git config --global user.email "you@example.com"
  git config --global user.name "Your Name"
```

**原因**：Git 不知道这次提交该记在谁名下。新装的 Git 第一次提交几乎都会遇到。
**修复**：按提示配置一次即可，全局配置对这台机器上所有仓库生效：

```bash
git config --global user.name "你的名字"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```

**为什么不能随便填**：提交记录里的作者信息是协作时的追溯依据。团队仓库里填「aaa」这种名字，出问题时没人知道该找谁。个人练习用真实常用邮箱即可，不必和账号邮箱完全一致，但要能对应到你。

#### 报错 5：提交后才发现密钥进了仓库

这是最需要冷静处理的情况。

**第一步**，立刻去服务商后台**吊销并重置**这个密钥。只要它进过 Git 历史，就必须当作已泄露。
**第二步**，确认它是否推到了远程。没推的话，本地改历史即可；推过就必须清理远程历史并强推，风险较高，务必先备份。
**第三步**，把 `.env` 加进 `.gitignore` 并提交这条规则，防止复发。

**不要**只做 `git rm --cached .env` 然后以为万事大吉——那只是让 Git 不再跟踪，历史快照里依然有它。

## 5. 本课自检清单与小练习

**练习 1**：在 `~/ai-lab` 下建三层目录 `a/b/c`，只用相对路径从 `c` 回到 `a`，并用 `pwd` 验证。写出你用的命令。

**练习 2**：写一个 `scan_secrets.py`，递归扫描当前目录下所有 `.py` 与 `.md` 文件，凡是出现 `sk-` 后跟 16 位以上字母数字的行就打印文件名与行号，并用退出码 1 表示「发现疑似密钥」。

**练习 3**：故意把 `.env` 从 `.gitignore` 里删掉，执行 `git status` 观察它是否出现在未跟踪列表；然后恢复规则，用 `git check-ignore -v .env` 验证恢复成功。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：

```bash
cd ~/ai-lab/a/b/c
cd ../..
pwd
```

预期输出 `/home/你的用户名/ai-lab/a`。两个 `..`：第一个从 `c` 退到 `b`，第二个从 `b` 退到 `a`。要点是数清「要退几级」，而不是数「建了几层」——站在 `c` 要到 `a`，中间隔着 `b` 和 `c` 两级，所以是两个 `..`。

练习 2 的核心实现：

```python
import re
import sys
from pathlib import Path

pattern = re.compile(r"sk-[A-Za-z0-9]{16,}")
hits = 0

for path in Path(".").rglob("*"):
    if path.suffix not in {".py", ".md"} or ".git" in path.parts:
        continue
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        if pattern.search(line):
            print(f"{path}:{lineno}: 疑似密钥")
            hits += 1

sys.exit(1 if hits else 0)
```

练习 3 的关键观察点：删掉规则后 `git status` 会出现 `.env`；恢复后它消失，`git check-ignore -v .env` 重新输出命中的规则行。

</details>

## 6. 下一课预告（或结语）

现在你能安全地放密钥、能回退代码了。下一个拦路虎是 Python 本身：为什么 Agent 代码里到处是 `str | None`、`@tool`、`async def`？
下一课只讲这些「Agent 开发真正用得上」的特性，不碰基础语法——你已经在别处学过的东西，这里不再重复。
