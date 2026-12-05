# 阶段 6 终极总成品 A：个人本地「杂乱文件夹」智能体检与归档管家

> **本课耗时预估**：120~150 分钟 | **前置要求**：阶段 0~5 全部完成 | **本课目标**：交付一个严格限制在沙盒内、带命名审计 Skill、最小权限 MCP、人工逐项确认、Trace 与 Eval 的文件夹归档流水线。

你的「下载」文件夹里躺着三百个文件：`2026 Q1 项目计划.md`、`Final-Report-V2.PDF`、`screenshot 2026-01-03.png`、`backup_2026.zip`，还有几十个叫 `新建文件夹 (2)` 的目录。
你想让 AI 一把收拾干净，又不敢把删除权限交给它。真正需要的不是「更聪明的模型」，而是一条**先体检、再计划、逐项确认、最后只在沙盒里移动**的流水线。
本课把阶段 3 的 Skill、阶段 4 的 MCP、阶段 5 的工作流与 HITL 拼成一个能每天用的本地管家。

## 1. 本课学习目标

- [ ] 交付一个可运行的文件夹体检与归档项目：扫描 → 命名审计 → 分类计划 → 评分 → 人工确认 → MCP 归档
- [ ] 用 `folder-naming-auditor` Skill 做只读命名检查，给出建议名
- [ ] 用 FastMCP 写一个最小权限 Server，只允许移动沙盒内文件到 `archive/`
- [ ] 用 Pydantic 定义文件、命名问题、归档动作与运行结果
- [ ] 实现逐项人工确认：拒绝时文件原位不动
- [ ] 用 JSONL Trace 记录每一步，拒绝路径也有记录
- [ ] 用 15 条测试与 3 条 Eval 防止回归
- [ ] 说清为什么不做删除、不做覆盖、不跟随符号链接

## 2. 本课核心术语表（先搞懂黑话再出发）

- **`Sandbox（沙盒）`**，指的是：被显式划定「只允许在这里操作」的目录。本项目所有路径都必须解析到 `sample_data/` 内，越界即拒绝。
- **`Least Privilege（最小权限原则）`**，指的是：只给完成当前任务所需的最小权限。归档只需要「移动」，不需要「删除」「覆盖」「读全文」。
- **`HITL（Human-in-the-loop，人在回路）`**，指的是：关键动作执行前必须由人确认。本项目每个归档动作都要单独点头。
- **`Router（路由）`**，指的是：先判断文件属于哪一类，再交给对应目录。这里按扩展名分成 docs、images、archives、code、data。
- **`Naming Audit（命名审计）`**，指的是：按固定规则检查文件名是否含空格、大写、中文、非法字符或超长，并给出建议名。
- **`Idempotent（幂等）`**，指的是：同一操作跑一次和跑多次结果一样。归档后再次扫描，`archive/` 下的文件会被跳过。
- **`Trace（链路追踪）`**，指的是：记录扫描、审计、计划、评分、确认、归档每一步的事件，出问题能定位。
- **`Eval（自动化评测）`**，指的是：用固定样本检查文件数、动作数、命名问题数与目标路径是否安全。
- **`Side Effect（副作用）`**，指的是：除返回结果外对外部世界造成的改变。移动文件是副作用，所以必须确认。
- **`Path Traversal（路径穿越）`**，指的是：用 `../` 或绝对路径跳出允许目录。本项目的 `GuardrailError` 专门拦它。
- **`Dry-run（演练模式）`**，指的是：只生成计划、不真正移动文件。默认模式必须是 dry-run。
- **`MCP Inspector`**，指的是：官方 MCP 调试器，可以在浏览器里列出工具、填参数、看返回，用来独立验证 Server。

## 3. 架构与安全边界

### 3.1 全景图

