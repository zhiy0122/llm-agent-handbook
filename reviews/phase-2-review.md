# 阶段 2 三方评审记录（`02-agents-and-prompt-md/`）

> 评审对象：阶段 2 两篇课程文档、`capstone-project-constitution/` 规则包（`AGENTS.md`、`CLAUDE.md`、写作规范、两份任务单、样本文章、自检脚本与测试）。
> 评审方式：先跑 `scripts/audit_phase.py`，再由三个上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 轮次：第一轮三方均 REJECT（82 / 80 / 70）；整改后第二轮 A 87、B 92、C 89；继续修复后第三轮 A 93、B 92、C 95，全票 PASS。

---

## 一、自动化质检（最终真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 02-agents-and-prompt-md
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `02-agents-and-prompt-md/01-agents-md-standard.md` | 4244 | 9055 | PASS | 通过 |
| `02-agents-and-prompt-md/02-prompt-md-templates.md` | 3719 | 7175 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/AGENTS.md` | 856 | 1590 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/CLAUDE.md` | 241 | 417 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/README.md` | 6467 | 13133 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/docs/style-guide.md` | 463 | 802 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/prompts/fix-terminology.md` | 306 | 604 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/prompts/review-article.md` | 351 | 663 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/sample_blog/context-window.md` | 382 | 530 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/sample_blog/rag.md` | 369 | 500 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/sample_blog/structured-prompt.md` | 376 | 520 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/scripts/check_constitution.py` | 0 | 4616 | PASS | 通过 |
| `02-agents-and-prompt-md/capstone-project-constitution/tests/test_check_constitution.py` | 0 | 3932 | PASS | 通过 |

## 汇总
- 检查文件数：13
- 错误总数（阻塞项）：0
- 警告总数：0
- 总体判定：PASS
EXIT=0
```

补充实跑（规则包目录内）：

```text
$ python3 -m pytest -q
.............                                                            [100%]
13 passed in 0.06s

$ python3 scripts/check_constitution.py
[PASS] AGENTS.md 体积            3821 字节（上限 32768）
[PASS] AGENTS.md 必备章节          齐全
[PASS] CLAUDE.md 兼容入口          包含 @AGENTS.md 导入
[PASS] 任务单数量                   找到 2 份（至少 2 份）
[PASS] 任务单 fix-terminology.md  章节齐全
[PASS] 任务单 review-article.md   章节齐全
[PASS] 写作规范                    .../docs/style-guide.md
[PASS] 样本文章数量                  找到 3 篇（至少 2 篇）
[PASS] 密钥扫描                    未发现
结果：0 个阻塞项，9 项检查
判定：PASS
EXIT=0
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，82 / 100

一票否决项：

1. 未解释黑话：`canonical`、软链接、渲染、KiB、CSS。
2. 2.1/2.2 的手把手指令引用了从未创建的文件（`docs/style-guide.md`、`scripts/check_constitution.py`），自检仍全 PASS。
3. 9.1「接入真实项目」不复制 `scripts/`，接入后规则包自己的验证命令必然失败。

### 第二轮：REJECT，87 / 100

9.1 已补脚本但缺 `sample_blog` 适配，接入后样本检查 FAIL；2.2 的 `docs/style-guide.md` 仍未创建；练习 3 的参考实现检测不到「整份复制」；字节数 3824 与实际 3821 不符；缓存仍在。

### 第三轮：PASS，93 / 100

实测确认：

- 9.1 空仓库接入：无 `sample_blog` 时样本项自动跳过，9 项 PASS，`pytest` 13 passed。
- 2.1 最小 `AGENTS.md` 656 字节，改名「边界」正确 FAIL；2.2 六区块 PASS，删「不做什么」exit 1。
- 练习 3 的 `RULE_SECTIONS` 可捕获整份复制（并去掉括号说明）。
- audit 13 文件、0 错误、0 警告。

结论：**PASS，93 / 100。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，80 / 100（0 个硬否决，3 个核心事实错误）

1. 声称「没有 `CLAUDE.md` 时只能用 `@AGENTS.md`」——Claude Code v2.1.277+ 已可直接读 `AGENTS.md`。
2. 把规则合并讲成「CSS 式后者覆盖前者」——主流客户端是拼接，且不自动裁决冲突。
3. 把文件级规则叠加叫 `Instruction Hierarchy`，并暗示「安全边界不会被下层推翻」——规则是上下文，不是权限系统。

另有脚本自称检查项与实际不符、密钥扫描盲区、接入不复制脚本、缓存污染等。

### 第二轮：PASS，92 / 100

逐项对照官方文档确认：

