# 第 1.3 课：上下文工程与双 API 协议——注意力是有限预算

> **本课耗时预估**：25~30 分钟 | **前置要求**：第 1.1、1.2 课 | **本课目标**：能判断「什么该放进上下文」，并写对 OpenAI 兼容接口与 Anthropic Messages API 两套请求，不再把两家的字段混用。

你把一份 30 页的产品文档整段粘进对话，问「第三章里的退款条件是什么」。模型回答得头头是道，但引用的却是第七章的内容。
你又开了一轮对话，把同样的文档再贴一次，这次它干脆说「文档中没有相关信息」。
文档没变、模型没变，变的是**上下文的位置与长度**——而这两件事，恰恰是提示词工程里最少被讲清楚的部分。

## 1. 本课学习目标

- [ ] 能说清上下文窗口、注意力预算、上下文腐烂三者的关系
- [ ] 能用「分层 + 裁剪 + 复述」三步，把长对话控制在有效范围内
- [ ] 能判断什么时候需要 RAG，而不是把整份资料塞进去
- [ ] 能写出结构正确的 OpenAI 兼容请求体与 Anthropic Messages 请求体
- [ ] 能指出两家协议在 `system`、工具调用、鉴权头上的差异，并避免混用

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Context Window（上下文窗口）`**，指的是：模型一次调用能「同时看见」的 Token 总量，包含系统规则、历史对话、检索资料与本次问题。超出窗口后通常直接报错（例如 400 `context_length_exceeded`）；是否自动截断取决于客户端或服务端实现，不要假设它会替你保留最重要的部分。
- **`Context Engineering（上下文工程）`**，指的是：决定「每一步该让模型看见什么」的工程实践。它不是把资料堆满，而是像编辑一样筛选、排序、压缩。
- **`Attention Budget（注意力预算）`**，指的是：把上下文窗口理解成一份有限预算。模型对长文本不同位置的关注度并不均匀，塞得越满，单位内容分到的注意力越少。
- **`Context Rot（上下文腐烂）`**，指的是：上下文越长、越杂，模型抓重点的能力越差，出现「信息都在，但用错或漏用」的现象。
- **`Lost in the Middle（中间遗失）`**，指的是：长上下文中，位于开头与结尾的信息更容易被利用，中间部分最容易被忽略。这是多篇评测论文反复观察到的现象。
- **`RAG（Retrieval-Augmented Generation，检索增强生成，通俗理解为「开卷考试」）`**，指的是：先从知识库里检索出相关片段，再让模型基于片段回答，而不是把整库内容塞进提示词。
- **`Tool Prompting（工具提示）`**，指的是：用结构化的工具描述（名称、用途、参数 schema）告诉模型「你能调用什么」。这里的 schema 指 JSON Schema，用字段名、类型、必填项描述参数结构。工具描述本身也占 Token，工具越多，注意力越分散。
- **`Top-K（前 K 个）`**，指的是：检索时只取相似度最高的前 K 条结果，常见取值 3~5。K 太大引入噪音，太小可能漏掉关键段落。
- **`OpenAI-Compatible API（OpenAI 兼容接口）`**，指的是：沿用 OpenAI 请求/响应格式的服务，端点通常是 `/v1/chat/completions`。DeepSeek、本地推理引擎（如 vLLM）等大量服务都兼容它。
- **`Messages API（Anthropic 消息接口）`**，指的是：Claude 官方接口，端点为 `/v1/messages`。`system` 是顶层字段，工具调用用 `tool_use` / `tool_result` 内容块。
- **`x-api-key`**，指的是：Anthropic 的旧式兼容鉴权头。当前（2026-10-21 版起）官方主推 `Authorization: Bearer <key>`，`x-api-key` 仍被接受；不能互换的是 **Key 本身**——OpenAI 的 Key 调不了 Claude。
- **`SSE（Server-Sent Events，服务器推送事件）`**，指的是：一条 HTTP 长连接上持续下发事件的协议。流式输出基于它；MCP（Model Context Protocol，模型上下文协议，阶段 4 详讲）的 Streamable HTTP 传输也用到它。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 上下文是分层预算，不是垃圾桶

把一次请求里的内容按「稳定性」分层，你就能决定谁该留、谁该删：

| 层级 | 内容 | 稳定性 | 处理策略 |
| :--- | :--- | :---: | :--- |
| 第 1 层 | 系统规则、身份、边界 | 最高 | 常驻，精简到能背下来 |
| 第 2 层 | 项目约定、术语表 | 高 | 常驻或按项目加载 |
| 第 3 层 | 本次任务指令 | 中 | 每次重写，放在靠近结尾处 |
| 第 4 层 | 素材（文档、代码、记录） | 低 | 只放相关片段，必要时检索 |
| 第 5 层 | 历史对话 | 最低 | 摘要、裁剪，保留结论与未决问题 |

**为什么按稳定性分层**：稳定内容可以复用、可以缓存；易变内容每次都要重新计算注意力。把最稳定的放最前、最关键的放最后，是成本与效果的折中。
**不这么做会引起什么错误**：历史对话越滚越长，系统规则被挤到最前面却逐渐「失效」，模型开始用早期的临时要求回答后期的问题。
**好处在哪里**：分层之后，稳定规则可以复用与缓存，易变素材可以按需替换；排查时也能逐层排除，而不是面对一整段混杂文本。

### 3.2 注意力预算：为什么「全塞进去」反而更差

先记住一个结论：**上下文长度增加，不等于有效信息增加**。

- 模型对长文本的利用并不均匀，开头与结尾通常更好，中间容易被跳过。
- 无关内容会稀释注意力：一段 5000 字的背景里只有 200 字有用，模型可能连那 200 字都抓不准。
- 长上下文还会带来延迟与费用上升，且更容易出现「自信地用错段落」。

三个可立即执行的动作：

1. **先检索再提问**：只把与问题最相关的 3~5 段放进 `<context>`，并附来源标识。
2. **指令前后各放一次**：关键要求放在开头与结尾，中间放素材。结尾那次用一句话重申。
3. **历史对话做摘要**：保留「已确认的结论、未决问题、用户偏好」，删掉寒暄与重复解释。

**好处在哪里**：同样的窗口能装下更多「有效信息」，而不是更多「曾经说过的话」；延迟和费用也会随之下降。

❌ 错误做法：

```text
（贴入 30 页文档）
以上是全部资料，请回答问题。
```

✅ 正确做法：

```text
<context source="产品文档 v3 第 3.2 节">
退款条件：签收后 7 日内可无理由退款；定制商品除外。
</context>

