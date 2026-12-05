# 第 5.2 课：五种编排模式——把「一堆模型调用」排成可靠流水线

> **本课耗时预估**：30 分钟 | **前置要求**：第 5.1 课 | **本课目标**：能用链式、路由、并行、编排者-工作者、评估回炉五种模式设计工作流，并说清每种模式的适用边界与失败点。

你接到一个需求：把一份 40 页的行业报告变成一篇公众号文章，再配三条不同风格的标题，最后由一个「审稿人」挑毛病。
你写了一个提示词，把所有要求塞进去。第一次输出还行；第二次标题跑题；第三次正文把报告里的数字改了。
你把提示词改长，模型开始漏掉后半段要求。你把要求拆成三次调用，又不知道中间结果该传给谁。

这不是提示词水平问题，而是**编排（Orchestration）**问题：你需要的不是一句更聪明的话，而是一张更清楚的数据流图。本课把五种最常用的编排模式拆开讲，每一种都给出可运行的代码与失败场景。

## 1. 本课学习目标

- [ ] 能画出五种编排模式的数据流，并说出各自解决什么问题
- [ ] 能判断一个任务该串行、并行、路由还是回炉
- [ ] 能写出带超时、重试上限与兜底分支的编排代码
- [ ] 能区分「编排者-工作者」与「交接（Handoff）」的差别
- [ ] 能识别并行汇总里的「投票幻觉」与路由里的「未覆盖分支」
- [ ] 能把这五种模式组合成一条真实流水线

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Orchestration（编排）`**，指的是：决定「谁在什么时候做什么、结果交给谁」的调度设计。它像餐厅后厨的出菜顺序，不改变每道菜的做法，但决定整桌能不能按时上齐。
- **`Prompt Chaining（提示词链）`**，指的是：把大任务拆成多个小步骤，上一步输出作为下一步输入。每一站只干一件事，像流水线。
- **`Routing（路由）`**，指的是：先判断任务属于哪一类，再交给对应分支。它把「一个万能提示词」拆成「几条专用提示词」。
- **`Parallelization（并行化）`**，指的是：多个互不依赖的子任务同时执行，最后汇总结果。常见两种形态：分段处理（Sectioning）与多路投票（Voting）。
- **`Fan-out / Fan-in（扇出 / 扇入）`**，指的是：一个任务拆成多路并发（扇出），结果再收拢成一个（扇入）。扇出容易，扇入难，因为要处理缺路、超时与冲突。
- **`Aggregator（汇总器）`**，指的是：把多路结果合并成一份输出的组件。它需要明确的合并规则，而不是「让模型自己看着办」。
- **`Orchestrator-Workers（编排者-工作者）`**，指的是：一个主模型负责拆任务与验收，多个工作模型分头执行。主模型是包工头，工作者是各工种。
- **`Handoff（交接）`**，指的是：把当前对话与上下文转交给另一个更合适的 Agent。交接后由新 Agent 继续对话，原 Agent 退出。
- **`Evaluator-Optimizer（评估者-优化者）`**，指的是：一个角色生成，另一个角色按标准打分挑错，不合格就打回重写，直到达标或触顶。
- **`Sub-agent（子智能体）`**，指的是：由主流程派生出来、只负责一个子任务的 Agent。它有自己的上下文，不天然共享主对话。
- **`Latency（延迟）`**，指的是：从发出请求到拿到结果的时间。串行会累加，并行取最大值，这是并行化最直接的收益。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 为什么需要编排：一次调用装不下所有要求

单次调用有三个硬限制：

1. **注意力有限**：要求越多，模型越容易漏掉中间那几条。第 1 课的注意力预算在这里同样成立。
2. **错误会累积**：一次生成里既有事实抽取又有风格改写，出错后你不知道该修哪一段。
3. **无法插入程序检查**：单次调用是一个黑盒，中间没有地方让你校验数字、权限与格式。

编排的本质，是**把黑盒切成有检查点的白盒**。每切一刀，你就多一个可以测试、可以重试、可以记录的位置。

| 维度 | 单次大提示词 | 编排后的多步流程 |
| :--- | :--- | :--- |
| 可测试性 | 只能测最终输出 | 每步可单独测 |
| 错误定位 | 靠猜 | 看哪一步失败 |
| 重试成本 | 整段重跑 | 只重跑失败步骤 |
| 上下文占用 | 所有要求挤在一起 | 每步只带必要信息 |
| 延迟 | 一次 | 可能更高，可靠并行抵消 |

**为什么不要一上来就拆成十步**：每多一步就多一次调用、多一个失败点。拆分的依据是「这一步是否需要独立校验或独立重试」，不是「步骤越多越专业」。

### 3.2 模式一：Prompt Chaining（链式）

```text
输入 → 抽取要点 → 生成提纲 → 写初稿 → 事实核对 → 输出
```

链式适合**步骤天然有先后依赖**的任务：不抽出要点就没法列提纲，没有提纲就没法写初稿。每一站的输出格式要稳定，下一站才能接得住。

**为什么链式能提升质量**：每一步的提示词只关注一件事，模型不用在「抽取」和「润色」之间切换注意力。就像写文章先列提纲再展开，比一口气写完再改更容易控制结构。

**不这么做的后果**：把抽取、写作、核对塞进一次调用，模型常在写作时顺手改掉原始数字，而你没有中间结果可以对照。

链式的典型失败是**误差传播**：第一步抽错一个数字，后面每一步都基于错数字展开，最后看起来很连贯，但事实全错。所以链式一定要在关键节点加程序校验，而不是一路信任下游。

### 3.3 模式二：Routing（路由）

```text
输入 → 分类器 → ┬→ 退款分支（专用提示词 + 退款工具）
                  ├→ 物流分支（专用提示词 + 物流工具）
                  ├→ 投诉分支（专用提示词 + 人工升级）
                  └→ 兜底分支（通用回答 / 转人工）
