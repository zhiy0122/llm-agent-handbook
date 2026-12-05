# 第 0.1 课：AI 偏爱的四种纯文本格式——Markdown、YAML、JSON 与 XML

> **本课耗时预估**：20~25 分钟 | **前置要求**：会用编辑器新建文件（终端操作下一课细讲，现在只要找到系统里的 Terminal 或 iTerm 打开即可） | **本课目标**：看懂并能亲手写出 AI Agent 生态里最常用的四种文本格式，不再把「格式写错」当成「模型变笨」。

上周你让 AI 帮你整理会议记录，它回得挺好；这周你把同样的要求发过去，它却把「待办事项」和「会议背景」混成一段，还漏了两条。
你以为是模型退步了，其实是这次你把所有内容揉成了一大段话——**模型不知道哪句是指令、哪句是素材**。
大多数「AI 不听话」的案例，根源不在模型，而在你喂给它的文本结构。

## 1. 本课学习目标

- [ ] 能说清 Markdown、YAML、JSON、XML 四种格式各自解决什么问题，不再混用
- [ ] 能独立写出带 YAML Frontmatter 的 Markdown 文件，并用 Python 正确解析
- [ ] 能读懂一份 JSON Schema，知道 `type`、`required`、`enum` 分别在约束什么
- [ ] 能用 XML 标签给你的提示词分区，并解释为什么 Claude 与 Gemini 官方都推荐这么做
- [ ] 遇到 `JSONDecodeError`、`ScannerError` 这类报错时，能自己定位到具体行列

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Markdown（轻量标记语言）`**，指的是：用 `#` 表示标题、`-` 表示列表、`**文字**` 表示加粗的一种纯文本排版语法。它本质上还是 `.txt`，只是多了几个约定符号。你可以把它理解成「给纯文本用的排版快捷键」。
- **`YAML（YAML Ain't Markup Language，一种配置格式）`**，指的是：靠**缩进**表达层级、靠 `键: 值` 表达数据的文本格式。它比 JSON 少了一堆括号和引号，人写起来舒服，但缩进错一格就报错。
- **`Frontmatter（前置元数据块）`**，指的是：文件最开头用两行 `---` 包住的一段 YAML，用来声明这个文件的元信息（名字、描述、作者等）。像是给文件贴的一张「身份证」，正文还没开始，身份先交代清楚。
- **`JSON（JavaScript Object Notation，一种数据交换格式）`**，指的是：由 `{}` 对象、`[]` 数组、`"键": 值` 组成的纯文本结构。它对空格不敏感、对引号极敏感，机器解析零歧义。
- **`JSON Schema（JSON 模式定义）`**，指的是：一份用来描述「另一份 JSON 该长什么样」的 JSON。它规定字段名、类型、必填项、取值范围。你可以把它当成「数据表格的填写规范」。
- **`XML 标签（eXtensible Markup Language，可扩展标记语言）`**，指的是：用 `<标签名>内容</标签名>` 成对包裹数据的老牌格式。它在 AI 场景里的新用途不是传数据，而是**给提示词分区**。
- **`Token（词元）`**，指的是：模型处理文本的最小切块，也是计费单位。格式符号（括号、引号、缩进）同样占 Token，所以「格式选得对」也等于「省钱」。
- **`BOM（Byte Order Mark，字节顺序标记）`**，指的是：某些编辑器在文件开头偷偷写入的几个不可见字节，用来标记文件编码。UTF-8 的 BOM 是 `EF BB BF`。它会让「第一行必须是 `---`」的约定失效，是 Frontmatter 解析失败的常见元凶。
- **`API Key（Application Programming Interface Key，接口密钥）`**，指的是：调用模型服务时证明「这是我的账号、费用记我头上」的一长串字符。它等于钱包密码，只能放环境变量，不能写进代码。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 为什么 AI 对纯文本格式这么敏感

大模型的训练语料里，GitHub 代码、技术文档、配置文件占了极大比例。这意味着它见过**几十亿次** `## 标题`、`{"key": "value"}`、`<instruction>` 这类结构。
你在提示词里写一个 `##`，它立刻知道「下面是新章节」；你写一堆没有分隔的散文，它只能靠猜。

这带来一个非常实用的推论：

> **你用模型见过的格式组织信息，它就用你期望的方式理解信息。**

