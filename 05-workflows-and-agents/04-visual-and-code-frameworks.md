# 第 5.4 课：从可视化画布到代码框架——同一张图，两种画法

> **本课耗时预估**：30 分钟 | **前置要求**：第 5.3 课 | **本课目标**：能把画布上的节点、连线、条件分支，翻译成代码里的 Agent、工具与交接，并判断什么时候该用画布、什么时候必须写代码。

你在一个可视化工具里拖了五个节点：开始 → 分类 → 查订单 → 写回复 → 结束。演示很顺，老板当场拍板。
两周后需求变了：退款金额超过 500 元要走主管审批，海外订单要换一套话术，失败要重试两次。
你发现画布上的连线越拉越乱，条件节点套了三层，版本对比只能靠截图；想把这段逻辑复用到另一个项目，导出的 JSON 没人看得懂。

画布不是「低配代码」，代码也不是「高级画布」。它们描述的是同一件事——**一张有节点、有边、有状态的数据流图**。
本课先讲画布的节点语义，再讲它如何落到 OpenAI Agents SDK 与 Google Agent Development Kit（ADK，智能体开发工具包）的代码结构，最后写一个约 90 行的迷你图执行器，让你亲手跑一遍「节点 + 边 + 条件」。

## 1. 本课学习目标

- [ ] 能说清画布里的节点、边、状态、条件分支分别对应代码里的什么
- [ ] 能写出 `Agent`、`@function_tool`、`Handoff` 的最小示例
- [ ] 能对比 OpenAI Agents SDK 与 Google ADK 的概念差异
- [ ] 能判断一个需求该用画布、代码，还是两者结合
- [ ] 能实现一个带条件路由与最大步数的迷你图执行器
- [ ] 能识别画布迁移到代码时最容易丢的三样东西

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Agent Builder（智能体构建器）`**，指的是：用可视化画布拖节点、连线来搭建 Agent 流程的产品形态。OpenAI、Dify、n8n、扣子等都有类似能力，具体节点名以各自当前文档为准。
- **`Node（节点）`**，指的是：画布上的一个处理单元，例如「调用模型」「调用工具」「条件判断」「人工确认」。节点是流程的最小积木。
- **`Edge（边）`**，指的是：节点之间的连线，决定执行顺序与数据流向。带条件的边就是分支。
- **`State（状态）`**，指的是：在节点之间传递的数据包。上一个节点写入，下一个节点读取；状态设计得好，节点才能独立替换。
- **`Declarative（声明式）`**，指的是：描述「要什么」，由框架决定「怎么做」。画布配置、YAML 工作流都属于这一类。
- **`Imperative（命令式）`**，指的是：逐步写清「怎么做」。Python 代码编排属于这一类，控制力更强。
- **`Orchestration Framework（编排框架）`**，指的是：提供 Agent、工具、交接、会话、追踪等抽象的开发库。OpenAI Agents SDK 与 Google ADK 都是。
- **`Function Tool（函数工具）`**，指的是：把一个普通 Python 函数注册成模型可调用的工具。函数名、参数类型与文档字符串会变成工具描述。
- **`Handoff（交接）`**，指的是：把当前对话转交给另一个 Agent。第 5.2 课讲过概念，本课看它在代码里怎么写。
- **`Session（会话）`**，指的是：一次持续交互的上下文容器，保存消息历史与状态。多轮 Agent 靠它记住前面说过什么。
- **`Vendor Lock-in（供应商锁定）`**，指的是：流程越依赖某家画布或框架的私有格式，迁移成本越高。选型时必须算这笔账。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 画布到底在画什么

不管产品叫什么，画布通常只有四类元素：

| 元素 | 作用 | 代码里的对应物 |
| :--- | :--- | :--- |
| 节点 | 执行一个动作 | 一个函数、一次模型调用、一个 Agent |
| 边 | 决定下一步 | `return next_node` 或 `if/else` |
| 状态 | 在节点间传数据 | 一个 `dict` 或 `Pydantic` 模型 |
| 条件 | 按状态选边 | 路由函数、`switch`、动态 `next` |

**为什么先讲这四类元素**：看懂画布不是记住某个产品的按钮，而是看懂「节点做什么、边怎么走、状态带什么」。换一个工具，这四件事不变。

**不这么做的后果**：你会把时间花在记按钮位置，换个产品又从零开始；也无法判断画布导出的流程到底能不能落地。

### 3.2 常见节点类型与坑

| 节点类型 | 典型用途 | 常见坑 |
| :--- | :--- | :--- |
| Start / End | 定义入口出口 | 多个出口没合并，状态丢失 |
| LLM | 生成、分类、抽取 | 提示词写在节点里，无法版本对比 |
| Tool | 查数据库、发请求 | 没设超时，卡住整条流程 |
| Condition | 分支判断 | 没有兜底分支，异常输入直接断 |
| Loop | 重试、逐条处理 | 没有最大次数，死循环 |
| Human Approval | 人工确认 | 确认界面信息不足，等于形式 |
| Guardrail | 输入输出检查 | 只在一个节点加，绕过路径仍能过 |

**为什么条件节点必须有兜底**：画布上的分支看起来穷尽了，但真实输入永远有第四种。没有 `else`，流程会在运行时直接断裂。

### 3.3 从画布翻译到代码：一对一映射

假设画布是：

```text
Start → 分类 →（退款）→ 查订单 → 写回复 → 人工确认 → End
              └（其他）→ 通用回复 ────────────→ End
