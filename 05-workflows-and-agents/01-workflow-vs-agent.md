# 第 5.1 课：Workflow 还是 Agent——先算清「谁来决定下一步」

> **本课耗时预估**：25 分钟 | **前置要求**：阶段 0~4 完成 | **本课目标**：能判断一个任务该写成固定工作流还是自主 Agent，并能说清两者在成本、可靠性、可调试性上的差异。

你做了一个「自动回复客户邮件」的系统，用 Agent 自由决定：查订单、查物流、写回复、发邮件。
上线第一周很顺；第二周它开始自己发挥：给一位投诉客户回复了「已退款」，其实还没退；又给另一位客户连续发了三封邮件。
你以为是模型变差，其实是**你把「决定下一步」的权力交给了一个概率系统**。

Workflow 与 Agent 的分界，不是「谁更先进」，而是「谁来决定下一步」。本课把这条线画清楚。

## 1. 本课学习目标

- [ ] 能用一句话说清 Workflow 与 Agent 的核心差异
- [ ] 能根据任务确定性、风险、成本，选对形态
- [ ] 能画出「固定流程」与「自主循环」的执行差异
- [ ] 能识别三种常见误用：过度 Agent、工作流僵化、循环无停止条件
- [ ] 能设计混合形态：确定性骨架 + 局部自主
- [ ] 能解释为什么大多数生产系统从 Workflow 开始

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Workflow（工作流）`**，指的是：步骤由人预先写死、模型只在某些节点做判断或生成的流程。它的关键词是**可控、可复现**。
- **`Agent（智能体）`**，指的是：能自己决定下一步做什么、调用哪个工具、何时停止的系统。它的关键词是**自主决策**。
- **`Autonomy（自主性）`**，指的是：系统在没有人类逐步指令的情况下，自己选择路径的程度。自主性越高，越灵活，也越难预测。
- **`Determinism（确定性）`**，指的是：同样输入得到同样输出。工作流天然更容易做到，Agent 很难。
- **`Tool Use（工具使用）`**，指的是：模型请求调用外部函数。Workflow 与 Agent 都可以用工具，区别在「谁决定调用」。
- **`Loop（循环）`**，指的是：重复执行直到满足条件。Agent 的核心结构，也是风险最高的部分——没有停止条件就会失控。
- **`Human-in-the-loop（HITL，人在回路）`**，指的是：关键动作前必须由人确认。它能把高自主性系统的风险降下来。
- **`Blast Radius（影响半径）`**，指的是：一次错误最多能造成多大破坏。发一封邮件与删一个数据库，影响半径完全不同。
- **`Trace（链路追踪记录）`**，指的是：把一次任务每一步的阶段、输入摘要、结果与耗时记下来，形成可回放的执行记录；第 5.3 课会展开讲。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 一句话分界：谁决定下一步

| 问题 | Workflow | Agent |
| :--- | :--- | :--- |
| 下一步做什么 | 代码/配置预先决定 | 模型根据状态决定 |
| 路径是否固定 | 固定或有限分支 | 可能每次都不同 |
| 结果可复现性 | 高 | 低 |
| 调试难度 | 低（按步骤查） | 高（要回放决策） |
| 成本 | 可预估 | 波动大 |
| 适合 | 流程稳定、风险可控 | 开放问题、路径不确定 |

**为什么这条线重要**：它决定了你要为「不确定性」付多少工程成本。Agent 的灵活性不是免费的，代价是测试、监控、权限与人工兜底。

**好处在哪里**：先把边界画清，团队就能用「路径能否枚举、失败代价多大」讨论，而不是用「哪个更先进」争论。

**不这么做会引起什么错误**：把本该固定的流程交给自主循环，测试覆盖不了、账单算不准、出事只能整段回滚。

### 3.2 同一任务，两种跑法

下面的 `agent_loop` 用 `if` **模拟**模型的决策输出：真实 Agent 的下一步由模型返回的 tool call 或文本决定，不是由规则决定。这里只对比「路径数量与可预测性」，不接真实 API，避免把「带条件的循环」误当成 Agent 的全部。

```python
def fixed_workflow(question: str) -> list[str]:
    return ["search", "summarize", "answer"]


def agent_loop(question: str) -> list[str]:
    state = {"has_search": False, "has_summary": False}
    steps = []
    while len(steps) < 3:
        if not state["has_search"] and ("最新" in question or "?" in question or "？" in question):
            steps.append("search")
            state["has_search"] = True
        elif not state["has_summary"]:
            steps.append("summarize")
            state["has_summary"] = True
        else:
            steps.append("answer")
            break
    return steps