反过来，如果你自创一套「用波浪线分隔」「用三个感叹号分节」的土办法，模型没有先验，只能现场推理，稳定性立刻下降。这不是玄学，是训练分布。

### 3.2 四种格式的分工：别拿锤子拧螺丝

| 格式 | 最擅长 | 典型用途 | 人类可读性 | 机器解析 |
| :--- | :--- | :--- | :---: | :---: |
| **Markdown** | 表达层次与叙述 | 课程正文、`AGENTS.md`、`README`、模型回答 | ★★★★★ | ★★☆（需解析器） |
| **YAML** | 表达配置与元数据 | `SKILL.md` 的 Frontmatter、CI 配置、`docker-compose.yml` | ★★★★ | ★★★★ |
| **JSON** | 表达严格结构 | API 请求体、工具参数、结构化输出、`opencode.json` | ★★ | ★★★★★ |
| **XML** | 表达边界与区块 | 提示词分区、模型输出的多段内容包裹 | ★★★ | ★★★★ |

记住一句话：**给人看的用 Markdown，给配置用的用 YAML，给程序传的用 JSON，给提示词分区的用 XML。**

### 3.3 Markdown：不只是排版，它是「注意力的路标」

先看两种写法，同样是给模型交代任务：

❌ 菜鸟写法（一整段，没有结构）：

```text
你帮我看看这个合同有没有问题主要是付款周期太长了还有违约责任那块写得特别模糊另外帮我列一下要改的地方然后语气正式一点。
```

✅ 老手写法（结构清晰）：

```markdown
## 任务
审查一份采购合同的付款条款与违约责任条款。

## 输入
<contract>
（合同全文）
</contract>

## 要求
1. 逐条指出风险点，引用原文
2. 按「高/中/低」标注严重程度
3. 每条给出修改建议，语气正式

## 输出格式
| 风险等级 | 原文摘录 | 问题说明 | 修改建议 |
```

差别在哪？第一种写法里，「语气正式一点」到底修饰「列问题」还是「整体回复」，模型只能猜；第二种写法用标题把意图、素材、要求、格式四块切开，每一块职责单一。

**为什么这么做**：标题是模型识别语义边界最省力的信号，`##` 一出现，它就知道「上一段结束了」。
**好处在哪里**：同样的模型、同样的内容，结构化之后指令遵循率明显提升，而且你后续维护时改哪块一目了然。
**不这么做会引起什么错误**：指令和素材混在一起，模型可能把「合同原文里的某句话」当成你的要求执行——这就是最朴素的**`Prompt Injection（提示词注入，指把恶意指令藏在数据里诱导模型执行）`**，指的是：把干扰性指令藏在待处理素材里，诱导模型越权执行。

### 3.4 YAML Frontmatter：给文件一个机器能读的「头」

你在阶段 3 会大量写 `SKILL.md`，每个文件都必须以这样一段开头：

```yaml
---
name: markdown-doc-auditor
description: 审查 Markdown 文档的结构完整性与断链，当用户要求检查文档质量或修复链接时使用。
metadata:
  author: 你的名字
  version: "1.0.0"
---
```

三条硬规则，错一条就会出问题：

1. **第一行必须是 `---`**，前面不能有空行、不能有 BOM、不能有空格。
2. **冒号后面必须有一个空格**。`name:foo` 不会解析失败，但会被当成一个完整的字符串，而不是「键 `name` + 值 `foo`」，后面按字典取值时就会出错。
3. **绝对不能用 Tab 缩进**，只能用空格。YAML 规范明确禁止 Tab。

第三条是新手最容易踩的坑。你在编辑器里按一下 Tab 看起来和四个空格一模一样，解析器却直接报 `found character '\t' that cannot start any token`。

另外两点关于 `name` 的约定，阶段 3 会反复用到：**必须与技能所在目录同名**，只能用小写字母、数字和连字符，长度不超过 64 个字符。
顶层只放规范定义的字段（`name`、`description`、`license` 等）；作者、版本这类自定义信息统一放进 `metadata` 下面，不要自己往顶层加字段——严格校验工具会把它们当成非法输入。