<question>定制商品能不能 7 天无理由退款？</question>

只依据 <context> 回答；找不到依据就写「资料未覆盖」。
```

### 3.2.1 一次真实的上下文裁剪

假设你有一份 6 万字的员工手册，用户问「年假能不能跨年」。
直接把全文塞进去，输入大约 3.7 万 Token，模型仍可能在第三章和第九章之间串台。
按下面三步裁剪，通常能把输入压到 1000 Token 以内：

| 步骤 | 动作 | 判断依据 |
| :--- | :--- | :--- |
| 1. 定位 | 用关键词「年假」「跨年」「结转」检索，命中 3 个段落 | 问题里的名词就是检索词 |
| 2. 扩边 | 每段向前后各取一个小节，避免断章取义 | 条款常依赖上一节的适用范围 |
| 3. 标注 | 给每段加 `<section source="第 5.3 节">` | 让模型能引用，方便你核对 |

裁剪后的提示词长这样：

```text
<section source="员工手册 第 5.3 节">
年假原则上应在当年度使用完毕。因工作原因未使用的，经部门负责人批准后可结转至次年第一季度。
</section>

<section source="员工手册 第 5.4 节">
结转年假须在次年 3 月 31 日前使用，逾期作废，不折算工资。
</section>

<question>年假能不能跨年？能跨到什么时候？</question>

