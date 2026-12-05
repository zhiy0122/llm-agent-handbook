# 阶段 1 实战：三场景结构化提示词套件与 A/B 实测报告

> **本课耗时预估**：60~90 分钟（含动手与验收） | **前置要求**：第 1.1 ~ 1.3 课、阶段 0 工作区 | **本课目标**：交付一套可复用的办公/学习提示词套件，并用可离线运行的 Python 工具产出「普通版 vs 结构化版」的对比报告，同时掌握 Anthropic Messages API 的等价写法。

你写了一份自认为很完整的提示词，发给模型，得到的答案「看起来不错」。
老板问：「比之前的版本好在哪里？」你只能说「感觉更整齐了」。
再问：「好多少？能量化吗？」你就答不上来了。

感觉不能作为交付标准。本课要做的，是把「提示词写得好不好」变成一张能拿给同事看的表：章节覆盖率、字数、条目数、Token 估算，以及同一份输入下两个版本的逐项差距。

## 1. 本课学习目标

- [ ] 交付三个真实场景的提示词套件：会议纪要、合同审查、学习自测
- [ ] 用同一份输入，分别跑「普通提示词」与「结构化提示词」，产出可对比的指标
- [ ] 能在完全离线的情况下验证流程与指标，再决定是否花真实 API 额度
- [ ] 能读懂 `out/report.md`，并解释「字数变多」为什么不等于「效果更好」
- [ ] 能写出同一任务的 Anthropic Messages API 请求，并说清与 OpenAI 兼容接口的字段差异
- [ ] 能用 9 条离线测试保证工具本身没有回归

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Prompt Suite（提示词套件）`**，指的是：围绕一组相关任务整理出的提示词集合，包含统一的角色设定、输出契约与场景差异。它不是「一堆散落的 txt」，而是有目录、有命名、可版本化的资产。
- **`A/B Test（对照实验）`**，指的是：只改变一个变量（这里是提示词结构），其余条件（输入、模型、温度、输出上限）保持一致，再比较结果。变量不唯一，结论就没有意义。
- **`Rubric（评分量规）`**，指的是：把「好不好」拆成可逐条打分的维度，例如「是否包含结论」「是否引用原文」「行动项是否有负责人」。没有量规，评审只能靠感觉。
- **`Coverage（覆盖率）`**，指的是：输出命中了多少个「必需章节」。它不衡量文笔，只衡量「该有的部分有没有」。
- **`Dry-run（演练模式）`**，指的是：用固定样本走完整个流程，不调用真实接口。它验证的是代码与指标口径，不是模型能力。
- **`Live Mode（真实模式）`**，指的是：真正发请求、消耗额度、拿到模型输出。它验证的是提示词在真实模型上的表现。
- **`Token Estimate（Token 估算）`**，指的是：按「中文约 1.6 字符/Token」粗略换算，用于横向比较成本。它不是账单数字，真正的计费以服务商返回的 usage 为准。

## 3. 套件架构：为什么不是一个巨大的提示词

### 3.1 目录结构

```text
structured-prompt-kit/
├── compare.py                 # 主程序：离线/真实两种模式
├── anthropic_preview.py       # 双协议请求体对照
├── scenarios.json             # 三个场景的配置
├── prompts/
│   ├── meeting_plain.txt
│   ├── meeting_structured.md
│   ├── contract_plain.txt
│   ├── contract_structured.md
│   ├── study_plain.txt
│   └── study_structured.md
├── sample_data/
│   ├── meeting_transcript.md
│   ├── contract_excerpt.md
│   └── study_notes.md
├── mock_responses.json        # 离线固定样本（不是真实模型输出）
├── pyproject.toml             # 依赖声明（--live 模式装 openai 用）
├── .env.example               # 环境变量占位模板（复制成 .env 填真实值）
├── .gitignore                 # 保证 .env 与 out/ 不入库
├── tests/test_compare.py      # 9 条离线测试
└── README.md
```

**为什么按场景拆文件**：一个「万能提示词」会把三个任务的规则堆在一起，模型每次都要在无关规则里找相关的那几条。拆开之后，每个文件只服务一个任务，改坏了也容易定位。
**为什么普通版和结构化版并排放**：对照实验要求「只改一个变量」。如果两版分散在不同目录，你很难保证输入、模型、参数完全一致。

### 3.2 三个场景与验收维度

| 场景 | 输入 | 必需章节 | 这项指标能说明什么 |
| :--- | :--- | :--- | :--- |
| 周会纪要 | 10 行会议记录 | 结论 / 行动项 / 待确认 | 有没有把「讨论」变成「可执行」 |
| 合同审查 | 5 条合同节选 | 结论 / 风险清单 / 修改建议 / 依据 | 有没有做到「每条判断可回溯」 |
| 学习自测 | 4 段学习笔记 | 核心概念 / 自测题 / 易错点 | 有没有从「读过」变成「能测」 |

**为什么用「必需章节」而不是「文笔打分」**：文笔需要人评，章节可以程序判。先用可自动化的硬指标筛掉明显不合格的输出，再让人看剩下的部分，效率高得多。

### 3.3 离线与真实：两条腿走路

| 模式 | 是否联网 | 验证什么 | 什么时候用 |
| :--- | :---: | :--- | :--- |
| 离线（默认，直接运行；也可显式 `--dry-run`） | 否 | 文件是否齐全、指标是否算对、报告是否生成 | 每次改代码后 |
| `--live` | 是 | 提示词在真实模型上的输出质量 | 流程稳定后、愿意花额度时 |

**为什么默认离线**：调试阶段最常见的失败不是「模型不行」，而是「路径写错」「字段名拼错」「报告没生成」。离线模式把这些问题先排掉，避免你把脚本 bug 误判成模型问题。
**不这么做会引起什么错误**：每改一行代码就调一次接口，半小时烧掉几十块，最后发现只是 JSON 键名写错了。

### 3.4 为什么不在网页版里「肉眼对比」

网页版当然能试提示词，但它有三个不可控变量：

| 变量 | 网页版 | 本套件 |
| :--- | :--- | :--- |
| 模型版本 | 可能随服务端更新而变 | `--model` 显式指定 |
| 系统提示词 | 平台自带，你看不到 | 由脚本固定 |
| 历史上下文 | 越聊越长，无法重置 | 每次独立请求 |
| 参数 | 温度等不可见 | 固定 `temperature=0` |
| 记录 | 散落在对话里 | 落盘为 `report.md` 与 `result.json` |

**为什么可控变量这么重要**：A/B 对比的前提是「只改一个东西」。网页版里模型版本、系统提示词、历史消息全在变，你无法判断差异到底来自哪里。
**好处在哪里**：同一份输入可以重复跑、可以交给同事复现、可以写进周报；出了争议，报告就是证据。

### 3.5 一次交付到底包含什么

套件不是「六个提示词文件」。一份能交给同事的交付物，至少包含下面六项：

| 交付项 | 作用 | 缺了会怎样 |
| :--- | :--- | :--- |
| `prompts/` 两版提示词 | 对照实验的自变量 | 无法复现，只剩口头描述 |
| `sample_data/` 输入样本 | 固定实验条件 | 每次换资料，结果不可比 |
| `scenarios.json` 场景配置 | 声明输入、提示词、必需章节 | 指标口径散落在代码里 |
| `compare.py` 指标与报告 | 自动算出覆盖率等硬指标 | 只能靠肉眼，无法横向比较 |
| `tests/` 离线测试 | 防止改代码改坏指标 | 某次重构后数字悄悄变了 |
| `README.md` 使用说明 | 让同事知道怎么跑、边界在哪 | 交付即失传 |

**验收顺序也有讲究**：先看 `README` 能不能让人独立跑通，再看 `report.md` 的数字，最后才看提示词写得好不好。前两步过不了，提示词再漂亮也无法证明有效。
**不这么做会引起什么错误**：你把提示词发给同事，他用自己的文档跑出完全不同的结果，然后你们花一下午争论「谁的模型更好」，其实只是输入不同。

## 4. 里程碑 1：先跑通离线流程

### 4.1 进入套件目录

```bash
# 在教程仓库根目录执行
cd 01-structured-prompting/structured-prompt-kit
python3 compare.py
```

不需要安装任何第三方库，也不需要 API Key。预期输出（节选）：

```text
[trace] scenario=meeting variant=plain chars=118 sections=0/3
[trace] scenario=meeting variant=structured chars=307 sections=3/3
[trace] scenario=contract variant=plain chars=142 sections=0/4
[trace] scenario=contract variant=structured chars=934 sections=4/4
[trace] scenario=study variant=plain chars=139 sections=0/3
[trace] scenario=study variant=structured chars=526 sections=3/3
```

完整报告会同时写到 `out/report.md` 与 `out/result.json`。表格部分如下：

```text
| 场景 | 版本 | 字数 | 小标题 | 条目 | 章节覆盖 | 估算 Token |
| :--- | :--- | ---: | ---: | ---: | :---: | ---: |
| 周会纪要整理 | 普通提示词 | 118 | 0 | 0 | 0/3 | 73 |
| 周会纪要整理 | 结构化提示词 | 307 | 3 | 5 | 3/3 | 191 |
| 采购合同条款审查 | 普通提示词 | 142 | 0 | 0 | 0/4 | 88 |
| 采购合同条款审查 | 结构化提示词 | 934 | 4 | 5 | 4/4 | 583 |
| 学习笔记转自测题 | 普通提示词 | 139 | 0 | 0 | 0/3 | 86 |
| 学习笔记转自测题 | 结构化提示词 | 526 | 6 | 6 | 3/3 | 328 |
```

### 4.2 验收点 1

- [ ] 命令退出码为 `0`
- [ ] `out/report.md` 与 `out/result.json` 都已生成
- [ ] 三个场景各出现两行（普通 / 结构化），共 6 行
- [ ] 普通版章节覆盖为 `0`，结构化版覆盖全部必需章节

> 注意：离线样本是人工写的固定文本，只能证明「指标与报告流程正常」，**不能证明模型真实表现**。这个界限必须写进交付说明，否则就是自欺欺人。

## 5. 里程碑 2：读懂指标，而不是只看字数

### 5.1 四个指标分别在说什么

| 指标 | 怎么算 | 能回答的问题 | 不能回答的问题 |
| :--- | :--- | :--- | :--- |
| 字数 | `len(text)` | 输出规模是否失控 | 内容是否有价值 |
| 小标题 | `^#{1,6} ` 行数 | 结构是否成形 | 结构是否合理 |
| 条目 | 列表项行数 | 是否把内容拆成可读单元 | 条目是否准确 |
| 章节覆盖 | 必需章节命中数 / 总数 | 该有的部分有没有 | 每一部分写得深不深 |

