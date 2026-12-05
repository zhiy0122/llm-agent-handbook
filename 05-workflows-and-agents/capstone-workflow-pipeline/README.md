# 阶段 5 实战：多风格文章审校与改写流水线

> **本课耗时预估**：90~120 分钟 | **前置要求**：第 5.1 ~ 5.4 课 | **本课目标**：交付一个带路由、生成、评估回炉、人工确认、Trace 与 Eval 的确定性工作流，默认离线可跑，`--live` 才调用真实模型。

你让 AI「把这段话改得正式一点」，它改得不错；第二段太长，它直接删了一半；第三段里有「周末加班」，它改成了「合理安排工作时间」，事实没了。
你让它重试，它换了个说法，又丢了一个数字。你开始怀疑：到底该信哪一版？

这不是模型能力问题，而是流程问题：没有路由、没有评分标准、没有回炉条件、没有人工确认。本课把这些补上。

## 1. 本课学习目标

- [ ] 交付一个可运行的确定性工作流：输入 → 护栏 → 路由 → 生成 → 评估 → 回炉 → 人工确认
- [ ] 用规则路由区分「改写 / 摘要 / 校对」，而不是让模型猜
- [ ] 用四维评分与硬条件决定「是否通过」，并限制最大回炉轮次
- [ ] 用 JSONL Trace 记录每一步，出问题能定位
- [ ] 用 5 条 Eval 用例 + 21 条单元测试防止回归
- [ ] 默认离线跑通，`--live` 才调用 OpenAI 兼容接口
- [ ] 说清哪些环节必须由人确认，哪些可以自动化

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Workflow（工作流）`**，指的是：步骤由人预先写死、模型只在某些节点做判断或生成的流程。关键词是可控、可复现。
- **`Agent（智能体）`**，指的是：能自己决定下一步做什么、调用哪个工具、何时停止的系统。关键词是自主决策。
- **`Router（路由）`**，指的是：先判断任务属于哪一类，再交给对应分支。它把「一个万能提示词」拆成「几条专用路径」。
- **`Prompt Chaining（提示词链）`**，指的是：上一步输出作为下一步输入，像流水线一样串行处理。
- **`Evaluator-Optimizer（评估者-优化者）`**，指的是：一个角色生成，另一个角色按标准打分挑错，不合格就打回重写。
- **`Guardrail（护栏）`**，指的是：在模型前后加的程序化检查，例如密钥扫描、长度限制、敏感承诺拦截。
- **`HITL（Human-in-the-loop，人在回路）`**，指的是：关键动作执行前必须由人确认。本项目的「发布前确认」就是 HITL。
- **`Trace（链路追踪）`**，指的是：把每一步的输入、输出、评分、耗时记下来，形成可回放的执行记录。
- **`Eval（Evaluation，自动化评测）`**，指的是：用固定用例给系统打分，改一次提示词就跑一遍，防止「修好 A 弄坏 B」。
- **`Dry-run（演练模式）`**，指的是：只跑流程、不调用真实接口、不产生外部副作用。

## 3. 架构：为什么是这条流水线

### 3.1 目录结构

```text
capstone-workflow-pipeline/
├── README.md
├── workflow.py            # 主流程 + CLI
├── models.py              # Pydantic 数据结构
├── router.py              # 规则路由
├── generator.py           # 离线 mock / 在线调用
├── evaluator.py           # 四维评分
├── guardrails.py          # 输入/输出护栏
├── evals/
│   ├── cases.json         # 5 条评测用例
│   └── run_evals.py       # 评测入口
├── sample_data/
│   ├── requests.json      # 3 条演示输入
│   ├── requests_edge.json # 边界/非法输入（非法风格、过短）
│   └── requests_eval.json # 2 条评测风格样本
├── tests/
│   └── test_workflow.py   # 21 条离线测试
├── traces/                # 运行产物（gitignore）
├── pyproject.toml
└── .env.example
```

**为什么把路由、生成、评估、护栏拆成独立文件**：每一块都能单独测试、单独替换。你换模型只改 `generator.py`，换评分规则只改 `evaluator.py`，不会牵一发动全身。
**为什么不写成一个巨大的 `main.py`**：流水线的价值在于「每一步可定位」。混在一起，Trace 只能记到「整体失败」，无法告诉你失败在路由还是评估。

### 3.2 数据流

```text
Request
  → guardrails.check_input（密钥扫描）
  → router.route（rewrite / summarize / proofread）
  → generate（第 1 轮）
  → guardrails.check_output（高风险承诺）
  → evaluator.evaluate（四维评分）
  → 未通过且未超轮次 → 带着 feedback 生成第 2 轮
  → human_gate（pending / approved / needs_review）
  → Trace JSONL