```

对「介绍一下 MCP 是什么」，固定流程仍然会先搜索；Agent 直接总结回答。
对「2026 年最新的 MCP 规范有哪些变化？」，两者都会搜索。

**为什么固定流程不一定差**：如果任务总是需要最新信息，固定搜索反而更稳；Agent 的「省一步」可能省掉关键事实。
**不这么做的后果**：为了展示「智能」，把简单任务做成自主循环，成本和故障率都上升。

### 3.3 选型：四个问题

1. **步骤是否稳定？** 稳定 → Workflow；每次路径都不同 → Agent。
2. **错误的影响半径多大？** 发邮件、删文件、付款 → 优先 Workflow + HITL。
3. **结果是否必须可复现？** 审计、财务、合规 → Workflow。
4. **问题是否开放到无法枚举分支？** 是 → Agent；否 → Workflow。

| 场景 | 推荐 | 原因 |
| :--- | :--- | :--- |
| 每日固定格式周报 | Workflow | 步骤稳定，模板固定 |
| 客服邮件分类 + 回复草稿 | Workflow + HITL | 分类可枚举，发送有风险 |
| 开放式研究助手 | Agent | 路径无法预先枚举 |
| 代码库自动修复 | Agent + 沙盒 + 测试 | 需要探索，但必须有硬护栏 |
| 合同条款审查 | Workflow + 人工复核 | 事实与责任敏感 |

**为什么大多数生产系统从 Workflow 开始**：先把稳定路径跑通，知道瓶颈在哪，再把局部交给 Agent。反过来做，通常会在调试上耗死。

另一个常被忽略的维度是**任务规模**：五分钟能做完的小任务，即使选错形态，代价也有限；跨小时、跨系统、会改真实数据的任务，选错一次可能要用一周来收拾。先按影响半径排序，再谈技术偏好。

### 3.4 混合形态：确定性骨架 + 局部自主

最常见也最实用的结构：

```text
固定步骤：读取输入 → 分类 → 生成 → 评估 → 人工确认
局部自主：分类拿不准时调用 Agent 探索；评估不通过时回炉
```

**为什么混合更稳**：外层流程保证「不会跑飞」，内层自主解决「这一步确实需要判断」。
**不这么做的后果**：全 Agent 难以测试；全固定又处理不了长尾。

### 3.5 三种常见误用

| 误用 | 表现 | 后果 | 修法 |
| :--- | :--- | :--- | :--- |
| 过度 Agent | 三步任务也做自主循环 | 成本高、结果飘 | 先写固定流程 |
| 工作流僵化 | 所有异常都报错退出 | 长尾任务全失败 | 留一个「转人工/转 Agent」分支 |
| 循环无停止 | `while True` 等模型说完成 | 死循环、烧钱 | 最大轮次 + 超时 + 预算 |

### 3.6 自主性的三项隐藏账单

很多人选 Agent 的理由是「少写分支」。但分支不会消失，只是从代码里转移到了运行时的决策成本里。下面把账摊开算。

| 账单 | Workflow | Agent | 你需要额外准备什么 |
| :--- | :--- | :--- | :--- |
| Token 成本 | 固定 N 次调用，可预算 | 平均 2~8 次，长尾可能更多 | 单任务预算上限、超额告警 |
| 延迟 | 稳定，便于做 SLA（Service Level Agreement，服务等级协议，通俗说就是对延迟与可用性的对外承诺） | 随路径波动，可能翻几倍 | 超时、降级、异步队列 |
| 调试 | 看步骤日志即可定位 | 必须回放「它为什么选这一步」 | 完整 Trace、决策快照 |
| 测试 | 输入输出可枚举 | 路径组合爆炸，难覆盖 | Eval 集 + 回归用例 |
| 权限 | 每个节点权限固定 | 模型可能组合出未预期调用 | 工具白名单 + 最小权限 |
| 责任 | 流程设计者负责 | 很难说清哪一步出错 | 人工确认 + 审计日志 |

**为什么要把隐性成本写成表**：Agent 的第一次演示往往很惊艳，问题总在第二周出现——重试变多、账单变高、用户投诉「它昨天不是这么说的」。提前把成本项列出来，才能判断这个灵活性值不值。

**不这么做的后果**：你会在上线后才发现，为了省下的那几个 `if`，付出的代价是每天读几十条不可复现的 Trace。

一个简单的判断标准：**如果一次失败需要人工花超过十分钟收拾，就不该把决定权完全交给模型**。十分钟是粗略阈值，但它能迅速把「看起来很酷」和「真的能上线」分开。

### 3.7 一张可以贴在墙上的决策树

```text
任务进来
  ├─ 步骤能否在写代码时枚举？
  │    ├─ 能 → 有外部副作用吗？
  │    │        ├─ 有 → Workflow + 人工确认
  │    │        └─ 无 → Workflow（可加自动重试）
  │    └─ 不能 → 失败代价可控吗？
  │             ├─ 可控（只读、沙盒、可回滚）→ Agent
  │             └─ 不可控 → 缩小任务，或先做 Workflow 兜底
  └─ 拿不准 → 先写 Workflow，把「拿不准的那一步」单独做成 Agent
