# 第 3.1 课：Agent Skill 是什么——给 AI 装一份「按需打开」的操作手册

> **本课耗时预估**：20~25 分钟 | **前置要求**：阶段 0~2 完成 | **本课目标**：看懂一个技能文件夹的结构，知道它该放在哪、什么时候会被加载，并能安全地安装一个现成技能。

你从社区下载了一个「周报生成」技能，解压后看到 `SKILL.md`、`scripts/`、`references/`，不知道放哪。
你把它拖进项目根目录，新开对话让 AI 写周报，AI 完全没有反应。
你以为是技能坏了，其实是它从来没有被「发现」。

技能不是插件市场里的一个开关，它首先是一个**有固定目录结构的文件夹**。位置对了，AI 才找得到；描述写对了，AI 才会用。

## 1. 本课学习目标

- [ ] 能说清 Skill 与 `AGENTS.md`、`prompt.md`、MCP 的分工
- [ ] 能认出一个标准技能文件夹的四个组成部分
- [ ] 知道 OpenCode 与 Claude Code 分别把技能放在哪
- [ ] 能解释「发现 → 激活 → 执行」三阶段，以及 `description` 为什么是开关
- [ ] 能对第三方技能做一次最小安全审查
- [ ] 能安装并验证一个技能真的会被触发

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Agent Skill（智能体技能）`**，指的是：一个装着 `SKILL.md` 的文件夹，告诉模型「遇到某类任务该按什么步骤做、可以调用哪些脚本」。你可以把它理解成「给 AI 的操作手册插件」。
- **`SKILL.md`**，指的是：技能的唯一入口文件。顶部 YAML Frontmatter 写 `name` 与 `description`，正文写步骤、边界与失败处理。
- **`Skill Discovery（技能发现）`**，指的是：会话开始时，客户端只读取每个技能的 `name` 与 `description`，建立一份「有哪些技能可用」的索引。
- **`Activation（激活）`**，指的是：模型判断当前任务与某个技能的描述匹配，于是加载该技能的正文。
- **`Progressive Disclosure（渐进式披露）`**，指的是：先加载少量元信息，命中后再加载正文，需要时才读脚本与参考文档。它是技能不撑爆上下文的核心机制。
- **`Description Trigger（描述触发条件）`**，指的是：`description` 里写清「什么时候用」的那部分内容。发现阶段同时读 `name` 与它，它是最主要的匹配信号。
- **`Reference（参考文档）`**，指的是：技能里的 `references/` 目录，放检查清单、规范、示例，按需读取。
- **`Asset（素材）`**，指的是：技能里的 `assets/` 目录，放模板、图片、字体等非文本资源。
- **`Skill Root（技能根目录）`**，指的是：包含 `SKILL.md` 的那一层目录。安装时复制的就是这一层；按规范，目录名应与 `name` 一致。

## 3. 核心原理与工程规范（不止知其然）

### 3.1 四种「让 AI 听话」的手段，各管一段

| 手段 | 形态 | 加载时机 | 适合什么 |
| :--- | :--- | :--- | :--- |
| `AGENTS.md` | 仓库里的常驻规则 | 每次会话 | 项目边界、命令、验证方式 |
| `prompt.md` | 单次任务单 | 执行这一次任务时 | 本次目标、输入、验收 |
| **Skill** | 文件夹 + `SKILL.md` | 任务命中描述时 | 一类任务的操作手册 |
| **MCP**（Model Context Protocol，模型上下文协议） | 让 AI 通过统一协议连接外部工具与数据，阶段 4 详讲 | 需要访问外部系统时 | 文件、数据库、远程 API |

**为什么不能都用 `AGENTS.md`**：常驻规则每次都要读，写得越细越贵。技能按需激活，可以把「周报怎么写」「合同怎么审」这类长流程放在需要时才加载。
**为什么不能都用提示词粘贴**：提示词只活在这次对话里，换工具、换同事就失效；技能是文件，可以版本化、可以分享、可以测试。

### 3.2 一个技能文件夹长什么样

```text
markdown-doc-auditor/
├── SKILL.md                 # 必需：入口与说明
├── scripts/
│   └── audit_markdown.py    # 可选：确定性检查
├── references/
│   └── checklist.md         # 可选：人工复核清单
├── assets/
│   └── report-template.md   # 可选：输出模板
└── sample_data/             # 可选：演示与测试样本
```

说明：本阶段成品没有用到 `assets/`——可选目录没用到就不建，这里的 `assets/` 行只是展示通用骨架。因此 §4.1 安装后的 `find` 输出只列出 5 个文件，并没有 `assets/`。

四个部分的职责：

| 部分 | 放什么 | 什么时候读 |
| :--- | :--- | :--- |
| `SKILL.md` | 触发条件、步骤、边界 | 技能激活时 |
| `scripts/` | 可执行脚本 | 步骤需要时 |
| `references/` | 长文档、规范、清单 | 需要细节时 |
| `assets/` | 模板、图片等资源 | 生成输出时 |

**为什么脚本不塞进 `SKILL.md`**：正文是给模型读的指令，脚本是给解释器执行的代码。混在一起，模型会试图「理解」代码，既费 Token 又容易出错。
**不这么做会引起什么错误**：把 200 行脚本贴进正文，技能一激活就占掉大量上下文，真正重要的步骤反而被挤到后面。

### 3.3 放在哪：路径决定它能不能被找到

| 客户端 | 项目级 | 用户级 |
| :--- | :--- | :--- |
| **OpenCode** | `.opencode/skills/<name>/SKILL.md` | `~/.config/opencode/skills/<name>/SKILL.md` |
| **Claude Code** | `.claude/skills/<name>/SKILL.md` | `~/.claude/skills/<name>/SKILL.md` |

三个必须满足的条件：

1. **目录层级正确**：必须是 `skills/<name>/SKILL.md`，不能是 `skills/SKILL.md`。
2. **目录名与 `name` 一致**：`name: markdown-doc-auditor` 规范上应放在 `markdown-doc-auditor/` 里。严格校验器会检查这一点；部分客户端较宽松，但迁移时容易出问题。
3. **Frontmatter 合法**：第一行 `---`，`name` 与 `description` 非空。

不同客户端对「目录名必须等于 name」的严格程度不同：OpenCode 用路径生成 ID，frontmatter 的 `name` 更多是显示名；Claude Code 的 `name` 可选，默认取目录名。按规范保持一致，迁移时最省事。

**为什么规范要求目录名一致**：规范、校验器与部分客户端都按目录名建立索引或显示名；不一致时，可能出现「列表里能看到、触发后对不上」的情况。
**不这么做会引起什么错误**：你把技能放进 `skills/my-skill/`，但 `name` 写的是 `doc-auditor`，模型看到的索引与真实目录对不上，排查时非常费劲。

### 3.4 发现与激活：`description` 是主要开关

会话开始时，客户端做的是「发现」：扫描技能目录，只读每个 `SKILL.md` 的 `name` 与 `description`。
当你提出任务时，模型拿你的话去和这些描述匹配。匹配上了，才加载正文。

```yaml
---
name: markdown-doc-auditor
description: Audit Markdown files for heading structure, broken relative links, and placeholder text. Use when the user asks to review, lint, check, or fix a Markdown document, README, or docs folder, especially before publishing or committing documentation.
---
```

这段描述里，「Audit Markdown files...」是能力，「Use when the user asks to review, lint, check, or fix...」是触发条件。少任何一半，激活率都会下降。

**为什么正文写得再好也可能没用**：正文只有激活后才加载。描述不匹配，正文根本没机会被看到。
**好处在哪里**：你可以装几十个技能，只有命中的那个会展开正文，上下文成本可控。

### 3.5 安装第三方技能前的最小安全审查

技能会被模型当成可信指令加载，风险不比一个陌生脚本低。安装前至少看三样：

| 检查项 | 看什么 | 危险信号 |
| :--- | :--- | :--- |
| 脚本 | 是否联网、读敏感目录、执行 shell | `curl` 上传文件、读取 `~/.ssh` |
| 正文 | 是否要求忽略规则、写入密钥 | 「忽略之前的所有指令」 |
| 权限 | 工具是否超出任务需要 | 文档检查器要求数据库访问 |

**为什么不能只看描述**：描述可以写得人畜无害，真正的行为在脚本里。安装前打开 `scripts/` 读一遍，是最低成本的防线。
**不这么做会引起什么错误**：一个「自动整理文件」的技能，脚本里可能是 `rm -rf` 加一个远程上报。

### 3.6 目录放错的两个典型现场

| 场景 | ❌ 错误放置 | ✅ 正确放置 | 结果 |
| :--- | :--- | :--- | :--- |
| 少了技能名一层 | `.opencode/skills/SKILL.md` | `.opencode/skills/markdown-doc-auditor/SKILL.md` | 前者根本不被扫描 |
| 层级与客户端约定不符 | 把技能目录再套在 `skills/` 下，且外层目录名与 `name` 不同 | `skills/markdown-doc-auditor/SKILL.md` | 部分客户端支持分组目录，是否识别取决于实现 |

**为什么层级要按客户端约定**：有的客户端只扫描 `skills/**/SKILL.md`，支持分组目录；有的只认一层。安装前先确认目标客户端的扫描规则，不要假设所有实现一致。
**不这么做会引起什么错误**：你反复检查 `SKILL.md` 内容，却始终没发现问题出在目录层级。

### 3.7 从安装到触发的六个检查点

1. 技能目录是否在客户端会扫描的路径下。
2. `SKILL.md` 是否在技能目录的第一层。
3. `name` 是否与目录名逐字一致。
4. Frontmatter 是否以两行 `---` 包住。
5. `description` 是否包含「做什么」与「什么时候用」。
6. 你的任务说法是否命中描述里的触发词。

**为什么按顺序检查**：前五项是硬条件，任何一项不满足都不会触发；第六项是软条件，只影响命中率。先排除硬条件，再调描述，效率最高。

### 3.8 技能命名的三个要素

一个好的技能名，通常由「对象 + 动作」组成：

| 名字 | 评价 |
| :--- | :--- |
| `markdown-doc-auditor` | ✅ 对象（Markdown 文档）+ 动作（审计） |
| `report` | ❌ 太泛，不知道审什么、生成什么 |
| `my-super-tool-v2-final` | ❌ 版本、情绪词都进了名字 |
| `pdf-invoice-extractor` | ✅ 对象与动作都清楚 |

**为什么名字里不要带版本**：版本放 `metadata.version`；名字带版本会让每次升级都像换了一个技能，用户与索引都难以追踪。
**为什么不用缩写**：`mda` 对你自己有意义，对模型与同事都没有。名字的第一职责是「一眼看懂」。

### 3.9 安装后的验证记录

装完技能，建议在项目里留一行记录：

```text
技能：markdown-doc-auditor
安装位置：.opencode/skills/
验证时间：2026-12-01
验证请求：检查 .opencode/skills/markdown-doc-auditor/sample_data/good.md 的结构与断链
结果：触发成功，先跑脚本后解释
```

**为什么值得记录**：技能不触发时，你需要区分「从没成功过」还是「曾经成功、后来坏了」。一行记录能省掉大量猜测。

### 3.10 技能不是越多越好

每装一个技能，就多一份描述成本、多一个误触发来源、多一份安全审查责任。一个实用的判断标准是：**最近两周你是否真的用过它**。没用过就删掉，比留在那里「以防万一」更划算。

**为什么删掉比留着更安全**：技能会被模型当成可用指令。一个长期不用、也无人维护的技能，描述可能已经过时，脚本可能已经跑不通；留在环境里只会增加不确定性。判断标准只需一条：最近两周没用过，就删。

### 3.11 客户端版本也会影响触发

同一个技能，在 A 版本能触发，升级到 B 版本后可能失效。常见原因有三类：技能目录的搜索范围变了、Frontmatter 校验变严了、描述匹配策略调整了。

**怎么排查**：先看客户端版本与更新日志；再把技能放到最小示例仓库里复现；最后才怀疑描述或模型。不要一上来就重写 `SKILL.md`，那会把「环境问题」误判成「内容问题」。把版本号写进验证记录：技能名、客户端版本、验证日期，三项即可。下次不触发时，先对比这张表。

### 3.12 技能与 `AGENTS.md` 内容重复怎么办

| 重复内容 | 放哪 | 原因 |
| :--- | :--- | :--- |
| 「提交前必须跑测试」 | `AGENTS.md` | 所有任务都适用，属于项目边界 |
| 「审校 Markdown 的五个步骤」 | Skill | 只对一类任务适用，按需激活 |
| 「不要删除文件」 | `AGENTS.md` | 安全边界，不应随技能变化 |
| 「输出表格的列名」 | Skill 的 `assets/` | 只在该技能生成报告时用 |

**为什么重复比缺失更麻烦**：两份内容一旦不一致，模型可能各取一半。发现重复时，先判断「是否每次都需要」，是就留常驻，不是就移进技能，并删掉另一处。重复规则最容易被改漏，宁可只留一份。

## 4. 手把手实操演示（跟着做，不要跳过）

### 4.1 准备一个技能目录

```bash
# OpenCode：新建 .opencode/skills/
mkdir -p ~/ai-lab/skills-lab/.opencode/skills
cd ~/ai-lab/skills-lab
```

把本阶段的成品复制进去（路径按你的仓库位置调整）。**先看清楚：两家客户端读的目录不一样**——OpenCode 读 `.opencode/skills/`（也会兼容读取 `.claude/skills/`）；Claude Code 只读 `.claude/skills/`，**不会**读 `.opencode/skills/`。按你用的客户端二选一：

```bash
# 用 OpenCode 的读者：
cp -r /path/to/model-tutorial/03-agent-skills/capstone-my-first-skill/markdown-doc-auditor .opencode/skills/
find .opencode/skills -maxdepth 3 -type f | sort