```text
用户 / CLI
  → prompt.md（本次任务：范围、是否执行、输出格式）
  → AGENTS.md（长期规则：沙盒、禁删、禁覆盖、必须确认）
  → workflow.py
       ├─ router.py        按扩展名分类
       ├─ Skill 脚本       只读命名审计
       ├─ planner.py       生成 archive/<category>/<safe_name>
       ├─ evaluator.py     评分：范围、安全、命名、覆盖
       ├─ HITL             逐项确认
       └─ mcp_client.py    stdio 调用 server/server.py
  → FastMCP Server
       ├─ list_sandbox_files
       ├─ archive_file
       ├─ sandbox_summary
       ├─ Resource folder://sandbox（沙盒概览）
       └─ Prompt archive_review_prompt（归档复核模板）
  → traces/run.jsonl
```

图中的 **FastMCP Server** 是泛称：Python SDK 2.x 的类名已经改为 `MCPServer`（阶段 4 讲过这次改名），本项目的 `server/server.py` 实际导入并使用 `MCPServer`。

这条链路只有一处能改变文件：MCP 的 `archive_file`。它只做 `rename`，不做删除、不做覆盖，且目标必须在 `archive/` 下。

### 3.2 目录结构

```text
capstone-01-folder-butler/
├── README.md
├── AGENTS.md                  # 项目级长期规则
├── prompt.md                  # 本次任务模板
├── workflow.py                # 主流程 + CLI
├── models.py                  # Pydantic 数据结构
├── router.py                  # 扩展名路由
├── planner.py                 # 归档计划与重名处理
├── evaluator.py               # 四维评分
├── guardrails.py              # 路径越界检查
├── mcp_client.py              # stdio MCP 客户端
├── server/
│   └── server.py              # FastMCP Server
├── skills/
│   └── folder-naming-auditor/
│       ├── SKILL.md
│       ├── scripts/audit_names.py
│       └── references/naming-rules.md
├── sample_data/               # 沙盒（9 个杂乱文件）
├── evals/
│   ├── cases.json
│   └── run_evals.py
├── tests/test_butler.py       # 15 条测试
├── traces/                    # 运行产物（gitignore）
├── pyproject.toml
└── .gitignore
```

### 3.3 为什么拆成四层

| 层 | 负责 | 不负责 | 为什么 |
| :--- | :--- | :--- | :--- |
| Skill | 判断命名是否合规 | 移动文件 | 规则确定、可单测、可复用 |
| MCP | 执行受控的文件移动 | 决定该不该移动 | 权限集中在一处，便于审计 |
| Workflow | 调度、评分、确认 | 直接改文件 | 每一步可记录、可回放 |
| 人 | 最终点头 | 手工算路径 | 副作用必须由人负责 |

**为什么不让 Skill 直接移动文件**：Skill 的定位是「知识与脚本」，一旦它拥有写权限，复用时就很难控制边界。把写操作收口到 MCP，才能统一做沙盒校验。
**好处在哪里**：换命名规则只改 Skill，换存储位置只改 MCP，换流程只改 Workflow。
**不这么做会引起什么错误**：命名脚本里顺手 `os.rename`，某天传入一个 `../` 路径，就把沙盒外的文件移走了。

**为什么这个任务不做成自主 Agent**：归档路径可以由扩展名与命名规则枚举，失败代价却是真实的文件位移。让模型现场决定「这个文件该去哪」，既不可复现，也无法证明它不会越界。这里用一个窄 Agent 的空间都没有，全部交给固定代码，是刻意的保守。

如果你确实遇到「无法判断文件属于哪个项目」的长尾，正确做法是加一个「转人工」分支，而不是放开整条链路的自主权。

### 3.4 安全边界

| 风险 | 处理 |
| :--- | :--- |
| 绝对路径 | `ensure_inside` 直接拒绝 |
| `../` 越界 | 逐段检查，拒绝 `..` |
| 符号链接 | 扫描与 MCP 都拒绝 |
| 覆盖已有文件 | `check_target` 检查存在即拒绝 |
| 删除 | 代码里没有删除函数 |
| 归档到沙盒外 | 目标必须以 `archive/` 开头 |
| 未确认执行 | `confirmer` 返回 `False` 时不调用 MCP |
| 误操作真实目录 | README 强制先用临时副本演示 |

**为什么「没有删除函数」比「删除前弹窗」更安全**：弹窗可以被脚本绕过，函数不存在则无法被调用。最小权限不是提示词，是代码事实。