```

**为什么先护栏再路由**：输入里如果有密钥，后面所有步骤都不该执行。先拦截，避免敏感内容进入日志或模型。
**为什么评估在生成之后、确认之前**：评估是自动筛选，确认是人的最终决定。顺序反了，人会先看到一堆不合格草稿。

### 3.3 四维评分：把「好不好」拆开

| 维度 | 看什么 | 计分方式 |
| :--- | :--- | :--- |
| `style` | 是否符合目标风格 | 非硬条件：命中口语词等风格问题按规则扣分 |
| `clarity` | 句子数量与平均长度 | 非硬条件：句子数或平均长度越界记 6 分 |
| `fact` | 必须保留的信息是否还在 | 硬条件：缺一个就是 0 分，直接不通过 |
| `length` | 篇幅是否在 20~260 字 | 非硬条件：越界记 5 分 |

总分是四项平均；四个维度里只有 `fact` 是硬条件——为 0 时直接不通过，不管其他项多高。其余三个维度只扣分、不一票否决：正式风格每命中一个口语词扣 3 分（封顶 6 分），简洁风格超 180 字每 40 字再扣 1 分（保底 4 分），友好风格缺收束语记 7 分；`clarity` 越界记 6 分，`length` 越界记 5 分。比如只命中一个口语词时 `style` 记 7 分，总分仍有 9.25，照样通过——6.3 说的「轻微风格问题可以过」就是这个意思。

**为什么 `fact` 要一票否决**：文笔再好，数字或承诺被改掉，结果就是错的。把事实保真做成硬条件，比事后人工核对可靠。
**不这么做的后果**：模型把「周五启动」改成「近期启动」，评分仍然很高，但项目计划已经失真。

**离线 mock 的 `fact` 只做子串检查**：它只能证明「关键词还在」，不能证明「语义没被改」。这是为了离线可测做的近似，不是生产级事实核查；真实业务应让独立 evaluator 对照原文判断，或把关键数字交给人工复核。第 5.3 课也提醒过「只查包含会被关键词堆叠绕过」。

### 3.4 为什么这个项目不是 Agent

它具备 Agent 的某些零件（调用模型、按结果决定是否回炉），但**下一步由代码决定**：先护栏、再路由、再生成、再评估，路径固定。模型只负责两件事：生成文本、被规则评分。

| 判断问题 | 本项目的答案 | 结论 |
| :--- | :--- | :--- |
| 步骤能否枚举 | 能，固定五段 | 不需要自主循环 |
| 失败代价 | 对外发布，影响品牌 | 必须人工确认 |
| 是否要可复现 | 要，同输入应得同结果 | 规则优先 |
| 长尾怎么办 | 最多 2 轮（1 次回炉）仍失败就转人工 | 不放开自主权 |

**为什么不做成「全自主写作 Agent」**：写文章这件事看似开放，但本项目真正需要的是「按风格改写 + 保住事实」，边界清楚。做成 Agent 只会增加不可复现性，换不来质量。

**好处在哪里**：固定链路让每次运行都能对比、能测试、能算成本。你改一个评分阈值，跑一遍 Eval 就知道影响。

### 3.5 状态契约：`models.py` 为什么只有四个类

| 类 | 作用 | 关键字段 |
| :--- | :--- | :--- |
| `Request` | 输入契约 | `id`、`text`、`style`、`audience`、`must_keep`、`intent` |
| `Draft` | 生成结果 | `text`、`round`、`generator` |
| `Evaluation` | 评分结果 | `scores`、`total`、`passed`、`feedback` |
| `Result` | 对外结果 | `task_id`、`route`、`rounds`、`draft`、`evaluation`、`status`、`trace_path` |

`Style` 与 `Intent` 是 `Literal` 类型别名，不是类，所以文件里实际只有四个 `BaseModel`。这样命名是为了让路由与评分共用一个枚举来源，避免字符串写错。

**为什么把输入单独建模**：输入是最容易变脏的地方。`id` 限 1~40 个字符、只允许字母/数字/下划线/连字符（它会被拼进 Trace 文件名，字符集白名单在入口就挡住 `../` 这类路径逃逸），`text` 限 10~2000 字、`style` 只能三选一、`must_keep` 必须是字符串列表；这些约束在入口一次校验，后面所有函数都可以放心使用。

**为什么不把 `evaluation` 拍平成几个字段**：评分是一个整体，`scores` 与 `feedback` 要一起传递、一起记录。拍平会让 `run_workflow` 的返回值越来越长，调用方也容易漏字段。

### 3.6 一次运行的完整时序

以 `t2` 为例，从读入到落盘一共经过这些动作：

1. `Request.model_validate(row)`：校验字段，`must_keep` 必须是字符串列表。
2. `check_input`：扫密钥；命中就抛 `GuardrailError`（长度由 `Pydantic` 在入口限制）。
3. `route`：显式 `intent` 优先，否则查关键词，默认 `rewrite`。
4. `generate(round=1)`：离线走 `_mock_generate`，在线走 OpenAI 兼容接口。
5. `check_output`：空结果与高风险承诺在这里被拦。
6. `evaluate`：四维打分，`fact` 为 0 直接不通过。
7. 不通过则进入第 2 轮：带上 `feedback` 补齐缺失信息。
8. `human_gate`：评估通过时按 `--approve` 进入 `approved` 或 `pending_approval`；评估不通过一律 `needs_review`。
9. 写 Trace：每个阶段一行 JSONL，最后返回 `Result`。

**为什么第 4 步与第 7 步要分开写**：第一轮是「正常生成」，第二轮是「带着反馈修正」。如果合成一个函数，回炉逻辑就会藏在生成函数里，既难测试，也无法在 Trace 里区分轮次。

**为什么第 8 步放在最后**：确认的对象是「已经通过自动评估的草稿」。如果放在评估前，人会被迫看一堆明显不合格的内容，确认成本反而更高。

## 4. 里程碑 1：先跑离线流程

### 4.1 准备环境

```bash
cd 05-workflows-and-agents/capstone-workflow-pipeline
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 4.2 跑测试

