# 第 0.3 课：Agent 开发者的 Python 速通——只学马上要用的那 20%

> **本课耗时预估**：25 分钟（阅读 15 分钟 + 动手 10 分钟） | **前置要求**：学过 Python 变量、函数、类的基础语法 | **本课目标**：看懂并能改写 Agent 代码里最常见的六类 Python 写法：类型标注、枚举、`Pydantic`、装饰器、生成器、异步。

你打开一个开源 Agent 项目，想改一行提示词，结果看到这样的代码：

```python
@mcp.tool()
async def search_notes(query: str, limit: int = 5) -> list[Note]:
    async with session.get(...) as resp:
        async for chunk in resp.content:
            yield chunk
```

每个词你都认识，合起来却不知道从哪下手。`@` 是什么？`async for` 为什么不能换成普通 `for`？`list[Note]` 写在箭头后面是装饰吗？

这些不是「高级语法炫技」，而是 Agent 生态的通用方言。本课只讲这六样，讲完你就能读懂绝大多数 Agent 与 MCP 示例代码。

> **前置说明**：本课**不教**变量、循环、`if/else`、函数定义这些通用基础。如果你还没学过，请先完成 [Python 官方中文教程](https://docs.python.org/zh-cn/3/tutorial/index.html) 的前 9 章，或 [哈佛 CS50P](https://cs50.harvard.edu/python/) 的前 5 周。跳过基础直接读本课，会在第 3 节卡住。

## 1. 本课学习目标

- [ ] 能用 `Type Hints` 给函数标注参数与返回值，并说清它为什么能变成给模型看的工具说明
- [ ] 会用 `Literal` 与 `Optional` 限定取值范围，避免模型传回「差不多但不对」的参数
- [ ] 能用 `Enum` 与 `Pydantic BaseModel` 定义一份自动校验的数据结构
- [ ] 能自己写一个带参数的装饰器，理解 `@mcp.tool()` 背后的机制
- [ ] 能解释生成器为什么天然适合处理流式输出，并写出一个 `yield` 版本的模拟流
- [ ] 能用 `async`/`await` 并发执行两个「等待型」任务，并知道忘记 `await` 会报什么错
- [ ] 会用 `venv` 与 `uv` 给项目建独立环境，不再污染系统 Python

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Type Hints（类型标注）`**，指的是：在参数、变量、返回值后面写 `: str`、`-> int` 来声明「这里应该是什么类型」。Python 运行时**不会**因为你标错而报错，但编辑器、`Pydantic`、MCP 框架都会读它。你可以把它理解成「给函数写的接口说明书」。
- **`Literal（字面量类型）`**，指的是：把取值限定为几个固定字符串或数字，例如 `Literal["high", "low"]`。它是给模型划选项最省事的方式。
- **`Optional（可选类型）`**，指的是：`Optional[str]` 等价于 `str | None`，表示「要么是字符串，要么是空」。注意它不等于「可以不传」，是否必填由默认值决定。
- **`Enum（枚举）`**，指的是：把一组固定取值命名成常量的类。相比裸字符串，它能防止拼写错误，还能被 `Pydantic` 自动校验。
- **`Pydantic（数据校验库）`**，指的是：用类 + 类型标注描述数据结构的库。实例化时自动校验类型、自动转换、报错精确到字段路径。Agent 的结构化输出、MCP 工具参数几乎都靠它。
- **`Decorator（装饰器）`**，指的是：写在函数上方 `@名字` 的语法，本质是「把函数传进另一个函数，返回一个增强版」。注册工具、计时、加缓存全靠它。
- **`Docstring（文档字符串）`**，指的是：写在函数定义第一行、用三引号包起来的那段说明文字。它不只是注释——`help()`、编辑器提示、MCP 工具描述都会读它，所以给模型用的工具函数必须写清楚「这个工具干什么、参数是什么」。
- **`Generator（生成器）`**，指的是：用 `yield` 逐个产出值的函数。它不会一次算完，而是「你要一个，我给一个」。模型流式输出就是这种节奏。
- **`Coroutine（协程）`**，指的是：`async def` 定义的函数，调用后不会立刻执行，必须 `await` 或交给事件循环。
- **`Event Loop（事件循环）`**，指的是：异步程序的调度中心，负责在「某个任务等待网络」时切去执行别的任务。`asyncio.run()` 就是启动它。
- **`venv（虚拟环境）`**，指的是：Python 自带的隔离机制，让每个项目拥有独立的依赖目录，A 项目装 1.0 版不会影响 B 项目的 2.0 版。
- **`uv`**，指的是：用 Rust 写的 Python 包与环境管理器，建环境、装依赖、锁版本都是一条命令，速度通常比传统 `pip` 快数倍到数十倍。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 类型标注：不是给 Python 看的，是给「工具链」看的

```python
def convert(amount, currency):
    return f"{amount} {currency}"
```

```python
def convert(amount: float, currency: str) -> str:
    return f"{amount} {currency}"
```

两段代码运行结果完全一样。那第二段的价值在哪？

| 消费方 | 拿到类型标注后能做什么 |
| :--- | :--- |
| 编辑器 | 自动补全、提前标红「你传了个字符串给 float 参数」 |
| `Pydantic` | 自动把 `"12.5"` 转成 `12.5`，转不了就报错 |
| MCP 框架 | 自动生成工具描述：`amount` 是 number、`currency` 是 string |
| 大模型 | 看到工具 schema，知道该传什么、不该传什么 |

这就是本教程反复强调的那句话：**在 Agent 世界里，类型标注就是 API 文档**。你写 `query: str`，模型就知道要填一段文本；你写 `limit: int = 5`，模型就知道这是个可选参数且默认 5。

**为什么不用注释代替**：注释是自由文本，机器不解析；类型标注是结构化数据，工具链直接消费。
**不这么做会引起什么错误**：MCP 工具的参数说明全靠类型推导，没标注就只能退化成「什么都接受」，模型传参的错误率会显著上升。

### 3.2 `Literal` 与 `Optional`：把「大概对」收紧成「必须对」

模型很擅长生成「语义正确但格式不对」的内容。你说优先级分高中低，它可能返回 `"高"`、`"High"`、`"P1"`、`"urgent"`。

❌ 菜鸟写法：

```python
def create_task(title: str, priority: str) -> dict:
    return {"title": title, "priority": priority}
```

✅ 老手写法：

```python
from typing import Literal

Priority = Literal["high", "medium", "low"]

def create_task(title: str, priority: Priority) -> dict:
    return {"title": title, "priority": priority}
```

`Literal` 会出现在工具 schema 的 `enum` 字段里，模型看到候选值后基本不会再自创。

`Optional` 则用来表达「可能没有」：

```python
from typing import Optional

def create_task(title: str, due_date: Optional[str] = None) -> dict:
    return {"title": title, "due_date": due_date}
```

两个容易混淆的点：

| 写法 | 含义 | 是否必填 |
| :--- | :--- | :--- |
| `due_date: str` | 必须有，且是字符串 | 必填 |
| `due_date: Optional[str] = None` | 可以是字符串或空 | 选填 |
| `due_date: Optional[str]` | 可以是字符串或空，但**没有默认值** | 必填（只是允许填 null） |

第三行是新手最大的陷阱：以为加了 `Optional` 就能不传。**能不能不传，只看有没有默认值。**

### 3.3 `Enum`：给固定取值一个正式身份

```python
from enum import Enum

class Priority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"

print(Priority.high == "high")     # True
print(Priority("medium"))          # Priority.medium
```

继承 `str` 的好处是：它能直接当字符串用（写 JSON、拼 SQL 都行），同时又保留了枚举的校验能力。如果不继承 `str`，标准库 `json.dumps` 无法直接序列化它。另外要记住：`Pydantic` 的 `model_dump()` 无论枚举有没有继承 `str`，默认都保留枚举对象；需要纯 JSON 值时必须显式写 `mode="json"`（后续「报错 2」会细讲）。

**为什么不用一堆常量**：常量之间没有「这组值属于同一个概念」的约束，别人可以传任意字符串进来；枚举把合法取值收进一个类型，校验、补全、文档三件事一次解决。

### 3.4 `Pydantic`：让错误在入口处爆炸

`Pydantic` 的核心用法只有三步：定义模型、校验数据、读字段。

```python
from pydantic import BaseModel, Field

class Task(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    priority: str = "medium"
    tags: list[str] = Field(default_factory=list)

task = Task(title="写周报", tags=["工作"])
print(task.model_dump())          # 转成字典
print(task.model_dump_json())     # 转成 JSON 字符串
```

三个必须掌握的细节：

1. **`default_factory=list` 而不是 `= []`**。可变默认值在 Python 里是共享的，两个实例会指向同一个列表，改一个另一个也变。`default_factory` 每次新建一个。
2. **`model_validate()` 校验外部数据**，`model_dump()` 输出。旧教程里的 `parse_obj()` 已废弃，别照抄。
3. **`ValidationError` 会给出字段路径**，例如 `tasks.0.priority`，直接告诉你是第几个元素的哪个字段错了。

**为什么 Agent 项目离不开它**：模型输出是「概率性文本」，你必须有一道确定性闸门。`Pydantic` 就是那道闸门：不合格的输出进不了业务逻辑。

### 3.5 装饰器：`@mcp.tool()` 到底做了什么

先看一个最小实现，你就懂了：

```python
from collections.abc import Callable
from functools import wraps
from typing import Any

REGISTRY: dict[str, Callable[..., Any]] = {}

def tool(func: Callable[..., Any]) -> Callable[..., Any]:
    """把函数登记到工具表里，并保留原函数的元信息。"""
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        print(f"[调用工具] {func.__name__} 参数={kwargs}")
        return func(*args, **kwargs)

    REGISTRY[func.__name__] = wrapper
    return wrapper


@tool
def get_weather(city: str) -> str:
    return f"{city} 晴，26 度"


print(REGISTRY.keys())
print(get_weather(city="杭州"))
```

输出：

```text
dict_keys(['get_weather'])
[调用工具] get_weather 参数={'city': '杭州'}
杭州 晴，26 度
```

三个关键点：

- `@tool` 等价于 `get_weather = tool(get_weather)`，只是写法更顺手。
- `@wraps(func)` 把原函数的名字、文档字符串复制到 `wrapper` 上，否则 `get_weather.__name__` 会变成 `wrapper`，工具列表里全是重名。
- 真实框架的 `@mcp.tool()` 还会读取函数的类型标注与 docstring，自动生成参数 schema 和工具描述。所以**装饰器 + 类型标注 + docstring 三件套，决定了模型能不能正确调用你的工具**。

**为什么 `@mcp.tool()` 后面有一对括号**：因为它不是「装饰器本身」，而是「返回装饰器的工厂函数」。你写 `@mcp.tool()` 时，Python 先执行 `mcp.tool()` 拿到真正的装饰器，再用它包住下面的函数。手写一个最小版本就能看明白（接在上面那段代码后面运行，复用其中的 `REGISTRY`、`wraps`、`Any`）：

```python
def tool(name: str):
    """带参数的装饰器：先接收配置，再返回真正的装饰器。"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            print(f"[调用工具] {name} 参数={kwargs}")
            return func(*args, **kwargs)

        REGISTRY[name] = wrapper
        return wrapper

    return decorator


@tool("weather")
def get_weather(city: str) -> str:
    return f"{city} 晴，26 度"
```

两层 `return` 分别对应两次调用：`tool("weather")` 返回 `decorator`，`decorator(get_weather)` 返回 `wrapper`。
理解这一点，你就不会再把 `@mcp.tool`（漏括号）和 `@mcp.tool()` 混为一谈——前者会把整个函数当成 `name` 参数传进去，行为完全不对。

### 3.6 生成器：为什么流式输出必须是它

普通函数 `return` 一次给完；生成器 `yield` 一次给一块。

```python
def fake_stream(text: str):
    for char in text:
        yield char


for piece in fake_stream("你好"):
    print(repr(piece))
```

输出：

```text
'你'
'好'
```

如果换成 `return text`，你必须等整段生成完才能看到第一个字。对话式产品里「一个字一个字蹦出来」的体验，底层就是生成器 + 网络分块传输。

**一个容易忽略的好处**：生成器是惰性的。你写 `for chunk in stream` 时，只有真的取下一个值，才会计下一块。对于可能几百 MB 的响应，这意味着内存占用是常数级，而不是把全部内容堆在内存里。

**常见错误**：把生成器当列表用，写 `len(stream)` 或 `stream[0]`，会直接报 `TypeError: object of type 'generator' has no len()`。需要长度就先 `list(stream)`，但要清楚这会一次性消耗掉全部内容。

### 3.7 `async` / `await`：等待的时候别干等

同步代码里调两次网络接口：

```python
import time

def fetch(name: str, seconds: float) -> str:
    time.sleep(seconds)
    return f"{name} 完成"

start = time.perf_counter()
fetch("A", 1.0)
fetch("B", 1.0)
print(f"同步耗时 {time.perf_counter() - start:.2f}s")   # 约 2.00s
```

异步版本：

```python
import asyncio
import time

async def fetch(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return f"{name} 完成"

async def main() -> None:
    start = time.perf_counter()
    results = await asyncio.gather(fetch("A", 1.0), fetch("B", 1.0))
    print(results)
    print(f"异步耗时 {time.perf_counter() - start:.2f}s")  # 约 1.00s

asyncio.run(main())
```

两条铁律：

1. **`async def` 函数必须被 `await`，或者被 `asyncio.run()` / `gather()` 调度**。直接调用只会得到一个协程对象，什么都不会发生，还会收到 `RuntimeWarning: coroutine was never awaited`。
2. **异步函数里不能写阻塞调用**。在 `async def` 里用 `time.sleep(5)` 或 `requests.get()`，整个事件循环会被卡住，其他任务全部停摆。要么用 `asyncio.sleep` 与异步 HTTP 库，要么用 `asyncio.to_thread()` 把阻塞调用丢到线程里。

**为什么 MCP Server 必须懂这个**：一个 Server 可能同时处理多个客户端请求，一个慢查询卡住事件循环，所有请求一起超时。这是生产环境最常见的性能事故之一。

### 3.8 虚拟环境：别把系统 Python 当试验田

| 方式 | 建环境 | 装依赖 | 锁版本 |
| :--- | :--- | :--- | :--- |
| `venv`（标准库） | `python3 -m venv .venv` | `.venv/bin/pip install pkg` | 手动 `pip freeze > requirements.txt` |
| `uv`（推荐） | `uv venv` | `uv add pkg` | 自动生成 `uv.lock` |

`uv` 的优势不只是快：`uv.lock` 会锁定每个依赖的精确版本与哈希，换机器重建时结果完全一致。这在「我这能跑，你那报错」的场景里能省下大量排查时间。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备工作：用 uv 建一个干净环境

如果你还没装 `uv`，任选一种方式（国内网络推荐先看第二种）：

```bash
# 方式一：官方安装脚本
curl -LsSf https://astral.sh/uv/install.sh | sh

# 方式二：已经有一个可用 Python 环境时，用 pip 装
python3 -m pip install uv -i https://pypi.tuna.tsinghua.edu.cn/simple
```

方式二若报 `externally-managed-environment`，说明系统禁止直接装包：改用方式一的官方脚本，或先 `python3 -m pip install --user pipx && pipx install uv`。

装完执行 `uv --version` 确认。如果提示 `command not found`，多半是 `~/.local/bin` 不在 `PATH` 里，按本课报错排查最后一节处理。
**网络超时提示**：`uv` 下载 Python 或包时若卡住，可加 `--index-url https://pypi.tuna.tsinghua.edu.cn/simple`，或设置环境变量 `UV_DEFAULT_INDEX` 指向镜像；仍然失败就先检查代理，不要反复重装。

```bash
mkdir -p ~/ai-lab/python-jit && cd ~/ai-lab/python-jit
uv venv
source .venv/bin/activate
uv pip install pydantic --index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

两条命令的输出是分开的：`uv venv` 只负责建环境。

```text
Using CPython 3.13.5
Creating virtual environment at: .venv
Activate with: source .venv/bin/activate
```

`uv pip install` 才负责装包：

```text
Resolved 5 packages in 0.31s
Installed 5 packages in 0.08s
 + pydantic==2.x.x
 + pydantic-core==2.x.x
 + annotated-types==x.x.x
 + typing-extensions==x.x.x
 + typing-inspection==x.x.x
```

`uv` 的输出措辞、包数量与 `+` 行顺序会随版本变化（实测常按字母序），只要没有报错、`python -c "import pydantic"` 能通过即可。

确认环境生效：

```bash
which python
python -c "import pydantic; print(pydantic.VERSION)"
```

预期输出：

```text
/home/zhiy/ai-lab/python-jit/.venv/bin/python
2.x.x
```

输出里的 `/home/zhiy` 是作者机器的用户名，你运行时会显示你自己的用户名。

如果 `which python` 还指向 `/usr/bin/python`，说明激活没成功，重新执行 `source .venv/bin/activate`。

### 4.2 第一步：一个文件跑通「类型 + 枚举 + Pydantic + 装饰器 + 生成器 + 异步」

新建 `mini_agent_core.py`，完整代码如下（可以整段复制，但建议至少手敲一遍装饰器部分）：

```python
import asyncio
from collections.abc import Callable, Generator
from enum import Enum
from functools import wraps
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

Priority = Literal["high", "medium", "low"]


class TaskStatus(str, Enum):
    pending = "pending"
    running = "running"
    done = "done"


class Task(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    priority: Priority = "medium"
    tags: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.pending


TOOLS: dict[str, Callable[..., Any]] = {}


def tool(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        print(f"[trace] tool={func.__name__} args={kwargs}")
        return func(*args, **kwargs)

    TOOLS[func.__name__] = wrapper
    return wrapper


@tool
def add_task(title: str, priority: Priority = "medium") -> dict:
    """创建一条待办任务。title 为任务名，priority 只能是 high/medium/low。"""
    task = Task(title=title, priority=priority)
    return task.model_dump()


@tool
def list_tasks() -> list[dict]:
    """列出所有任务。"""
    return [
        Task(title="写周报", priority="high", tags=["工作"]).model_dump(),
        Task(title="订机票", priority="low", status=TaskStatus.done).model_dump(),
    ]


def stream_answer(text: str) -> Generator[str, None, None]:
    """模拟模型流式输出：逐字产出。"""
    for char in text:
        yield char


async def slow_job(name: str, seconds: float) -> str:
    await asyncio.sleep(seconds)
    return f"{name} 完成"


async def run_all() -> None:
    print("== 已注册工具 ==")
    for name, fn in TOOLS.items():
        print(f"  {name}: {fn.__doc__}")

    print("\n== 调用工具 ==")
    print(add_task(title="准备周会", priority="high"))
    print(list_tasks())

    print("\n== 流式输出 ==")
    print("".join(stream_answer("正在生成回答")), end="\n")

    print("\n== 并发执行 ==")
    results = await asyncio.gather(slow_job("抓取网页", 1.0), slow_job("读取笔记", 1.0))
    print(results)


if __name__ == "__main__":
    print("== 非法参数校验 ==")
    try:
        add_task(title="", priority="urgent")
    except ValidationError as exc:
        for err in exc.errors():
            print(f"  字段 {err['loc']} 出错：{err['msg']}")

    asyncio.run(run_all())
```

运行：

```bash
python mini_agent_core.py
```

预期输出（顺序与细节可能略有差异）：

```text
== 非法参数校验 ==
[trace] tool=add_task args={'title': '', 'priority': 'urgent'}
  字段 ('title',) 出错：String should have at least 1 character
  字段 ('priority',) 出错：Input should be 'high', 'medium' or 'low'

== 已注册工具 ==
  add_task: 创建一条待办任务。title 为任务名，priority 只能是 high/medium/low。
  list_tasks: 列出所有任务。

== 调用工具 ==
[trace] tool=add_task args={'title': '准备周会', 'priority': 'high'}
{'title': '准备周会', 'priority': 'high', 'tags': [], 'status': <TaskStatus.pending: 'pending'>}
[trace] tool=list_tasks args={}
[{'title': '写周报', 'priority': 'high', 'tags': ['工作'], 'status': <TaskStatus.pending: 'pending'>}, {'title': '订机票', 'priority': 'low', 'tags': [], 'status': <TaskStatus.done: 'done'>}]

== 流式输出 ==
正在生成回答

== 并发执行 ==
['抓取网页 完成', '读取笔记 完成']
```

请重点观察四件事：

1. **非法参数在进入业务逻辑前就被拦住**，报错精确到字段名。
2. **`@tool` 让两个函数自动进了 `TOOLS` 表**，而且 docstring 完好无损——这是 `@wraps` 的功劳。
3. **流式输出是逐字拼出来的**，如果换成 `return "".join(...)`，你就失去了「边生成边展示」的能力。
4. **两个 1 秒任务总耗时约 1 秒**，不是 2 秒。

### 4.3 第二步：验证并发确实省了时间

在 `run_all()` 里加一行计时：

```python
import time
start = time.perf_counter()
results = await asyncio.gather(slow_job("抓取网页", 1.0), slow_job("读取笔记", 1.0))
print(results, f"耗时 {time.perf_counter() - start:.2f}s")
```

预期输出：

```text
['抓取网页 完成', '读取笔记 完成'] 耗时 1.00s
```

再把 `gather` 换成两次串行 `await`：

```python
r1 = await slow_job("抓取网页", 1.0)
r2 = await slow_job("读取笔记", 1.0)
```

预期耗时约 2.00s。**这个对比就是异步的全部意义**：不是让单个任务变快，而是让等待时间重叠。

### 4.4 第三步：清理环境，确认隔离有效

```bash
deactivate
which python
```

预期输出：`/usr/bin/python`，或者 `/usr/local/bin/python`；有些系统只提供 `python3`，这条命令会**没有任何输出**，改用 `which python3` 即可。

再尝试导入 `pydantic`：

```bash
python3 -c "import pydantic" ; echo "退出码：$?"
```

如果系统环境没装，会看到 `ModuleNotFoundError` 且退出码为 1。这恰好证明：**依赖被关在项目自己的 `.venv` 里，没有污染系统**。想继续用，重新 `source .venv/bin/activate` 即可。

### 4.5 常见报错排查

#### 报错 1：`RuntimeWarning: coroutine 'slow_job' was never awaited`

```text
RuntimeWarning: coroutine 'slow_job' was never awaited
```

**原因**：调用了 `async def` 函数却没 `await`，例如写成 `slow_job("A", 1.0)` 而不是 `await slow_job("A", 1.0)`。
**定位**：搜代码里所有 `async def` 的函数名，检查每个调用点前有没有 `await`，或者是否被 `gather` / `create_task` 调度。
**修复**：在协程里加 `await`；在同步入口用 `asyncio.run(main())`；注意 `asyncio.run()` 不能在已有事件循环里嵌套调用，Jupyter 里要用 `await main()`。

#### 报错 2：枚举序列化 TypeError（仅纯 `Enum` 触发）

```text
TypeError: Object of type TaskStatus is not JSON serializable
```

**原因**：把枚举对象直接交给标准库 `json.dumps`，而枚举没有定义 JSON 序列化方式。
注意一个容易误判的细节：本课的 `TaskStatus` 继承了 `str`，所以 `json.dumps(task.model_dump())` 通常**不会**报这个错；只有**不继承 `str` 的纯枚举**才会：

```python
import json
from enum import Enum


class PlainStatus(Enum):
    done = "done"


json.dumps({"status": PlainStatus.done})   # 这里才会抛 TypeError
```

**定位**：先确认枚举类有没有继承 `str`；再打印 `type(task.model_dump()["status"])`，如果拿到的是枚举对象而不是字符串，说明你走的序列化路径没有做转换。
**修复**：不要自己拼 `json.dumps`，统一用 `model_dump(mode="json")`，它会把枚举、日期等类型转成 JSON 友好值：

```python
print(task.model_dump(mode="json"))
```

**为什么仍然建议继承 `str`**：继承后它在日志打印、字符串拼接等场景下更顺手；但不要把「继承 `str`」当成万能序列化方案，涉及嵌套结构时，显式 `mode="json"` 更可靠。

#### 报错 3：`pydantic_core._pydantic_core.ValidationError` 但看不懂哪个字段错

**原因**：只打印了异常对象，没读 `exc.errors()` 的结构化信息。
**定位与修复**：

```python
except ValidationError as exc:
    for err in exc.errors():
        print(err["loc"], err["type"], err["msg"])
```

`loc` 是字段路径，`type` 是错误类型（本课 `priority` 的 `Literal` 实测报 `literal_error`，`title` 长度不足报 `string_too_short`；0.1 课的 Enum 字段报的则是 `enum`），`msg` 是人话说明。把这三样打进日志，排查效率比看一整段红字高得多。

#### 报错 4：`ModuleNotFoundError: No module named 'pydantic'`（明明刚装过）

**原因**：装包与运行用的不是同一个解释器，或者虚拟环境没激活。
**定位**：

```bash
which python
python -m pip show pydantic | head -3
```

**修复**：激活环境后用 `python -m pip install` 重装；或者干脆统一用 `uv run python script.py`，让 `uv` 自动使用项目环境。

## 5. 本课自检清单与小练习

**练习 1**：给一个「发送邮件」工具函数补全类型标注，要求 `to` 是必填字符串、`subject` 必填、`body` 选填且默认空字符串、`priority` 只能取 `normal` 与 `urgent`。

**练习 2**：写一个生成器 `chunk_text(text: str, size: int)`，把长文本按固定长度切块产出，并用它模拟「每 0.2 秒输出一块」的流式效果（提示：在生成器里 `yield` 之前调用 `time.sleep` 只是演示，真实异步场景要用 `asyncio.sleep`）。

**练习 3**：用 `Pydantic` 定义 `EmailDraft` 模型，要求 `subject` 长度 1~100、`body` 不超过 5000 字符，并用 `ValidationError` 捕获一次超长输入，打印出字段路径。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：

```python
from typing import Literal, Optional

def send_email(
    to: str,
    subject: str,
    body: str = "",
    priority: Literal["normal", "urgent"] = "normal",
) -> dict:
    return {"to": to, "subject": subject, "body": body, "priority": priority}
```

注意 `body: str = ""` 已经表达了「可不传」，不需要再套 `Optional`。如果确实允许传 `null`，才写 `Optional[str] = None`。

练习 2：

```python
import time

def chunk_text(text: str, size: int):
    for start in range(0, len(text), size):
        yield text[start : start + size]
        time.sleep(0.2)

for piece in chunk_text("这是一段用来演示分块输出的较长文本。", 4):
    print(piece, flush=True)
```

`flush=True` 的作用是「立刻把这一行推出去」，否则 Python 会先把输出攒在缓冲区里，等攒够了或程序结束才一次性打印，你就看不到「一块一块出现」的效果。

练习 3：

```python
from pydantic import BaseModel, Field, ValidationError

class EmailDraft(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    body: str = Field(max_length=5000)

try:
    EmailDraft(subject="周会", body="很" * 6000)
except ValidationError as exc:
    for err in exc.errors():
        print(err["loc"], err["msg"])
```

预期会看到 `('body',) String should have at most 5000 characters`。

</details>

## 6. 下一课预告（或结语）

六样东西凑齐了：类型标注让工具可被描述，`Pydantic` 让数据可被校验，装饰器让工具可被注册，生成器让输出可被流式消费，异步让等待可被重叠，虚拟环境让依赖可被隔离。
下一课是阶段 0 的实战：把前面三课串起来，从零搭一个**标准的个人 AI 练习工作区**——目录结构、`.gitignore`、`.env.example`、隔离环境、一个真正能跑的环境体检脚本，外加一份可复现的验收清单。
