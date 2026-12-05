# 第 4.1 课：MCP 为什么存在——从 N×M 连接难题到三大原语

> **本课耗时预估**：25 分钟 | **前置要求**：阶段 0~3 完成 | **本课目标**：画清 Host / Client / Server 的关系，说清 Tools / Resources / Prompts 的分工，并能读懂一条 JSON-RPC 消息。

你想让 AI 读你的笔记，于是写了一个脚本；想让它查数据库，又写一个；想让它发消息，再写一个。
每换一个 AI 客户端，这些脚本都要重新适配一遍。三个工具、四个客户端，就是十二份粘合代码；工具越多，维护越像无底洞。

MCP 解决的就是这件事：把「工具怎么被 AI 调用」抽成一套标准协议。工具只写一次，任何支持 MCP 的宿主都能接。

## 1. 本课学习目标

- [ ] 能用 N×M 问题解释 MCP 的价值，而不是只背定义
- [ ] 能画出 Host、Client、Server 三方关系，并说清各自职责
- [ ] 能区分 Tools、Resources、Prompts 三个原语，知道什么该做成什么
- [ ] 能读懂 `initialize` / `tools/list` / `tools/call` 的消息结构
- [ ] 能说出 stdio 与 Streamable HTTP 的适用场景
- [ ] 能区分 MCP 与 Skill、普通 API 的边界

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`MCP（Model Context Protocol，模型上下文协议）`**，指的是：一套让 AI 应用统一连接外部工具与数据的开放协议。你可以把它理解成「AI 工具界的 USB-C」。
- **`Host（宿主）`**，指的是：你正在用的 AI 应用，例如 OpenCode、Claude Desktop、Cursor。它负责发起连接、展示结果、决定权限。
- **`Client（客户端）`**，指的是：宿主内部负责与某个 Server 通信的组件。一个宿主可以同时连多个 Server，每个连接一个 Client。
- **`Server（服务端）`**，指的是：提供工具、资源、提示词的程序。它可以是本地子进程，也可以是远程 HTTP 服务。
- **`JSON-RPC 2.0`**，指的是：MCP 的消息格式，用 `jsonrpc`、`method`、`params`、`id` 描述请求与响应。它只规定消息形状，不规定业务。
- **`Tools（工具）`**，指的是：模型可以主动调用的动作，例如「新增待办」「发送邮件」。有副作用，需要权限控制。
- **`Resources（资源）`**，指的是：模型或宿主可以读取的数据，例如「全部待办快照」「数据库表结构」。通常只读，用 URI 标识。
- **`Prompts（提示词）`**，指的是：服务端提供的可复用提示词模板，供用户主动选用，而不是模型自己调用。
- **`stdio（Standard Input/Output，标准输入输出）`**，指的是：宿主启动 Server 子进程，双方通过 stdin/stdout 传 JSON-RPC 消息。适合本地工具。
- **`Streamable HTTP`**，指的是：MCP 的远程传输方式，走 HTTP 与 SSE，支持多客户端与服务端部署。
- **`Capability Negotiation（能力协商）`**，指的是：握手时双方声明「支持哪些能力」，避免调用对方没实现的功能。
- **`SSE（Server-Sent Events，服务器推送事件）`**，指的是：一条 HTTP 长连接上持续下发事件的协议；Streamable HTTP 的流式响应基于它。
- **`Bearer Token（持有者令牌）`**，指的是：放在 `Authorization: Bearer <token>` 头里的凭证，远程 MCP 最常见的鉴权方式。
- **`OAuth 2.1（开放授权协议）`**，指的是：让第三方在拿不到密码的前提下获得有限权限的授权框架，适合接入第三方服务。
- **`SSRF（Server-Side Request Forgery，服务端请求伪造）`**，指的是：诱导服务端访问内网或元数据地址；「抓取 URL」类工具最容易中招。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 N×M 问题：为什么每接一个工具都要重写