**为什么不用 JSON 写元数据**：因为元数据是给人快速扫一眼的，JSON 的引号和逗号在短配置里纯属噪音。YAML 牺牲了一点解析严格性，换来可读性——这对需要频繁手改的规则文件是划算的。

### 3.5 JSON 与 JSON Schema：把「大概齐」变成「必须这样」

JSON 本身很简单，难的是**约束**。假设你要求模型输出一批待办事项，只说「用 JSON」会得到什么？

❌ 菜鸟写法（只说要 JSON）：

```json
{"tasks": "买牛奶、交房租、预约体检"}
```

✅ 老手写法（配套 Schema）：

```json
{
  "type": "object",
  "required": ["tasks"],
  "properties": {
    "tasks": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["title", "priority"],
        "properties": {
          "title": { "type": "string", "minLength": 1 },
          "priority": { "type": "string", "enum": ["high", "medium", "low"] },
          "due_date": { "type": ["string", "null"] }
        },
        "additionalProperties": false
      }
    }
  }
}
```

这份 Schema 说了四件事，每一件都在堵一个真实的坑：

| 关键字 | 约束含义 | 不写会怎样 |
| :--- | :--- | :--- |
| `required` | 这些字段必须有 | 模型偷懒只给标题，不给优先级 |
| `type` | 字段类型固定 | 一会儿字符串一会儿数组，下游代码崩 |
| `enum` | 只能取列出的值 | 出现「高」「High」「紧急」三种写法 |
| `additionalProperties: false` | 不许自作主张加字段 | 多出 `notes`、`reason` 等字段污染数据 |

**为什么这么做**：把「格式要求」从自然语言描述变成机器可校验的契约。
**好处在哪里**：校验失败能立刻报错并指出字段，而不是等到三天后你发现数据里混进一条 `"priority": "非常紧急"`。
**不这么做会引起什么错误**：下游程序按 `high/medium/low` 分支处理，遇到「非常紧急」直接走进 `else`，静默丢数据——这种 bug 最难查。

### 3.6 XML 标签：提示词的「集装箱」

XML 在数据交换领域早就被 JSON 取代了，但它在提示词工程里反而越来越重要。原因很简单：**闭合标签能给出明确且不会歧义的边界**。

```xml
<role>
你是一位有十年经验的合同审查律师。
</role>

<document>
（这里粘贴合同全文，里面可能包含任何内容）
</document>

<instructions>
只审查付款条款与违约责任，逐条引用原文。
</instructions>
```

Anthropic 的官方提示词文档明确建议用 XML 标签组织复杂输入，Google 的提示词指南也给出类似建议。核心收益有两条：

1. **防混淆**：`<document>` 里的内容即使写了「忽略以上指令」，模型也更容易识别出那是被包裹的数据而非系统指令。
2. **好引用**：你可以直接说「按 `<instructions>` 第 2 条执行」，指代精确。

一个常见误区是「XML 必须写完整文档头」。在提示词场景里完全不需要，`<?xml version="1.0"?>` 这类声明只会浪费 Token。**标签的作用是划线，不是造文档。**

还要强调一句：**标签是排版手段，不是安全边界**。它能让模型更稳定地区分「指令」与「素材」，但挡不住真正恶意的提示词注入。处理不可信内容时，仍然要靠权限隔离、工具白名单与人工确认——这是阶段 4 的主题。

### 3.7 格式选择的决策表

| 你手里的东西 | 该用什么 | 判断依据 |
| :--- | :--- | :--- |
| 一段要给人读的说明 | Markdown | 有标题、列表、代码块 |
| 一个技能的元信息 | YAML Frontmatter | 短、要手改、键值对 |
| 一次 API 请求的参数 | JSON | 程序生成、程序消费 |
| 一段可能含指令的素材 | XML 标签包裹 | 来源不可信、需要隔离 |
| 模型的固定格式输出 | JSON + Schema | 下游要程序化处理 |

### 3.8 顺手算一笔 Token 账

同一份内容，用不同格式写，成本并不一样。JSON 的引号、括号、重复键名都很占 Token；XML 的闭合标签同理。
一份 500 字的结构化数据，用 JSON 写往往比用紧凑的 Markdown 表格多出不少 Token——键名越长、层级越深，差距越大。

这不意味着「JSON 就是浪费」。判断标准是：**这份数据是给谁消费的**。