```

路由解决的是「一类输入一套打法」。退款问题需要查订单，物流问题需要查运单，投诉问题需要安抚与升级；用同一个提示词硬扛，每一类都只能做到六十分。

| 路由方式 | 优点 | 缺点 | 适用 |
| :--- | :--- | :--- | :--- |
| 关键词规则 | 快、免费、可解释 | 覆盖不了同义表达 | 类别少、词表稳定 |
| 小模型分类 | 泛化好、成本低 | 需要标注样本 | 类别多、表达多样 |
| 大模型分类 | 零样本可用 | 慢、贵、可能不稳 | 冷启动、长尾多 |
| 混合 | 规则先行、模型兜底 | 逻辑稍复杂 | 生产环境最常见 |

**为什么必须有无兜底分支**：分类器一定会遇到没见过的输入。没有兜底，程序要么报错，要么被硬塞进一个错误分支。兜底不是失败，它是把「不确定」显式接住。

**好处在哪里**：路由让每个分支的提示词、工具与评测都可以独立演进。退款分支改坏了，不影响物流分支。

**不这么做会引起什么错误**：所有输入挤进一个万能提示词，模型既要判断类型又要处理细节，最终每类都只能做到及格；某个分支改坏，整条链路一起回归。

### 3.4 模式三：Parallelization（并行化）

并行有两种完全不同的目的，别混为一谈：

| 形态 | 做法 | 目的 | 例子 |
| :--- | :--- | :--- | :--- |
| Sectioning（分段） | 把长输入切成互不重叠的块，同时处理 | 降延迟、绕开上下文上限 | 40 页报告分 4 段摘要 |
| Voting（投票） | 同一输入跑多路，比较或投票 | 提稳定性、多视角审查 | 三个审稿人分别看事实/语气/长度 |

延迟可以粗略写成：

```text
串行总延迟 = 第1步 + 第2步 + … + 第N步
并行总延迟 ≈ max(各路延迟) + 汇总延迟
```

**为什么并行不是越多越好**：每一路都要花 Token，而且扇入时要处理冲突。三路审查通常够用；十路审查的边际收益很低，反而让汇总变成新的瓶颈。

**不这么做的后果**：把「分段摘要」做成「每段都读全文」，上下文没省下来，成本还翻了四倍。

并行最大的坑是**汇总器偷懒**：把三路结果直接拼在一起，冲突原样留给用户。正确做法是先定合并规则，例如「事实以校验路为准，语气以主编路为准，长度取中位数」。

### 3.5 模式四：Orchestrator-Workers 与 Handoff

这两个词经常被混用，其实解决的是不同问题：

| 对比项 | Orchestrator-Workers | Handoff |
| :--- | :--- | :--- |
| 控制权 | 主 Agent 始终掌握 | 交给另一个 Agent |
| 上下文 | 主 Agent 汇总后分发 | 连对话一起转交 |
| 适合 | 任务可拆成并行子任务 | 任务需要另一种专长接管 |
| 结束方式 | 主 Agent 汇总后结束 | 新 Agent 继续，原 Agent 退出 |
| 风险 | 主 Agent 拆分不合理 | 来回踢皮球、上下文丢失 |

**编排者-工作者**像装修：你（主 Agent）拆出水电、木工、油漆三件事，分别找师傅，最后你验收。**交接**像转诊：内科医生看不了，把病历交给专科医生，之后由专科医生负责。

**为什么交接要有明确条件**：没有条件的交接会变成「谁都不想负责」。工程上要写清「满足什么条件才交出、交出时必须带哪些字段、对方拒绝时怎么回到原流程」。

### 3.6 模式五：Evaluator-Optimizer（评估回炉）

```text
生成 → 评估（按维度打分）→ 通过？→ 输出
          ↑                    │
          └──── 不通过：带着反馈重写 ←┘