```

**为什么把「失败代价」放在「能不能枚举」之后**：路径不确定并不自动等于要用 Agent。很多任务可以先拆成「固定骨架 + 一个开放式子问题」，既保留可控性，又解决长尾。

**好处在哪里**：这张树把争论从「你觉得哪个更智能」变成「这三个问题分别怎么答」，团队更容易达成一致。

### 3.8 案例：把「会自己发邮件」的 Agent 改回工作流

回到开头的客服系统。原设计让 Agent 自己决定查订单、查物流、写回复、发邮件。改成下面这条固定流水线：

```text
读取邮件
  → 规则分类（退款 / 物流 / 投诉 / 其他）
  → 按分类调用只读查询工具
  → 生成回复草稿
  → 规则检查（金额、承诺、敏感词）
  → 人工确认
  → 发送
```

Agent 只保留在一个很窄的位置：**分类置信度低于阈值时**，让它去读邮件并给出候选分类，仍然不碰发送。

| 指标 | 原方案 | 改后 |
| :--- | :--- | :--- |
| 每封邮件模型调用 | 平均 6 次，长尾 12 次 | 固定 2 次，分类兜底 3 次 |
| 重复发送 | 出现过 3 次 | 0 次（发送前有人工确认） |
| 错误承诺 | 出现过 1 次 | 被规则检查拦截 |
| 问题定位 | 只能看对话记录猜 | 每一步有固定日志 |

**为什么这个改法有效**：它没有削弱模型，只是把「有副作用的动作」从模型手里拿走。模型仍负责理解与写作，这两件事它擅长；「是否真的退款了」「能不能发」交给代码与数据。

**不这么做会引起什么错误**：模型看到订单状态里写着「退款处理中」，就可能写成「已退款」。它不是撒谎，而是在做概率最高的续写。把「读状态」与「下结论」之间加一道程序校验，才能避免这类错误。

### 3.9 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 选型 | 先上 Agent，跑不通再改 | 先写固定流程，只把长尾交给 Agent |
| 工具权限 | 给 Agent 全部读写权限 | 只给当前任务需要的只读工具 |
| 循环 | `while True` 等模型说完成 | 步数、工具次数、超时三重上限 |
| 失败处理 | 异常直接抛出，整单失败 | 转人工或降级，保留现场 |
| 交接 | 模型说转就转 | 写清条件、字段与回退路径 |

**为什么这些差异在演示时看不出来**：正常输入下，两种写法都能跑通；差别只在异常输入、长尾任务和真实账单里出现。选型时多问一句「失败了怎么办」，比争论技术栈有用。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 写一个对比脚本

新建 `workflow_vs_agent.py`（代码与 3.2 相同，这里完整列出方便直接运行；`agent_loop` 仍是规则模拟，不是真实模型决策）：

```python
def fixed_workflow(question: str) -> list[str]:
    return ["search", "summarize", "answer"]


def agent_loop(question: str) -> list[str]:
    state = {"has_search": False, "has_summary": False}
    steps: list[str] = []
    while len(steps) < 3:
        if not state["has_search"] and ("最新" in question or "?" in question or "？" in question):
            steps.append("search")
            state["has_search"] = True
        elif not state["has_summary"]:
            steps.append("summarize")
            state["has_summary"] = True
        else:
            steps.append("answer")
            break
    return steps


for question in ("介绍一下 MCP 是什么", "2026 年最新的 MCP 规范有哪些变化？"):
    print("问题：", question)
    print("  固定流程：", fixed_workflow(question))
    print("  Agent  ：", agent_loop(question))
```

运行：

```bash
python3 workflow_vs_agent.py
```

预期：

```text
问题： 介绍一下 MCP 是什么
  固定流程： ['search', 'summarize', 'answer']
  Agent  ： ['summarize', 'answer']
问题： 2026 年最新的 MCP 规范有哪些变化？
  固定流程： ['search', 'summarize', 'answer']
  Agent  ： ['search', 'summarize', 'answer']
```

### 4.2 观察三个差异

1. **路径数量**：固定流程永远三步；Agent 会根据问题裁剪。
2. **可预测性**：固定流程的日志永远长一样；Agent 的日志每次都要读。
3. **风险**：Agent 省掉的「search」，可能正是关键事实来源。

### 4.3 给 Agent 加停止条件

只靠「模型说完成了」远远不够。把循环改成最多四步，并同时限制工具调用次数与总耗时：

```python
import time