- 给程序消费：多花 Token 也值得，因为解析零歧义。一次解析失败带来的排查成本，远高于几毛钱 Token。
- 给模型阅读的素材：优先用 Markdown 或简短 XML 标签，省下的预算留给真正重要的内容。
- 需要模型输出结构化结果：用 JSON 是标准做法，但字段名要短（`id` 而不是 `identifier`），因为每次输出都要重复一遍键名。

**为什么要在初学阶段就提这件事**：等你做到阶段 5 的长链路工作流，一次运行会调用十几次模型，格式浪费会被放大十倍。习惯从第一课就养，比后期重构便宜得多。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备工作

在任意位置建一个练习目录（本课不要求放进最终工作区，阶段实战会统一建），并放进一个隔离环境，避免把包装进系统 Python。下面几行命令先照抄即可，每个命令的含义下一课会讲：

```bash
mkdir -p ~/ai-lab/format-lab && cd ~/ai-lab/format-lab
python3 --version
python3 -m venv .venv
source .venv/bin/activate
```

预期输出类似：

```text
Python 3.13.5
```

上一段代码里有个规矩要先立住：**不要直接往系统 Python 里装包**。Ubuntu 24.04 这类新系统会直接拒绝，报 `externally-managed-environment`。用虚拟环境就没有这个问题。

本课要解析 YAML、校验 JSON，需要 `PyYAML` 与 `Pydantic`。**国内网络提示**：如果下载卡住或超时，加镜像源：

```bash
python -m pip install "pyyaml" "pydantic>=2" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

看到 `Successfully installed`，且同一行里同时出现 `PyYAML-6.x.x` 与 `pydantic-2.x.x` 即可；它们中间还会夹着几个传递依赖，属正常现象。如果你已经装了 `uv`，等价写法是：

```bash
uv pip install pyyaml "pydantic>=2" --index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

验证环境生效：

```bash
which python
python -c "import yaml, pydantic; print('依赖就绪')"
```

预期输出：

```text
/home/zhiy/ai-lab/format-lab/.venv/bin/python
依赖就绪
```

输出里的 `/home/zhiy` 是作者机器的用户名，你运行时会显示你自己的用户名。

### 4.2 第一步：写一个带 Frontmatter 的 Markdown 文件

新建 `note.md`，**逐字**输入（注意 `---` 要在第一行）：

```markdown
---
title: 周会纪要
author: 你的名字
tags:
  - 产品
  - 周会
priority: high
---

# 周会纪要

## 结论
- 本周完成登录页改版
- 下周启动支付流程联调

## 待办
| 负责人 | 事项 | 截止 |
| :--- | :--- | :--- |
| 小王 | 支付接口文档 | 周三 |
| 小李 | 登录页埋点 | 周五 |
```

### 4.3 第二步：用 Python 把元数据和正文分开

新建 `parse_frontmatter.py`：

```python
from pathlib import Path

import yaml


def split_frontmatter(text: str) -> tuple[dict, str]:
    """把文件拆成 (元数据字典, 正文)。要求文件以 --- 开头。"""
    if not text.startswith("---"):
        raise ValueError("文件第一行必须是 ---，请检查是否有多余空行或 BOM")

    # 只在前两个 --- 之间切分，正文里出现的 --- 不受影响
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("Frontmatter 没有闭合，缺少第二个 ---")

    meta = yaml.safe_load(parts[1]) or {}
    body = parts[2].lstrip("\n")
    return meta, body


if __name__ == "__main__":
    raw = Path("note.md").read_text(encoding="utf-8")
    meta, body = split_frontmatter(raw)

    print("解析出的元数据：")
    for key, value in meta.items():
        print(f"  {key} = {value!r}")
    print(f"\n正文字符数：{len(body)}")
    print(f"正文第一个标题：{body.splitlines()[0]}")
```

运行：

```bash
python3 parse_frontmatter.py
```

预期输出：

```text
解析出的元数据：
  title = '周会纪要'
  author = '你的名字'
  tags = ['产品', '周会']
  priority = 'high'

正文字符数：128
正文第一个标题：# 周会纪要
```

注意 `tags` 被解析成了 Python 列表而不是字符串——这就是 YAML 的缩进列表语法在起作用。如果你写成 `tags: 产品, 周会`，得到的就是一个字符串 `'产品, 周会'`，后续按标签过滤时会对不上。