- Claude Code：`CLAUDE.md` 优先；无项目级 `CLAUDE.md` / `CLAUDE.local.md` 时 v2.1.277+ 直接读 `AGENTS.md`；`@path` 导入仍有效。
- OpenCode：全局 + 从当前目录向 home 加载（home 外停在项目根），合并但不裁决冲突。
- Claude Code：从根到当前目录拼接，不互相覆盖。
- 规则文件是上下文，不是强制配置；硬约束需 `permissions` / hooks / sandbox。
- 密钥扫描覆盖 `.env`、YAML、Shell、AWS/Slack 模式；`.env.example` 跳过。

结论：**PASS，92 / 100。**

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，70 / 100

一票否决项：

1. 2.1 §4.4 的 FAIL 演示是伪造的：`if section in text` 全文子串匹配，正文里的「边界」让改名后仍 PASS。
2. 3.4 与报错 2/5 宣称「改章节名会立刻失败」，实测改标题、甚至删整节仍 PASS。
3. 交付目录残留 `.pytest_cache` 与 `__pycache__`，且缺少 `.gitignore`。

### 第二轮：REJECT，89 / 100

章节锚定、破坏性测试、`.env` 扫描、`.gitignore`、12 条测试均已修好；剩余 3824/3821、`{{ARTICLE}}` 回显、9.1 接入、缓存四项收尾。

### 第三轮：PASS，95 / 100

实测确认：

- 9 个必备章节逐个改名全部 FAIL；删整节仍 FAIL（正文残留「边界」也不误判）。
- `.env` 中 `sk-`、`AKIA`、`xoxb` 全部命中；`.env.example` 跳过。
- audit 13 文件 / 0 警告；`pytest` 13 passed / 0.06s；`check_constitution` 9 项 PASS。
- 9.1 空仓库接入 9 项 PASS，目标仓库 13 条测试通过。

结论：**PASS，95 / 100。**

---

## 五、主要整改记录

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| 章节检查用全文子串 | 改为标题行锚定（支持阿拉伯数字序号），新增改名/删节测试 | C 逐节改名 |
| 2.1 演示输出伪造 | 同步脚本实现，实测改名 FAIL / exit 1 | C 实跑 |
| Claude Code 读取行为过时 | 补充 v2.1.277+ 直接读 `AGENTS.md` 的版本条件 | B 对照官方文档 |
| 规则合并比作 CSS | 改为「拼接，不裁决冲突」，给出三家顺序表 | B 复核 |
| 规则当权限系统 | 新增 3.3.1，明确硬约束用 permissions/hooks/sandbox | B 复核 |
| 密钥扫描漏 `.env`/AWS | 扩展后缀、`.env`/`.env.*`、AKIA/xoxb/通用 api_key；跳过 `.env.example` | C 实跑 |
| 9.1 接入后自检失败 | 复制 `scripts/*.py`、`tests/*.py`；无 `sample_blog` 时自动跳过；补博客专属章节说明 | A/C 空仓库接入 |
| 2.2 引用未创建文件 | 4.1 补 `docs/style-guide.md` | A 实跑 |
| 练习 3 捕获不到整份复制 | 改为按标题行 + 规则章节集合，去编号与括号说明 | A 复核 |
| 任务单/规则冲突表述含糊 | 改为「任务细节以任务单为准；安全边界以 `AGENTS.md` 为准；冲突时停下」 | B 复核 |
| `CLAUDE.md` 行数与检查冲突 | 文档改为「只转发规则正文，可保留使用说明」，练习改按标题检查 | A 复核 |
| 缓存污染 | 新增 `.gitignore`，交付前清理 | C 扫描 |
| 数字/文案漂移 | 3821 字节、656 字节、13 passed、`ARTICLE` 回显全部对齐 | A/C 实跑 |

---

## 六、最终决议

| 评审方 | 结论 | 评分 | 一票否决项 |
| :--- | :---: | ---: | :---: |
| 子代理 A（零基础学习者） | PASS | 93 | 0 |
| 子代理 B（技术标准合规） | PASS | 92 | 0 |
| 子代理 C（可运行性审计） | PASS | 95 | 0 |
| 自动化质检 | PASS | —— | 0 错误 / 0 警告 |

**最终决议：PASS。** 阶段 2 达到放行标准，可在 `PROGRESS.md` 勾选并进入阶段 3。

### 遗留的非阻塞事项

1. `audit_phase.py` 的 `py_compile` 会生成 `__pycache__`；交付前的固定顺序应为「跑测试 → 清缓存 → 跑 audit」，最后一步不要再跑 pytest。
2. 「样本文章数量」在无 `sample_blog/` 时以 PASS + 「跳过」呈现，报告暂未引入 `SKIP` 状态；文档已明确该行为。
3. Anthropic / Claude Code / OpenCode 的读取行为会继续演进，阶段 6 前建议再核对一次官方文档。
