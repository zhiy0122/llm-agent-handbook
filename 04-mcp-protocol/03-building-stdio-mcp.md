# 第 4.3 课：用 Python 写一个 stdio MCP Server——从 echo 到可测

> **本课耗时预估**：30 分钟 | **前置要求**：第 4.1、4.2 课，会写 Pydantic 模型 | **本课目标**：从零写出一个能被 Inspector 与客户端调用的 stdio MCP Server，并说清工具描述、参数校验、stdout 纪律与测试方法。

你写了一个函数，想让 AI 调用它。你把它包成脚本，让 AI「运行这个脚本」，结果 AI 只能看到一段终端输出，拿不到结构化结果，也不知道参数该传什么。
MCP Server 要做的，不是「让 AI 跑脚本」，而是「把函数变成模型能理解、能传参、能拿到结果的工具」。

本课先写一个最小的 `echo` Server，把链路跑通，再讨论怎么把真实业务塞进去。

## 1. 本课学习目标

- [ ] 用 `MCPServer` 写出一个可运行的 stdio Server
- [ ] 能用装饰器、类型标注与 docstring 生成模型可读的工具 schema
- [ ] 能用 Pydantic 校验参数，并写出模型能读懂的错误信息
- [ ] 理解 stdio 的 stdout 纪律：协议消息与日志必须分开
- [ ] 能用 Python 客户端完成 `initialize → tools/list → tools/call` 往返
- [ ] 能用 Inspector 手动验证工具

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`MCPServer`**，指的是：MCP Python SDK 2.x 的服务端类；1.x 版本里叫 `FastMCP`，导入路径是 `mcp.server.fastmcp.FastMCP`。本课使用 2.x 的 `mcp.server.mcpserver.MCPServer`。
- **`Tool Decorator（工具装饰器）`**，指的是：`@mcp.tool()`，把普通函数注册成 MCP 工具，并自动生成参数 schema。
- **`Docstring`**，指的是：函数第一行的三引号说明。它会成为工具描述，模型靠它判断「什么时候用、怎么填参数」。
- **`Input Schema`**，指的是：由类型标注生成的 JSON Schema，描述参数名、类型、必填项与默认值。
- **`Structured Output（结构化输出）`**，指的是：工具返回 Pydantic 模型或字典，客户端拿到的是结构化数据，而不是一段难以解析的文本。
- **`Stdio Hygiene（标准输出纪律）`**，指的是：stdio Server 的 stdout 只能输出 JSON-RPC 消息，日志与调试信息必须走 stderr。
- **`Smoke Test（冒烟测试）`**，指的是：启动真实 Server，走一遍最小调用链，确认「能连、能列、能调」。
- **`MCP Inspector`**，指的是：官方独立调试器，可以列出工具、填参数、查看返回。
- **`ToolError`**，指的是：MCP Python SDK 2.x 的业务错误类型。抛 `ValueError` 会被脱敏成通用报错；抛 `ToolError` 才会把提示原样传给模型。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 最小 Server：十行代码

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("echo-demo", version="0.1.0")


@mcp.tool()
def echo(text: str) -> str:
    """原样返回输入文本，用来验证连接是否正常。"""
    return text


if __name__ == "__main__":
    mcp.run()
```

保存为 `echo_server.py`，执行 `python3 echo_server.py`。它不会打印任何东西，而是等待 stdin 上的 JSON-RPC 消息——这是 stdio Server 的正常状态。

**为什么入口要放在 `if __name__ == "__main__"`**：测试导入模块时不应该启动服务；只有直接运行时才进入 stdio 循环。
**不这么做会引起什么错误**：`pytest` 导入模块时卡住，或者客户端刚连上就退出。

### 3.2 工具描述：模型能看到的只有三样

模型看不到你的函数体，它只能看到：

| 元素 | 来自哪里 | 作用 |
| :--- | :--- | :--- |
| 工具名 | 函数名（或 `@mcp.tool(name=...)`） | 模型选择工具的第一信号 |
| 描述 | docstring | 说明「什么时候用、做什么」 |
| 参数 schema | 类型标注 + 默认值 | 说明每个参数的类型、是否必填 |

```python
@mcp.tool()
def add_task(title: str, due: str | None = None, priority: Priority = Priority.medium) -> Task:
    """新增一条待办。title 必填；due 用 YYYY-MM-DD；priority 取 high/medium/low。"""
    return store.add_task(title=title, due=due, priority=priority)