**为什么不能只看字数**：结构化提示词会让输出变长，这是必然的——它要求模型把结论、行动项、待确认分开写。字数增加只是「结构成本」，不是「质量提升」。真正说明问题的是覆盖率：从 `0/3` 到 `3/3`，意味着三个必需部分从「完全没有」变成「全部出现」。

**为什么覆盖率也不是万能**：模型可以为了凑章节写空话。所以覆盖率之后还要人工抽检一次，看「行动项」里有没有负责人和截止时间，看「依据」里是不是真的引用了原文。

### 5.1.1 指标是怎么算出来的

打开 `compare.py`，核心只有三个函数：

```python
HEADING_RE = re.compile(r"^#{1,6}\s+", re.MULTILINE)
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\S", re.MULTILINE)


def measure(text: str, required: list[str]) -> Measurement:
    hit = [item for item in required if item in text]
    missing = [item for item in required if item not in text]
    return Measurement(
        chars=len(text),
        headings=len(HEADING_RE.findall(text)),
        bullets=len(BULLET_RE.findall(text)),
        sections_hit=hit,
        missing=missing,
        estimated_tokens=max(1, int(len(text) / 1.6)),
    )
```

三个细节值得说清：

1. **章节匹配用的是「子串」而不是「标题精确匹配」**。`"结论" in text` 会把正文里出现的「结论」也算命中，所以它衡量的是「有没有提到」，不是「有没有作为标题存在」。这是有意的宽松口径——先抓「完全没提」的大问题。
2. **条目统计只认行首的 `-`、`*`、`1.`**。表格行不算条目，因为它们有自己的结构，混在一起会让指标失真。
3. **Token 是估算**。1.6 字符/Token 只是一个经验值，不同模型差异很大，真实计费看服务商返回的 `usage`。报告里写「估算」，是为了不误导。