这些规则不是写在 README 里就生效，而是落在 `guardrails.py` 里。下面是它的完整源码，与仓库文件逐字一致：

```python
from __future__ import annotations

from pathlib import Path


class GuardrailError(ValueError):
    pass


def ensure_inside(root: Path, relative: str) -> Path:
    """把相对路径解析到 root 内，拒绝绝对路径与 ../ 越界。"""
    raw = Path(relative)
    if raw.is_absolute():
        raise GuardrailError("只允许沙盒内的相对路径")
    if any(part == ".." for part in raw.parts):
        raise GuardrailError("路径不允许包含 ..")
    root = root.resolve()
    target = (root / raw).resolve()
    if not target.is_relative_to(root):
        raise GuardrailError("路径越过沙盒边界")
    return target


def check_source(root: Path, relative: str) -> Path:
    path = ensure_inside(root, relative)
    if not path.exists():
        raise GuardrailError(f"源文件不存在：{relative}")
    if not path.is_file():
        raise GuardrailError(f"源路径不是文件：{relative}")
    if path.is_symlink():
        raise GuardrailError(f"拒绝处理符号链接：{relative}")
    return path


def check_target(root: Path, relative: str) -> Path:
    if not relative.startswith("archive/"):
        raise GuardrailError("目标必须位于 archive/ 下")
    target = ensure_inside(root, relative)
    if target.exists():
        raise GuardrailError(f"目标已存在，拒绝覆盖：{relative}")
    return target
```

**为什么先 `resolve` 再判断**：`../` 与符号链接都可能在解析后跳出沙盒；只看字符串前缀会被绕过。先解析成真实路径，再用 `is_relative_to` 比较，才可靠。注意 `root` 自己也要先 `resolve()`：如果传入的沙盒路径本身带符号链接，`root` 不解析而 target 解析，所有合法路径都会被误判越界。

**为什么 `check_target` 还要检查 `archive/` 前缀**：即使路径在沙盒内，也不允许把文件移到 `sample_data/` 根目录或别的业务目录。归档只能进 `archive/`，这是一条更窄的规则。

### 3.5 数据流与控制流

```text
数据流：
文件列表 → 命名审计 → 分类 → 目标路径 → 评分 → 确认结果 → 移动结果 → Trace

控制流：
扫描 → 审计 → 计划 → 评分
  ├─ 评分不通过 → blocked，停止
  ├─ dry-run → planned，停止
  └─ apply → 逐项确认
        ├─ 全部拒绝 → pending_confirmation
        ├─ 部分确认 → partial
        └─ 全部确认 → applied
```

**为什么评分不通过要 `blocked` 而不是继续确认**：让人确认一个本身就越界的计划，等于把安全问题转嫁给操作者。先修计划，再谈确认。

### 3.6 人工确认怎么设计

确认回调一次只处理一个动作，展示四件事：

| 展示项 | 例子 | 作用 |
| :--- | :--- | :--- |
| 源路径 | `2026 Q1 项目计划.md` | 人知道改的是哪个文件 |
| 目标路径 | `archive/docs/2026_q1.md` | 人知道会去哪 |
| 分类 | `docs` | 人判断分类对不对 |
| 原因 | 命名不合规：空格、中文 | 人判断是否接受建议名 |

**为什么不用一个「全部通过」按钮**：批量确认会让人跳过细节。逐项确认成本高一点，但能拦住「这个文件不该归档」这类业务错误。
**为什么保留 `--yes`**：测试与演示需要非交互执行；它被明确限制在临时副本或沙盒演示中，不作为生产默认。

确认流程有三种失败，必须分别处理：

| 情况 | 状态 | 文件 | 处理 |
| :--- | :--- | :--- | :--- |
| 全部拒绝 | `pending_confirmation` | 原位不动 | 调整计划后重跑 |
| 部分确认 | `partial` | 已确认的移动，其余不动 | 记录未确认项，下一轮继续 |
| 计划本身不通过 | `blocked` | 全部不动 | 先修越界/覆盖/命名问题 |