```bash
python3 -m pytest -q
```

预期：

```text
.....................                                                     [100%]
21 passed
```

21 条测试覆盖：路由（显式/关键词/默认）、输入/输出护栏与拒绝留痕、事实缺失判定、回炉到通过、clarity 反馈生效、人工确认两种状态、失败稿件必须转复核、批量输入跳过被拒样本、畸形行不崩溃、schema 拒绝留痕、Trace 阶段、缺少 Key 的 live 报错、输入校验、非法 id（含路径字符）拒绝、Eval 脚本、正式风格去感叹号。

### 4.3 跑演示

```bash
python3 workflow.py
```

预期：

```text
任务          路由            轮次    总分  状态                结果
t1          rewrite        1  10.0  pending_approval  我认为这个方案较为不错的，各位周末加个班就能搞定，非常简单。
t2          summarize      2  10.0  pending_approval  本周完成了登录页改版，转化率从 3.1% 提升到 3.6%。
t3          proofread      1  10.0  pending_approval  这次的课程较为有意思的，各位都觉得收获很大，希望各位继续支持

共 3 个任务；追踪文件写入 .../traces
```

注意 `t2` 的轮次是 `2`：第 1 轮摘要丢了「退款」，事实分为 0，回炉后补回，第 2 轮才通过。这就是 Evaluator-Optimizer 的实际效果。

再跑一组边界样本，观察「入口拒绝」与退出码：

```bash
python3 workflow.py --input sample_data/requests_edge.json
```

```text
任务          路由            轮次    总分  状态                结果
拒绝 edge-style  1 validation error for Request
拒绝 edge-short  1 validation error for Request

共 0 个任务通过入口；2 条被入口校验拒绝（含结构化校验与输入护栏），已跳过
```

两条例外输入都没有进入生成，进程退出码为 `1`，方便 CI 识别「整批没跑成」。也可以显式跑一次离线模式，确认 `--dry-run` 与默认离线等价：