```

**为什么 docstring 要写「参数怎么填」**：模型不会读你的源码，只会读 schema 与描述。描述里不写日期格式，它就可能传 `2026/12/05`。
**为什么参数类型要窄**：`priority: str` 会让模型自由发挥；`Priority` 枚举会在 schema 里列出三个合法值，传错直接被拦。

### 3.3 Pydantic：错误在入口爆炸，而不是写坏数据

```python
class Event(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    date: date
    start: str
    end: str

    @model_validator(mode="after")
    def end_after_start(self) -> "Event":
        if self.end <= self.start:
            raise ValueError("结束时间必须晚于开始时间")
        return self
```

**为什么不在工具函数里写一堆 if**：Pydantic 把「字段缺失、类型错误、长度、跨字段关系」声明式表达；错误信息带字段路径，开发者能快速定位；工具层再包成 `ToolError`，模型才能看到修复提示。
**不这么做会引起什么错误**：脏数据写进 JSON，下一次 `list` 时整个数组解析失败，所有任务都看不见。

### 3.4 stdio 纪律：stdout 只能有协议消息

stdio Server 的 stdout 是 JSON-RPC 通道。你在工具里 `print("debug")`，客户端会收到一行不是 JSON 的内容，直接报解析错误。

| 输出 | 去哪 | 原因 |
| :--- | :--- | :--- |
| 工具返回值 | 协议响应 | 由 SDK 序列化 |
| 调试日志 | stderr | 不污染协议 |
| 进度信息 | stderr 或 MCP 日志能力 | 同上 |
| 用户可读文本 | 工具结果 content | 由模型转述 |

**为什么 `print` 是致命错误**：它不是「输出多一点」，而是「在协议流里插入垃圾」。客户端可能报解析错误，甚至中断会话。
**不这么做会引起什么错误**：本地测试用 Inspector 能看到工具，接进客户端就报 `Unexpected token`。

### 3.5 测试：业务测试 + 真实往返

| 层级 | 测什么 | 方法 |
| :--- | :--- | :--- |
| 业务层 | 校验、读写、排序 | 直接调用 `Store` 或工具函数 |
| 协议层 | 能否握手、列工具、调用 | 启动真实子进程，用 MCP 客户端连 |
| 展示层 | 工具描述是否清楚 | Inspector 人工看 |

**为什么协议层不能省**：工具可能因为导入错误没注册，日志可能污染 stdout，这些业务测试都发现不了。
**好处在哪里**：一条真实往返测试，能同时覆盖「进程能起、协议能通、工具能调、结果能回」四件事。

### 3.6 工具命名与错误信息

| 命名 | 评价 |
| :--- | :--- |
| `echo` | ✅ 短、明确 |
| `do_stuff` | ❌ 不知道做什么 |
| `add_task_v2_final` | ❌ 版本与情绪词进名字 |
| `list_tasks` | ✅ 动作 + 对象 |

错误信息要写成「下一步怎么做」：

❌ 菜鸟写法：

```text
Task not found
```

✅ 老手写法：

```text
未找到任务 a1b2c3d4；先调用 list_tasks 查看可用 id
```

**为什么错误信息是工具的一部分**：模型会读错误并重试。告诉它「先 list」，它就会修正；只说「not found」，它只会重复同一个错误。

但有一个 SDK 细节必须知道：**MCP Python SDK 2.x 会把普通 `ValueError` 脱敏成通用报错**，模型只看到 `Error executing tool ...`。要让提示传到模型，必须抛 `ToolError`：

```python
from mcp.server.mcpserver.exceptions import ToolError

@mcp.tool()
def complete_task(task_id: str) -> Task:
    """把指定 id 的任务标记为完成。"""
    try:
        return store.complete_task(task_id)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc
```

**为什么不能只 raise ValueError**：SDK 认为未捕获异常是服务端内部错误，出于安全不回显细节。`ToolError` 是「业务错误」，内容会原样进入工具结果，模型才能读到修复提示。

### 3.7 资源与提示词：几行代码的差别

```python
@mcp.resource("task://all")
def all_tasks() -> str:
    """全部任务的 JSON 快照。"""
    return json.dumps([item.model_dump(mode="json") for item in store.list_tasks(True)], ensure_ascii=False)


@mcp.prompt()
def daily_plan(focus: str = "") -> str:
    """生成今日计划提示词。"""
    return f"请基于 list_tasks 与 list_events 生成今日计划，重点：{focus or '按截止时间'}"
```

**为什么资源返回字符串**：MCP 资源以文本/二进制内容返回，JSON 序列化后最通用；需要结构化时，客户端自己解析。
**为什么提示词不查数据**：提示词是模板，执行时再让模型调用工具拿数据。模板里塞死数据，第二天就过期。

### 3.8 从普通函数到 MCP 工具的迁移清单

1. 函数只做一件事，参数不超过 5 个。
2. 参数用窄类型（枚举、日期字符串、`Literal`），不用裸 `dict`。
3. docstring 写清「做什么、参数格式、失败怎么办」。
4. 错误信息带下一步动作。
5. 返回值用 Pydantic 模型，避免拼字符串。
6. 不 `print`，日志走 stderr。
7. 补一条真实 stdio 往返测试。

**为什么按这个顺序**：先收敛接口，再补描述，最后测协议。接口没收敛就写描述，只会把模糊固化。

### 3.9 返回值：结构化比字符串好

| 返回 | 客户端拿到 | 适合 |
| :--- | :--- | :--- |
| `str` | 一段文本 | 简单确认、日志 |
| `dict` | JSON 对象 | 多字段结果 |
| Pydantic 模型 | 带 schema 的 JSON | 需要稳定字段 |
| 列表 | JSON 数组 | 多条记录 |

**为什么模型更喜欢结构化**：字段名固定，模型引用时不会把「标题」和「备注」混在一起；下游脚本也能直接解析。
**不这么做的后果**：你返回「已添加：交房租，截止 12-05」，模型要自己拆字符串，拆错就把日期当成标题。

### 3.10 全局状态与并发

MCP Server 可能同时处理多个请求。全局可变状态（例如一个共享的列表）会带来竞态：

```python
TASKS = []  # 多个请求同时 append，顺序不可控
```

**推荐做法**：把状态放进仓库对象，写操作加锁，或用文件锁；读取时重新加载，避免缓存过期。
**为什么本地小工具也要考虑**：Inspector 和客户端可能同时调用；一次并发写就可能把 JSON 写坏。

### 3.11 工具拆到什么粒度

| 粒度 | 例子 | 问题 |
| :--- | :--- | :--- |
| 太粗 | `manage_tasks(action, payload)` | 参数难描述，模型不会填 |
| 太细 | `set_title`、`set_due`、`set_priority` | 工具太多，调用链变长 |
| 合适 | `add_task`、`list_tasks`、`complete_task` | 一个动作一个工具 |

**为什么不要做「万能工具」**：`action` 参数会让 schema 变成一堆可选字段，模型不知道该填哪些；错误也只能在运行时暴露。
**为什么不要拆太细**：每多一个工具，发现层与选择成本都上升。按「用户会说的动作」拆，而不是按数据库字段拆。

### 3.12 版本与依赖

Server 的 `MCPServer(version="0.1.0")` 只是元信息，不会自动升级协议。真正需要锁定的是依赖版本：

```toml
dependencies = ["mcp>=2.0,<3", "pydantic>=2.6"]
```

**为什么锁大版本**：MCP SDK 在 2.x 里把 `FastMCP` 改名为 `MCPServer`；不锁版本，`pip install` 可能装到不兼容的 3.x。
**不这么做的后果**：本地能跑，同事装完报 `ImportError`，排查半天发现是 SDK 大版本变了。

### 3.13 工具描述写多长

| 长度 | 适合 | 风险 |
| :--- | :--- | :--- |
| 一句话 | 简单工具 | 参数格式说不清 |
| 2~4 句 | 大多数工具 | 基本够用 |
| 一整段 | 复杂业务 | 占上下文、重点被稀释 |

**推荐结构**：第一句说「做什么」，第二句说「参数怎么填」，第三句说「失败怎么办」。超过三句，把细节移到工具返回的错误信息里。

### 3.14 命名前缀：让工具在列表里可分组

工具多起来后，统一前缀能让模型与用户都更容易扫读：

```text
task_add / task_list / task_complete
event_add / event_list
```

**为什么不用 `add`、`list` 这种裸名**：多个 Server 挂在一起时，`add` 到底加什么？前缀是最低成本的作用域说明，也方便按前缀做白名单。

### 3.15 导入路径的版本差异

```python
# SDK 2.x
from mcp.server.mcpserver import MCPServer

# SDK 1.x（旧教程常见）
from mcp.server.fastmcp import FastMCP
```

**为什么要写清版本**：网上大量教程基于 1.x；照抄后报 `ModuleNotFoundError`，很容易误判成环境坏了。先 `pip show mcp` 看版本，再选导入。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备环境

```bash
mkdir -p ~/ai-lab/mcp-lab && cd ~/ai-lab/mcp-lab
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install "mcp>=2.0,<3" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

验证：

```bash
python3 -c "import mcp; print('mcp ok')"
```

### 4.2 写 echo Server

新建 `echo_server.py`：

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("echo-demo", version="0.1.0")


@mcp.tool()
def echo(text: str) -> str:
    """原样返回输入文本，用来验证连接是否正常。"""
    return text


if __name__ == "__main__":
    mcp.run()
```

### 4.3 写一个 Python 冒烟客户端

新建 `smoke_client.py`：

```python
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

SERVER = Path(__file__).with_name("echo_server.py")


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("工具：", [item.name for item in tools.tools])
            result = await session.call_tool("echo", {"text": "你好，MCP"})
            print("返回：", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
```

运行：

```bash
python3 smoke_client.py
```

预期：

```text
工具： ['echo']
返回： 你好，MCP
```

这两行说明：子进程起来了、握手成功、工具注册了、参数传对了、结果回来了。

### 4.4 用 Inspector 再看一眼

```bash
npx -y @modelcontextprotocol/inspector python3 echo_server.py
```

在 Tools 里应看到 `echo`，描述是「原样返回输入文本，用来验证连接是否正常」。填 `{"text": "hello"}`，返回 `hello`。

### 4.5 故意犯一次 stdout 错误

在 `echo` 里加一行 `print("debug")`，再跑 `smoke_client.py`。

你会看到客户端报 JSON 解析错误，后续调用也可能受影响。删掉这行，恢复 `stderr`：

```python
import sys
print("debug", file=sys.stderr)
```

**这就是 stdio 纪律的现场演示**：不是「日志多一点」，而是协议被污染。

### 4.6 常见报错排查

#### 报错 1：`ModuleNotFoundError: No module named 'mcp'`

**原因**：客户端或测试用的解释器没装 `mcp`。
**修复**：用虚拟环境的绝对路径启动，例如 `.venv/bin/python smoke_client.py`；配置里也写这个绝对路径。

#### 报错 2：`Unexpected token` / JSON 解析失败

**原因**：stdout 混入了 `print` 或第三方库日志。
**修复**：所有日志改 `sys.stderr`；检查导入的库是否在 import 时打印横幅。

#### 报错 3：工具列表为空

**原因**：`@mcp.tool()` 函数定义在 `if __name__ == "__main__"` 里面，或者模块导入时抛异常。
**修复**：工具定义放模块顶层；先直接运行 server，看 stderr 是否有 traceback。

#### 报错 4：调用参数校验失败

**原因**：模型传了 `2026/12/05` 这类非 ISO 日期，或把枚举值写成中文。
**修复**：在 docstring 写清格式；把参数类型收窄为枚举；错误信息里给出正确示例。

### 4.7 Inspector 里该看什么

| 检查项 | 合格表现 |
| :--- | :--- |
| 工具列表 | 名称、描述、参数 schema 都能展开 |
| 参数表单 | 必填项有标记，枚举有下拉 |
| 调用结果 | 结构化内容可读，错误有提示 |
| 资源列表 | URI 与描述正确 |
| 提示词 | 参数可填，生成的模板完整 |

**为什么先看 schema 再看调用**：schema 不对，模型传参必然错；调用成功只说明「这次碰巧传对了」。

### 4.8 把 echo 换成真实业务

echo 只验证链路。真实工具至少要做三件事：

1. **校验**：Pydantic 拦非法参数。
2. **持久化**：写入固定目录，原子替换。
3. **错误提示**：失败时告诉模型下一步。

**为什么不要直接在 echo 上堆逻辑**：echo 是「链路测试」，业务是「数据与权限」。混在一起，测试失败时你分不清是协议问题还是业务问题。

### 4.9 一次完整的调试记录

```text
1. 直接运行 server.py：无输出、不退出 → 正常等待 stdin
2. smoke_client.py：工具 ['echo']，调用返回「你好，MCP」
3. 加 print("debug")：客户端 JSON 解析失败
4. 改为 stderr：恢复正常
5. Inspector：工具描述与参数 schema 正确
```

**为什么记录每一步**：MCP 的故障经常跨层（进程、协议、业务）。有记录才能判断「改哪一步之后坏了」。

### 4.10 测试金字塔

| 层级 | 数量 | 例子 |
| :--- | ---: | :--- |
| 业务单元测试 | 多 | 新增、完成、校验、排序 |
| 协议往返测试 | 少 | 一条 `initialize → list → call` |
| 人工 Inspector | 一次 | 看描述与 schema |

**为什么协议测试只留一条**：它慢、依赖子进程，但能抓住「工具没注册」「stdout 被污染」这类致命问题。业务细节交给单元测试。
**不这么做的后果**：全是单元测试，上线才发现 Server 根本起不来。

### 4.11 从 Inspector 到真实客户端

Inspector 通过，不等于客户端通过。还要确认：

- 客户端用的解释器与 Inspector 相同。
- 工作目录与数据目录正确。
- 客户端权限允许调用写工具。

**为什么两步都要做**：Inspector 是「标准客户端」，真实客户端有额外配置与权限层。跳过第二步，交付时才发现问题。

## 5. 本课自检清单与小练习

**练习 1**：给 echo Server 增加 `add(a: int, b: int) -> int` 工具，用冒烟客户端调用 `1+2`，确认返回 `3`。

**练习 2**：把 `echo` 的返回值改成 Pydantic 模型 `{"text": ..., "length": ...}`，观察客户端拿到的结构化结果。

**练习 3**：故意在工具里 `print` 一行日志，记录客户端报错；再改成 `stderr`，确认恢复。用一句话说明为什么 stdio 模式不能随便打印。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：

```python
@mcp.tool()
def add(a: int, b: int) -> int:
    """返回两个整数之和。"""
    return a + b
```

客户端调用 `session.call_tool("add", {"a": 1, "b": 2})`，结果文本为 `3`。

练习 2 的返回模型：

```python
from pydantic import BaseModel

class EchoResult(BaseModel):
    text: str
    length: int

@mcp.tool()
def echo(text: str) -> EchoResult:
    """原样返回文本，并给出字符数。"""
    return EchoResult(text=text, length=len(text))
```

客户端会拿到结构化 JSON，而不是纯字符串。

</details>

## 6. 下一课预告（或结语）

stdio Server 能在本机跑了。但有些工具需要部署到服务器、给多个客户端共用，还要处理鉴权、限流与路径穿越。
下一课讲 Streamable HTTP 与安全：两种传输的差异、Bearer / OAuth 的边界、以及一份生产前的威胁清单。