只依据以上 section 回答，并标注引用的 section。
```

**为什么这一步不能省**：裁剪不是「偷懒少给资料」，而是把「找资料」和「读资料」拆开。检索阶段可以粗糙，阅读阶段必须精准。
**不这么做会引起什么错误**：模型在 6 万字里「大致记得」有年假条款，于是给出一个方向正确、细节错误的答案——这种错误比明确说「不知道」更难发现。

### 3.3 RAG：把「背下来」换成「查得到」

RAG 的核心不是向量数据库，而是**先缩小范围，再让模型阅读**。一个最小可用的 RAG 流程只有四步：

```text
文档 → 切块 → 检索（关键词或向量） → 把 Top-K 片段放进 <context>
```

**什么时候该上 RAG**：

| 场景 | 直接塞上下文 | 上 RAG |
| :--- | :---: | :---: |
| 资料少于 3 页、问题集中 | ✅ | 不必 |
| 资料几十页、每次只问一小块 | ❌ | ✅ |
| 资料会更新、需要引用来源 | ❌ | ✅ |
| 需要跨多个文档对比 | 勉强 | ✅ |

**为什么不能只靠长上下文**：窗口再大也有上限，且「能放下」不等于「能用好」。检索的价值是把「找」和「读」分开，让模型只负责读。

### 3.4 工具提示：工具越多，模型越容易选错

每个工具都要在上下文里占一段描述：名称、用途、参数 schema、必填项。十个工具就是十段说明，模型的注意力被切成十份。

三条实践原则：

1. **只挂当前任务需要的工具**。整理文件时不需要「发送邮件」。
2. **描述写「什么时候用」，不只写「是什么」**。`search_notes` 的说明应包含「当用户问过去记录过的内容时使用」。
3. **参数用枚举收窄**。`priority: Literal["high","medium","low"]` 比 `priority: string` 可靠得多。

### 3.5 双协议对照：同一件事，两种写法

| 维度 | OpenAI 兼容接口 | Anthropic Messages API |
| :--- | :--- | :--- |
| 端点 | `POST {base_url}/chat/completions` | `POST https://api.anthropic.com/v1/messages` |
| 鉴权 | `Authorization: Bearer <key>` | `Authorization: Bearer <key>`（当前官方主推）；`x-api-key: <key>` 为旧式兼容头，仍可用 |
| 版本头 | 无 | `anthropic-version: 2026-10-21`（必填，取当前 API 版本） |
| 系统规则 | `messages` 中 `role: "system"` | 顶层 `system` 字段 |
| 消息角色 | `system` / `user` / `assistant` / `tool` | `user` / `assistant` |
| 工具定义 | `tools[].function.{name,description,parameters}` | `tools[].{name,description,input_schema}` |
| 模型请求工具 | `message.tool_calls[]` | `content[]` 中的 `tool_use` 块 |
| 工具结果回传 | `role: "tool"` + `tool_call_id` | `user` 消息中的 `tool_result` 块 |
| `max_tokens` | 兼容服务普遍接受；OpenAI 官方新推理模型要求 `max_completion_tokens` | **必填** |
| `temperature` | 普通模型支持；OpenAI o 系列/GPT-5 系推理模型仅接受默认值 1，传其他值（含 0）会返回 400 | 当前 API（2026-10-21）已移除，发送会返回 400 |
| 流式 | `stream: true`，SSE | `stream: true`，SSE |

一个最常见的混用错误：把 Anthropic 的 `system` 放进 `messages`，得到一个 400。鉴权头反而是两家里最像的部分——2026-10-21 版起 Anthropic 同样主推 `Authorization: Bearer <key>`（`x-api-key` 降为旧式兼容头）；真正不能互换的是 **Key 本身**：OpenAI 的 Key 调不了 Claude，反过来也一样。

### 3.6 两段可直接对照的请求

OpenAI 兼容：

```bash
curl https://api.deepseek.com/v1/chat/completions \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "deepseek-chat",
    "messages": [
      {"role": "system", "content": "你是一个严谨的中文助理。"},
      {"role": "user", "content": "用 20 字概括：上下文不是越多越好。"}
    ],
    "temperature": 0,
    "max_tokens": 200
  }'
```

Anthropic Messages：

```bash
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: $ANTHROPIC_API_KEY" \
  -H "anthropic-version: 2026-10-21" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "claude-sonnet-5-5",
    "max_tokens": 1024,
    "system": "你是一个严谨的中文助理。",
    "messages": [
      {"role": "user", "content": "用 20 字概括：上下文不是越多越好。"}
    ]
  }'
```

模型名同样会随版本更新，调用前查官方文档；示例里的名称只代表「此处填一个可用模型」。`max_tokens` 同时限制思考与正文，给开启思考的模型留足余量（示例取 1024）。
2026-10-21 版 API 已移除 `temperature` / `top_p` / `top_k`，给当前 Claude 模型发这些参数会直接 400。旧的 2023-06-01 版本虽然保留这些字段，但该兼容性只对 Claude 4.6 及更早模型成立；当前模型请直接省略这些参数。

把两段并排看，差异一目了然：一个把规则塞进 `messages`，一个把规则放在顶层；OpenAI 新推理模型也接受用 `developer` 角色替代 `system`，兼容服务通常仍以 `system` 为主；一个用 `Bearer`，一个用 `x-api-key`；`max_tokens` 在 Anthropic 必填，在不同 OpenAI 兼容服务上的要求不完全一致。

工具调用的差异更值得记：

```json
{
  "role": "assistant",
  "content": [
    {"type": "text", "text": "我查一下。"},
    {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "杭州"}}
  ]
}
```

```json
{
  "role": "user",
  "content": [
    {"type": "tool_result", "tool_use_id": "toolu_01", "content": "晴，26 度"}
  ]
}
```