MAX_STEPS = 4
MAX_TOOL_CALLS = 2
TIMEOUT_S = 3.0

steps: list[str] = []
tool_calls = 0
deadline = time.monotonic() + TIMEOUT_S
stop_reason = "max_steps"

for _ in range(MAX_STEPS):
    if "answer" in steps:
        stop_reason = "answered"
        break
    if tool_calls >= MAX_TOOL_CALLS:
        stop_reason = "tool_budget"
        break
    if time.monotonic() > deadline:
        stop_reason = "timeout"
        break
    if not steps:
        steps.append("search")
        tool_calls += 1
    elif "summarize" not in steps:
        steps.append("summarize")
    else:
        steps.append("answer")

print("steps =", steps)
print("tool_calls =", tool_calls)
print("stop_reason =", stop_reason)
```

运行后输出：

```text
steps = ['search', 'summarize', 'answer']
tool_calls = 1
stop_reason = answered
```

**为什么要把停止原因也打印出来**：只看到「跑完了」没有意义。`answered` 是正常结束，`tool_budget` 与 `timeout` 是强制刹车；把原因写进日志，才知道这次是完成还是被截断。

**为什么三个限制都要有**：步数防「绕圈」，工具调用数防「反复查同一件事」，超时防「网络卡住但循环还在」。任何单独一个都能被另一种失败绕过。

### 4.4 把选型结论写成可执行的断言

选型讨论最容易停在「我觉得」。把判断写成测试，结论才可复现：

```python
def choose_form(steps_enumerable: bool, blast_radius: str, reversible: bool) -> str:
    if not steps_enumerable:
        if blast_radius == "high" and not reversible:
            return "workflow_with_human_gate"
        return "agent_with_sandbox"
    if blast_radius == "high":
        return "workflow_with_human_gate"
    return "workflow"


assert choose_form(True, "low", True) == "workflow"
assert choose_form(True, "high", False) == "workflow_with_human_gate"
assert choose_form(False, "low", True) == "agent_with_sandbox"
assert choose_form(False, "high", False) == "workflow_with_human_gate"
print("选型断言全部通过")
```

**为什么用断言而不是文档**：文档会过期，断言会在下次改逻辑时立刻失败。它把「我们的选型原则」变成 CI 能检查的东西。

### 4.5 常见报错排查

#### 报错 1：Agent 反复调用同一个工具

**原因**：没有记录「已经做过什么」，模型看到同样的状态又选同一个动作。
**修复**：在状态里记录已完成步骤；同一动作连续两次就强制切换或退出。

#### 报错 2：Workflow 遇到未覆盖的分支直接崩

**原因**：`if/elif` 没有 `else`，或 `else` 直接 `raise`。
**修复**：加「转人工」或「转 Agent」兜底分支，并记录未覆盖样本。

#### 报错 3：结果每次都不一样，无法复现

**原因**：Agent 路径随机、模型温度高、没有固定种子或记录。
**修复**：降低温度、记录完整 Trace、把关键决策改成规则；必要时回到 Workflow。

## 5. 本课自检清单与小练习

**练习 1**：给你的一个日常任务画两版流程：固定版与 Agent 版，标出「谁决定下一步」。

**练习 2**：为 Agent 版加最大步数、最大工具调用次数、超时三个限制，并说明各自防什么。

**练习 3**：判断下面任务该用哪种形态：① 每周固定格式的销售周报；② 从一堆未知格式的 PDF 里找一份合同；③ 给客户投诉写回复并发送。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 3：

1. **Workflow**：步骤与格式固定，模板化最稳。
2. **Agent**：PDF 格式未知，需要探索与试错；但要限制目录与只读。
3. **Workflow + HITL**：分类与起草可自动，发送必须人工确认。

判断口诀：**路径能枚举就 Workflow，枚举不了才 Agent；有外部副作用就加人工确认。**

</details>


> **延伸阅读**：Anthropic [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) 给出 workflow 与 agent 的经典划分；OpenAI [A Practical Guide to Building Agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf) 从产品落地角度讲护栏与人工确认。读完本课再看这两篇，会更容易把概念对上号。

## 6. 下一课预告（或结语）

知道了「该不该自主」，下一个问题是「流程内部怎么组织」：串行、并行、路由、编排者-工作者、评估回炉。
下一课讲五种经典编排模式，并用代码画出它们的数据流。先把这条边界记牢：**能枚举的路径交给代码，枚举不了的判断才交给模型。**
