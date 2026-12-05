# 阶段 4 实战：写一个本地待办与日程 MCP Server

> **本课耗时预估**：90~120 分钟 | **前置要求**：第 4.1 ~ 4.4 课 | **本课目标**：交付一个可被 MCP Inspector 与 OpenCode / Claude 实际调用的 stdio MCP Server，含 6 个工具、2 个资源、1 个提示词、Pydantic 校验与 11 条离线测试。

AI 能帮你写代码，却不知道你明天下午要去看牙医；你让它把「交房租」加到待办，它只能回一段文字，你还得自己复制到备忘录。
不是模型不聪明，是它**够不到你的本地数据**。

MCP 就是给模型接上「手」的协议。本课不从协议理论讲起，而是直接交付一个能用的 Server：读写本地 JSON、暴露 6 个工具、能在 Inspector 里点着调用、也能接进 OpenCode 与 Claude。

## 1. 本课学习目标

- [ ] 交付一个可运行的 stdio MCP Server：`task-schedule`
- [ ] 用 Pydantic 定义待办与日程模型，非法输入在入口被拦住
- [ ] 写出模型能读懂的 6 个工具：列表、新增、完成、日程、搜索
- [ ] 提供 2 个资源与 1 个提示词，理解三大原语的分工
- [ ] 用 11 条离线测试覆盖仓库逻辑与真实 stdio 往返
- [ ] 用 MCP Inspector 与 OpenCode / Claude 配置完成端到端验证
- [ ] 说清最小权限、数据目录边界与错误提示的设计取舍

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`MCP（Model Context Protocol，模型上下文协议）`**，指的是：让 AI 应用用统一方式连接外部工具与数据的开放协议。工具写一次，多个宿主都能用。
- **`Host（宿主）`**，指的是：你正在用的 AI 应用，例如 OpenCode、Claude Desktop。它负责发起连接、展示结果、决定权限。
- **`Client（客户端）`**，指的是：宿主内部负责与某个 Server 通信的组件。一个宿主可以同时连多个 Server。
- **`Server（服务端）`**，指的是：提供工具、资源、提示词的程序。本课交付的就是一个本地 stdio Server。
- **`JSON-RPC 2.0`**，指的是：MCP 的消息格式，用 `method`、`params`、`id` 描述一次请求与响应。它只规定消息长什么样，不规定业务。
- **`Tools（工具）`**，指的是：模型可以主动调用的动作，例如「新增待办」。有副作用，需要权限控制。
- **`Resources（资源）`**，指的是：模型可以读取的数据，例如「全部待办快照」。通常只读，用 URI 标识。
- **`Prompts（提示词）`**，指的是：服务端提供的可复用提示词模板，供用户主动选用，而不是模型自己调用。
- **`stdio（标准输入输出）`**，指的是：宿主启动 Server 子进程，通过 stdin/stdout 交换 JSON-RPC 消息。适合本地工具。
- **`Streamable HTTP`**，指的是：MCP 的远程传输方式，走 HTTP 与 SSE，支持多客户端与服务端部署。
- **`MCPServer（MCP 服务端类）`**，指的是：MCP Python SDK 2.x 提供的服务端封装；1.x 里叫 `FastMCP`，2.x 改名为 `MCPServer`。本课使用 2.x 的导入路径。

## 3. 架构：为什么这样拆

### 3.1 目录结构

```text
capstone-custom-mcp-server/
├── README.md
└── task-schedule-mcp/
    ├── server.py              # MCP 入口：6 工具 + 2 资源 + 1 提示词
    ├── store.py               # 数据层：Pydantic 模型 + JSON 读写
    ├── pyproject.toml
    ├── .gitignore
    ├── sample_data/
    │   ├── tasks.json         # 演示用种子数据
    │   └── events.json
    └── tests/
        ├── test_store.py      # 9 条数据层测试
        └── test_server.py     # 2 条真实 stdio 往返测试
```

**为什么把 `store.py` 与 `server.py` 分开**：数据校验、文件读写、ID 生成属于业务逻辑；工具描述、参数 schema、协议入口属于 MCP 层。分开之后，测试可以直接测业务，不必每次启动子进程。
**为什么测试里要真的走 stdio**：只测函数，无法发现「日志打到 stdout 把协议污染了」「工具没注册上」这类问题。真实往返测试是 MCP 项目的底线。