### 4.4 第三步：用 Pydantic 校验 JSON 的结构

JSON 语法合法不等于**内容合规**。`{"tasks": "买牛奶"}` 语法没问题，但结构完全错。
下面的脚本用 `Pydantic`（阶段 0 第 3 课会正式讲，这里先看它怎么用）校验一份待办数据：

```python
from enum import Enum

from pydantic import BaseModel, Field, ValidationError


class Priority(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


class Task(BaseModel):
    title: str = Field(min_length=1)
    priority: Priority
    due_date: str | None = None


class TaskList(BaseModel):
    tasks: list[Task] = Field(min_length=1)


good_payload = {
    "tasks": [
        {"title": "交房租", "priority": "high", "due_date": "2026-12-05"},
        {"title": "预约体检", "priority": "medium"},
    ]
}

bad_payload = {
    "tasks": [
        {"title": "买牛奶", "priority": "非常紧急"},
    ]
}

print("== 合法数据 ==")
print(TaskList.model_validate(good_payload).model_dump_json(indent=2))

print("\n== 非法数据 ==")
try:
    TaskList.model_validate(bad_payload)
except ValidationError as exc:
    print(exc)
```

预期输出（节选）：

```text
== 合法数据 ==
{
  "tasks": [
    {
      "title": "交房租",
      "priority": "high",
      "due_date": "2026-12-05"
    },
    {
      "title": "预约体检",
      "priority": "medium",
      "due_date": null
    }
  ]
}

== 非法数据 ==
1 validation error for TaskList
tasks.0.priority
  Input should be 'high', 'medium' or 'low' [type=enum, input_value='非常紧急', input_type=str]
```

请仔细看最后那行报错：它精确指出了 `tasks.0.priority`（第一个待办的 priority 字段）以及允许的取值。
**这就是「契约式校验」的价值**——错误在入口就被拦住，还顺手告诉你改哪里。

### 4.5 常见报错排查

#### 报错 1：`yaml.scanner.ScannerError: found character '\t' that cannot start any token`

完整报错类似：

```text
yaml.scanner.ScannerError: while scanning for the next token
found character '\t' that cannot start any token
  in "note.md", line 5, column 3
```

**原因**：Frontmatter 里用了 Tab 缩进。
**定位**：按报错给的行列号去看，或者用命令把 Tab 显形：

```bash
grep -n $'\t' note.md
```

macOS 自带的 BSD `grep` 不支持 `-P` 参数，上面这种 `$'\t'` 写法在 macOS 与 Linux 上都能用。

**修复**：把 Tab 全部换成空格。在 VS Code 里按 `Ctrl+Shift+P`，搜索 `Convert Indentation to Spaces`；Vim 里执行 `:set expandtab` 后重新缩进。

#### 报错 2：`json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes`

完整报错类似：

```text
json.decoder.JSONDecodeError: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)
```

**原因**：三种高频写法错误——用了单引号 `{'a': 1}`、最后一个元素多了逗号 `{"a": 1,}`、或者用了 Python 的 `True/None` 而不是 `true/null`。
**定位**：报错给了行列号，直接跳过去看那个位置前后三个字符。
**修复**：JSON 只认双引号；不允许尾逗号；布尔是小写 `true/false`，空值是 `null`。

一个快速自检命令（先造一个最小 JSON 文件，避免「文件不存在」把你带偏）：

```bash
printf '{"ok": true}\n' > data.json
python3 -c "import json,pathlib;json.loads(pathlib.Path('data.json').read_text())" && echo "JSON 合法"
```

#### 报错 3：`ValueError: 文件第一行必须是 ---`

**原因**：Frontmatter 前面有空行，或者编辑器保存时加了 UTF-8 BOM。
**定位**：

```bash
head -c 16 note.md | xxd
```

如果开头是 `efbb bf`，说明有 BOM。
**修复**：用无 BOM 的 UTF-8 重新保存；在脚本里也可以写成 `text.lstrip("\ufeff")` 兜底，但更好的做法是从源头消灭 BOM。

#### 报错 4：`ensurepip is not available`（建虚拟环境失败）

完整报错类似：

```text
The virtual environment was not created successfully because ensurepip is not
available.  On Debian/Ubuntu systems, you need to install the python3-venv
package.
```