**为什么 `blocked` 不进入确认**：让人确认一个已经越界的计划，等于把安全责任推给操作者。程序应先拒绝，再让人修计划。

### 3.7 正反写法对照

| 场景 | ❌ 菜鸟写法 | ✅ 老手写法 |
| :--- | :--- | :--- |
| 路径处理 | 直接拼 `root / user_input` | 先 `resolve` 再判断是否在沙盒内 |
| 重名 | 覆盖目标文件 | 生成 `-1`、`-2` 后缀或转人工 |
| 命名 | 脚本直接改名 | 只给建议，人工确认后归档 |
| 删除 | 提供 `delete_file` 工具 | 第一版根本没有删除能力 |
| 执行 | 默认 `--apply` | 默认 dry-run，显式 `--apply` |
| 失败 | 捕获异常后继续 | 记录原因并停止该动作 |

### 3.8 为什么这个项目不引入数据库或向量库

文件系统的状态已经由目录本身表达：源文件在哪、`archive/` 里有什么，都是事实。再建一个数据库记录「文件已归档」，就要处理两边不一致、并发写、迁移与备份。

| 需求 | 本项目做法 | 什么时候才需要升级 |
| :--- | :--- | :--- |
| 记录运行过程 | JSONL Trace | 需要跨机器查询时再上日志系统 |
| 记录文件状态 | 直接读文件系统 | 文件量大到扫描慢时再加索引 |
| 判断文件内容 | 只看扩展名与命名 | 需要语义分类时再加文本抽取 |
| 多用户并发 | 单机单进程 | 多人同时归档时再加锁与队列 |

**为什么先不加**：每加一个存储就多一份一致性负担。这个成品的价值是「权限边界清楚、可离线复现」，不是「技术栈齐全」。等你真的遇到扫描性能或多用户冲突，再按触发信号升级。

### 3.9 一次运行的完整时序

以 `python3 workflow.py --root /tmp/butler-demo --apply --yes` 为例：

1. CLI 解析参数，确认 `--apply` 与 `--yes` 同时出现，且 root 存在。
2. `route_files` 扫描普通文件，跳过符号链接与 `archive/`。
3. `run_audit` 通过子进程调用 Skill 脚本，拿到每项的 `issues` 与 `suggested`。
4. `build_plan` 按分类与建议名生成目标，遇到重名追加 `-1`。
5. `evaluate_plan` 检查范围、安全、命名、覆盖四项，任何一项不合格就不放行。
6. `confirmer` 逐项询问；拒绝的动作不进入待执行列表。
7. `archive_via_mcp` 启动 stdio Server，逐个调用 `archive_file`。
8. 每一步写入 `traces/run.jsonl`，最后返回 `RunResult`。

**为什么审计要单独起子进程**：Skill 脚本是独立可执行单元，换语言、换实现都不影响主流程；子进程失败也能用退出码明确判断，不会把异常吞进主进程。

**为什么不把确认放在 MCP 里**：MCP 是能力层，不应该知道「人是否看过」。确认属于调度层，放在 Workflow 才能按任务、按批次记录。

### 3.10 它与阶段 5 的文章流水线有什么不同

阶段 5 的流水线主要处理文本：输入是一段文字，输出是一段文字，失败最多是「文章不好」。本项目的输出是**真实文件位移**，失败可能让文件找不到。

| 维度 | 文章流水线 | 文件夹管家 |
| :--- | :--- | :--- |
| 副作用 | 无，只生成草稿 | 移动文件 |
| 失败代价 | 重写一次 | 文件位置改变，可能丢引用 |
| 权限 | 调模型即可 | 必须有沙盒与最小权限 MCP |
| 确认 | 发布前确认 | 每个动作前确认 |
| 回滚 | 重新生成 | 记录目标路径，人工决定是否移回 |

**为什么不能直接套用文章流水线的「自动重试」**：文本重试没有副作用，文件移动重试可能覆盖目标。副作用越强，重试越要保守；这条差异决定了本项目不能默认自动执行，也适用于其他会改真实文件的本地自动化。

## 4. 里程碑 1：准备环境并跑通测试