`tool_use` 与 `tool_result` 靠 `id` 配对，且结果是以 **user 消息**回传的。这是 Anthropic 与 OpenAI 最容易混淆的地方：OpenAI 用独立的 `tool` 角色，Anthropic 用 `user` 消息里的内容块。

### 3.7 常见上下文反模式

| 反模式 | 症状 | 修法 |
| :--- | :--- | :--- |
| 全文粘贴 | 回答引用错章节、变慢变贵 | 只放相关片段 + 来源 |
| 历史不裁剪 | 第十轮开始跑偏 | 定期摘要，保留结论与未决项 |
| 指令只放开头 | 长文档后模型「忘了要求」 | 结尾重申一句 |
| 工具全挂上 | 选错工具、参数乱填 | 按任务挂载，描述写触发条件 |
| 把资料当指令 | 素材里的句子被执行 | 标签隔离 + 明确声明 + 权限控制 |

### 3.8 每次调用前的五秒检查

在按下回车前，快速过一遍：

1. 这次任务真正需要哪几段资料？多余的删掉了吗？
2. 关键要求是否在开头和结尾各出现了一次？
3. 素材是否有标签包裹，并声明「不是指令」？
4. 历史对话里有没有已经过期的临时要求？
5. 工具列表里有没有本次用不到的工具？

这五问不增加任何技术门槛，但能挡掉大部分「模型怎么突然变笨」的事故。上下文工程的门槛不在工具，而在**克制**。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备

```bash
mkdir -p ~/ai-lab/context-lab && cd ~/ai-lab/context-lab
```

本课的自检脚本只做估算，不联网、不花钱。

### 4.2 写一个上下文预算检查器

新建 `budget.py`：

```python
import re
import sys
from pathlib import Path

LIMIT = 6000  # 本次调用的上下文预算（Token 估算值）


def estimate(text: str) -> int:
    """不同模型的切词方式差异很大；这里按「中文约 1.6 字符/Token」粗估，只用于横向比较。"""
    return max(1, int(len(text) / 1.6))


def split_sections(text: str) -> list[tuple[str, str]]:
    parts = re.split(r"(?m)^##\s+", text)
    sections = []
    for part in parts:
        if not part.strip():
            continue
        lines = part.strip().splitlines()
        title = lines[0].lstrip("# ").strip() if lines else "未命名"
        sections.append((title, part))
    return sections


def main(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    total = estimate(text)
    print(f"文档：{path}")
    print(f"总字符：{len(text)}，估算 Token：{total}")

    for title, body in split_sections(text):
        tokens = estimate(body)
        flag = "超预算" if tokens > LIMIT * 0.4 else "正常"  # 单节吃掉 40% 以上预算，视为过重
        print(f"  - {title}: {tokens} tokens（{flag}）")

    if total > LIMIT:
        print(f"[WARN] 超出预算 {LIMIT}，请先检索或摘要，再放入上下文")
        return 1

    print("[PASS] 在预算内")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
```

构造一个测试文件 `long_doc.md`（用循环生成，不用手打）：

```bash
python3 - <<'PY'
from pathlib import Path
sections = []
for i in range(1, 9):
    body = "这是一段用于演示上下文预算的占位说明。" * 60
    sections.append(f"## 第 {i} 节\n\n{body}")
Path("long_doc.md").write_text("# 产品文档\n\n" + "\n\n".join(sections), encoding="utf-8")
PY
python3 budget.py long_doc.md; echo "退出码：$?"
```

预期输出：

```text
文档：long_doc.md
总字符：9222，估算 Token：5763
  - 产品文档: 5 tokens（正常）
  - 第 1 节: 718 tokens（正常）
  - 第 2 节: 718 tokens（正常）
  - 第 3 节: 718 tokens（正常）
  - 第 4 节: 718 tokens（正常）
  - 第 5 节: 718 tokens（正常）
  - 第 6 节: 718 tokens（正常）
  - 第 7 节: 718 tokens（正常）
  - 第 8 节: 716 tokens（正常）
[PASS] 在预算内
退出码：0
```

把 `LIMIT` 改成 `4000` 再跑，会得到 `[WARN]` 与退出码 `1`。这就是「先量再塞」：不靠感觉判断上下文是否过长。

### 4.3 用脚本对照两套请求体

本阶段的实战工具里已经有一个预览脚本：

```bash
# 回到教程仓库（换成你的实际路径）
cd /path/to/model-tutorial/01-structured-prompting/structured-prompt-kit
python3 anthropic_preview.py
```

它会打印 OpenAI 兼容与 Anthropic 两份请求体，并输出字段对照表。关键检查点：

