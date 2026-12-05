# 第 3.3 课：从零写 `SKILL.md`——让技能被找到、被读懂、被信任

> **本课耗时预估**：25 分钟 | **前置要求**：第 3.1、3.2 课 | **本课目标**：写出一份格式合法、触发准确、步骤可执行的 `SKILL.md`，并用校验脚本在上线前抓出问题。

你照着教程写了一个技能：`SKILL.md` 有 300 行，把你知道的所有检查规则都写了进去。
装上去之后，AI 从来不主动用它；你手动点名，它读了两屏就开始漏步骤。
你以为是模型不行，其实是这份文件同时犯了三个错：**名字对不上、描述没触发、正文太胖**。

`SKILL.md` 是技能的唯一入口，它既要给「发现层」看（名字与描述），又要给「激活层」看（正文）。这两个读者要的东西完全不同，写作时必须分开考虑。

## 1. 本课学习目标

- [ ] 能写出符合 `agentskills.io` 规范的 Frontmatter，知道哪些字段必填、哪些不能自造
- [ ] 能设计一段「能力 + 触发 + 范围」齐全的 `description`
- [ ] 能用六块结构写出可执行的正文，而不是一篇知识散文
- [ ] 能控制正文长度，把细节正确下沉到 `references/` 与 `scripts/`
- [ ] 能用校验脚本检查名称、描述、章节与密钥
- [ ] 能诊断「技能不触发」「触发后跳步」两类高频问题

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Frontmatter（前置元数据）`**，指的是：`SKILL.md` 顶部用两行 `---` 包住的 YAML，声明 `name`、`description` 等字段。
- **`Name Constraint（名称约束）`**，指的是：`name` 必须与技能目录同名，只能用小写字母、数字、连字符，长度不超过 64。
- **`Description（描述）`**，指的是：发现层与 `name` 一起加载的主要匹配信号，必须同时说明「做什么」与「什么时候用」。
- **`Body（正文）`**，指的是：Frontmatter 之后的内容，负责步骤、输出解读、边界与失败处理。
- **`Allowed Tools（预授权工具列表）`**，指的是：Frontmatter 里用空格分隔的工具名列表（实验性）。Claude Code 会据此在调用该技能的当轮免询问放行对应工具；OpenCode 目前不解释该字段。它不是「预期用到的工具」，而是**权限声明**，第三方技能必须单独审查。
- **`Metadata（元数据）`**，指的是：放作者、版本等自定义信息的字段。规范字段放顶层，自定义信息放这里。
- **`Skill Validator（技能校验器）`**，指的是：在上线前检查名称、描述、章节、密钥的脚本，把「格式错误」挡在安装之前。
- **`Trigger Vocabulary（触发词表）`**，指的是：用户真实会说的动词与名词集合，例如 review、lint、check、审校、检查、发布前。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 Frontmatter：字段少，规则硬

```yaml
---
name: markdown-doc-auditor
description: Audit Markdown for heading structure, broken links, and placeholders. Use when the user asks to review, lint, check, or fix a Markdown document or docs folder before publishing.
metadata:
  author: your-name
  version: "1.0.0"
---
```

| 字段 | 必填 | 规则 |
| :--- | :---: | :--- |
| `name` | ✅ | 与目录同名；小写字母、数字、连字符；≤64；首尾不能是连字符，不能有连续连字符 |
| `description` | ✅ | 1~1024 字符；写清能力与触发条件 |
| `license` | 否 | 许可证标识 |
| `compatibility` | 否 | 兼容性说明 |
| `metadata` | 否 | 作者、版本等自定义键值 |
| `allowed-tools` | 否 | 空格分隔的预授权工具名（实验性；客户端支持不一） |

**为什么不能自造顶层字段**：严格校验工具会把未知字段当成非法输入。作者、版本放 `metadata`，既有位置，又不会破坏规范。
**不这么做会引起什么错误**：你在顶层写 `version: 1.0`，严格校验器会拒绝；宽松客户端可能忽略未知字段，但迁移时就会暴露。

### 3.2 `description`：一句话决定技能生死

写描述前，先列出用户可能说的三种话：正式说法（review this document）、口语说法（帮我看看这个 README）、场景说法（发布前检查一下）。描述不必逐字覆盖，但至少要覆盖每类里的一个高频词。

合格描述包含三件事：

1. **能力**：检查什么（标题结构、断链、占位符）。
2. **触发**：用户会说什么（review / lint / check / 审校 / 检查）。
3. **范围**：什么时候用（发布前、提交前、文档交接前）。

| 写法 | 评价 |
| :--- | :--- |
| `一个 Markdown 工具` | ❌ 不知道何时用 |
| `检查 Markdown` | ❌ 触发词太窄，用户说「审一下 README」可能不命中 |
| `Audit Markdown for structure and links. Use when the user asks to review, lint, or check a README or docs folder before publishing.` | ✅ 能力、触发、时机齐全 |

**为什么中英文触发词都要考虑**：用户可能说「帮我看看这个 README」，也可能说「review this doc」。描述里覆盖两类表达，命中率更高。
**为什么不要把检查清单写进描述**：描述乘以技能数量，越长发现层越贵；细节放正文与 `references/`。

### 3.3 正文六块：照着做就能完成

| 区块 | 必须回答 | 反例 |
| :--- | :--- | :--- |
| 什么时候用 | 哪些请求该触发 | 「适用于各种文档场景」 |
| 什么时候不用 | 哪些请求不该触发 | 整块缺失 |
| 输入 | 需要用户提供什么 | 「给我文件」 |
| 步骤 | 先做什么、后做什么 | 「分析并优化」 |
| 输出解读 | 结果怎么读、怎么转述 | 只贴脚本输出 |
| 边界与失败 | 不能做什么、出错怎么办 | 「注意安全」 |

**为什么「什么时候不用」不能省**：技能误触发比不触发更烦人。写清「不适用于内容改写、翻译、事实核查」，模型才不会拿检查器去干审稿的活。
**为什么步骤要编号**：模型按顺序执行时更稳；出问题也能说清「第 3 步错了」，而不是「整体感觉不对」。

### 3.4 写作风格：祈使句、短句、可验证

❌ 菜鸟写法：

```markdown
## 步骤