### 4.1 安装

```bash
cd 06-final-review-and-capstone/capstone-01-folder-butler
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e ".[dev]" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

国内网络如果卡在 `mcp` 下载，先换镜像源重试；仍然失败时检查代理与 DNS，不要跳过依赖直接运行。

### 4.2 跑测试

```bash
python3 -m pytest -q
```

预期：

```text
...............                                                          [100%]
15 passed
```

15 条测试覆盖：分类、命名问题识别、干净文件名、路径越界、dry-run 不移动、拒绝确认不移动、部分确认只移动已批准项、确认后归档、二次运行幂等、MCP 列文件、MCP 归档、MCP 拒绝覆盖、MCP 拒绝越界、CLI dry-run、Eval 脚本。

### 4.3 验收点 1

- [ ] 15 条测试全部通过
- [ ] `python3 workflow.py` 退出码 `0`
- [ ] `sample_data/` 文件数量与内容没有变化

## 5. 里程碑 2：默认 dry-run，先看计划

```bash
python3 workflow.py
```

预期（节选）：

```text
源文件                               分类        目标                                                原因
2026 Q1 项目计划.md                   docs      archive/docs/2026_q1.md                           命名不合规，按建议名归档：文件名包含非 ASCII 字符、文件名包含空格、文件名包含大写字母、文件名含不允许的字符
Final-Report-V2.PDF               docs      archive/docs/final-report-v2.pdf                  命名不合规，按建议名归档：文件名包含大写字母
README.txt                        docs      archive/docs/readme.txt                           命名不合规，按建议名归档：文件名包含大写字母
backup_2026.zip                   archives  archive/archives/backup_2026.zip                  命名合规，按扩展名归档
notes.md                          docs      archive/docs/notes.md                             命名合规，按扩展名归档
screenshot 2026-01-03.png         images    archive/images/screenshot_2026-01-03.png          命名不合规，按建议名归档：文件名包含空格、文件名含不允许的字符

评估：10.0/10 scores={'scope': 10, 'safety': 10, 'naming': 10, 'coverage': 10} passed=True
状态：planned；已归档：0；Trace：.../traces/run.jsonl
```

样本共 9 个文件，其中 5 个有命名问题。注意 `project alpha/final notes.txt` 会被建议成 `final_notes.txt`，并归到 `archive/docs/`；源目录本身不动，只是归档目标不再复刻原来的层级。

**为什么 dry-run 是默认**：人要先看见「会发生什么」，才谈得上确认。默认执行等于把确认变成事后通知。
**为什么不直接改名**：改名会破坏文件引用；先移动到 `archive/` 并保留建议名，出错还能从原路径追溯。

把 9 条动作按类型读一遍，你会看到 Router 的全部判断：

| 分类 | 文件 | 目标目录 | 判断依据 |
| :--- | :--- | :--- | :--- |
| docs | `notes.md`、`README.txt`、`Final-Report-V2.PDF` | `archive/docs/` | 文档扩展名 |
| images | `screenshot 2026-01-03.png` | `archive/images/` | 图片扩展名 |
| archives | `backup_2026.zip`、`logs_2026.tar.gz` | `archive/archives/` | 压缩包扩展名 |
| data | `data_export.csv` | `archive/data/` | 表格扩展名 |
| docs | `project alpha/final notes.txt` | `archive/docs/` | 文档扩展名，目录层级不保留 |

**为什么目录层级不保留**：归档目标是「按类型收拢」，不是「原样复制目录树」。保留层级会让 `archive/` 里又出现一层 `project alpha`，与分类目标冲突。如果业务需要保留项目维度，应把项目名放进目标文件名或单独的分类规则，而不是直接复制目录。

### 5.1 验收点 2

- [ ] 输出包含 9 条归档动作
- [ ] 所有目标以 `archive/` 开头
- [ ] `sample_data/` 没有新增或移动任何文件
- [ ] `traces/run.jsonl` 有 scan / audit / plan / evaluation / done

## 6. 里程碑 3：命名审计 Skill

Skill 的标准入口是 `SKILL.md`，脚本在 `scripts/audit_names.py`。它只读，不移动、不改名。

```bash
python3 skills/folder-naming-auditor/scripts/audit_names.py --root sample_data --json
```

输出是一个 JSON 数组，每项包含 `path`、`issues`、`suggested`。例如：

```json
{
  "path": "2026 Q1 项目计划.md",
  "issues": [
    "文件名包含非 ASCII 字符",
    "文件名包含空格",
    "文件名包含大写字母",
    "文件名含不允许的字符"
  ],
  "suggested": "2026_q1.md"
}
```

**为什么把规则写进脚本而不是提示词**：提示词会漂移，脚本可测试。`Bad Name.TXT` 必须稳定地得到 `bad_name.txt`，不能今天一个建议、明天另一个。
**为什么不自动执行建议名**：脚本不知道业务含义。`2026 Q1 项目计划` 里的中文可能含项目名，删掉会丢信息；所以只给建议，由人确认。

### 6.1 验收点 3

- [ ] `--json` 输出合法 JSON
- [ ] 含空格/大写/中文的文件被标记
- [ ] `notes.md` 的 `issues` 为空
- [ ] 运行前后文件列表不变

## 7. 里程碑 4：最小权限 MCP Server

Server 提供三个工具、一个资源、一个提示词：

| 类型 | 名称 | 作用 | 边界 |
| :--- | :--- | :--- | :--- |
| Tool | `list_sandbox_files` | 列出沙盒内普通文件 | 只读，不返回内容 |
| Tool | `archive_file` | 移动到 `archive/` | 拒绝越界、覆盖、符号链接 |
| Tool | `sandbox_summary` | 文件数、字节数、已归档数 | 只读 |
| Resource | `folder://sandbox` | 沙盒概览，JSON 字符串 | 只读 |
| Prompt | `archive_review_prompt` | 归档前人工复核任务模板 | 可复用 |