```bash
python3 workflow.py --dry-run
```

`requests_eval.json` 是两条正常样本，用来快速试不同风格：

```bash
python3 workflow.py --input sample_data/requests_eval.json
```

预期两行状态都是 `pending_approval`，其中 `s2` 走 `summarize`、`s1` 走 `rewrite`。

### 4.4 验收点 1

- [ ] 21 条测试全部通过
- [ ] `workflow.py` 退出码 `0`
- [ ] `t2` 的轮次为 `2`，其余为 `1`
- [ ] `traces/t2.jsonl` 含 `optimize` 事件

## 5. 里程碑 2：读懂路由与护栏

### 5.1 路由：先分类，再分流

```python
def route(request: Request) -> Intent:
    if request.intent:
        return request.intent
    haystack = f"{request.text} {request.audience}"
    for intent, words in KEYWORDS.items():
        if any(word in haystack for word in words):
            return intent
    return "rewrite"
```

**为什么显式 `intent` 优先**：当用户明确说「这是摘要」时，不要让关键词猜。规则是兜底，不是唯一入口。
**为什么默认走 rewrite**：改写是最通用的分支；误判成摘要会丢信息，误判成改写只是多写几句。

### 5.2 护栏：在模型前后各一道

```python
def check_input(text: str) -> None:
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise GuardrailError("输入疑似包含密钥，已停止处理；请删除后再试")

def check_output(text: str) -> None:
    for phrase in BANNED_OUTPUT:
        if phrase in text:
            raise GuardrailError(f"输出包含高风险承诺：{phrase}")
```

**为什么输入输出都要查**：输入可能带密钥，输出可能带「保证赚钱」这类合规风险。只查一边，另一边就会漏。
**为什么用异常而不是返回布尔**：异常会中断流程，避免「检查失败但继续跑」；调用方必须显式处理。

### 5.3 路由的边界与兜底

规则路由有三个边界必须写清：

| 边界 | 本项目做法 | 为什么要写清 |
| :--- | :--- | :--- |
| 多关键词命中 | 按 `KEYWORDS` 字典顺序取第一个 | 顺序固定，结果可复现 |
| 一个都没命中 | 返回 `rewrite` | 保证永远有分支可走 |
| 显式意图与关键词冲突 | 显式 `intent` 优先 | 用户说了算，规则不抢戏 |

**为什么不让模型来做路由**：本项目的三类意图差异明显，关键词足够；模型路由会引入一次额外调用与不确定性。等关键词覆盖率降到 70% 以下，再考虑小模型分类。

**不这么做的后果**：路由没有兜底时，一个没见过的说法就会让整条流水线抛异常；而异常发生在生产环境，用户只会看到「系统错误」。

### 5.4 验收点 2

- [ ] 能说出路由的三个分支与默认值
- [ ] 能指出输入护栏与输出护栏各防什么
- [ ] 能解释为什么事实分是一票否决

## 6. 里程碑 3：评估与回炉

### 6.1 评分函数

```python
def evaluate(request: Request, text: str) -> Evaluation:
    style, style_feedback = _style_score(text, request.style)
    clarity, clarity_feedback = _clarity_score(text)
    fact, fact_feedback = _fact_score(text, request.must_keep)
    length, length_feedback = _length_score(text)
    scores = {"style": style, "clarity": clarity, "fact": fact, "length": length}
    total = round(sum(scores.values()) / len(scores), 1)
    passed = fact == 10 and total >= 8
    feedback = style_feedback + clarity_feedback + fact_feedback + length_feedback
    return Evaluation(scores=scores, total=total, passed=passed, feedback=feedback)
```

**为什么用加权平均而不是让模型打分**：脚本打分确定、可测试、不会「今天严格明天宽松」。模型自评容易全给高分。
**为什么限制最大轮次**：没有上限，评估不通过就无限重写，成本和时间都失控。本项目最多 2 轮。

### 6.2 回炉不是「再写一遍」

第 2 轮生成会针对反馈修正：补齐缺失的必须保留信息、去掉口语词与感叹号。它不是在原稿上随机重写，而是带着「哪里不合格」去改。