假设有 3 个 AI 客户端（A、B、C）和 4 个工具（笔记、数据库、日历、邮件）：

```text
不用协议：3 × 4 = 12 份适配代码
用 MCP：  3 份客户端适配 + 4 份 Server = 7 份，且工具可复用
```

**为什么省下来的不只是代码量**：没有协议时，每个客户端对「工具描述长什么样、参数怎么传、错误怎么返回」都有自己的约定。你修一个工具的 bug，要改 12 个地方。
**好处在哪里**：Server 只实现一次，客户端只实现一次协议；新增工具不需要改客户端，新增客户端也不需要改工具。
**不这么做会引起什么错误**：工具越多，适配代码越像复制粘贴的沼泽；最后没人敢改，因为不知道哪份是「最新版」。

### 3.2 三方关系：Host、Client、Server

```text
┌──────────── Host（OpenCode / Claude Desktop）────────────┐
│  ┌──────── Client A ────────┐   ┌──────── Client B ────────┐ │
│  │  与 Server A 的 JSON-RPC  │   │  与 Server B 的 JSON-RPC  │ │
│  └───────────┬──────────────┘   └───────────┬──────────────┘ │
└──────────────┼──────────────────────────────┼────────────────┘
               │                              │
        ┌──────▼──────┐                ┌──────▼──────┐
        │ Server A    │                │ Server B    │
        │ 本地 stdio  │                │ 远程 HTTP   │
        └─────────────┘                └─────────────┘
```

| 角色 | 负责什么 | 不负责什么 |
| :--- | :--- | :--- |
| Host | 展示对话、决定要不要调用、管理权限 | 不直接实现工具 |
| Client | 维持连接、收发 JSON-RPC、处理超时 | 不决定业务 |
| Server | 暴露工具/资源/提示词、执行业务 | 不决定何时调用 |

**为什么要把 Client 单独拿出来**：一个宿主可能同时连本地文件 Server、远程数据库 Server、公司内部 API Server。每个连接有独立的生命周期、超时与错误处理，混在 Host 里会失控。
**不这么做的后果**：一个 Server 卡住，整个宿主界面无响应；一个 Server 崩溃，所有工具都不可用。

### 3.3 三大原语：工具做事、资源看数、提示词开场

| 原语 | 谁发起 | 有副作用 | 典型例子 | 本教程的对应 |
| :--- | :--- | :---: | :--- | :--- |
| Tools | 模型 | 可能有 | 新增待办、发送邮件 | 阶段 4 实战 |
| Resources | 宿主（应用）决定读取 | 无 | 文件内容、表结构 | `task://all` |
| Prompts | 用户选用 | 无 | 「今日计划」模板 | `daily_plan` |

**为什么不能都用 Tools**：工具会被模型主动调用。把「读取全部数据」做成工具，模型可能为了看一眼就触发一次调用；做成资源，读取是显式的、可控的。
**为什么 Prompts 不是给模型自动调的**：提示词模板是「用户想起草某类任务」时选用的，属于用户意图，不是模型意图。混进工具，模型会自己给自己下任务。

### 3.4 一次握手：消息长什么样

MCP 消息基于 JSON-RPC 2.0。下面用 SDK 2.3.0 实际协商的 `2025-11-25` 做示例；更新的 2026-07-28 规范把版本放进请求 `_meta`、用 `server/discover` 取代握手，本文仍以经典的 `initialize` 生命周期讲解，实际项目以客户端协商结果为准。

```json
{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "demo-client", "version": "0.1.0"}}}
```

按规范，`params` 里的 `capabilities` 与 `clientInfo` 也是必填：`capabilities` 示例先给空对象，正式客户端会在这里声明自己支持的功能（如 roots、sampling）；`clientInfo` 标识客户端的名称与版本。