### 3.2 三个原语，各管一段

| 原语 | 谁发起 | 典型用途 | 本课例子 |
| :--- | :--- | :--- | :--- |
| Tools | 模型 | 有副作用的动作 | `add_task`、`complete_task` |
| Resources | 宿主（应用）决定读取 | 只读数据快照 | `task://all`、`schedule://today` |
| Prompts | 用户选用 | 可复用提示词模板 | `daily_plan` |

**为什么不能都用工具**：工具会被模型主动调用，适合「做事」；资源是只读数据，适合「看」；提示词由用户选择，适合「按某个模板开始」。混在一起，模型会在不该动手的时候动手。
**不这么做的后果**：把「读取全部待办」也做成工具，模型可能为了看一眼数据而触发一次有副作用的调用。

### 3.3 一次经典调用的生命周期（2025-11-25 及更早）

```text
Host 启动 Server 子进程
  → initialize（协商协议版本与能力）
  → tools/list（拿到 6 个工具的名称与 schema）
  → tools/call add_task {"title": "交房租"}
  → 返回结构化结果
  → 会话结束，关闭子进程
```

**为什么先 `initialize`**：双方要确认协议版本、支持的能力（工具/资源/提示词）与 Server 信息。跳过握手，后面的调用可能字段对不上。
**为什么工具 schema 很重要**：模型只能看到名称、描述与参数 schema。描述写得含糊，模型就传错参数；参数没有类型，模型就自由发挥。

### 3.4 数据边界：只碰 `data/`

`Store` 的所有路径都由 `data_dir` 拼出来：

```python
self.tasks_path = data_dir / "tasks.json"
self.events_path = data_dir / "events.json"
```

**为什么不让工具接收任意路径**：一旦暴露 `read_file(path)`，模型就可能读到 `~/.ssh`、项目密钥、系统配置。MCP 工具的权限比提示词硬得多，必须从设计上收窄。
**不这么做会引起什么错误**：一个「帮我整理待办」的工具，被提示词注入诱导去读 `~/.aws/credentials`，然后把内容写进待办标题。

### 3.5 数据模型：两个文件，四个约束

| 文件 | 模型 | 关键约束 |
| :--- | :--- | :--- |
| `tasks.json` | `Task` | title 1~120；priority 三选一；due 可空 |
| `events.json` | `Event` | date 为 ISO 日期；start/end 为 HH:MM；end > start |

**为什么不用数据库**：本项目的目标是演示 MCP 的「工具 + 校验 + 权限边界」，不是数据库选型。两个 JSON 文件足够，也方便你直接打开检查。
**为什么仍然用 Pydantic**：文件简单，不代表数据可以脏。模型校验让「写入前」和「读取时」都安全。

### 3.6 为什么本项目选 stdio

| 需求 | 结论 |
| :--- | :--- |
| 只在本机用 | stdio 足够 |
| 需要给同事共享 | 再改 HTTP |
| 不需要鉴权 | stdio 更简单 |
| 需要审计/限流 | HTTP + 网关 |

**为什么不在第一版就做 HTTP**：多一个网络入口，就多一套证书、鉴权、限流、部署与攻击面。先把工具与数据模型做对，再谈远程。
**什么时候必须改**：多人共用、集中审计、跨机器访问。那时再按第 4.4 课补安全措施。

### 3.7 一次 `add_task` 经过哪些层

```text
模型决定调用 add_task
  → MCP 客户端把参数序列化成 JSON-RPC
  → Server 的 @mcp.tool() 包装层校验参数
  → store.add_task 构造 Task 模型
  → 读取 tasks.json
  → 追加记录
  → 写临时文件并原子替换
  → 返回 Task 模型
  → SDK 序列化成结构化结果
```

**为什么每一层都要能单独测**：协议层出错（参数没到）与业务层出错（日期格式错）表现不同。分层测试能快速定位。
**不这么做的后果**：所有测试都走端到端，一条失败要翻五层日志。

### 3.8 为什么写入要用临时文件

```python
tmp = path.with_suffix(".tmp")
tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
tmp.replace(path)
```

**为什么直接 `write_text` 不够**：写到一半进程被杀，文件就变成半截 JSON，下一次读取直接解析失败。
**原子替换的好处**：要么旧文件完整，要么新文件完整，不会出现「半截数据」。这是本地工具也值得做的工程习惯。