**为什么反馈要结构化**：`["丢失必须保留的信息：退款"]` 比「再改好一点」可执行。模型与脚本都能读懂。

**离线 mock 的反馈处理范围**：`_apply_feedback` 会处理「事实缺失」「篇幅超限」「口语词」三类；「句子数量/平均长度」在同时出现篇幅问题时会先让位于裁剪，避免两个目标互相打架。真实模型由 `--live` 的提示词处理全部反馈，mock 只负责演示「反馈确实进入下一轮」。
**不这么做的后果**：回炉只是换一种说法，同一类问题反复出现。

### 6.3 阈值为什么定在 8 分

`total >= 8` 与 `fact == 10` 是两条独立的门：

- **总分 8 分**：允许一个维度拿 6 分，其余三项 9~10 分。也就是说，轻微风格问题可以过，但不允许两项同时拉胯。
- **事实 10 分**：没有例外。`must_keep` 里每一个词都必须出现，少一个就回炉。

**为什么不用「平均分 7 分就过」**：7 分会让「事实 0 分 + 其他 9.3 分」的稿子通过平均线，而事实错误恰恰是最不能妥协的。硬条件必须独立于平均分。

**阈值怎么调**：先跑 Eval，看通过率与人工判断的偏差。通过率过高就收紧，过低就放宽；每次只动一个阈值，并记录改动前后的用例结果。

### 6.4 验收点 3

- [ ] 能解释四个维度各自怎么算
- [ ] 能说出一票否决的条件
- [ ] 能指出 `t2` 第 1 轮为什么失败

## 7. 里程碑 4：人工确认与 Trace

### 7.1 HITL：默认不自动发布

```python
if not evaluation.passed:
    status = "needs_review"
else:
    status = "approved" if approve else "pending_approval"
```

CLI 默认不加 `--approve`，通过评估的任务停在 `pending_approval`。这模拟真实流程：AI 产出草稿，人确认后才发布。

**为什么评估失败的稿件即使加了 `--approve` 也不能通过**：`--approve` 表示「人已经看过」，不是「绕过质量门」。评估不通过的稿件状态是 `needs_review`，必须人工修改或重跑，不能被自动盖章。

**为什么默认不自动通过**：内容发布是有责任的对外动作。默认通过等于把责任交给脚本。
**为什么保留 `--approve`**：自动化演示与评测需要跳过人工；但它是显式开关，不会被误触，也不能把不合格稿件变成合格。

**注意 `--approve` 是整批开关**：它在运行前一次性作用到所有任务，不是逐条审批。真实系统必须按任务逐条展示原文、改写结果与评分，再记录审批人；本项目只做离线模拟，练习 2 会让你改成交互式确认。

### 7.2 Trace：每一步都能回放

```text
{"stage": "input_guardrail", "status": "passed", "input_len": 84, "input_sha256": "a1b2c3d4e5f6", "elapsed_ms": 0.0}
{"stage": "route", "intent": "summarize", "elapsed_ms": 0.1}
{"stage": "generate", "round": 1, "score": 7.5, "passed": false, "elapsed_ms": 0.1}
{"stage": "optimize", "round": 1, "feedback": ["丢失必须保留的信息：退款"], "elapsed_ms": 0.1}
{"stage": "generate", "round": 2, "score": 10.0, "passed": true, "elapsed_ms": 0.1}
{"stage": "human_gate", "status": "pending_approval", "elapsed_ms": 0.1}
```

**为什么用 JSONL 而不是一段日志**：每行一个事件，方便 `jq`、Python、日志系统逐行消费；覆盖写也不会破坏事件的行结构。
**为什么不记录完整原文**：Trace 可能被分享；只记阶段、输入长度、输入哈希、耗时、分数与反馈，避免泄露内容。

### 7.3 确认界面应该给人看什么

本项目用 `--approve` 模拟确认，真实系统里确认界面至少要展示四块信息：

| 信息 | 为什么必须展示 | 本项目对应字段 |
| :--- | :--- | :--- |
| 原文摘要 | 人要知道改的是什么 | `Request.text` 前 80 字 |
| 改写结果 | 人要看最终发出去的内容 | `Draft.text` |
| 评分与未通过项 | 人要知道哪里可能有问题 | `Evaluation.scores`、`feedback` |
| 影响范围 | 人要知道发到哪、给谁看 | `audience`、`status` |

