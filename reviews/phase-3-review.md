# 阶段 3 三方评审记录（`03-agent-skills/`）

> 评审对象：阶段 3 四篇课程、`capstone-my-first-skill/` 技能包（`SKILL.md`、脚本、参考清单、样本、9 条测试）。
> 评审方式：先跑 `scripts/audit_phase.py`，再由上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 轮次：第一轮 A 78 / B 86 / C 84，均 REJECT；整改后 A 89 / C 91 / B 89；继续修复后 A 94、B 95、C 91，全票 PASS。

---

## 一、自动化质检（最终真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 03-agent-skills
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `03-agent-skills/01-using-skills.md` | 3656 | 9373 | PASS | 通过 |
| `03-agent-skills/02-progressive-disclosure.md` | 3644 | 7553 | PASS | 通过 |
| `03-agent-skills/03-authoring-skill-md.md` | 3638 | 9090 | PASS | 通过 |
| `03-agent-skills/04-skills-with-scripts.md` | 3734 | 8030 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/README.md` | 5654 | 12196 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/markdown-doc-auditor/SKILL.md` | 573 | 1293 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/markdown-doc-auditor/references/checklist.md` | 319 | 436 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/markdown-doc-auditor/sample_data/bad-structure.md` | 351 | 425 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/markdown-doc-auditor/sample_data/good.md` | 325 | 453 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/markdown-doc-auditor/scripts/audit_markdown.py` | 0 | 2697 | PASS | 通过 |
| `03-agent-skills/capstone-my-first-skill/tests/test_audit_markdown.py` | 0 | 1933 | PASS | 通过 |

## 汇总
- 检查文件数：11
- 错误总数（阻塞项）：0
- 警告总数：0
- 总体判定：PASS
EXIT=0
```

补充实跑：

```text
$ python3 -m pytest -q
.........                                                                [100%]
9 passed in 0.03s

$ python3 markdown-doc-auditor/scripts/audit_markdown.py markdown-doc-auditor/sample_data
[FAIL] .../bad-structure.md:9 [placeholder] 发现未完成标记：待补充
[FAIL] .../bad-structure.md:1 [multiple-h1] 出现 2 个一级标题
[FAIL] .../bad-structure.md:3 [heading-jump] 标题从 h1 跳到 h3
结果：3 个问题，检查 2 个文件
判定：FAIL
EXIT=1
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，78 / 100

一票否决项：

1. 阶段 3 安装命令在 `capstone-my-first-skill/` 目录内复用仓库根相对路径，`cp` 必然失败，还会在错误位置建 `.opencode/skills/`。
2. 3.3 校验脚本的创建与执行目录不一致，照做第一步即 `[FAIL] 缺少 SKILL.md`。
3. MCP、正则、traceback、围栏、符号链接环等术语首现未解释。

### 第二轮：REJECT，89 / 100

上述问题已修，剩余：

- 3.2 的预算数字因 `SKILL.md` 改动而过期（701→753/766）。
- 触发验证路径 `sample_data/good.md` 在文档指定工作目录下不存在。

### 第三轮：PASS，94 / 100

实测确认：

- 安装命令先 `cd` 回仓库根，`ls` 自检命中。
- 3.3 在 `authoring-lab/` 层创建并执行校验器，4 PASS、exit 0。
- 3.2 数字按当前技能重算为 154/766/2239（30 个 22980），后统一改为字符数代理 245/1225/3621（30 个 36750）。
- 触发请求使用真实存在的技能内 sample 路径。

结论：**PASS，94 / 100。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，86 / 100

一票否决项：把 `allowed-tools` 说成「预期工具、不是权限强制」。正确语义是空格分隔的预授权工具列表；Claude Code 会在调用该技能的当轮免询问放行，OpenCode 目前不解释。

必须修改：

- 把「name 与目录不一致会被客户端跳过」当成客户端事实；实际这是 agentskills.io 规范要求，OpenCode 用路径生成 ID、`name` 多为显示名，V2 不强制同名；Claude Code 的 `name` 可选、默认取目录名。
- 「换客户端直接拒绝」不准确：宽松客户端会忽略未知字段，只有严格校验器拒绝。
- 名称规则缺「首尾不能是连字符、不能连续连字符」；`description` 规范为 1~1024，校验器用 `>=50` 会误杀短描述。
- 预算把 `字符数/1.6` 标成 Token，英文描述实际约 60 Token，脚本却报 154。