请仔细分析文档，尽量发现问题，注意保持专业，必要时给出建议。
```

✅ 老手写法：

```markdown
## 步骤

1. 运行 `python3 scripts/audit_markdown.py <path>`。
2. 按 `rule` 分类汇总问题，不要逐行复述。
3. 每条问题给出「位置 + 现状 + 建议」，等待用户确认后再改。
4. 修改后复跑脚本，确认退出码为 `0`。
```

**为什么用祈使句**：技能是操作手册，不是倡议书。「仔细分析」无法判断是否执行，「运行脚本」可以。
**为什么每条都要能验证**：不能验证的步骤，模型可以用一句「已检查」糊弄过去；能验证的步骤，你可以拿输出对照。

### 3.5 上线前跑一次校验

校验器至少检查五项：

1. `SKILL.md` 存在，Frontmatter 合法。
2. `name` 与目录名一致，字符合法。
3. `description` 非空，包含触发词。
4. 正文包含「什么时候用 / 步骤 / 边界」三类章节。
5. 没有硬编码密钥。

### 3.6 一份可直接套用的正文骨架

```markdown
# 技能名

## 什么时候用

- 用户要求……时。

## 什么时候不用

- 用户要……时（这是另一个技能的职责）。

## 输入

- 必需：……

## 步骤

1. 先……
2. 再……

## 输出解读

| 字段/规则 | 含义 | 怎么转述 |
| :--- | :--- | :--- |
| …… | …… | …… |

## 边界与失败