**为什么不直接让模型给自己打分**：模型自评容易「都说好」，而且每次标准漂移。先用确定性脚本算硬指标，再让人做主观复核，两者分工明确。

### 5.2 报告里的逐场景差距

```text
- **周会纪要整理**：章节覆盖 0/3 → 3/3（+3），字数 118 → 307
  - 普通版本缺失：结论, 行动项, 待确认
- **采购合同条款审查**：章节覆盖 0/4 → 4/4（+4），字数 142 → 934
  - 普通版本缺失：结论, 风险清单, 修改建议, 依据
- **学习笔记转自测题**：章节覆盖 0/3 → 3/3（+3），字数 139 → 526
  - 普通版本缺失：核心概念, 自测题, 易错点
```

这张表最适合拿去做汇报：它不吹「效果好」，只陈述「哪些必需部分从无到有」。

### 5.3 验收点 2

- [ ] 能指着报告说出：哪个场景的字数涨幅最大，为什么
- [ ] 能解释「覆盖率 4/4 但内容可能仍然很差」的原因
- [ ] 能说出离线样本与真实输出的区别

### 5.4 覆盖率之后：用 Rubric 做一次人工复核

机器指标只能筛掉「缺件」，剩下的要靠人。给你一张四维量规，每维 0~2 分，总分 8 分：