启动方式：

```bash
python3 server/server.py
```

### 7.1 用 MCP Inspector 验证

在项目根目录执行：

```bash
npx -y @modelcontextprotocol/inspector python3 server/server.py
```

国内网络卡在 `npx` 下载时，可先配置：

```bash
npm config set registry https://registry.npmmirror.com
```

在 Inspector 中依次测试：

1. 列出能力清单，确认三个工具、一个资源、一个提示词都在。
2. 调 `list_sandbox_files`，应看到 9 个文件。
3. 调 `sandbox_summary`，确认 `files` 与 `archived` 数量。
4. 调 `archive_file`，`source="notes.md"`、`target="archive/docs/notes.md"`，确认返回 `moved: true`。
5. 再调一次同样参数，应返回「目标已存在，拒绝覆盖」。
6. 调 `source="../outside.txt"`，应返回路径越界错误。

Inspector 验证会真的移动文件，建议先把 `sample_data/` 复制到临时目录，再用 `FOLDER_BUTLER_SANDBOX` 指向副本：

```bash
cp -r sample_data /tmp/butler-inspector
FOLDER_BUTLER_SANDBOX=/tmp/butler-inspector npx -y @modelcontextprotocol/inspector python3 server/server.py
```

### 7.2 验收点 4

- [ ] 三个工具、一个资源、一个提示词都能在 Inspector 中列出
- [ ] 正常移动成功
- [ ] 覆盖被拒绝
- [ ] `../` 越界被拒绝
- [ ] 沙盒外文件没有被读取或移动

### 7.3 工具描述为什么这样写

模型能不能正确调用工具，很大程度取决于名称、参数与 docstring：

| 写法 | 效果 |
| :--- | :--- |
| `do_file(path)` | 太泛，模型不知道是读、移还是删 |
| `archive_file(source, target)` | 动词明确，参数含义清楚 |
| docstring 只写「归档文件」 | 模型不知道边界与失败条件 |
| docstring 写「移动到 archive/，拒绝覆盖与越界」 | 模型知道何时该调用、失败会怎样 |

**为什么错误信息要具体**：`目标已存在，拒绝覆盖` 能让调用方决定换目标；只返回 `error` 则无法恢复。MCP 的 `ToolError` 会把这条信息原样传给客户端，所以错误文案也是接口的一部分。