```

这个模式在第 5.1 课已经出现过：生成者写，评估者挑错，不合格就打回。它适合**有明确质量标准、但一次生成很难稳定达标**的任务，例如文案合规、代码风格、摘要保真。

**为什么评估标准要外部化**：让生成者「自己觉得好不好」等于让它既当运动员又当裁判。把评分维度写成独立函数或独立提示词，标准才稳定、可测试。

**为什么必须有最大轮次**：评估不通过就无限重写，是最常见的烧钱方式。轮次上限、总 Token 预算、超时，三者至少要有两个。

回炉的另一个坑是**反馈太模糊**。「再写好一点」无法执行；「丢失必须保留的信息：退款」才能让下一轮有的放矢。反馈要具体到「哪一项、差多少、怎么补」。

### 3.7 怎么选：一张组合表

| 任务特征 | 首选模式 | 可叠加 |
| :--- | :--- | :--- |
| 步骤有严格先后 | 链式 | 关键节点加校验 |
| 输入类型差异大 | 路由 | 兜底分支 + 人工升级 |
| 子任务互不依赖 | 并行 | 汇总规则 + 超时 |
| 任务需要现场拆解 | 编排者-工作者 | 子任务上限 + 预算 |
| 需要专长接管 | 交接 | 交接条件 + 回退路径 |
| 质量难一次达标 | 评估回炉 | 轮次上限 + 具体反馈 |

真实系统通常是组合，而不是单选。本课实战项目的完整链路是：

```text
输入护栏 → 路由 → 生成 → 输出护栏 → 评估 →（不通过）回炉 → 人工确认
```

这里同时用了路由、链式、评估回炉与 HITL。模式是积木，不是单选题。

### 3.8 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 拆分任务 | 一个提示词写 12 条要求 | 按「抽取 / 生成 / 校验」拆三步 |
| 路由兜底 | `else: raise` | `else: 转人工并记录样本` |
| 并行汇总 | 三路结果直接字符串拼接 | 先定冲突规则再合并 |
| 回炉停止 | `while not passed` | `for round in range(2)` + 预算 |
| 交接 | 模型说「转给专家」就转 | 明确条件、字段与回退路径 |

**为什么这些差异重要**：菜鸟写法在演示时都能跑通，差别只在异常输入下才暴露。生产系统的质量，取决于异常路径写得多认真。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备

新建目录并写入 `orchestration_demo.py`。本演示只用标准库，不需要装包；如果你还没有虚拟环境，先执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

国内网络安装依赖时可加镜像源，例如 `-i https://pypi.tuna.tsinghua.edu.cn/simple`；本演示不装第三方包，不受影响。

### 4.2 完整代码

代码里的 `ThreadPoolExecutor` 是 Python 标准库的线程池：你提交多个任务，它用固定数量的线程并发执行，`max_workers` 控制同时跑几个。这里用它模拟「三路审查同时进行」，不涉及多进程，也不需要额外依赖。