### 3.9 并发写入：小工具也要想一步

两个客户端同时调用 `add_task`，可能都读到旧数组，各自追加，后写的覆盖先写的。

| 方案 | 复杂度 | 适合 |
| :--- | :--- | :--- |
| 单进程串行 | 低 | 本地单人 |
| 文件锁 | 中 | 多客户端 |
| SQLite 事务 | 中 | 结构化查询 |
| 远程服务 | 高 | 多人共享 |

**为什么本地工具也会并发**：Inspector、客户端、测试可能同时跑。一次覆盖，任务就悄悄丢了。

### 3.10 为什么第一版不做删除

删除是不可逆动作。模型可能因为一句「清理一下」就删掉整张任务表；而「完成」只改一个布尔值，可恢复。

| 动作 | 可逆 | 第一版 |
| :--- | :---: | :---: |
| 新增 | 可删 | ✅ |
| 完成 | 可改回 | ✅ |
| 删除 | 不可逆 | ❌ |

**为什么先做可逆动作**：把风险高的能力放到有确认、有审计、有备份之后，而不是第一版就开放。

## 4. 里程碑 1：先跑测试，再启动

### 4.1 准备环境

```bash
cd 04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

如果 `pip` 超时，先换镜像源；仍然失败再检查代理。`mcp` 需要 Python 3.10 及以上。

### 4.2 跑离线测试

```bash
python3 -m pytest -q
```

预期：

```text
...........                                                              [100%]
11 passed in 2.66s
```

11 条测试分两类：

- `test_store.py`：新增、完成、缺失 id 提示、非法时间、非零填充时间比较、日程过滤、搜索、持久化、空查询。
- `test_server.py`：真实启动子进程，走完 `initialize → tools/list → tools/call`，并检查资源与提示词已注册。

### 4.3 准备演示数据

```bash
mkdir -p data
cp sample_data/*.json data/
ls data
```

预期：

```text
events.json  tasks.json
```

### 4.4 验收点 1

- [ ] 11 条测试全部通过
- [ ] `data/` 下有 `tasks.json` 与 `events.json`
- [ ] 能说出 `store.py` 与 `server.py` 各自负责什么

### 4.5 测试失败时先看哪一层

| 失败现象 | 先看 |
| :--- | :--- |
| 导入错误 | `python3 server.py` 的 stderr |
| 断言字段不对 | `store.py` 的模型定义 |
| 协议往返超时 | 子进程是否启动、stdout 是否被污染 |
| 测试之间互相影响 | 是否用了固定路径而不是 `tmp_path` |

**为什么先分层**：业务测试失败和协议测试失败的修法完全不同。混在一起改，容易把好的部分改坏。

## 5. 里程碑 2：用 Inspector 点着调用

MCP Inspector 是官方独立调试器，能在浏览器里列出工具、填参数、看返回。它不依赖任何 AI 客户端，是验证 Server 是否可用的第一站。

### 5.1 启动 Inspector

```bash
npx -y @modelcontextprotocol/inspector python3 server.py
```

国内网络如果卡在 `npx` 下载，先配置 npm 镜像：

```bash
npm config set registry https://registry.npmmirror.com
```

仍然超时，就检查代理，或者先跳过 Inspector，用第 4.2 节的测试作为验证。

### 5.2 在界面里确认三件事

1. **Tools 列表**：应看到 6 个工具：`add_event`、`add_task`、`complete_task`、`list_events`、`list_tasks`、`search`。
2. **Resources 列表**：应看到 `task://all` 与 `schedule://today`。
3. **Prompts 列表**：应看到 `daily_plan`。

### 5.3 手动调用一次

在 Inspector 里选 `add_task`，填：

```json
{"title": "交房租", "due": "2026-12-05", "priority": "high"}
```

预期返回一个结构化对象，包含 `id`、`title`、`due`、`priority`、`done: false`。
再调用 `list_tasks`，应能看到刚新增的任务。

### 5.4 故意制造一次错误

调用 `complete_task`，把 `task_id` 填成 `not-exist`。

预期返回错误，内容包含：

```text
Error executing tool complete_task: 未找到任务 not-exist；先调用 list_tasks 查看可用 id
```

**为什么错误信息要写成「下一步怎么做」**：模型看到「not found」只会重试；看到「先调用 list_tasks」才知道该怎么修正。工具的错误信息是给模型看的操作指南。

### 5.5 验收点 2

- [ ] Inspector 能看到 6 工具、2 资源、1 提示词
- [ ] `add_task` 能成功写入并在 `list_tasks` 中看到
- [ ] 错误 id 返回带修复提示的错误

### 5.6 一次 Inspector 调用记录

```text
工具：add_task
参数：{"title": "交房租", "due": "2026-12-05", "priority": "high"}
返回：{"id": "a1b2c3d4", "title": "交房租", "due": "2026-12-05",
       "priority": "high", "done": false, "created_at": "..."}

工具：list_tasks
参数：{}
返回：逐条一个 JSON 对象（Inspector 会显示多个 content 块）
```

**为什么要记录 id**：后续 `complete_task` 要用真实 id；靠猜或复制错误 id，会得到「未找到任务」。
**为什么记录返回结构**：字段名一旦变化，客户端解析就会失败；记录能帮你发现兼容性问题。

### 5.7 Inspector 通过不代表客户端通过

| 差异 | Inspector | 真实客户端 |
| :--- | :--- | :--- |
| 解释器 | 你手动指定 | 配置里的 command |
| 工作目录 | 你启动的目录 | 客户端决定 |
| 权限 | 无额外限制 | 可能有确认/白名单 |
| 环境变量 | 继承终端 | 配置里显式传 |

**为什么要在客户端再验一次**：Inspector 是最宽松的环境；客户端可能用错解释器、读不到 `data/`、或限制写工具。

### 5.8 在 Inspector 里调用资源

切到 Resources 页，选 `task://all`，点读取。返回应是 JSON 数组，包含 `sample_data` 里的三条任务。

**为什么资源不显示「调用」按钮**：资源是读取，不是动作；界面用「Read」而不是「Call」。如果你把它做成工具，反而会多一次副作用入口。
**读不到时先看什么**：`data/tasks.json` 是否存在、路径是否正确、JSON 是否合法。

### 5.9 在 Inspector 里试一次提示词

切到 Prompts 页，选 `daily_plan`，`focus` 填「交房租」。生成的模板应包含：

- 今天日期
- 先 `list_tasks`、再 `list_events` 的步骤
- 「不要编造」的约束

**为什么提示词也要测**：模板里的日期、工具名、参数写错，模型会按错的指令执行。它不报错，只是结果不对；模板也要像代码一样验证。

## 6. 里程碑 3：逐段读懂 Server

### 6.1 工具定义：装饰器 + 类型 + docstring

```python
@mcp.tool()
def add_task(title: str, due: str | None = None, priority: Priority = Priority.medium) -> Task:
    """新增一条待办。title 必填；due 用 YYYY-MM-DD；priority 取 high/medium/low。"""
    return store.add_task(title=title, due=due, priority=priority)
```

三样东西共同决定模型能不能正确调用：

| 元素 | 作用 |
| :--- | :--- |
| `@mcp.tool()` | 把函数注册成工具，生成 schema |
| 类型标注 | 告诉模型参数类型与是否可选 |
| docstring | 工具描述，模型靠它判断「什么时候用、怎么填」 |

**为什么 `due` 用 `str | None` 而不是 `date`**：MCP 的参数 schema 对字符串日期更友好，模型传 `2026-12-05` 比构造日期对象自然；真正的校验交给 `store.add_task` 里的 `date.fromisoformat`。
**不这么做的后果**：参数类型太复杂，模型传参失败率上升；没有 docstring，模型只能靠函数名猜。

### 6.2 数据层：Pydantic 把错误挡在入口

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

**为什么用模型而不是一串 if**：字段缺失、类型错误、时间格式、结束早于开始，全部由模型声明式表达；错误信息带字段路径，模型能读懂。
**不这么做的后果**：脏数据写进 JSON，下一次读取时整个列表解析失败。

### 6.3 资源与提示词：只读与模板

```python
@mcp.resource("task://all")
def all_tasks() -> str:
    """全部待办（含已完成）的 JSON 快照。"""
    rows = [item.model_dump(mode="json") for item in store.list_tasks(include_done=True)]
    return json.dumps(rows, ensure_ascii=False, indent=2)
```

资源用 URI 标识，返回文本；提示词返回一段可复用的指令。两者都不应该产生副作用。

### 6.4 验收点 3

- [ ] 能指出 `add_task` 的 schema 由哪三部分组成
- [ ] 能解释为什么 `due` 用字符串而不是 `date`
- [ ] 能说出资源与工具的区别

### 6.5 六个工具逐个看

| 工具 | 参数 | 副作用 | 失败提示 |
| :--- | :--- | :---: | :--- |
| `list_tasks` | `include_done` | 无 | 数据文件损坏时提示文件名与行号 |
| `add_task` | `title`、`due`、`priority` | 写 | 参数非法时给格式示例 |
| `complete_task` | `task_id` | 写 | 未找到时提示先 `list_tasks` |
| `list_events` | `on_date` | 无 | 日期格式错误时提示 YYYY-MM-DD |
| `add_event` | `title`、`on_date`、`start`、`end` | 写 | 结束早于开始时说明 |
| `search` | `query` | 无 | 空查询时提示不能为空 |

**为什么每个工具都要写失败提示**：模型遇到错误会重试；提示写得像「操作指南」，它才能自我修正。
**为什么读工具也列出来**：读工具没有副作用，但仍要说明参数与返回结构，否则模型不知道该传什么。

### 6.6 把 Pydantic 错误变成模型能读的提示

```python
from mcp.server.mcpserver.exceptions import ToolError

try:
    task = Task(...)
except ValidationError as exc:
    first = exc.errors()[0]
    raise ToolError(f"参数不合法：{first['loc']} {first['msg']}；due 用 YYYY-MM-DD") from exc
```

**为什么要包一层**：Pydantic 原始错误是给开发者看的；`ToolError` 的内容才会原样传给模型。补上「怎么改」，模型才能重试成功。普通 `ValueError` 会被 SDK 脱敏成通用错误。
**不这么做的后果**：模型看到一长串英文校验信息，不知道是日期格式错了还是字段名错了。

### 6.7 资源与工具的选择再确认

| 需求 | 用哪个 | 原因 |
| :--- | :--- | :--- |
| 查看全部任务快照 | Resource `task://all` | 只读、可缓存 |
| 新增任务 | Tool `add_task` | 有副作用 |
| 搜索任务 | Tool `search` | 需要参数与逻辑 |
| 生成今日计划 | Prompt `daily_plan` | 用户主动选用 |

**为什么搜索不做成 Resource**：搜索需要参数（关键词），资源 URI 不适合承载复杂查询；工具更适合。

### 6.8 工具描述的正反例

❌ 菜鸟写法：

```python
@mcp.tool()
def task(data: dict) -> dict:
    """处理任务。"""
    return {"ok": True}
```

✅ 老手写法：

```python
@mcp.tool()
def add_task(title: str, due: str | None = None, priority: Priority = Priority.medium) -> Task:
    """新增一条待办。title 必填；due 用 YYYY-MM-DD；priority 取 high/medium/low。"""
    return store.add_task(title=title, due=due, priority=priority)
```

**为什么差别这么大**：前者参数是 `dict`，模型不知道填什么；后者每个字段都有类型与说明，模型能一次填对。

## 7. 里程碑 4：接进 OpenCode 与 Claude

### 7.1 OpenCode 配置

在项目根目录的 `opencode.json` 中加：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "task-schedule": {
        "type": "local",
        "command": ["/绝对路径/.venv/bin/python", "/绝对路径/task-schedule-mcp/server.py"]
      }
    }
  }
}
```

把 `/绝对路径/` 换成真实路径；`command` 必须是数组，第一项是可执行文件。

### 7.2 Claude Desktop 配置

在 `claude_desktop_config.json` 中加：

```json
{
  "mcpServers": {
    "task-schedule": {
      "command": "/绝对路径/.venv/bin/python",
      "args": ["/绝对路径/task-schedule-mcp/server.py"],
      "env": {"TASK_DATA_DIR": "/绝对路径/task-schedule-mcp/data"}
    }
  }
}
```

### 7.3 验证是否真的连上

新开一个会话，问：

```text
帮我看看这周还有哪些待办，顺便把「交房租」标成完成。
```

合格表现：

1. 先调用 `list_tasks`，拿到真实 id。
2. 再调用 `complete_task`，而不是猜 id。
3. 返回结果时引用真实标题，不编造。

如果工具列表里没有 `task-schedule`：检查命令路径、Python 解释器、`data/` 权限，以及客户端日志。

### 7.4 验收点 4

- [ ] 客户端工具列表出现 6 个工具
- [ ] 模型先列表再完成，不猜 id
- [ ] 数据写入 `data/tasks.json`，重启后仍在

### 7.5 客户端里怎么判断「它真的用了工具」

| 信号 | 说明 |
| :--- | :--- |
| 出现工具调用卡片 | 客户端展示了 `list_tasks` / `complete_task` |
| 返回里有真实 id | 不是模型编的 |
| 文件真的变了 | `data/tasks.json` 里 `done: true` |
| 重启后仍在 | 不是只在内存里 |

**为什么看文件**：界面上的「已完成」可能只是模型说的话；文件变化才是事实。

## 8. 里程碑 5：安全边界与最小权限

| 风险 | 本项目的处理 |
| :--- | :--- |
| 读到项目外的文件 | 工具不接收路径，只操作 `data/` |
| 模型猜 id | 错误信息提示先 `list_tasks` |
| 脏数据写坏文件 | Pydantic 校验 + 临时文件原子替换 |
| 密钥泄露 | 不需要任何 API Key；不联网 |
| 误删数据 | 没有删除工具；完成只改 `done` |

**为什么不做 `delete_task`**：删除是不可逆动作，收益低、风险高。需要清理时，让人手动改 JSON，或者单独做一个带人工确认的工具。
**为什么不做 `read_file(path)`**：一旦开放任意路径，前面所有边界都失效。MCP 工具的权限要按「最小可用」设计，而不是「先开放再限制」。

### 8.1 权限矩阵

| 能力 | 本 Server | 原因 |
| :--- | :---: | :--- |
| 读 `data/` | ✅ | 业务需要 |
| 写 `data/` | ✅ | 新增/完成需要 |
| 读项目其他文件 | ❌ | 最小权限 |
| 删除文件 | ❌ | 不可逆，收益低 |
| 联网 | ❌ | 本地工具，无必要 |
| 执行 shell | ❌ | 高风险 |

**为什么把「不做什么」也列出来**：权限设计不只是「允许什么」，更是「明确拒绝什么」。评审时，拒绝项比允许项更重要。

### 8.2 换数据目录时要注意什么

1. 新目录必须存在且可写。
2. 旧数据先复制，再切换 `TASK_DATA_DIR`。
3. 切换后先跑 `list_tasks`，确认条数一致。
4. 不要在两个目录之间来回切，容易写串。

**为什么强调「先复制再切换」**：直接改配置指向空目录，工具会「正常工作但读不到数据」，看起来像模型失忆。

### 8.3 交付前检查表

- [ ] `data/` 在 `.gitignore` 中，示例数据放 `sample_data/`。
- [ ] 工具不接收任意路径/URL。
- [ ] 写操作有校验与错误提示。
- [ ] 日志只写 stderr，stdout 只有协议消息。
- [ ] `TASK_DATA_DIR` 可配置，默认值明确。
- [ ] 11 条测试在干净环境可跑。
- [ ] README 写清安装、Inspector、客户端配置。
- [ ] 没有真实密钥、个人信息、内部地址。

**为什么把 `.gitignore` 写进检查表**：`data/` 是运行产物，提交后每次测试都会产生 diff；更糟的是，真实待办里可能有私人信息。

### 8.4 备份与恢复

`tasks.json` 与 `events.json` 就是全部数据。备份只需要复制 `data/`；恢复时先停 Server，再覆盖文件，最后用 `list_tasks` 校验条数。

**为什么恢复前要停 Server**：`store.py` 每次操作都重新读文件、没有内存缓存，要防的不是「旧数据被缓存写回」，而是恢复窗口里的在途写入——一次已经读走旧数据的调用，落盘时会把刚恢复好的文件再次覆盖。先停、再换、再验，顺序不能反。数据备份要定期验证。

## 9. 常见报错排查

### 报错 1：Inspector 连上但工具列表为空

**原因**：`server.py` 在导入时抛异常，进程退出；或者工具装饰器写在了 `if __name__ == "__main__"` 里面。
**定位**：直接运行 `python3 server.py`，看 stderr；工具必须定义在模块顶层。
**修复**：把 `@mcp.tool()` 函数移到模块级；确保 `mcp.run()` 只在入口调用。

### 报错 2：客户端报 `Unexpected token` 或 JSON 解析失败

**原因**：Server 把日志/`print` 打到了 stdout，污染了 JSON-RPC 通道。
**修复**：所有调试输出改到 `sys.stderr`；stdio Server 的 stdout 只能输出协议消息。

### 报错 3：`ModuleNotFoundError: No module named 'mcp'`

**原因**：客户端用的 Python 和你安装依赖的 Python 不是同一个。
**修复**：配置里写虚拟环境解释器的绝对路径，例如 `.venv/bin/python`；先用同一条命令手动启动 Server 验证。

### 报错 4：写入成功但重启后数据没了

**原因**：`TASK_DATA_DIR` 指向了临时目录，或者客户端每次启动都换工作目录。
**修复**：在配置里显式设置 `TASK_DATA_DIR` 为绝对路径；检查 `data/tasks.json` 是否真的存在。

### 报错 5：数据文件被写成空数组

**原因**：两个进程同时写同一个 JSON，后写的覆盖了先写的；或者写入过程中被中断。
**修复**：写入用临时文件 + `replace` 原子替换；并发场景加文件锁；每次写入前重新读取。

### 报错 6：工具调用成功但数据没变

**原因**：`TASK_DATA_DIR` 指向了另一个目录；或者客户端启动的是另一份代码。
**定位**：在工具返回里打印数据文件绝对路径（不要打印内容），对比客户端配置。
**修复**：统一 `TASK_DATA_DIR`；确认客户端 `command` 指向当前 `server.py`。

### 报错 7：`Permission denied` 写数据

**原因**：`data/` 属于另一个用户，或客户端以只读方式挂载。
**修复**：把 `data/` 放在当前用户可写目录；不要用 `sudo` 启动客户端；容器里检查挂载权限。

### 报错 8：`JSONDecodeError` 读数据

**原因**：文件被手工改坏，或写入中断留下半截 JSON。
**修复**：先备份文件，用 `python3 -m json.tool data/tasks.json` 检查；修复后用原子写入，避免再次发生。

## 10. 本课自检清单与小练习

**练习 1**：新增 `delete_task(task_id, confirm: bool)` 工具，要求 `confirm=False` 时只返回将要删除的内容，不真正删除。补两条测试。

**练习 2**：新增 `weekly_summary(start_date)` 工具，统计一周内完成的待办与日程数量，返回结构化对象。

**练习 3**：把 `task://all` 改成按优先级过滤的资源模板 `task://priority/{level}`，并说明资源模板与固定 URI 的区别。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1 的关键设计：

```python
@mcp.tool()
def delete_task(task_id: str, confirm: bool = False) -> dict:
    """删除待办。confirm=False 时只预览，不删除；confirm=True 才真正删除。"""
    task = store.get_task(task_id)
    if not confirm:
        return {"preview": task.model_dump(mode="json"), "deleted": False}
    store.delete_task(task_id)
    return {"deleted": True, "id": task_id}
```

测试要覆盖：预览不改变文件、确认后文件少一条、id 不存在时报错并提示 `list_tasks`。

练习 2 的返回结构建议：

```json
{"start": "2026-12-01", "done_tasks": 3, "events": 5}
```

统计逻辑放 `store.py`，工具只做参数转换与调用。

</details>

**练习 4**：给 `search` 增加 `limit` 参数，限制返回条数，并补一条测试。

**练习 5**：把 `Task` 的 `priority` 改成 `Literal["high","medium","low"]`，比较它与 `Enum` 在 MCP schema 里的差异。

**练习 6**：把 `store.py` 的 JSON 存储换成 SQLite，保持工具接口不变，并说明迁移时哪些测试需要改。

**练习 7**：给 Server 增加一个 `health` 工具，返回数据目录、任务数、日程数与版本号，用于接入后的快速自检。

## 11. 结语：你已经有了一双「受控的手」

这个 Server 只有两百多行，但它把四件事做完整了：

1. **协议入口**：工具、资源、提示词都注册正确，Inspector 与客户端能看到。
2. **数据校验**：Pydantic 在入口拦住脏数据，错误信息带修复提示。
3. **权限边界**：只碰 `data/`，没有任意路径、没有删除、没有联网。
4. **可验证**：11 条测试里有一条真的走完 stdio 往返。

下一阶段，我们把这些「手」编进流程：什么时候该串行、什么时候该并行、什么时候必须让人确认。那时你会用到本阶段的工具，也会第一次感受到「工具多了之后，编排比工具本身更难」。
