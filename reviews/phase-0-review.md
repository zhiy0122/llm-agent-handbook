# 阶段 0 三方评审记录（`00-prerequisites/`）

> 评审对象：阶段 0 全部课程 Markdown、`workspace-template/` 可运行成品、配置与测试。
> 评审方式：先跑 `scripts/audit_phase.py`，再由三个上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 评审轮次：3 轮。第一轮三方均 REJECT（78 / 80 / 78），整改后复审；第二轮 A 89、C 91、B 93（B 在最终快照中发现代码围栏缺陷，转为 87 并要求修复）；修复围栏后 B 第三次确认 PASS（93）。

---

## 一、自动化质检（最终一次真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 00-prerequisites
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `00-prerequisites/01-text-formats.md` | 4453 | 12723 | PASS | 通过 |
| `00-prerequisites/02-terminal-and-git.md` | 3914 | 10774 | PASS | 通过 |
| `00-prerequisites/03-python-jit-for-agents.md` | 4243 | 15755 | PASS | 通过 |
| `00-prerequisites/capstone-workspace-setup.md` | 6429 | 21150 | PASS | 通过 |
| `00-prerequisites/workspace-template/README.md` | 710 | 1689 | PASS | 通过 |
| `00-prerequisites/workspace-template/check_env.py` | 0 | 5320 | PASS | 通过 |
| `00-prerequisites/workspace-template/tests/test_check_env.py` | 0 | 2436 | PASS | 通过 |

## 汇总
- 检查文件数：7
- 错误总数（阻塞项）：0
- 警告总数：0
- 总体判定：PASS
EXIT=0
```

补充实跑（模板副本内，非仓库目录）：

```text
$ pytest -q
..........                                                               [100%]
10 passed in 0.11s
EXIT=0

$ python check_env.py --init --dry-run   （占位值状态）
[FAIL] 配置校验 ... 结果：1 个阻塞项，0 个提醒项   EXIT=1

$ python check_env.py --init             （假值 + 首次）
创建 sandbox/notes/projects/data/out ... 结果：0 个阻塞项   EXIT=0

$ python check_env.py --init             （第二次，幂等）
== 目录初始化 == 已齐全，无需创建 ... EXIT=0
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，78 / 100

一票否决项：

1. 多个核心黑话首现未解释且词典缺失：`API Key`、`BOM`、`docstring`、`dataclass`、`argparse`、`monkeypatch`、`CI`。
2. 关键实操跳步：0.1 的 Pydantic 脚本未安装 `pydantic`；0.3 直接使用 `uv` 却未给安装指引。
3. 预期输出与实际不符：正文字符数 198、`git check-ignore -v .env.example` 退出码、`pytest` 摘要、`deactivate` 后的结果。

### 第二轮：REJECT，89 / 100

上一轮 A-1/A-2 已清零，A-3 三条已修复；但发现实战课 5.1 让读者先改 Key，而 6.3 的预期输出仍建立在「占位值未改」上，流程自相矛盾；另 `command not found: python` 第三种结果与 `ensurepip` 缺失未覆盖。

### 第三轮：PASS，94 / 100

实测确认：

- 5.1 → 6.3 → 6.4 字面走查：6.3 得到 `1 个阻塞项 / exit 1`，6.4 得到 `0 个阻塞项 / exit 0`，与文档一致。
- `deactivate` 后 `python` 不存在（127）与改用 `python3`（ModuleNotFoundError）两条路径都已写入。
- `ensurepip is not available` 已给出 `python3-venv` 与 `uv venv` 两种修法。
- 术语、篇幅、三问解释、成品完整度全部达标。

评分明细：门槛平滑度 20 / 实操可复现 19 / 三问解释 20 / 成品完整度 19 / 文风篇幅 16。

结论：**PASS，94 / 100，零一票否决项。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，80 / 100

一票否决项：

1. `git check-ignore -v` 的退出码语义写反，验收点必然失败。
2. 0.3「`str, Enum` 会触发 `json.dumps` TypeError」为虚构报错，与本课自身结论矛盾。
3. 0.1 声称 YAML 可作为 `opencode.json` 的替代写法——OpenCode 只支持 JSON / JSONC。
4. 0.1 把非标准顶层 `version` 当作 `SKILL.md` 必备字段——agentskills.io 规范中版本应放 `metadata`。

### 第二轮：PASS，93 / 100

逐条复核 V1–V4 与 M1–M8 均已修正，并实测确认：

- `git check-ignore -v .env.example` → 打印反忽略规则、退出码 0；不带 `-v` → 无输出、退出码 1。
- `PlainStatus(Enum)` 才抛 `TypeError`，`TaskStatus(str, Enum)` 正常序列化。
- `opencode.json` 只出现在 JSON 行；`SKILL.md` 顶层仅 `name`/`description`/`metadata`。
- 无真实密钥；权限边界与最小权限说明成立。

提出 6 条非阻塞建议（三条硬规则措辞、`model_dump` 表述、装饰器工厂、uv 输出版本差异、pip 安装 uv 的 externally-managed 兜底、工作目录为文件时的判定）。

### 第三轮：REJECT，87 / 100（仅一处新引入缺陷）