| 维度 | 0 分 | 1 分 | 2 分 |
| :--- | :--- | :--- | :--- |
| 事实依据 | 大量内容无出处 | 部分有出处 | 每条判断都能指回原文 |
| 可执行性 | 全是「建议完善」 | 有动作但缺负责人或期限 | 动作、负责人、期限齐全 |
| 结构完整 | 缺必需章节 | 章节有但顺序乱 | 章节齐全、顺序符合契约 |
| 简洁度 | 明显注水 | 有个别重复 | 无重复、无空泛形容词 |

**为什么用 0/1/2 而不是百分制**：三个档位的判断成本低，不同人打分更容易一致；百分制会让你在 73 和 76 之间纠结半小时，而那点差距没有意义。
**怎么用**：先各自独立打分，再对差异超过 1 分的维度讨论。不要一上来就开会，那会变成「谁声音大听谁的」。

## 6. 里程碑 3：亲手改一版提示词

### 6.1 找到普通版的问题

打开 `prompts/contract_plain.txt`，它只有一句话：

```text
看看这个合同有没有问题，帮我分析一下风险。
```

用第 1.1 课的五槽位检查：角色缺失、任务模糊、约束缺失、输出格式缺失、上下文没有边界。它能产出内容，但产出什么完全靠模型猜。

### 6.2 给结构化版加一条「可检验」的约束

打开 `prompts/contract_structured.md`，找到「约束」一节，把第 3 条改成更硬的判据：

```text
3. 修改建议必须写成「把 X 改成 Y」，其中 X 必须是原文摘录，Y 必须包含具体数字、期限或责任主体。
```