- 不……
- 路径不存在时……
```

**为什么用这个骨架**：它覆盖了模型执行时最需要的六件事：何时开始、何时停止、需要什么、怎么做、结果怎么读、出错怎么办。少一块，模型就要猜。
**不这么做的后果**：正文写成一篇介绍文章，模型读完知道「这个技能很厉害」，但不知道第一步该敲什么命令。

### 3.7 名称与目录的四个常见错误

| 错误 | 例子 | 修法 |
| :--- | :--- | :--- |
| 大写或下划线 | `Markdown_Auditor` | 改成 `markdown-auditor` |
| 首尾或连续连字符 | `-pdf`、`pdf--tool` | 改成 `pdf`、`pdf-tool` |
| 超过 64 字符 | 一长串描述当名字 | 取核心动词 + 对象 |
| 名字与目录不一致 | 目录 `doc-audit`，name `markdown-doc-auditor` | 二者统一，推荐改目录 |

**为什么名称要短**：名称会出现在技能列表、日志与用户的选择界面里。短名称更容易被记住，也减少拼写错误。

### 3.8 中英文描述怎么选

| 场景 | 建议 | 原因 |
| :--- | :--- | :--- |
| 团队使用中文 | 中文描述 + 英文触发词 | 用户可能中英混说 |
| 开源分享 | 英文描述 | 覆盖面更广 |
| 内部工具、用户固定 | 用户的语言 | 命中率优先 |

**为什么可以混写**：描述是给模型读的自然语言，不是给编译器解析的枚举。只要触发词覆盖真实说法，混写不会降低效果。
**不这么做的后果**：只写英文，中文用户说「帮我审一下」时不命中；只写中文，英文 issue 里的说法又不命中。

### 3.9 校验器的误报与漏报

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| 描述长度刚过阈值却被判失败 | 阈值按字符算，中文与英文密度不同 | 调整阈值，或改成「包含触发词」判断 |
| 正文含「边界」但仍报缺失 | 章节标题写法不同 | 统一标题，或让校验器接受同义词 |
| 密钥扫描误报示例文本 | 文档里写了假的 `sk-` 长串 | 示例改成拼接字符串或占位符 |

**为什么校验器也要被测试**：它是技能的质量门禁，自己误报会让作者干脆绕过它。给校验器补正例与反例，和给业务脚本写测试同样重要。

### 3.10 正文里的示例怎么放

示例是正文里最容易膨胀的部分。三条规则：

1. **一个示例只演示一个要点**，不要把输入、输出、错误处理全塞进同一段。
2. **示例要能被复制执行**，不要写「类似上面的结构」这种指代。
3. **超过 20 行的示例移到 `references/examples.md`**，正文只留一句「参考 examples 的第 2 节」。

**为什么示例也会影响触发后的稳定性**：模型会模仿示例的格式。示例里用了 `null`，输出契约却写「留空」，它就会摇摆。示例与契约必须逐字一致，否则模型会优先模仿示例，而不是遵守文字规则。示例越短，越容易被完整模仿。长示例拆成两个短示例，每个只保留一个判断点；其余细节放 `references/`。

### 3.11 一段描述的重写过程

原文：

```text
一个非常强大、全面的文档处理工具，支持各种格式、各种场景，能够帮助用户完成文档相关的任务。
```

重写后：

```text
Audit Markdown for heading structure, broken links, and placeholders. Use when the user asks to review, lint, or check a README or docs folder before publishing.
```

改动点：

1. 删掉「非常强大、全面、各种」这类无法验证的形容词。
2. 把能力收敛到三个具体检查项。
3. 补上触发动词（review / lint / check）与时机（before publishing）。

**为什么重写后更容易触发**：模型在发现层只需要判断「这个任务是否涉及 Markdown 结构检查」。原文什么都说，等于什么都没说。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 建一个最小技能

```bash
mkdir -p ~/ai-lab/authoring-lab/my-skill && cd ~/ai-lab/authoring-lab/my-skill
```

新建 `SKILL.md`：

```markdown
---
name: my-skill
description: Summarize meeting notes into decisions and action items. Use when the user asks to summarize a meeting transcript, extract action items, or turn notes into a project update.
metadata:
  version: "0.1.0"
---

# 会议纪要整理

## 什么时候用

用户提供会议记录，要求整理结论、行动项或项目更新时。

## 什么时候不用

需要改写文章、翻译、或判断合同风险时。

## 输入

一份会议记录文本，或包含记录的 Markdown 文件路径。

## 步骤

1. 通读记录，标出已确认的结论。
2. 提取行动项，补齐负责人和截止时间；缺失写「待确认」。
3. 按「结论 / 行动项 / 待确认」三节输出。
4. 检查每条结论是否能在原文找到依据。

## 输出解读

行动项表格中，「待确认」表示记录没有给出对应信息，不要替参会人补。

## 边界与失败

- 不补充记录之外的事实。
- 记录过短时，先说明信息不足，再给出能确认的部分。
```

### 4.2 写校验脚本

先回到 `my-skill` 的上一层，再新建 `validate_skill.py`（脚本要操作 `my-skill/` 目录）：

```bash
cd ~/ai-lab/authoring-lab
```

新建 `validate_skill.py`：

```python
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SECRET_RE = re.compile(r"\b(sk-[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,})\b")
REQUIRED_SECTIONS = ("什么时候用", "步骤", "边界")


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        raise ValueError("第一行必须是 ---")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("Frontmatter 没有闭合")
    meta = {}
    for line in parts[1].splitlines():
        if ":" in line and not line.strip().startswith("#"):
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta


def main(skill_dir: Path) -> int:
    path = skill_dir / "SKILL.md"
    problems = 0
    if not path.exists():
        print("[FAIL] 缺少 SKILL.md")
        return 1

    text = path.read_text(encoding="utf-8")
    try:
        meta = parse_frontmatter(text)
    except ValueError as exc:
        print(f"[FAIL] Frontmatter：{exc}")
        return 1

    name = meta.get("name", "")
    name_ok = len(name) <= 64 and bool(NAME_RE.fullmatch(name)) and name == skill_dir.name
    print(f"[{'PASS' if name_ok else 'FAIL'}] name：{name or '空'} / 目录 {skill_dir.name}")
    problems += 0 if name_ok else 1

    desc = meta.get("description", "")
    trigger_ok = any(word in desc.lower() for word in ("use when", "when the user", "使用", "当用户"))
    desc_ok = 0 < len(desc) <= 1024 and trigger_ok
    print(f"[{'PASS' if desc_ok else 'FAIL'}] description：{len(desc)} 字符")
    problems += 0 if desc_ok else 1

    missing = [item for item in REQUIRED_SECTIONS if item not in text]
    print(f"[{'PASS' if not missing else 'FAIL'}] 正文章节：{', '.join(missing) if missing else '齐全'}")
    problems += 0 if not missing else 1

    if SECRET_RE.search(text):
        print("[FAIL] 正文疑似包含常见格式密钥")
        problems += 1
    else:
        print("[PASS] 未发现常见格式密钥")

    print(f"\n结果：{problems} 个问题")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