响应：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2025-11-25",
    "capabilities": {"tools": {"listChanged": false}},
    "serverInfo": {"name": "mini-server", "version": "0.1.0"}
  }
}
```

三个字段要记住：

- `id`：请求与响应的配对标识。并发调用时，靠它把结果对回请求。
- `method`：调什么，例如 `tools/list`、`tools/call`。
- `result` / `error`：二选一。协议错误用 `error`，业务失败通常放在 `result.isError` 里。

**为什么 `id` 不能省**：stdio 是一条双向流，多个请求可以同时在途。没有 `id`，你无法知道「这个结果对应哪个请求」。
**不这么做的错误**：并发调用两个工具，结果错配，模型把 A 的结果当成 B 的，排查时还以为工具返回了脏数据。

### 3.5 两种传输：本地用 stdio，远程用 Streamable HTTP

| 维度 | stdio | Streamable HTTP |
| :--- | :--- | :--- |
| 连接方式 | 宿主启动子进程 | HTTP 请求 + SSE |
| 适合 | 本地文件、本地数据库 | 远程服务、多客户端 |
| 鉴权 | 进程权限 | Bearer / OAuth / 网关 |
| 部署 | 跟宿主同机 | 独立服务 |
| 调试 | MCP Inspector（官方独立调试器）直接启动 | curl / Inspector 连 URL |

**为什么本地工具优先 stdio**：不需要开端口、不需要鉴权、进程生命周期跟着宿主走，简单且安全。
**为什么不建议把本地文件 Server 暴露成公网 HTTP**：一旦有网络入口，就要处理鉴权、限流、路径穿越、SSRF。没有明确需求时，不要给自己增加攻击面。

### 3.6 MCP、Skill、普通 API：别混用

| 你手里的东西 | 该用什么 | 原因 |
| :--- | :--- | :--- |
| 一类任务的操作步骤 | Skill | 告诉模型「怎么做」 |
| 访问本地文件/数据库 | MCP Server | 给模型「一双手」 |
| 公司内部 REST API | 先包一层 MCP Server | 统一鉴权与 schema |
| 一次性的脚本 | 直接命令行 | 不需要协议 |

**为什么不能拿 Skill 代替 MCP**：Skill 是说明文档，不能建立连接、不能鉴权、不能执行。它可以告诉模型「调用哪个 MCP 工具」，但自己不提供工具。
**为什么不能拿 MCP 代替 Skill**：MCP 提供能力，不提供流程。工具多了之后，「先查再改、失败重试、何时停」仍然需要 Skill 或工作流来编排。

### 3.7 MCP 与 Function Calling 不是一回事

| 维度 | Function Calling | MCP |
| :--- | :--- | :--- |
| 是什么 | 模型 API 的一种输出能力 | 一套工具发现与调用的协议 |
| 谁定义工具 | 每次请求里临时传 | Server 统一暴露，客户端发现 |
| 复用范围 | 单次调用、单个应用 | 多客户端、多工具 |
| 传参格式 | 由模型厂商定义 | JSON-RPC + JSON Schema |
| 解决什么 | 模型如何表达「我要调工具」 | 工具如何被找到、连接、鉴权 |

❌ 错误理解：

```text
MCP 就是 Function Calling 的另一种写法，学会一个就够了。
```

✅ 正确理解：

```text
Function Calling 负责「模型怎么说出要调什么」；
MCP 负责「工具在哪里、怎么连、怎么描述、怎么鉴权」。
两者可以叠加：宿主把 MCP 工具转成模型支持的 tool schema，模型再用 Function Calling 表达调用意图。
```

**为什么容易混**：在客户端里，你看到的是「模型调用了工具」，中间的协议层被隐藏了。但一旦你要自己写 Server、配远程鉴权，两者就分得很清楚。
**不区分会怎样**：你以为写好一个 JSON schema 就够了，结果没有 Server、没有连接、没有权限控制，工具根本到不了模型手里。

### 3.8 生命周期：不止一次请求

一次经典的 MCP 会话（2025-11-25 及更早的握手模型）通常包含：

| 阶段 | 消息 | 作用 |
| :--- | :--- | :--- |
| 握手 | `initialize` | 协商版本与能力 |
| 确认 | `notifications/initialized` | 通知服务端「握手完成」，无 `id` |
| 发现 | `tools/list` / `resources/list` / `prompts/list` | 拿到可用能力 |
| 调用 | `tools/call` / `resources/read` | 执行具体动作 |
| 通知 | `notifications/...` | 进度、日志、列表变更 |
| 结束 | 关闭连接 / 子进程 | 释放资源 |

**为什么 `notifications/initialized` 没有 `id`**：通知不需要响应，带上 `id` 反而会让客户端等一个永远不会来的结果。
**为什么列表变更要通知**：Server 可能在运行中新增工具；通知客户端刷新，避免模型一直看到旧列表。

### 3.9 失败也分两层：协议错误与业务错误

| 层级 | 长什么样 | 谁该处理 |
| :--- | :--- | :--- |
| 协议错误 | 顶层 `error`，带 `code` 与 `message` | 客户端/开发者 |
| 业务错误 | `result.isError: true`，内容里写原因 | 模型/用户 |

```json
{"jsonrpc": "2.0", "id": 7, "error": {"code": -32601, "message": "未知方法"}}
```

```json
{"jsonrpc": "2.0", "id": 8, "result": {"content": [{"type": "text", "text": "任务不存在，请先调用 list_tasks"}], "isError": true}}
```

**为什么要分开**：协议错误说明「你调错了接口」，模型重试也没用；业务错误说明「参数或状态不对」，模型可以按提示修正。混在一起，模型会反复重试一个不可能成功的请求。

### 3.10 什么时候不该用 MCP

- 只是一次性脚本：直接命令行更快。
- 工具只服务一个客户端、没有复用需求：本地函数就够。
- 需要复杂事务与强一致：MCP 不是数据库事务协议，业务层要自己保证。
- 数据高度敏感、无法做权限隔离：先把权限设计好，再谈接入。

**为什么要把「不该用」写清楚**：MCP 会增加连接、协议、鉴权、调试成本。为了一个只用一次的脚本上 MCP，是把简单问题复杂化。

### 3.11 一页速查：遇到新场景怎么判断

| 问题 | 答案 |
| :--- | :--- |
| 只是给模型一段说明？ | 用提示词或 Skill，不必上 MCP |
| 要让模型读写本地文件？ | 本地 MCP Server + stdio |
| 多个客户端要共用？ | 远程 MCP + Streamable HTTP |
| 只需要只读数据？ | 优先 Resource，而不是 Tool |
| 需要用户主动选模板？ | Prompt |
| 工具会改数据？ | Tool + 权限校验 + 人工确认 |

**为什么这张表有用**：它把「协议选择」变成四个问题，避免一上来就写 Server。很多需求其实只需要一份 Skill 或一个只读 Resource，根本不需要工具调用。

**一个常见误区**：把所有能力都做成 Tool，觉得「反正模型都能调」。结果是模型为了读一眼数据也触发一次工具调用，日志里全是无意义的读操作，权限也很难收窄。先把「只读」拆成 Resource，再把「会改」留给 Tool，边界会清楚很多。

### 3.12 三个常见误解

| 误解 | 实际情况 |
| :--- | :--- |
| 「MCP 是模型的一部分」 | 它是应用层协议，模型本身不实现 |
| 「装了 MCP 就有工具」 | 还要配置 Server、启动进程、授予权限 |
| 「工具越多越强」 | 工具越多，选择成本与攻击面越大 |

**为什么要先破这三个误解**：它们会让人把「协议」「客户端配置」「工具设计」混为一谈。出了问题，也不知道该查哪一层。

### 3.13 选型口诀

**能写进提示词的不上 Skill，能写进 Skill 的不上 MCP，能本地的不上远程，能只读的不给写。**

**为什么按这个顺序**：越往后，工程成本与安全风险越高。先用最低成本的手段解决问题，确实不够时再升级；升级前先算清维护与安全成本。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 写一个四十多行的「迷你 MCP」感受协议

本课不装 SDK，先用标准库实现三条方法，四十多行就能看清消息形状。

新建 `mini_rpc.py`：

```python
import json
import sys