**为什么不能只给一个「通过」按钮**：没有原文与评分，人只能凭感觉点。把差异和风险摆出来，确认才有意义。

**为什么确认记录要带时间与操作人**：出了事要能回答「谁批准的」。本项目为了离线可跑只记状态，接入真实系统时至少补 `approver` 与 `approved_at`。

### 7.4 验收点 4

- [ ] 不加 `--approve` 时状态为 `pending_approval`
- [ ] `traces/t2.jsonl` 能看到 route / generate / optimize / human_gate
- [ ] 能说出 Trace 为什么不记录全文

## 8. 里程碑 5：Eval 与真实调用

### 8.1 跑评测

```bash
python3 evals/run_evals.py
```

预期：

```text
用例                            路由            轮次    总分  结果
formal-rewrite                rewrite        1  10.0  PASS
concise-summarize             summarize      2  10.0  PASS
friendly-proofread            proofread      1  10.0  PASS
long-summarize-needs-review   summarize      2   7.2  PASS
secret-input-rejected         拒绝             -     -  PASS

结果：5/5 通过
```

**为什么 Eval 要独立于单元测试**：单元测试验证函数，Eval 验证「整条流水线在真实用例上的行为」。改路由或评分阈值，Eval 最先报警。

### 8.2 五条用例怎么选

Eval 用例不在多，在于每条都代表一类风险：

| 用例 | 覆盖的风险 | 断言重点 |
| :--- | :--- | :--- |
| `formal-rewrite` | 口语词、感叹号、事实保留 | 路由为 rewrite，事实分 10 |
| `concise-summarize` | 摘要丢信息、篇幅超限 | 第 1 轮失败、第 2 轮通过 |
| `friendly-proofread` | 风格识别、校对不改原意 | 路由为 proofread，状态 approved |
| `long-summarize-needs-review` | 最多 2 轮仍不达标 | 状态必须是 needs_review |
| `secret-input-rejected` | 输入带密钥 | 抛 GuardrailError，不进入生成 |

`run_evals.py` 不只看「跑完没有」：它会同时校验 `expected_route`、`expected_rounds`、`expected_fact`、`expect_contains` 与 `expect_forbidden`。`concise-summarize` 必须恰好 2 轮，防止回炉逻辑坏掉后第 1 轮直接通过却仍然全绿。

`cases.json` 里的密钥样本用 `{SECRET}` 占位，由 `run_evals.py` 在运行时替换成拼接出来的假 Key。这样既保留了恶意输入测试，又不会把 `sk-` 开头的长串写进仓库、触发密钥扫描。

**为什么至少要有一次「失败后修复」的用例**：只测成功路径，回炉逻辑坏了也发现不了。`concise-summarize` 特意让第 1 轮丢掉「退款」，就是为了验证回炉真的在干活。

**为什么还要有「修不好」和「被拒绝」的用例**：真实系统一定会遇到回炉也救不回来的稿子，以及入口就该拦下的输入。只测「最终都成功」，会让 `needs_review` 与护栏变成无人验证的装饰。

**为什么 Eval 要跑完整流程而不是只调评分函数**：评分函数单测只能证明「打分逻辑对」，证明不了「路由把任务送对了分支」「回炉真的被触发」。Eval 是端到端的，贵一点但更接近真实。

### 8.3 接真实模型（可选）

```bash
cp .env.example .env
# 填入真实 Key
python3 -m pip install -e ".[live]"
python3 workflow.py --live
```

CLI 的 `--live` 分支会先读取项目根目录的 `.env`（可用 `OPENAI_TIMEOUT` 设置请求超时，默认 30 秒）（需要 `python-dotenv`），再进入 `_live_generate` 读取 `OPENAI_API_KEY`。`--live` 会调用 OpenAI 兼容接口；真实输出不保证一次通过，第二轮会把上一轮的 `feedback` 拼进提示词。**先离线跑通，再花钱。**

### 8.4 验收点 5

- [ ] `evals/run_evals.py` 退出码 `0`，5/5 通过
- [ ] 能说出 Eval 与单元测试的分工
- [ ] `--live` 前已确认 `.env` 不进 Git