```

翻成代码，骨架就是：

```python
def run(state: dict) -> dict:
    state = classify(state)
    if state["kind"] == "refund":
        state = lookup_order(state)
        state = write_reply(state)
        state = human_gate(state)
    else:
        state = general_reply(state)
    return state
```

**为什么代码版更容易改**：加一个「金额大于 500 走主管」的条件，只是多一个 `if`；在画布上则要新增条件节点、重连线、处理两个出口的合并。流程越复杂，代码的可读性优势越明显。

**为什么画布仍然有价值**：它让非程序员能看懂流程、参与讨论；也适合快速验证「这条链路是否成立」。画布负责沟通与原型，代码负责长期维护，这是最常见的分工。

### 3.4 OpenAI Agents SDK：Agent + 工具 + 交接

OpenAI Agents SDK 的核心抽象很少：

- `Agent`：一个带指令、工具、交接列表的智能体。
- `@function_tool`：把 Python 函数注册成工具。
- `Runner`：负责跑循环、调模型、执行工具、处理交接。
- `handoffs`：声明这个 Agent 可以把对话交给谁。

最小示例（需安装 `openai-agents`；本课不强制联网安装，先读懂结构即可）：

```bash
python3 -m pip install openai-agents -i https://pypi.tuna.tsinghua.edu.cn/simple
```


```python
from agents import Agent, Runner, function_tool


@function_tool
def get_order_status(order_id: str) -> str:
    """根据订单号查询状态。"""
    fake_db = {"A100": "退款审核中", "B200": "已发货"}
    return fake_db.get(order_id, "未找到订单")


billing = Agent(
    name="billing",
    instructions="你负责退款与账单问题。先查订单，再回答；不确定就转人工。",
    tools=[get_order_status],
)

triage = Agent(
    name="triage",
    instructions="先判断用户问题类型。退款与账单交给 billing。",
    handoffs=[billing],
)

result = Runner.run_sync(triage, "订单 A100 什么时候退款？")
print(result.final_output)
```

这段代码做了三件事：`triage` 判断意图；命中退款时把对话交给 `billing`；`billing` 调 `get_order_status` 拿事实再回答。

注意这个示例默认请求 OpenAI 官方模型；本仓库实操主线用的 DeepSeek 等 OpenAI 兼容服务，需要先用 `set_default_openai_client` 把客户端指向兼容服务的 `base_url` 后再接入。本课先读懂结构即可，不要求现在跑通。

**为什么工具函数的文档字符串很重要**：模型靠函数名、参数类型与 docstring 决定「什么时候调、传什么」。docstring 写成「查询」，模型只能猜；写成「根据订单号查询状态」，它才知道要传订单号。

**为什么交接要配指令**：只写 `handoffs=[billing]`，主 Agent 不知道「什么时候该交」。指令里写清边界，交接才不会变成踢皮球。

**好处在哪里**：主 Agent 保持调度权，专家 Agent 只处理自己擅长的一段，上下文与责任都清楚。

**不这么做会引起什么错误**：没有边界的交接会让两个 Agent 来回推诿，用户看到的是「正在转接」循环，问题始终没人解决。

### 3.5 Google ADK：工作流 Agent 的组合思路

Google Agent Development Kit（ADK）把「会思考的 Agent」和「控制流程的 Agent」分开：

| ADK 概念 | 作用 | 类比 |
| :--- | :--- | :--- |
| `LlmAgent` | 由模型驱动的智能体 | 会说话的员工 |
| `SequentialAgent` | 按顺序执行子 Agent | 流水线 |
| `ParallelAgent` | 并行执行子 Agent | 多个人同时干活 |
| `LoopAgent` | 循环执行直到退出条件 | 反复打磨 |
| `Runner` | 驱动执行、管理会话 | 调度台 |
| `BaseSessionService`（实现类如 `InMemorySessionService`） | 保存会话与状态 | 档案柜 |

**版本提示（2026 实测 `google-adk` 2.x）**：`SequentialAgent`、`ParallelAgent`、`LoopAgent` 这三个工作流 Agent 类已被官方标记弃用，ADK 2.x 开始改用 `Workflow` 图编排 API（用 `Node`、`Edge`、`FunctionNode` 等构件显式建图）来取代它们。用新版运行下表涉及的概念或下文的 `SequentialAgent` 示例，会先看到一条 `DeprecationWarning`（提示 in favor of Workflow）；旧类眼下仍能运行，但未来版本会移除。「`LlmAgent` 负责思考、工作流 Agent 负责编排」这个概念分层不受影响，具体类名与迁移写法以官方文档为准。

概念示意（需安装 `google-adk`；同样先理解分层，不要求现在跑通）：

```bash
python3 -m pip install google-adk -i https://pypi.tuna.tsinghua.edu.cn/simple
```


```python
from google.adk.agents import LlmAgent, SequentialAgent