在作者按建议同步 6.1 源码块时，代码块结束围栏被误删，导致 6.2 及后文被渲染进 `<pre>`。要求补回围栏。

### 第四轮：PASS，93 / 100

实测确认：

- 围栏计数 76（偶数），`<pre>` / `</pre>` 各 38 对，6.2 恢复为 `<h3>`。
- `audit_phase.py` EXIT=0。
- 装饰器工厂示例可独立运行；工作目录为文件时只报 FAIL，不再出现 PASS 矛盾。
- 无阻塞问题。

结论：**PASS，93 / 100，零一票否决项。**

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，78 / 100

一票否决项（6 处文档与实际结构性不符）：

1. `pytest -q` 因 `addopts="-q"` 叠加成 `-qq`，没有 `7 passed` 摘要。
2. `git check-ignore -v .env.example` 文档写退出码 1，实际为 0。
3. `deactivate` 后预期 `[WARN]`，实际 `ModuleNotFoundError`。
4. 0.1 正文字符数 198，实际 128。
5. 0.3 枚举序列化报错无法复现。
6. 可编辑安装产生的 `ai_workbench.egg-info/` 未被忽略。

### 第二轮：PASS，91 / 100

实际走通完整链路：venv → `uv pip install -e ".[dev]"`（12 packages）→ dry-run（rc 1）→ init（rc 0）→ 幂等 → `pytest`（9 passed）→ `git check-ignore` → `git status` → commit。
确认 6.1 源码块与文件逐字一致；同名文件、越界工作目录、`--dry-run` 单用等新增防护均按预期工作。
保留一项交付前清理要求（`__pycache__`）与 5 条表述精度建议。

最终结论：**PASS，91 / 100，零一票否决项。**

---

## 五、整改记录（按问题归类）

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| 黑话未解释 | 补 API Key、BOM、CI、Remote、Docstring、dataclass、argparse、monkeypatch、egg-info；GLOSSARY 同步并修正 Dry-run 归属 | A 第二轮 grep 全命中 |
| 0.1 缺 Pydantic 安装 | 4.1 改为 venv 内安装 `pyyaml` + `pydantic>=2`，并给镜像与验证命令 | A/B 实跑通过 |
| 0.2/0.3 系统 pip 与 uv 前置 | 统一 venv；0.3 补 uv 安装、镜像、超时；补 `ensurepip` 与 externally-managed 兜底 | A/C 实跑 |
| 正文字符数 198 | 改为实测 128 | B 重建文件复测 |
| `pytest` 摘要缺失 | 删除 `addopts="-q"`；测试扩至 10 条 | C 三种跑法均见 `10 passed` |
| `git check-ignore` 语义 | 改用不带 `-v` 判退出码 1，并解释 `-v` 的另一层语义 | A/B/C 实跑 |
| `deactivate` 预期 | 改为三种真实结果（dotenv/pydantic 缺失、WARN、无 python 别名） | A/C 实跑 |
| 枚举序列化虚构报错 | 改为纯 `Enum` 才抛错，并给出 `PlainStatus` 示例与 `mode="json"` | B 实跑 |
| `opencode.json` YAML 说法 | 删除，改为 CI / docker-compose | B 全文检索 |
| `SKILL.md` 顶层 version | 移入 `metadata.version`，补 name 规则 | B 解析 Frontmatter |
| 5.1 与 6.3 流程矛盾 | 5.1 保留占位值，6.4 再改；验收点同步 | A 字面走查 |
| 目录数不一致（out/） | `SUBDIRS` 纳入 `out`，全部输出/验收改为五个目录 | C 实跑 |
| egg-info 未忽略 | `.gitignore` 增加 `*.egg-info/`，文档说明 | C git status |
| 缓存残留 | 交付前清理 `__pycache__` / `.pytest_cache` | C 洁净度扫描 |
| 6.1 围栏丢失 | 补结束围栏，源码块与文件逐字一致 | B 渲染 + 计数 |
| 工作目录为文件时矛盾 | `is_dir()` 判定 + 新增测试，测试数 10 | B 实跑 |

---

## 六、最终决议

| 评审方 | 结论 | 评分 | 一票否决项 |
| :--- | :---: | ---: | :---: |
| 子代理 A（零基础学习者） | PASS | 94 | 0 |
| 子代理 B（技术标准合规） | PASS | 93 | 0 |
| 子代理 C（可运行性审计） | PASS | 91 | 0 |
| 自动化质检 | PASS | —— | 0 错误 / 0 警告 |

**最终决议：PASS。** 阶段 0 达到放行标准，可在 `PROGRESS.md` 勾选「初始化」与「阶段 0」，进入阶段 1。

### 遗留的非阻塞事项（转入后续阶段顺手处理）

1. `audit_phase.py` 可考虑增加「Markdown 代码围栏奇偶校验」，本次围栏丢失是人工评审发现的。
2. 在模板目录直接跑 `pytest` 会生成 `__pycache__` / `.pytest_cache`，交付前需清理；建议后续统一在副本中跑测试。
3. 可补充阿里云等备用 PyPI 镜像，减少单一镜像不可用时的阻塞。