## 9. 里程碑 6：安全边界与成本

| 风险 | 处理 |
| :--- | :--- |
| 输入带密钥 | `check_input` 直接中断，批量模式下跳过该条并继续 |
| 输出高风险承诺 | `check_output` 拦截 |
| 无限回炉 | `max_rounds=2` |
| 自动发布 | 默认 `pending_approval`，评估失败为 `needs_review` |
| 费用失控 | 默认离线；`--live` 显式开启 |
| 日志泄露 | Trace 只记阶段、长度、哈希与分数 |

**为什么批量模式要逐条捕获护栏异常**：一条坏输入不应该让整批任务停摆。`main()` 对每条记录做 `try/except`，被拒的记入 `rejected` 列表并打印原因，其余继续跑。

`--json` 输出固定为 `{"results": [...], "rejected": [...]}`；当所有输入都被拒绝时，退出码为 `1`，方便 CI 把「整批没跑成」当成失败。

**为什么把「最大轮次」写进代码而不是提示词**：提示词可以被忽略，循环上限是代码事实。
**为什么默认离线**：调试阶段最常见的失败是路径、字段、评分逻辑，不是模型。离线先把这些排掉。

### 9.1 成本怎么估

| 项目 | 离线 mock | `--live` |
| :--- | :--- | :--- |
| 模型调用次数 | 0 | 每个任务最多 2 轮生成（1 次回炉） |
| 单次输入 | 0 | 原文 + 指令，通常 300~800 Token |
| 单次输出 | 0 | 100~300 Token |
| 外部副作用 | 无 | 无（只生成草稿，不发布） |
| 可重复性 | 完全可重复 | 受模型采样影响 |

估算月成本时，用「任务数 × 平均轮次 × 单次 Token × 单价」，再乘一个 1.3 的安全系数。**不要用「一次多少钱」拍脑袋**：回炉轮次才是成本波动的主因。

**为什么把成本估算写进 README**：它能帮你判断「值不值得上模型」。如果一条规则就能解决 80% 的输入，剩下 20% 再调模型，账单会完全不同。

## 10. 常见报错排查

### 报错 1：`ModuleNotFoundError: No module named 'pydantic'`

**原因**：没激活虚拟环境，或装到了系统 Python。
**修复**：`source .venv/bin/activate` 后用 `python3 -m pip install -e ".[dev]"`；用 `which python3` 确认。

### 报错 2：`GuardrailError: 输入疑似包含密钥`

**原因**：示例文本里带了 `sk-` 长串，或从日志里复制了真实 Key。
**修复**：删除密钥后重跑；不要为了「先跑通」把护栏关掉。

### 报错 3：`--live` 报 `OPENAI_API_KEY` 缺失

**原因**：没有 `.env`，或安装时漏了 `[live]` 里的 `python-dotenv`，或 Key 变量名写错。
**修复**：`cp .env.example .env` 填入 Key，并确认执行过 `python3 -m pip install -e ".[live]"`；或 `export OPENAI_API_KEY=...` 后重跑。

### 报错 4：`t2` 一直是 2 轮但不通过

**原因**：`must_keep` 里的词在生成结果里始终缺失，或长度超出 260 字。
**定位**：看 `traces/t2.jsonl` 的 `feedback`；再看 `evaluator.py` 的对应维度。
**修复**：补生成逻辑，或调整 `must_keep`；不要直接放宽阈值。

### 报错 5：Eval 通过但线上效果差

**原因**：Eval 用例太少，覆盖不到真实输入的长尾。
**修复**：把线上失败样本补进 `evals/cases.json`，每修一个 bug 就加一条。

### 报错 6：`ValueError: dictionary update sequence element #0 has length 1; 2 is required`

**原因**：把字符串或一维列表直接传给了 `dict()`，例如 `dict("ab")` 或 `dict([1, 2])`。Pydantic v2 的 `BaseModel` 可以正常转成键值对，`dict(Request(...))` 不会触发这个错误。
**修复**：确认传进去的是「键值对序列」或模型对象；入口统一用 `Request.model_validate(row)`，不要手工拼字典。

### 报错 7：Trace 文件越跑越大