**为什么这样改**：原来的「不要写空话」仍然是形容词；改成「必须包含数字、期限或责任主体」之后，你可以拿输出逐条打勾。比如「建议完善违约责任」不合格，「把『另行协商』改成『每逾期一日按 0.5% 支付违约金』」才合格。

**改完约束要自测**：把这条约束单独拿出来，问自己「如果我是一个从没看过合同的人，能不能用它判断一条建议是否合格」。不能，就继续拆；能，再放进提示词。约束的可检验性，决定了你后面能不能用脚本或人工快速验收。

### 6.3 重跑并对比

```bash
python3 compare.py --scenario contract
```

预期输出中，结构化版仍然是 `4/4`。**注意：离线模式读的是 `mock_responses.json`，不会重新调用模型，所以你改的提示词不会立刻改变输出。** 这一步只能验证「报告仍能正常生成」。
要验证新约束是否真的生效，有两条路：加 `--live` 跑真实模型；或者手动改 `mock_responses.json` 里对应的输出，再跑一次观察指标变化（后者只演示流程，不代表模型行为）。
如果 `--live` 之后模型仍写「建议完善」，说明约束还不够具体，需要继续拆成「必须包含数字、期限或责任主体」，或者放进 Few-shot 示例。

### 6.4 验收点 3

- [ ] 你能说出自己改的那一条，为什么比原来更可检验
- [ ] 重跑后报告仍能正常生成
- [ ] 你至少人工抽检了 3 条输出，而不是只看覆盖率

## 7. 里程碑 4：接真实模型（可选，但强烈建议跑一次）