```python
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor


def extract(topic: str) -> list[str]:
    return [part.strip() for part in topic.split("，") if part.strip()][:3]


def outline(points: list[str]) -> str:
    return " / ".join(f"要点{i + 1}：{p}" for i, p in enumerate(points))


def write_draft(skeleton: str) -> str:
    return f"草稿包含 {skeleton}"


def prompt_chain(topic: str) -> str:
    points = extract(topic)
    skeleton = outline(points)
    return write_draft(skeleton)


ROUTES = {
    "退款": "billing",
    "登录": "account",
    "报错": "engineering",
}


def route(ticket: str) -> str:
    for keyword, queue in ROUTES.items():
        if keyword in ticket:
            return queue
    return "general"


def review(text: str, role: str) -> tuple[str, bool]:
    if role == "事实":
        return role, "2024" not in text
    if role == "语气":
        return role, "！" not in text
    return role, len(text) <= 120


def parallel_review(text: str) -> dict[str, bool]:
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(lambda role: review(text, role), ["事实", "语气", "长度"]))
    return dict(results)


def split(task: str) -> list[str]:
    return [f"{task}-收集", f"{task}-撰写", f"{task}-校对"]


def worker(subtask: str) -> str:
    return f"[{subtask}]完成"


def orchestrate(task: str) -> str:
    parts = [worker(item) for item in split(task)]
    return "；".join(parts)


def evaluate(text: str) -> tuple[bool, list[str]]:
    problems = []
    if len(text) < 20:
        problems.append("内容太短")
    if "结论" not in text:
        problems.append("缺少结论")
    return not problems, problems


def optimize(text: str, problems: list[str]) -> str:
    if "内容太短" in problems:
        text += "这里补充一段背景说明。"
    if "缺少结论" in problems:
        text += "结论：先验证再上线。"
    return text


def evaluator_optimizer(topic: str, max_rounds: int = 2) -> tuple[str, bool, int]:
    text = topic
    passed = False
    for round_no in range(1, max_rounds + 1):
        passed, problems = evaluate(text)
        if passed:
            return text, True, round_no
        text = optimize(text, problems)
    return text, passed, max_rounds


if __name__ == "__main__":
    print("1 链式：", prompt_chain("路由，评估，回炉"))
    print("2 路由：", route("我要申请退款"), route("登录不上"), route("随便聊聊"))
    print("3 并行：", parallel_review("系统在 2024 年上线，运行稳定。"))
    print("4 编排：", orchestrate("周报"))
    final, passed, rounds = evaluator_optimizer("本周完成了登录页改版。")
    print("5 回炉：", final, "通过=", passed, "轮次=", rounds)
```

### 4.3 运行与预期输出

```bash
python3 orchestration_demo.py
```

```text
1 链式： 草稿包含 要点1：路由 / 要点2：评估 / 要点3：回炉
2 路由： billing account general
3 并行： {'事实': False, '语气': True, '长度': True}
4 编排： [周报-收集]完成；[周报-撰写]完成；[周报-校对]完成
5 回炉： 本周完成了登录页改版。这里补充一段背景说明。结论：先验证再上线。 通过= True 轮次= 2
```

逐行读输出：

- 第 1 行验证链式：输入被切成三个要点，再拼成提纲，再写草稿。每一步都能单独替换。
- 第 2 行验证路由：命中关键词走专用队列，没命中走 `general`。注意最后那个「随便聊聊」不是错误，而是兜底。
- 第 3 行验证并行：`事实` 为 `False`，因为文本里出现了 2024；这正是多路审查的价值——单看语气和长度都合格。
- 第 4 行验证编排：主流程拆出三个子任务，再汇总。真实系统里每个子任务会换成一次模型调用。
- 第 5 行验证回炉：第一轮太短且缺结论，补完后第二轮通过。

### 4.4 把并行改成带超时的扇入

`ThreadPoolExecutor.map` 在某个任务卡住时会一直等，而且取结果按输入顺序串行等待——三路任务本身仍是并发执行的（4.2 节的「同时进行」说的就是这个），串行的只是「按输入顺序收结果」这一步。生产代码要给整批设一个统一截止时间，并允许部分失败：

```python
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout, as_completed


def safe_parallel(text: str, timeout: float = 2.0) -> dict[str, bool | str]:
    roles = ["事实", "语气", "长度"]
    results: dict[str, bool | str] = {}
    pool = ThreadPoolExecutor(max_workers=3)
    futures = {pool.submit(review, text, role): role for role in roles}
    try:
        for future in as_completed(futures, timeout=timeout):
            role = futures[future]
            try:
                _, ok = future.result()
                results[role] = ok
            except Exception:
                results[role] = "错误"
    except FutureTimeout:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    for future, role in futures.items():
        if role not in results:
            results[role] = "超时"
    return results
```

**为什么用 `as_completed` 而不是逐个 `result(timeout=...)`**：逐个等待会让超时累加，三路各 2 秒最坏就是 6 秒；`as_completed` 给整批一个截止时间，到点就返回。

**为什么不能只用 `with ThreadPoolExecutor(...)`**：`with` 退出时会 `shutdown(wait=True)`，仍然等待正在运行的线程，超时形同虚设。上面的写法在超时后 `shutdown(wait=False, cancel_futures=True)`，先让主流程返回。但要记住：**Python 线程无法被强杀**，真正卡死的任务仍会占用后台线程；生产环境必须给底层 HTTP 请求设超时，或用进程隔离。