```

运行：

```bash
python3 validate_skill.py my-skill; echo "退出码：$?"
```

预期：

```text
[PASS] name：my-skill / 目录 my-skill
[PASS] description：173 字符
[PASS] 正文章节：齐全
[PASS] 未发现常见格式密钥

结果：0 个问题
退出码：0
```

### 4.3 故意制造一次名称错误

```bash
mv my-skill renamed-skill
python3 validate_skill.py renamed-skill; echo "退出码：$?"
```

预期：

```text
[FAIL] name：my-skill / 目录 renamed-skill
[PASS] description：173 字符
[PASS] 正文章节：齐全
[PASS] 未发现常见格式密钥

结果：1 个问题
退出码：1
```

这说明**目录名也是契约**。客户端按目录名建索引，名字对不上就会出问题；校验器提前把它拦住。

### 4.4 常见报错排查

#### 报错 1：描述明明写了，技能还是不触发

**原因**：描述只有能力、没有触发词，或者触发词是你的说法而不是用户的说法。
**定位**：把描述单独读一遍，问自己「用户在什么场景下会说这句话」。
**修复**：补 `Use when the user asks to ...`，并加入用户真实会说的动词（review / check / 审校 / 检查 / 发布前）。

#### 报错 2：Frontmatter 解析失败

**三个高频原因**：第一行不是 `---`、冒号后缺空格、用了 Tab 缩进。
**修复**：用空格重写；`head -8 SKILL.md` 检查；必要时用 `yaml.safe_load` 验证。

#### 报错 3：技能激活后模型跳步

**原因**：步骤写成了段落，没有编号；或者关键约束藏在长文中间。
**修复**：改成编号步骤；每条步骤一个动作；把「必须做」的检查放最后一条「验证」。

#### 报错 4：`[FAIL] 缺少 SKILL.md`

**原因**：工作目录不对。你可能在 `my-skill/` 里执行 `python3 validate_skill.py my-skill`，脚本会去找 `my-skill/my-skill/SKILL.md`。
**修复**：回到上一层再执行：`cd ~/ai-lab/authoring-lab && python3 validate_skill.py my-skill`。

#### 报错 5：正文太长，模型只读了前半部分

**原因**：正文超过 200 行，细节没有下沉。
**修复**：把检查清单移到 `references/`，把可执行逻辑移到 `scripts/`，正文只留「什么时候用、步骤、边界、去哪找细节」。

## 5. 本课自检清单与小练习

**练习 1**：为一个你熟悉的任务写 `SKILL.md`，要求 Frontmatter 合法、描述含触发词、正文含六块，并用 `validate_skill.py` 跑到退出码 `0`。

**练习 2**：把你的描述压缩到 200 字符以内，同时保留能力、触发、范围三类信息，说明删掉了什么、为什么可以删。

**练习 3**：找出一个「什么时候不用」写得太窄的技能，补两条不该触发的场景，并说明这样能避免什么误触发。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 2 的压缩示例：

原文 260 字符，删掉「支持多种文档格式」「可扩展」这类不影响触发的描述，保留：

```text
Audit Markdown for structure, links, and placeholders. Use when the user asks to review, lint, or check a README or docs folder before publishing.
```

它仍然是「能力 + 触发 + 范围」三件套，但发现层成本下降约三分之一。

练习 3 的示例：

```text
## 什么时候不用

- 用户要改写、翻译或润色内容时。
- 用户要判断事实是否正确或合同风险时。
- 文档不是 Markdown 时。
```

这三条把「内容工作」和「结构检查」分开，减少误触发。

</details>

## 6. 下一课预告（或结语）

`SKILL.md` 写好了，但它现在还只是「说明书」。真实任务里，模型需要数行数、查文件、跑校验——这些确定性工作交给脚本更可靠。
下一课讲技能与脚本的配合：接口怎么设计、退出码怎么约定、输出怎么交给模型，以及怎样用测试保证脚本不悄悄改坏。