TOOLS = [
    {
        "name": "add_task",
        "description": "新增一条待办",
        "inputSchema": {
            "type": "object",
            "properties": {"title": {"type": "string"}},
            "required": ["title"],
        },
    }
]


def handle(request: dict) -> dict:
    method = request.get("method")
    req_id = request.get("id")

    if method == "initialize":
        result = {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "mini-server", "version": "0.1.0"},
        }
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = request.get("params", {})
        if params.get("name") != "add_task":
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "未知工具"}}
        title = params.get("arguments", {}).get("title", "")
        result = {"content": [{"type": "text", "text": f"已新增：{title}"}], "isError": False}
    else:
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "未知方法"}}

    return {"jsonrpc": "2.0", "id": req_id, "result": result}


for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    print(json.dumps(handle(json.loads(line)), ensure_ascii=False))
```

运行三条请求：

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"add_task","arguments":{"title":"交房租"}}}' \
  | python3 mini_rpc.py
```

预期输出（每行一条）：

```text
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-11-25", "capabilities": {"tools": {"listChanged": false}}, "serverInfo": {"name": "mini-server", "version": "0.1.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "add_task", "description": "新增一条待办", "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]}}]}}
{"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "已新增：交房租"}], "isError": false}}
```

### 4.2 观察三件事