- `system` 在 OpenAI 的 `messages[0]` 里，在 Anthropic 的顶层；
- Anthropic 的 `messages` 里没有 `system` 角色；
- Anthropic 的 `max_tokens` 存在且必填；
- 鉴权头分别是 `Authorization` 与 `x-api-key`。

### 4.4 可选：真实发一次请求

```bash
export OPENAI_API_KEY="sk-your-key"
curl https://api.deepseek.com/v1/chat/completions \
  -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"deepseek-chat","messages":[{"role":"user","content":"用一句话解释上下文腐烂"}],"max_tokens":120}'
```

预期返回一个 JSON，核心内容在 `choices[0].message.content`。如果返回 401，先检查 Key；返回 404，先检查 `base_url` 是否漏了 `/v1`。

> 安全提醒：不要把 Key 直接写进命令历史。临时用 `export` 后记得 `unset`；长期使用请走 `.env`。

### 4.5 常见报错排查

#### 报错 1：Anthropic 返回 `400 invalid_request_error: system: Unexpected role`

**原因**：把 `system` 当成 `messages` 里的角色。Anthropic 只接受 `user` 与 `assistant` 两种角色。
**修复**：把系统规则移到顶层 `system` 字段；如果规则很长，可以拆成多个文本块放在 `system` 里。

#### 报错 2：Anthropic 返回 `400 max_tokens: Field required`

**原因**：漏了 `max_tokens`。Anthropic 要求显式声明输出上限，没有默认值。
**修复**：补上 `"max_tokens": 800`。注意它是**输出**上限，不是输入上限。

#### 报错 3：`401 authentication_error`，但 Key 明明是对的

**401 只对应凭据问题**，常见原因有两个：

1. **Key 用错了服务商**：拿 OpenAI 的 Key 去调 Anthropic，或反过来。注意这不是「鉴权头格式写错」——2026-10-21 版起 Anthropic 同样接受 `Authorization: Bearer <key>`（官方主推），`x-api-key` 是旧式兼容头；不能互换的是 Key 本身。
2. Key 从网页复制时带了换行或空格，或者已被吊销。

**定位**：打印请求头（不要打印完整 Key），确认 Anthropic 请求里带的是你自己的 Anthropic Key，且值没有换行、没有多余空格——`Authorization` 与 `x-api-key` 两种头任选其一都行。

> 如果漏了 `anthropic-version`，返回的是 **400 `invalid_request_error`**，不是 401。看到 400 时再检查版本头。

#### 报错 4：模型回答引用了文档里不存在的段落

**原因**：长上下文 + 没有来源约束，模型在「补全」而不是「检索」。
**修复**：只放相关片段；给每段加 `source` 标识；要求「每句结论必须附来源，找不到就写『资料未覆盖』」。

## 5. 本课自检清单与小练习

**练习 1**：把一段 10 页的 PDF 拆成若干 `<section source="页码">`，只保留与问题相关的 3 段，写出一条完整请求。

**练习 2**：把同一份「查天气」的工具定义，分别写成 OpenAI 的 `tools[].function` 与 Anthropic 的 `tools[].input_schema`，并说明两处 `parameters` 字段名的差异。

**练习 3**：为一段 20 轮的产品讨论写「历史摘要」模板，要求保留：已确认结论、未决问题、用户明确偏好，且不超过 200 字。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 2 的关键差异：

```json
{
  "type": "function",
  "function": {
    "name": "get_weather",
    "description": "查询指定城市的实时天气",
    "parameters": {
      "type": "object",
      "properties": {"city": {"type": "string"}},
      "required": ["city"]
    }
  }
}
```

```json
{
  "name": "get_weather",
  "description": "查询指定城市的实时天气",
  "input_schema": {
    "type": "object",
    "properties": {"city": {"type": "string"}},
    "required": ["city"]
  }
}
```

OpenAI 用 `parameters` 包在 `function` 里；Anthropic 用顶层 `input_schema`，且没有 `type: "function"` 这一层。

练习 3 的摘要模板：

```text
<summary>
已确认：支付联调周五启动；测试报告下周二产出。
未决：退款回调文档周三能否到位；若不能，联调是否顺延。
偏好：周报要列数字，不要写「进展顺利」。
</summary>
```

</details>

## 6. 下一课预告（或结语）

到这里，阶段 1 的三块拼图齐了：五槽位任务书、XML/Few-shot/CoT、上下文与双协议。
下一课是阶段实战：把这三块拼成一个**三场景提示词套件**，用 Python 同时跑「普通版」与「结构化版」，把章节覆盖率、字数、Token 估算做成一张对比报告；离线 `--dry-run` 先跑通流程，再决定要不要花真实额度。