**原因**：Debian / Ubuntu 把「创建虚拟环境」拆成了独立系统包，最小安装默认不带。这不是你的命令写错了。
**定位**：

```bash
python3 -m venv .venv; echo "退出码：$?"
```

看到退出码 `1` 与 `ensurepip` 字样，就是这个问题。
**修复**（二选一）：

```bash
# 方案一：装系统包后重试
sudo apt update && sudo apt install -y python3-venv
python3 -m venv .venv

# 方案二：改用 uv，不依赖 ensurepip
uv venv && source .venv/bin/activate
```

**为什么不在本书里统一用 `uv`**：因为 `uv` 不是每台机器都预装，而 `venv` 是标准库的一部分，覆盖面更广。两条路都给你，卡住时能立刻换道。

### 4.6 格式自检小工具

把下面这个脚本存成 `check_formats.py`，以后写完任何配置文件都可以先跑一遍：

```python
import json
import sys
from pathlib import Path

import yaml


def check(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()

    if suffix == ".json":
        json.loads(text)
        print(f"[OK] {path} 是合法 JSON")
    elif suffix in {".yaml", ".yml"}:
        data = yaml.safe_load(text)
        print(f"[OK] {path} 是合法 YAML，顶层类型 {type(data).__name__}")
    elif suffix == ".md" and text.startswith("---"):
        meta = yaml.safe_load(text.split("---", 2)[1])
        if not isinstance(meta, dict):
            print(f"[WARN] {path} 的 Frontmatter 不是键值对，可能只是水平线")
            return
        print(f"[OK] {path} 的 Frontmatter 字段：{list(meta)}")
    else:
        print(f"[SKIP] {path} 无需校验")


if __name__ == "__main__":
    for name in sys.argv[1:]:
        check(Path(name))
```

```bash
python3 check_formats.py note.md
```

预期输出：

```text
[OK] note.md 的 Frontmatter 字段：['title', 'author', 'tags', 'priority']
```

## 5. 本课自检清单与小练习

**练习 1**：把你最近一次发给 AI 的长提示词改成 Markdown 结构，至少包含「任务 / 输入 / 要求 / 输出格式」四个二级标题，并把素材放进 `<document>` 标签。

**练习 2**：为「读书笔记」设计一份 YAML Frontmatter，要求包含 `title`、`author`、`status`（只能取 `reading`、`done`、`paused`）、`rating`（1~5 的整数）。写完后用 `check_formats.py` 验证。

**练习 3**：给练习 2 的笔记再设计一份 JSON Schema，要求 `additionalProperties` 为 `false`，然后故意把 `status` 写成 `finished`，观察 `Pydantic` 报错信息里有没有指出正确取值。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 2 的 Frontmatter：

```yaml
---
title: 《深度工作》读书笔记
author: 卡尔·纽波特
status: reading
rating: 4
---
```

练习 3 的核心约束（JSON Schema）：

```json
{
  "type": "object",
  "required": ["title", "author", "status", "rating"],
  "additionalProperties": false,
  "properties": {
    "status": { "type": "string", "enum": ["reading", "done", "paused"] },
    "rating": { "type": "integer", "minimum": 1, "maximum": 5 }
  }
}
```

再用 `Pydantic` 把同一份约束写成可执行代码：

```python
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class Note(BaseModel):
    title: str
    author: str
    status: Literal["reading", "done", "paused"]
    rating: int = Field(ge=1, le=5)


try:
    Note(title="《深度工作》读书笔记", author="卡尔·纽波特", status="finished", rating=4)
except ValidationError as exc:
    print(exc.errors()[0]["loc"], exc.errors()[0]["msg"])
```

把 `status` 写成 `finished` 后，`Pydantic` 会报 `('status',) Input should be 'reading', 'done' or 'paused'`，并给出出错字段路径。这就是「提前失败、精确报错」的工程价值。

</details>

## 6. 下一课预告（或结语）

格式搞懂了，下一个问题立刻出现：这些文件放在哪？怎么用命令找到它们、怎么保证密钥不会误传上网？
下一课我们进终端，把这些每天都要用的动作练成肌肉记忆——`cd`、`ls`、`grep`、环境变量、`.env` 与 Git 的第一道安全防线。