### 第二轮：PASS，95 / 100

逐项确认：

- `allowed-tools` 语义、name/目录客户端行为、严格校验器表述均已改正。
- `NAME_RE` 改为 `^[a-z0-9]+(-[a-z0-9]+)*$`，`name_ok` 含 `len(name) <= 64`。
- `description` 改为 1~1024，校验器不再用 50 字符下限。
- 预算改为字符数代理，脚本 `estimate = len(text)`，数字 245/1225/3621、30 个 7350/36750。
- 描述「唯一」改「主要依据」；校验器六项改五项。

结论：**PASS，95 / 100。**

> 另有一名独立 B 角复核给出 PASS 94，确认同样的事实；两轮 B 结论一致。

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，84 / 100

一票否决项：

1. 七处为凑字数追加的同义反复长尾，约占正文 7%。
2. 3.4 练习 2 的参考答案 `assert audit.scan_file(empty) != []` 实测失败（空文件返回 `[]`）。

### 第二轮：PASS，91 / 100

实测确认：

- 注水长尾已替换为表格/示例/判断标准；四课 3542~3680 字。
- `test_empty_file` 改为 `== []`，空文件不崩、不误报。
- `SKILL.md` 补执行目录与退出码 0/1/2；3.1 练习输出补全；缓存清理；pytest 安装指引补齐。
- 唯一遗留为 3.2 预算数字漂移（701/753），已在后续统一为字符数代理。

结论：**PASS，91 / 100。**

---

## 五、主要整改记录

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| 安装路径在错误目录 | 7.1/7.2 先 `cd` 仓库根，补 `ls` 自检 | A 实跑 |
| 3.3 校验器目录不一致 | 4.2 明确回到 `authoring-lab/` 再建脚本，4.3 删除多余 `cd ..`；新增「缺少 SKILL.md = 目录不对」 | A 实跑 |
| MCP/正则/traceback/围栏/符号链接环 | 补术语表与 GLOSSARY | A 复核 |
| `allowed-tools` 语义错误 | 改为预授权工具列表，说明 Claude Code 免询问、OpenCode 不解释、需安全审查 | B 复核 |
| name/目录客户端行为 | 区分规范要求与客户端加载条件；删除「多套一层必失败」 | B 复核 |
| 严格校验器 vs 宽松客户端 | 改为「只有严格校验器拒绝」 | B 复核 |
| 名称规则不完整 | 补首尾/连续连字符；正则收紧；补长度检查 | B 复核 |
| description 长度规则 | 改为 1~1024，校验器不再误杀短描述 | B 复核 |
| Token 误标 | 改为字符数代理，脚本与全部数字重算 | A/B 实跑 |
| description「唯一」 | 改为「主要匹配信号/主要依据」 | B 复核 |
| 注水长尾 | 删除同义反复，替换为表格、示例与判断标准 | C 复核 |
| 空文件断言写反 | 改为 `== []` | C 实跑 |
| 缓存污染 | 清理并加 `.gitignore` | C 扫描 |
| 预算数字漂移 | 按当前技能重算并同步 | A/C 实跑 |

---

## 六、最终决议

| 评审方 | 结论 | 评分 | 一票否决项 |
| :--- | :---: | ---: | :---: |
| 子代理 A（零基础学习者） | PASS | 94 | 0 |
| 子代理 B（技术标准合规） | PASS | 95 | 0 |
| 子代理 C（可运行性审计） | PASS | 91 | 0 |
| 自动化质检 | PASS | —— | 0 错误 / 0 警告 |

**最终决议：PASS。** 阶段 3 达到放行标准，可在 `PROGRESS.md` 勾选并进入阶段 4。

### 遗留的非阻塞事项

1. `audit_phase.py` 的 `py_compile` 会在源码旁生成 `__pycache__`；交付前最后一步清理，之后不要再跑 pytest/audit。
2. 3.2 的预算采用字符数代理，不是具体 tokenizer；不同模型的真实 Token 数会不同。
3. `allowed-tools` 仍属实验性字段，跨客户端行为会变化，阶段 6 前建议再核对官方文档。