## 8. 里程碑 5：人工确认后执行归档

先复制一份沙盒，绝不要在真实个人目录上试：

```bash
cp -r sample_data /tmp/butler-demo
python3 workflow.py --root /tmp/butler-demo --apply --yes --out /tmp/butler-traces
```

预期末尾：

```text
评估：10.0/10 scores={'scope': 10, 'safety': 10, 'naming': 10, 'coverage': 10} passed=True
状态：applied；已归档：9；Trace：/tmp/butler-traces/run.jsonl
```

查看 Trace：

```bash
cat /tmp/butler-traces/run.jsonl
```

```text
{"stage": "scan", "root": "/tmp/butler-demo", "files": 9, "elapsed_ms": 0.0}
{"stage": "audit", "issues": 5, "elapsed_ms": 51.4}
{"stage": "plan", "actions": 9, "skipped": 0, "elapsed_ms": 51.4}
{"stage": "evaluation", "scores": {"scope": 10, "safety": 10, "naming": 10, "coverage": 10}, "passed": true, "elapsed_ms": 51.4}
{"stage": "human_gate", "status": "confirmed", "approved": 9, "rejected": 0}
{"stage": "apply", "moved": 9}
{"stage": "done", "status": "applied", "applied": 9, "elapsed_ms": 946.4}
```

### 8.1 只确认一部分

去掉 `--yes`，在终端里逐项输入 `y` 或 `N`。只确认前两个动作时，状态会是 `partial`，未确认的文件留在原位。

如果对已经归档过的副本再次执行 `--apply --yes`，扫描不到待归档文件，状态会是 `nothing_to_do`，Trace 的 `human_gate` 也记为 `nothing_to_do`，不会再要求人工确认。

**为什么部分确认也要允许**：真实整理时，人可能只想归档一部分。强行「全有或全无」会逼人放弃使用。

### 8.2 归档失败与回滚

MCP 逐个移动，不是事务。第 3 个文件失败时，前 2 个已经移动，后 6 个还在原位。此时不要假装成功，也不要把已移动的文件强行移回（可能覆盖原路径的新文件）。正确做法是：

1. 记录失败的动作与错误，状态标记为 `partial`。
2. 保留已移动文件的目标路径，写入 Trace。
3. 下一轮重新扫描：`archive/` 下文件被跳过，未移动文件继续生成计划。
4. 由人决定是重试剩余项，还是手工处理冲突。

**为什么不做自动回滚**：回滚本身也是写操作，可能覆盖原路径上新生成的文件。对本地文件系统，透明记录 + 人工决定，比「悄悄回滚」更安全。

### 8.3 验收点 5

- [ ] 拒绝确认时状态为 `pending_confirmation`，文件不动
- [ ] 全部确认时状态为 `applied`
- [ ] 部分确认时状态为 `partial`
- [ ] 归档后原文件不存在、目标存在
- [ ] Trace 的 `human_gate` 记录 approved/rejected 数量

## 9. 里程碑 6：Eval 与回归

```bash
python3 evals/run_evals.py
```

预期：

```text
用例                          文件  动作  问题  结果
default-plan                 9   9   5  PASS
targets-are-safe             9   9   5  PASS
targets-are-normalized       9   9   5  PASS

结果：3/3 通过
```

三条用例分别检查：数量与状态、目标都在 `archive/` 下且扩展名不变、目标名全部小写无空格。它们跑的是 dry-run，不会移动 `sample_data/`。

**为什么 Eval 不直接跑 apply**：评测必须可重复、无副作用。真正的移动由测试里的临时副本覆盖，Eval 只验证计划逻辑。

### 9.1 验收点 6

- [ ] Eval 退出码 `0`
- [ ] 3/3 通过
- [ ] `sample_data/` 仍保持 9 个文件

### 9.2 Eval 失败时先看哪一层

先看 `default-plan`：文件数不对，说明扫描范围错了；动作数不对，说明路由或跳过逻辑错了；问题数不对，说明命名规则变了。再看 `targets-are-safe`：目标前缀或扩展名不对，说明规划器错了。最后看 `targets-are-normalized`：命名还有空格或大写，说明建议名没有生效。