researcher = LlmAgent(
    name="researcher",
    model="gemini-2.0-flash",
    instruction="收集资料并列出事实清单。",
)

writer = LlmAgent(
    name="writer",
    model="gemini-2.0-flash",
    instruction="根据事实清单写一篇 300 字短文，不得添加新事实。",
)

pipeline = SequentialAgent(name="pipeline", sub_agents=[researcher, writer])
```

具体构造参数会随版本演进，实际接入时以官方文档为准；`model` 也要换成你账号当前可用的型号。但「`LlmAgent` 负责思考、工作流 Agent 负责编排」这个分层是稳定的。

### 3.6 两套框架怎么对比

| 维度 | OpenAI Agents SDK | Google ADK |
| :--- | :--- | :--- |
| 核心抽象 | `Agent` + `Runner` + 工具 + 交接 | `LlmAgent` + 工作流 Agent + 工具 |
| 编排风格 | 以 Agent 为中心，交接表达分流 | 以组合为中心，顺序/并行/循环显式建模 |
| 多 Agent | `handoffs` 直接声明 | 子 Agent 组合成工作流 |
| 会话状态 | 运行结果与上下文 | `Session` + `State` + `BaseSessionService` |
| 适合 | 对话式分流、工具调用密集 | 结构化多步流程、明确阶段 |
| 注意 | 交接条件要写清 | 工作流与模型职责要分清 |

**为什么不用「哪个更好」来选**：两者都能实现同样的流程，差别在「你更习惯哪种表达」。团队已经在用某家模型与部署体系时，优先选同生态，减少集成成本。

### 3.7 画布还是代码：一张决策表

| 场景 | 推荐 | 原因 |
| :--- | :--- | :--- |
| 给业务方演示流程 | 画布 | 直观、改起来快 |
| 一次性数据整理 | 画布 | 不值得建工程 |
| 需要版本审查、单元测试 | 代码 | 可 diff、可测试 |
| 复杂条件与循环 | 代码 | 画布连线会爆炸 |
| 多团队长期维护 | 代码 + 画布文档 | 代码是事实，画布是沟通 |
| 强合规、要审计 | 代码 + Trace | 每一步要能举证 |

**为什么复杂流程最终会回到代码**：画布的复杂度是「视觉复杂度」，节点一多，连线本身就成为维护负担；代码可以用函数抽取、类型与测试控制复杂度。

**为什么不建议完全抛弃画布**：非技术同事看不懂 `if/else`，但看得懂流程图。把画布当「可执行的架构图」，比让它承担全部生产逻辑更合理。

### 3.8 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 工具描述 | `def f(x): """查询"""` | 写清参数含义、返回格式与失败情况 |
| 交接 | 所有 Agent 互相 `handoffs` | 只声明有明确条件的交接 |
| 状态 | 每个节点随便加字段 | 用 `Pydantic` 定义状态契约 |
| 循环 | 画布上连回自己 | 最大次数 + 退出条件 |
| 迁移 | 直接照抄导出 JSON | 先抽状态与边，再重写节点 |

**为什么状态契约最重要**：节点可以换实现、框架可以换，状态字段是它们共同的接口。状态乱了，换什么框架都要重写。

### 3.9 从画布迁移到代码的检查清单

| 检查项 | 要问的问题 | 不通过的表现 |
| :--- | :--- | :--- |
| 入口 | 有几个 Start？是否都汇到同一状态？ | 同一任务有两种初始字段 |
| 出口 | 成功、失败、转人工是否分开？ | 失败也走成功回调 |
| 条件 | 每个 Condition 都有 else 吗？ | 未覆盖输入直接断流 |
| 循环 | 最大次数与退出条件写了吗？ | 跑飞、重复扣费 |
| 状态 | 字段是否都有类型与默认值？ | 下游 `KeyError` |
| 工具 | 超时、重试、权限是否声明？ | 一个慢接口拖垮全流程 |
| 追踪 | 每个节点有唯一名称吗？ | 日志无法定位 |
| 确认 | 有副作用的节点前有人工闸门吗？ | 未审内容外发 |

**为什么用清单而不是「凭经验」**：画布看起来一目了然，最容易漏的恰恰是异常路径。逐项打勾，能把「演示能跑」提升到「上线敢跑」。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 写一个迷你图执行器

不需要安装任何框架，用标准库就能跑。新建 `graph_demo.py`：

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


Next = str | Callable[[dict], str | None] | None


@dataclass
class Node:
    name: str
    run: Callable[[dict], dict]
    next: Next = None


@dataclass
class Graph:
    nodes: dict[str, Node]
    start: str
    trace: list[str] = field(default_factory=list)

    def run(self, state: dict, max_steps: int = 6) -> dict:
        current: str | None = self.start
        for _ in range(max_steps):
            if current is None:
                break
            node = self.nodes[current]
            self.trace.append(current)
            state = node.run(state)
            current = node.next(state) if callable(node.next) else node.next
        else:
            self.trace.append("stopped:max_steps")
        return state


def clean(state: dict) -> dict:
    return {**state, "text": state["text"].strip()}


def route(state: dict) -> dict:
    if "退款" in state["text"]:
        kind = "refund"
    elif "地址" in state["text"]:
        kind = "general"
    else:
        kind = "unknown"
    return {**state, "kind": kind}


def refund(state: dict) -> dict:
    return {**state, "reply": "已受理退款，3 个工作日内处理。"}


def general(state: dict) -> dict:
    return {**state, "reply": "已收到，我们会尽快回复。"}


def fallback(state: dict) -> dict:
    return {**state, "reply": "已转人工处理，请稍候。"}


def next_after_route(state: dict) -> str:
    if state["kind"] == "refund":
        return "refund"
    if state["kind"] == "general":
        return "general"
    return "fallback"


graph = Graph(
    nodes={
        "clean": Node("clean", clean, "route"),
        "route": Node("route", route, next_after_route),
        "refund": Node("refund", refund, None),
        "general": Node("general", general, None),
        "fallback": Node("fallback", fallback, None),
    },
    start="clean",
)

for text in ("  我要申请退款  ", "  请问怎么修改地址  ", "  我要投诉  "):
    state = graph.run({"text": text})
    print("input =", text.strip())
    print("  state =", state)
    print("  trace =", graph.trace)
    graph.trace.clear()
```