### 7.1 准备环境

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[live,dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
cp .env.example .env
```

编辑 `.env`，填入真实 Key：

```text
OPENAI_API_KEY=sk-你的真实密钥
OPENAI_BASE_URL=https://api.deepseek.com/v1
OPENAI_MODEL=deepseek-chat
```

`.env` 已经在 `.gitignore` 里，不会进仓库。

### 7.2 跑一次真实对比

```bash
python3 compare.py --live --model deepseek-chat
```

预期会看到 6 条 `[trace]`，随后是报告。**真实输出的字数、覆盖率与离线样本不会完全一样**，这是正常的——离线样本只是流程校验。

### 7.3 成本与边界

- 三个场景 × 两个版本 = 6 次请求。每次输出上限 1200 Token，成本可控。
- 不要在调试循环里反复跑 `--live`。先用离线模式把路径、字段、报告改对。
- 真实报告要保留，不要用离线样本覆盖；两者混在一起，结论就不可信了。

一个粗略的预算方法：把 `result.json` 每行的 `input_estimated_tokens`（输入估算）与 `measurement.estimated_tokens`（输出估算）分别求和，再分别乘以输入、输出单价。跑 `--live` 时，以接口返回的 `usage.prompt_tokens` 与 `usage.completion_tokens` 为准——`usage` 是服务商给出的真实用量字段，比估算可靠。
估算与账单会有偏差，但足够判断「这次实验是几毛钱还是几十块」。如果一次实验超过你愿意承担的额度，先减少场景，而不是缩短关键约束。

### 7.4 验收点 4

- [ ] 至少成功跑过一次 `--live`，并保存了 `out/report.md`
- [ ] 能说出这次真实输出与离线样本的一处差异
- [ ] `.env` 没有被提交（`git status` 里看不到）

## 8. 里程碑 5：Anthropic Messages API 对照

同一件事，换一套协议，字段就变了。运行：

```bash
python3 anthropic_preview.py
```

预期输出包含两份请求体。OpenAI 侧：

```json
{
  "model": "deepseek-chat",
  "messages": [
    {"role": "system", "content": "你是一个严谨的中文助理。"},
    {"role": "user", "content": "把下面这句话改写成 20 字以内的标题：..."}
  ],
  "temperature": 0,
  "max_tokens": 800
}
```

Anthropic 侧：

```json
{
  "model": "claude-sonnet-5-5",
  "max_tokens": 800,
  "system": "你是一个严谨的中文助理。",
  "messages": [
    {"role": "user", "content": [{"type": "text", "text": "把下面这句话改写成 20 字以内的标题：..."}]}
  ]
}
```

> 模型别名（如 `claude-sonnet-5-5`）会随服务商更新，调用前先查官方模型列表；这里用别名只为示例。
2026-10-21 版 API 已移除 `temperature` / `top_p` / `top_k`，给当前 Claude 模型发这些参数会返回 400。

四个必须记住的差异：

1. **`system` 的位置**：OpenAI 放在 `messages` 里；Anthropic 放在顶层。
2. **鉴权**：两家都接受 `Authorization: Bearer <key>`（Anthropic 2026-10-21 版起官方主推，`x-api-key` 为旧式兼容头）；Anthropic 还必填 `anthropic-version`。Key 本身不通用——OpenAI 的 Key 调不了 Claude。
3. **`max_tokens` 与命名**：Anthropic 必填；DeepSeek 等兼容服务用 `max_tokens`；OpenAI 官方新推理模型要求 `max_completion_tokens`，迁移时要注意。
4. **消息角色**：Anthropic 只有 `user` / `assistant`；工具结果用 `user` 消息里的 `tool_result` 块回传，而不是独立的 `tool` 角色。

工具调用还要多记一对：

```json
{"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "杭州"}}
```

```json
{"type": "tool_result", "tool_use_id": "toolu_01", "content": "晴，26 度"}
```

**为什么必须成对**：`tool_use_id` 是模型区分「这是哪一次调用结果」的唯一依据。十个工具并发时，少了这个 ID，结果就会串。

### 8.1 一个完整回合长什么样

工具调用不是一次请求就结束，而是至少两次：

**第 1 次请求**：带上工具定义，问「杭州天气」。

```json
{
  "model": "claude-sonnet-5-5",
  "max_tokens": 400,
  "system": "你是天气助手。",
  "tools": [
    {
      "name": "get_weather",
      "description": "当用户询问某个城市的实时天气时使用",
      "input_schema": {
        "type": "object",
        "properties": {"city": {"type": "string"}},
        "required": ["city"]
      }
    }
  ],
  "messages": [{"role": "user", "content": "杭州今天天气怎么样？"}]
}
```

**第 1 次响应**：模型不直接回答，而是请求调用工具。

```json
{
  "stop_reason": "tool_use",
  "content": [
    {"type": "text", "text": "我查一下。"},
    {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "杭州"}}
  ]
}
```

**你执行工具**，然后把「上一轮的 assistant 内容 + 工具结果」一起带回。第二次请求的 `messages` 必须同时包含这三条：

```json
{
  "model": "claude-sonnet-5-5",
  "max_tokens": 400,
  "system": "你是天气助手。",
  "messages": [
    {"role": "user", "content": "杭州今天天气怎么样？"},
    {
      "role": "assistant",
      "content": [
        {"type": "text", "text": "我查一下。"},
        {"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "杭州"}}
      ]
    },
    {
      "role": "user",
      "content": [
        {"type": "tool_result", "tool_use_id": "toolu_01", "content": "晴，26 度"}
      ]
    }
  ]
}
```

**第 2 次响应**：模型基于工具结果给出最终回答。注意 `stop_reason` 从 `tool_use` 变成 `end_turn`。

**为什么必须把 assistant 的 `tool_use` 原样带回**：模型需要看到「我请求过什么」，才能把结果与请求对应上。只回传结果、不回传请求，模型会认为你在提供一段无来源的数据。
OpenAI 兼容接口的等价写法是：assistant 消息里的 `tool_calls`，加上一条 `role: "tool"`、带 `tool_call_id` 的消息。两套协议结构不同，但「请求—执行—回传」的节奏一致。

### 8.2 可选：真实调用 Claude

```bash
export ANTHROPIC_API_KEY="sk-ant-你的密钥"
python3 anthropic_preview.py --live
```

如果只想看字段、不想花钱，保持默认（不加 `--live`）即可。

### 8.3 验收点 5

- [ ] 能默写出两家 `system` 的位置差异
- [ ] 能说出 `tool_use` 与 `tool_result` 靠什么配对
- [ ] 能指出「把 Anthropic 的 system 放进 messages」会得到什么错误

## 9. 测试与总验收

### 9.1 跑离线测试

如果还没装测试依赖（离线模式本身不需要 pytest）：

```bash
python3 -m pip install pytest -i https://pypi.tuna.tsinghua.edu.cn/simple
```

然后运行：

```bash
python3 -m pytest -q
```

预期输出：

```text
.........                                                                [100%]
9 passed in 0.04s
```

9 条测试分别覆盖：

| 测试 | 保护的行为 |
| :--- | :--- |
| `test_three_scenarios_with_all_files` | 三个场景的输入、两版提示词都存在 |
| `test_measure_counts_sections` | 标题、条目、章节覆盖算得对 |
| `test_build_prompt_injects_source` | 素材被正确注入模板 |
| `test_dry_run_report_and_json` | 离线跑通、报告与 JSON 都生成 |
| `test_anthropic_system_is_top_level` | Anthropic 的 `system` 不在 messages 里 |
| `test_openai_system_is_a_message` | OpenAI 的 system 是第一条消息 |
| `test_tool_turn_pairs_ids` | `tool_use` 与 `tool_result` 的 ID 配对 |
| `test_preview_cli_does_not_network` | 预览脚本默认不联网 |
| `test_explicit_dry_run_flag` | 显式 `--dry-run` 与默认离线行为一致 |

### 9.2 阶段验收清单

- [ ] `python3 compare.py` 退出码 `0`，生成 6 行对比
- [ ] `out/report.md` 含「章节覆盖」与逐场景差距
- [ ] 至少改过一条约束，并能解释它为什么更可检验
- [ ] `python3 -m pytest -q` 输出 `9 passed`
- [ ] 能写出两套请求体，并指出至少 4 处字段差异
- [ ] `.env` 与 `out/` 没有进 Git

### 9.3 交付说明模板

把套件交给同事时，附上这段说明，比「你跑一下就知道」专业得多：

```markdown
## 这是什么
三个办公/学习场景的提示词套件，附带普通版 vs 结构化版的对比工具。

## 怎么跑
1. cd structured-prompt-kit
2. python3 compare.py            # 离线，不花钱
3. python3 -m pytest -q         # 9 条测试

## 结果在哪
- out/report.md  对比表与逐场景差距
- out/result.json  指标明细

## 边界
- 离线样本是固定文本，只验证流程，不代表模型真实表现。
- 真实对比需 --live，并自行配置 .env。

## 已知限制
- Token 为估算值，不是账单。
- 章节覆盖按子串匹配，偏宽松，需要人工抽检。
```

**为什么交付说明也要写**：没有说明的套件，等于把理解成本转嫁给下一个人。他要么重新猜一遍，要么干脆不用。
**不这么做的后果**：三个月后你自己也忘了 `mock_responses.json` 是人工写的，拿它当真实评测结论，做出错误决策。

## 10. 常见报错排查

### 报错 1：`openai.AuthenticationError: 401`

**原因**：Key 没加载、被引号或空格污染、或复制时带了换行。
**定位**：

```bash
python3 -c "import os; from dotenv import load_dotenv; load_dotenv(); k=os.environ.get('OPENAI_API_KEY',''); print(bool(k), len(k), repr(k[:4]))"
```

**修复**：确认在套件目录执行（`.env` 在这里）；Key 不要加引号；换行用编辑器删掉。不要把 Key 打进日志或截图。

### 报错 2：`openai.NotFoundError: 404`

**原因**：`OPENAI_BASE_URL` 写错。最常见是漏 `/v1`，或者把 `/chat/completions` 也拼进去了。
**修复**：`base_url` 到版本号为止，例如 `https://api.deepseek.com/v1`；SDK 自己拼端点。

### 报错 3：`ModuleNotFoundError: No module named 'openai'`

**原因**：离线模式不需要 `openai`，但 `--live` 需要；你可能没装 `live` 依赖，或者装到了系统 Python。
**修复**：

```bash
source .venv/bin/activate
python3 -m pip install -e ".[live,dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
which python3
```

确认 `which python3` 指向套件目录下的 `.venv`。

### 报错 4：`anthropic.BadRequestError: 400 system: Unexpected role`

**原因**：把 Anthropic 的 `system` 放进了 `messages`。
**修复**：移到顶层 `system` 字段；`messages` 只保留 `user` 与 `assistant`。同时确认请求头有 `anthropic-version: 2026-10-21`。

### 报错 5：命令跑完，但 `out/report.md` 没有生成

**三个高频原因**：

1. 不在套件目录执行，`scenarios.json` 找不到，脚本在写报告前就退出了。
2. `--out` 指向了一个没有写权限的目录。
3. 某个场景的文件名拼错，读取时抛异常。

**定位**：

```bash
pwd
ls scenarios.json prompts/ sample_data/
python3 compare.py; echo "退出码：$?"
```

**修复**：回到套件目录；用相对路径 `--out out`；对照 `scenarios.json` 检查每个文件是否存在。脚本退出码非 `0` 时，先看最后一行报错，不要急着改提示词。

## 11. 本课自检清单与小练习

**练习 1**：新增第四个场景「客户投诉邮件回复」，要求必需章节为「共情 / 事实确认 / 解决方案 / 后续动作」，并补两版提示词与样本。提示：在 `scenarios.json` 加一项，文件放齐，跑 `python3 compare.py --scenario complaint` 验证。

**练习 2**：把 `compare.py` 的指标增加一项「表格行数」，并在报告中展示。要求离线测试仍全部通过。

**练习 3**：为合同场景写一条真正可执行的修改建议，要求同时包含「原文摘录」「新表述」「量化责任」三要素，并用 50 字以内表达。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 3 示例：

> 把「逾期交付的，具体金额由双方另行协商」改成「每逾期一日按合同总价 0.5% 支付违约金，上限 10%」。

它满足三要素：引用了原文、给出了新表述、量化了责任。相比之下，「建议明确违约责任」不合格，因为无法验收。

练习 1 的关键步骤：

1. 在 `sample_data/` 放一封虚构投诉邮件；
2. 在 `prompts/` 放 `complaint_plain.txt` 与 `complaint_structured.md`；
3. 在 `scenarios.json` 增加 `complaint` 条目，`required` 写四个章节；
4. 在 `mock_responses.json` 增加对应的离线样本；
5. 运行 `python3 compare.py --scenario complaint`（`--scenario` 的合法值动态取自 `scenarios.json` 的键，新增场景不用改代码；名字拼错时会列出全部可用场景并以退出码 2 退出），确认 2 行输出、覆盖率正确。

</details>

## 12. 结语：你已经有了一套可交付的提示词资产

回头看，这个套件真正的价值不是「三个提示词」，而是三样可以复用的东西：

1. **一套结构**：角色、任务、上下文、约束、输出格式；换场景只换内容，不换骨架。
2. **一套指标**：覆盖率、字数、条目、Token 估算；以后每改一版，都能拿出前后对比。
3. **一套双协议写法**：同一份提示词，能在 OpenAI 兼容接口与 Anthropic Messages API 之间迁移，不被任何一家绑死。

下一阶段，我们把这些散落的提示词上升为「项目规则」：用 `AGENTS.md` 固化常驻约定，用 `prompt.md` 固化单次任务，让 AI 每次开工都自动读到该读的东西，而不是靠你反复粘贴。