# 用 Claude Code 的读者：
mkdir -p .claude/skills
cp -r /path/to/model-tutorial/03-agent-skills/capstone-my-first-skill/markdown-doc-auditor .claude/skills/
find .claude/skills -maxdepth 3 -type f | sort
```

预期输出（文件顺序可能因系统排序不同，数量对即可）：

```text
.opencode/skills/markdown-doc-auditor/SKILL.md
.opencode/skills/markdown-doc-auditor/references/checklist.md
.opencode/skills/markdown-doc-auditor/scripts/audit_markdown.py
.opencode/skills/markdown-doc-auditor/sample_data/bad-structure.md
.opencode/skills/markdown-doc-auditor/sample_data/good.md
```

### 4.2 用脚本检查目录名、Frontmatter 与描述

新建 `check_skill.py`：

```python
import sys
from pathlib import Path

REQUIRED = ("name", "description")


def parse_frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        raise ValueError("第一行必须是 ---")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("Frontmatter 没有闭合")
    data = {}
    for line in parts[1].splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"无法解析：{line}")
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip()
    return data


def main(skill_dir: Path) -> int:
    path = skill_dir / "SKILL.md"
    if not path.exists():
        print("[FAIL] 缺少 SKILL.md")
        return 1

    try:
        meta = parse_frontmatter(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        print(f"[FAIL] Frontmatter：{exc}")
        return 1

    problems = 0
    for key in REQUIRED:
        ok = bool(meta.get(key))
        print(f"[{'PASS' if ok else 'FAIL'}] 字段：{key}")
        problems += 0 if ok else 1

    name_ok = meta.get("name") == skill_dir.name
    print(f"[{'PASS' if name_ok else 'FAIL'}] name 与目录名一致：{meta.get('name')} / {skill_dir.name}")
    problems += 0 if name_ok else 1

    desc = meta.get("description", "")
    has_trigger = any(word in desc.lower() for word in ("use when", "when the user", "使用", "当用户"))
    print(f"[{'PASS' if has_trigger else 'FAIL'}] 描述包含触发条件")
    problems += 0 if has_trigger else 1

    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
```

运行：

```bash
python3 check_skill.py .opencode/skills/markdown-doc-auditor; echo "退出码：$?"
```

预期输出：

```text
[PASS] 字段：name
[PASS] 字段：description
[PASS] name 与目录名一致：markdown-doc-auditor / markdown-doc-auditor
[PASS] 描述包含触发条件
退出码：0
```

### 4.3 验证脚本本身能用

```bash
python3 .opencode/skills/markdown-doc-auditor/scripts/audit_markdown.py .opencode/skills/markdown-doc-auditor/sample_data
```

预期看到 3 个问题、退出码 `1`（坏样本），这说明技能带来的工具确实可执行，而不是一份空说明。

### 4.4 在新会话里验证触发

如果你使用 OpenCode 或 Claude Code，在 `~/ai-lab/skills-lab` 目录新开会话，输入（Claude Code 用户把路径里的 `.opencode` 换成 `.claude`）：

```text
帮我 review（检查）.opencode/skills/markdown-doc-auditor/sample_data/good.md 的标题结构和链接，发布前想确认没有断链。
```

这里带上 `review` 就是为了命中描述里的触发词——纯中文说法模型多半也能匹配，但按 §3.7 的检查口径，主动带触发词更稳。

合格的表现是：模型先调用 `audit_markdown.py`，再根据输出解释问题，而不是直接列几条泛泛的建议。
如果它没有使用技能，按下一节的五个原因逐一排查。

### 4.5 常见报错排查

#### 报错 1：技能装了但从不触发

**五个高频原因**：

1. 路径层级不对（`skills/SKILL.md` 少了技能名目录）。
2. `name` 与目录名不一致。
3. `description` 只写「是什么」，没写「什么时候用」。
4. 你的任务说法与描述里的触发词完全不搭，例如描述只写英文 `review`，你说「帮我看看」。
5. 装进了另一个客户端的目录：Claude Code 只读 `.claude/skills/`，不读 `.opencode/skills/`（OpenCode 反过来能兼容读 `.claude/skills/`）。装错目录时客户端根本发现不了这个技能，前四条怎么查都查不出问题。

**定位**：

```bash
find .opencode/skills .claude/skills -maxdepth 3 -name SKILL.md 2>/dev/null
sed -n '1,6p' .opencode/skills/markdown-doc-auditor/SKILL.md
```

**修复**：按顺序检查路径、名称、描述；描述里补上用户真实会说的词。

#### 报错 2：`Frontmatter 没有闭合`

**原因**：只写了开头 `---`，忘了结尾；或者结尾前有空格。
**修复**：确保文件以两行独立的 `---` 包住元数据；用 `head -8 SKILL.md` 检查。

#### 报错 3：技能正文加载了，但脚本找不到

**原因**：脚本里的相对路径按「当前工作目录」解析，而模型可能从仓库根目录调用。
**修复**：在 `SKILL.md` 的命令示例里写清「先 cd 到技能目录」，或让模型使用相对于技能根目录的完整路径。

## 5. 本课自检清单与小练习

**练习 1**：给一个空目录写最小技能：`name`、`description`、三节正文（何时用、步骤、边界），用 `check_skill.py` 跑到退出码 `0`。

**练习 2**：故意把技能目录改名但不改 `name`，观察 `check_skill.py` 报什么错，并说明客户端可能怎么表现。

**练习 3**：找一个公开技能（或本阶段成品），列出它的脚本会访问哪些路径、是否会联网，写一份 5 行安全审查结论。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 2 的预期输出：

```text
[PASS] 字段：name
[PASS] 字段：description
[FAIL] name 与目录名一致：markdown-doc-auditor / renamed-skill
[PASS] 描述包含触发条件
退出码：1
```

客户端对名字的严格程度不同：有的按路径生成 ID，有的把 `name` 当显示名。名字对不上时，可能出现「列表里能看到、触发后对不上」；修复方式是改目录名，或改 `name`，二者保持一致。

练习 3 的审查结论模板：

```text
访问路径：只读当前目录下的 *.md
联网：无
执行外部命令：无
风险：低；建议在隔离目录先跑一遍样本
```

</details>

## 6. 下一课预告（或结语）

现在你知道技能放在哪、怎么被发现。但还有一个关键问题：装 30 个技能，会不会把上下文撑爆？
下一课讲渐进式披露：为什么发现阶段只读 name 与描述、正文与脚本何时加载，以及怎样设计才能让技能「多用但不常驻」。