**为什么允许「超时」作为结果**：汇总器如果只接受布尔值，一路超时就会让整批失败。把超时显式记成一个状态，汇总时才能决定「用剩下两路继续」还是「整批重试」。

想亲手验证，把上面的 `review` 临时换成一个慢函数：

```python
import time


def slow_review(text: str, role: str) -> tuple[str, bool]:
    time.sleep(2)
    return role, False
```

再把 `safe_parallel` 里的 `review` 改成 `slow_review`，调用 `safe_parallel("测试", timeout=0.1)`，你会看到三项都返回 `"超时"`，并且函数约 0.1 秒就返回，而不是等 2 秒。

### 4.5 常见报错排查

#### 报错 1：`RuntimeError: cannot schedule new futures after shutdown`

**原因**：线程池已经 `shutdown`，代码还在往它里面提交新任务。对已经提交的 Future 调用 `result()` 是合法的，真正会抛异常的是 `shutdown` 之后再次 `submit`。

```python
pool = ThreadPoolExecutor(max_workers=1)
future = pool.submit(lambda: 42)
pool.shutdown()
print(future.result())   # 合法：取已提交任务的结果
pool.submit(lambda: 1)   # 这里才抛 cannot schedule new futures after shutdown
```

**修复**：不要在重试逻辑里复用已经关闭的线程池；每次重试新建一个 pool，或把所有 `submit` 都放在同一个 `with` 块内。排查时先搜 `submit`，而不是先搜 `result()`。

#### 报错 2：路由永远走兜底分支

**原因**：关键词表用了全角/半角不一致的写法，或输入先被转成小写而词表没有；也可能是分类字段根本没传进来。
**修复**：在路由入口打印一次规范化后的文本与命中的关键词；把词表统一成同一套大小写与标点规则，并补一条「命中率」测试。

#### 报错 3：最多 2 轮仍不通过，但程序不报错

**原因**：循环结束后直接返回最后一版，没有把「未达标」状态传出去，调用方把「跑完 2 轮」当成「通过」。
**修复**：返回值加上 `passed` 标志；调用方必须处理 `False`，例如转人工，而不是当作成功继续发布。

#### 报错 4：并行结果顺序错乱

**原因**：用 `as_completed` 收集结果后直接按到达顺序拼接，而每一路的语义位置不同。
**修复**：用 `role -> result` 的字典按固定顺序渲染，或让每个任务返回自己的 `role` 字段再排序。

## 5. 本课自检清单与小练习

**练习 1**：给路由加一个「置信度」返回值（0~1）。低于 0.6 时转人工，高于等于 0.6 才进分支，并补两条断言。

**练习 2**：把并行审查从三路扩到五路，增加「合规」与「事实来源」两路；先写清楚汇总冲突规则，再改代码。

**练习 3**：为评估回炉加一个总 Token 预算：每轮扣减，预算不足时立即停止并返回 `budget_exhausted`。说明它和最大轮次分别防什么。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1 的关键是把「分类」与「分流」分开：

```python
def route_with_confidence(ticket: str) -> tuple[str, float]:
    hits = [queue for keyword, queue in ROUTES.items() if keyword in ticket]
    if not hits:
        return "general", 0.3
    return hits[0], 0.9
```

调用方判断 `confidence < 0.6` 就转人工。测试要覆盖「无命中」「多命中」「刚好 0.6」三种边界。

练习 2 的汇总规则可以写成：合规有一票否决权；事实来源以「能指回原文」为准；其余取多数。先写规则再写代码，避免最后变成「谁先返回听谁的」。

练习 3 在循环里维护 `budget -= estimated_tokens`，小于等于 0 时 `break` 并返回原因。最大轮次防「质量不达标」，预算防「单轮很贵但轮次没超」，两者防的不是同一件事。

</details>


> **延伸阅读**：Anthropic [Building Effective Agents](https://www.anthropic.com/engineering/building-effective-agents) 用同样的五种模式组织全文，可与本课的表格逐项对照。

## 6. 下一课预告（或结语）

五种模式解决的是「怎么排」。但排得再漂亮，输入带密钥、输出乱承诺、出了问题查不到原因，系统仍然不能上线。
下一课讲生产级三大护盾：护栏、人在回路、追踪与评测，并把这些能力接进本阶段的实战项目。