1. **握手先声明能力**：`capabilities.tools` 告诉宿主「我有工具」。
2. **工具列表带 schema**：模型靠 `description` 与 `inputSchema` 决定怎么调用。
3. **调用结果在 `result.content`**：文本内容放在数组里，允许返回多段；业务失败用 `isError`，协议错误用顶层 `error`。

### 4.3 常见报错排查

#### 报错 1：客户端连上但看不到工具

**原因**：`initialize` 的 `capabilities` 没声明 `tools`，或者 `tools/list` 返回了空数组。
**定位**：用 `printf` 手动发一条 `tools/list`，看 `result.tools` 是否为空。
**修复**：声明 `capabilities.tools`；确保工具注册发生在模块加载时，而不是某个条件分支里。

#### 报错 2：响应对不上请求

**原因**：响应里的 `id` 与请求不一致，或者并发时复用了同一个 `id`。
**修复**：每个请求分配唯一 `id`；响应原样带回；不要用时间戳当唯一 id。

#### 报错 3：`JSONDecodeError`

**原因**：把日志、`print` 调试信息打进了 stdout，和 JSON 混在一起。
**修复**：stdio 模式下 stdout 只输出协议消息，日志走 stderr。

## 5. 本课自检清单与小练习

**练习 1**：给 `mini_rpc.py` 增加 `tools/call` 的第二个工具 `list_tasks`，返回一个固定数组，并用 `printf` 验证。

**练习 2**：故意把某条响应的 `id` 改错，观察如果客户端按 `id` 配对会发生什么；用一句话说明后果。

**练习 3**：判断下面三件事该做成 Tool、Resource 还是 Prompt：① 读取今天的日程；② 新增一条待办；③ 生成「今日计划」的提示词模板。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 3：

1. **Resource**：只读数据，URI 可用 `schedule://today`。
2. **Tool**：有副作用，需要参数校验与权限。
3. **Prompt**：用户主动选用的模板，不该由模型自动触发。

判断口诀：**会改数据 → Tool；只读数据 → Resource；给人起稿 → Prompt。**

</details>

## 6. 下一课预告（或结语）

协议形状看懂了，接下来是「怎么用」：怎么在 OpenCode 与 Claude 里配置一个现成 Server，怎么确认它真的连上，以及为什么不能一次挂 30 个工具。