### 4.2 运行与预期输出

```bash
python3 graph_demo.py
```

```text
input = 我要申请退款
  state = {'text': '我要申请退款', 'kind': 'refund', 'reply': '已受理退款，3 个工作日内处理。'}
  trace = ['clean', 'route', 'refund']
input = 请问怎么修改地址
  state = {'text': '请问怎么修改地址', 'kind': 'general', 'reply': '已收到，我们会尽快回复。'}
  trace = ['clean', 'route', 'general']
input = 我要投诉
  state = {'text': '我要投诉', 'kind': 'unknown', 'reply': '已转人工处理，请稍候。'}
  trace = ['clean', 'route', 'fallback']
```

这段输出验证了三件事：

- **节点**：`clean`、`route`、`refund`/`general`/`fallback` 各自只做一件事。
- **边**：`route` 的 `next` 是 `next_after_route` 函数，按 `state["kind"]` 动态选边，等价于画布上的条件分支。
- **状态**：每个节点返回新字典，`kind` 与 `reply` 逐层累积，最终得到完整结果。

### 4.3 兜底分支与最大步数

上面代码里的 `next_after_route` 已经包含兜底：`kind` 既不是 `refund` 也不是 `general` 时，返回 `fallback`。第三段输入「我要投诉」走的就是这条边。这里的「退款 / 地址」只是用关键词模拟分类器，生产环境应换成真实分类逻辑。