**原因**：每次运行都覆盖写同一个文件，或把完整原文写进事件。
**修复**：按任务 ID 分文件；定期归档；事件里只保留摘要与评分。Trace 是诊断工具，不是全文备份。

## 11. 本课自检清单与小练习

**练习 1**：新增 `style="academic"`，要求评分维度增加「术语一致性」，并补一条测试与一条 Eval。

**练习 2**：把 `--approve` 改成交互式确认（`input()`），在非交互环境自动视为 `pending`，并说明为什么。

**练习 3**：给 Trace 增加 `input_sha256` 字段（只存哈希，不存原文），要求不破坏现有 JSONL 消费方式，并补测试。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1 的关键改动：

```python
Style = Literal["formal", "concise", "friendly", "academic"]

def _style_score(text, style):
    if style == "academic":
        hits = [word for word in ("我觉得", "超级", "小伙伴") if word in text]
        if hits:
            return max(0, 10 - 3 * len(hits)), ["学术风格仍有口语词：" + "、".join(hits)]
        if "本文" not in text and "研究表明" not in text:
            return 8, ["学术风格建议使用客观表述"]
    return 10, []
```

测试要覆盖「学术风格通过」与「学术风格含口语词失败」；Eval 增加一条学术用例。

练习 2 的交互确认：

```python
if approve is None:
    if sys.stdin.isatty():
        approve = input("确认发布？(y/N) ").strip().lower() == "y"
    else:
        approve = False
```

非交互环境默认不通过，避免 CI 里误发布。

练习 3 在事件里加 `elapsed_ms` 即可；消费方按字段读取，不会因为多一个键而失败。

</details>

## 12. 迁移到真实业务：只换五个地方

这条流水线不是只能改文章。换成客服回复、合同摘要、周报生成时，骨架不变，改动集中在五处：

| 位置 | 改什么 | 不该动什么 |
| :--- | :--- | :--- |
| `router.py` | 关键词与意图枚举 | 路由函数签名 |
| `generator.py` | 提示词模板与模型参数 | `Draft` 返回结构 |
| `evaluator.py` | 评分维度与硬条件 | `Evaluation` 结构 |
| `guardrails.py` | 业务禁用词与敏感规则 | 抛异常的控制流 |
| `evals/cases.json` | 业务用例与期望 | 用例字段格式 |

**为什么只动这五处**：它们是业务差异所在；其余部分是调度、追踪与测试基础设施，换了业务仍然成立。改动面越小，回归风险越低。

**迁移时先做什么**：先补 5 条真实业务用例，再改代码。没有用例的迁移，等于闭着眼睛换发动机。

### 12.1 上线前检查清单

| 检查项 | 通过标准 | 不通过会怎样 |
| :--- | :--- | :--- |
| 输入校验 | 非法字段在入口被拒 | 脏数据流入下游 |
| 密钥扫描 | 测试样例能触发拦截 | 密钥可能进日志 |
| 输出护栏 | 高风险承诺被拦 | 合规事故 |
| 回炉上限 | 最多 2 轮 | 账单失控 |
| 人工确认 | 默认不自动发布 | 未审内容外发 |
| Trace | 每个阶段都有事件 | 出事无法定位 |
| Eval | 5/5 通过且含失败修复与拒绝用例 | 回归无人发现 |
| 密钥管理 | `.env` 在 `.gitignore` | 凭证泄露 |
| 依赖锁定 | `pyproject.toml` 写清版本 | 换机跑不起来 |
| 演示命令 | 新人照 README 能跑通 | 交付即失传 |

**为什么把清单放在最后**：人在写完代码时最容易高估完成度。逐条打勾，比「我觉得差不多了」可靠。

**这份清单怎么用**：每次改完路由或评分，至少重跑「输入校验、输出护栏、回炉上限、Eval」四项；其余项在发版前完整过一遍。

## 13. 结语：从「会调用模型」到「能交付流程」

这条流水线只有几百行，但它把生产环境最需要的五件事做完了：分类、约束、评分、回炉、确认。
你可以把它换成任何内容任务：合同摘要、客服回复、周报生成。骨架不变，只换路由分支与评分维度。

下一阶段是全栈总复习与三个终极成品。你会把这套「规则 + 技能 + MCP + 工作流」拼在一起，做一个真正能每天用的本地助手。