**为什么按这个顺序**：数量是地基，安全是底线，命名是表现。地基错了，后面两项再绿也没有意义。

## 10. 常见报错排查

### 报错 1：`GuardrailError: 路径不允许包含 ..`

**原因**：输入里带了 `../`，或 MCP 目标写成 `archive/../docs/x`。
**修复**：使用沙盒内相对路径；目标必须以 `archive/` 开头。不要为了「先跑通」把校验删掉。

### 报错 2：`目标已存在，拒绝覆盖`

**原因**：目标文件已存在，或上一次归档已经跑过。
**修复**：让规划器生成带序号的新目标；或先检查 `archive/`，确认是否重复执行。禁止直接覆盖。

### 报错 3：`ModuleNotFoundError: No module named 'mcp'`

**原因**：没有激活虚拟环境，或安装时漏了依赖。
**修复**：`source .venv/bin/activate` 后执行 `python3 -m pip install -e ".[dev]"`；用 `which python3` 确认解释器。

### 报错 4：`非交互环境执行 --apply 必须显式加 --yes`

**原因**：CI 或脚本里没有 TTY（TeleTYpewriter，交互式终端的别称），程序无法逐项提问。
**修复**：在临时副本上显式加 `--yes`；生产环境应改成审批系统或交互式终端，不要默认自动确认。

### 报错 5：归档后目录里还有原文件

**原因**：该动作被拒绝确认，或 MCP 调用失败但流程继续。
**修复**：看 Trace 的 `human_gate` 与 `apply` 事件；失败时应保留原文件并显式报错，不要静默跳过。

### 报错 6：命名建议把中文全删了

**原因**：`slugify` 只保留 ASCII，中文被替换成下划线。
**修复**：这是有意的安全策略；需要保留中文语义时，由人确认一个新名字，或扩展规则支持音译。不要让脚本擅自决定业务名。

## 11. 本课自检清单与小练习

**练习 1**：新增一个 `videos` 分类（`.mp4`、`.mov`），补一条路由测试与一条 Eval。要求未知扩展名仍然进入 `skipped`。

**练习 2**：把 `--yes` 改成「先生成确认清单文件，人工编辑后再执行」。说明为什么这比在命令行里一路按 `y` 更适合团队。

**练习 3**：给 MCP Server 增加一个只读工具 `preview_archive_target(source, category)`，返回建议目标但不移动文件；要求它同样做沙盒校验。

<details>
<summary>参考答案（先自己做，再展开）</summary>

练习 1：在 `router.py` 的 `CATEGORY_BY_SUFFIX` 增加 `.mp4`、`.mov` 到 `videos`，并把 `Category` Literal 扩展。测试覆盖 `classify("demo.mp4") == "videos"` 与未知扩展名仍走 `other`。Eval 增加一条 `videos` 样本，断言目标以 `archive/videos/` 开头。

练习 2：把确认结果写进 `confirmations.json`，每项包含 `source`、`target`、`approved`；执行前重新读取并校验 source/target 未变化。好处是可审计、可异步、可多人复核；命令行一路按 `y` 无法留下「谁批准了什么」。

练习 3：工具内部复用 `guardrails.check_source` 与 `ensure_inside`，返回 `{"source":..., "suggested_target":...}`，不调用 `rename`。测试要覆盖越界路径与正常路径两种情况。

</details>

## 12. 结语：把「整理」变成一条可审计的流程

这个成品没有删除能力，也没有覆盖能力，甚至默认不移动任何文件。它不是功能最少的版本，而是**最敢交给别人用的版本**。
你学到的不只是文件夹归档：把「只读审计」「受控写操作」「逐项确认」「Trace 与 Eval」拆开，可以复用到任何有副作用的本地任务。

下一课是终极成品 C：**个人本地笔记库整理与周报自动生成助手**。它会把重点从「权限与确认」转向「链式生成与事实核查」，用 Evaluator-Optimizer 保证每条结论都能指回原笔记。