**为什么要有兜底**：分类函数可能返回第三种值，没有兜底就会 `KeyError`。这与画布上「条件节点必须有 else」是同一条原则。

**为什么还要有最大步数**：兜底解决了「走错边」，`max_steps` 解决「绕圈」。两者一个管分支完整性，一个管循环终止，缺一不可。

### 4.4 接真实框架时怎么迁移

1. **先抽状态**：把 `text`、`kind`、`reply` 写成 `Pydantic` 模型。
2. **再抽节点**：每个节点变成一个函数或一个 `Agent`。
3. **最后接边**：顺序边用 `SequentialAgent` 或普通函数调用；条件边用路由函数或 `handoffs`；循环边用 `LoopAgent` 或带上限的 `for`。

**为什么按这个顺序**：状态是接口，节点是实现，边是调度。先定接口，换框架时只需要重写调度层，节点逻辑可以复用。

### 4.5 常见报错排查

#### 报错 1：`KeyError: 'kind'`

**原因**：某个节点没有把 `kind` 写回状态，或返回了一个全新字典但漏了字段。
**修复**：所有节点统一用 `{**state, ...}` 合并；用 `Pydantic` 模型时开启必填字段校验，让错误在节点边界就暴露。

#### 报错 2：流程在画布上能跑，导出代码后死循环

**原因**：循环边没有退出条件，或退出条件依赖的字段永远不更新。
**修复**：给图执行器加 `max_steps`；循环节点每轮必须更新一个「进度」字段，并在满足条件时返回 `None`。

#### 报错 3：`@function_tool` 注册后模型从不调用

**原因**：函数缺少类型标注或 docstring 太模糊，模型不知道什么时候该用；也可能工具没挂到当前 Agent 的 `tools` 列表。
**修复**：补全参数类型与 docstring，写清「什么时候用、参数是什么、返回什么」；确认工具挂在真正处理该意图的 Agent 上。

#### 报错 4：交接后上下文丢失

**原因**：把交接当成「重新开一个 Agent」，只传了最后一句用户输入。
**修复**：使用框架提供的交接机制而不是手动新建会话；交接前把关键字段写入共享状态，交接后从状态恢复。

## 5. 本课自检清单与小练习

**练习 1**：给迷你图执行器加一个 `loop` 节点：同一节点最多执行 2 次，第 3 次强制走 `fallback`。补一条断言验证不会无限循环。

**练习 2**：把 `graph_demo.py` 的状态改成 `Pydantic` 模型，字段为 `text`、`kind`、`reply`，并让 `kind` 只能是 `refund` / `general`。说明这样做后，哪一类错误会提前暴露。

**练习 3**：画一张你自己的工作流图，标注每个节点属于「LLM / Tool / Condition / Human Approval」中的哪一类，并写出每个节点的输入输出字段。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1 可以在节点上增加 `visits` 计数，执行前判断：

```python
if node.name == "loop" and state.get("visits", 0) >= 2:
    current = "fallback"
    continue
state["visits"] = state.get("visits", 0) + 1
```

测试断言 `trace.count("loop") <= 2`，并确认最终走到了 `fallback`。

练习 2 用 `Literal["refund", "general"]` 限定 `kind`。这样路由函数返回未知值时，`ValidationError` 会在节点边界立刻报错，而不是等到下游 `KeyError`。错误暴露得越早，定位成本越低。

练习 3 没有唯一答案，但每个节点都必须写清「输入什么、输出什么、失败怎么办」。如果某个节点写不出输出字段，说明它与其他节点的契约还没想清楚。

</details>


> **延伸阅读**：OpenAI Agents SDK 文档 [openai.github.io/openai-agents-python](https://openai.github.io/openai-agents-python/) 与 Google ADK 文档 [google.github.io/adk-docs](https://google.github.io/adk-docs/)。两边的 Agent、工具、工作流概念可以与本课的对照表互相印证。

## 6. 下一课预告（或结语）

到这里，阶段 5 的四节正课讲完了：先判断该不该自主，再学五种编排，再补护栏、确认、追踪与评测，最后把画布翻译成代码。
下一课是阶段实战：把路由、生成、评估回炉、人工确认、Trace 与 Eval 拼成一个真正能跑的「多风格文章审校与改写流水线」。你会看到这些概念如何在同一个项目里协作，而不是各自躺在 PPT 里。
