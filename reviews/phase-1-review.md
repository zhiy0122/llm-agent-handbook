# 阶段 1 三方评审记录（`01-structured-prompting/`）

> 评审对象：阶段 1 四篇课程文档、`structured-prompt-kit/` 三场景提示词套件、对比脚本、双协议预览与 9 条离线测试。
> 评审方式：先跑 `scripts/audit_phase.py`，再由三个上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 轮次：第一轮三方均 REJECT（78 / 88 / 84）；整改后第二轮 A 89、B 94、C 93；A 指出残留 `python -c` 等收尾项，修复后第三轮 A 93、B 94、C 93，全票 PASS。

---

## 一、自动化质检（最终真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 01-structured-prompting
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `01-structured-prompting/01-prompt-anatomy.md` | 4235 | 8688 | PASS | 通过 |
| `01-structured-prompting/02-xml-fewshot-cot.md` | 3851 | 8597 | PASS | 通过 |
| `01-structured-prompting/03-context-and-api-formats.md` | 4064 | 10702 | PASS | 通过 |
| `01-structured-prompting/capstone-structured-prompt.md` | 5779 | 14059 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/README.md` | 508 | 1421 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/anthropic_preview.py` | 0 | 3002 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/compare.py` | 0 | 6656 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/mock_responses.json` | 0 | 2216 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/prompts/contract_structured.md` | 341 | 511 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/prompts/meeting_structured.md` | 291 | 442 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/prompts/study_structured.md` | 269 | 430 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/sample_data/contract_excerpt.md` | 344 | 405 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/sample_data/meeting_transcript.md` | 328 | 409 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/sample_data/study_notes.md` | 294 | 421 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/scenarios.json` | 0 | 554 | PASS | 通过 |
| `01-structured-prompting/structured-prompt-kit/tests/test_compare.py` | 0 | 2778 | PASS | 通过 |

## 汇总
- 检查文件数：16
- 错误总数（阻塞项）：0
- 警告总数：0
- 总体判定：PASS
EXIT=0
```

补充实跑（模板副本内）：

```text
$ python3 -m pytest -q
.........                                                               [100%]
9 passed in 0.03s
EXIT=0

$ python3 compare.py --dry-run
[trace] scenario=meeting    variant=plain      chars=118 sections=0/3
[trace] scenario=meeting    variant=structured chars=307 sections=3/3
[trace] scenario=contract   variant=plain      chars=142 sections=0/4
[trace] scenario=contract   variant=structured chars=934 sections=4/4
[trace] scenario=study      variant=plain      chars=139 sections=0/3
[trace] scenario=study      variant=structured chars=526 sections=3/3
EXIT=0
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，78 / 100

一票否决项：

1. 阶段 1 命令普遍使用 `python`，而读者环境只有 `python3`，第一个实验即 `command not found`。
2. 三处目录路径错误：1.1 的 `cp ../structured-prompt-kit/...`、1.3 的 `cd ../structured-prompt-kit`、实战的 `cd 01-structured-prompting/...` 在读者所在目录下均不存在。
3. `pip install -e ".[live,dev]"` 在 flat-layout 下构建失败（`Multiple top-level packages discovered`）。
4. 多处黑话未解释：幻觉、过拟合、Top-K、schema、SDK、temperature、max_tokens、finish_reason、usage。
5. 实战 6.3 用离线 mock 验证提示词改动，得出「约束生效」的假结论。

### 第二轮：REJECT，89 / 100

主流程已通；剩余两条 `python -c`、`GLOSSARY` 缺 Top-K、`result.json` 未保存 `usage`、离线读者可能没装 pytest、自洽性与 Claude 新 API 冲突等收尾项。

### 第三轮：PASS，93 / 100

实测确认：严格 grep 已无 `python` 残留；`pip install -e` 成功；9 条测试通过；`result.json` 每行含 `input_estimated_tokens`、`usage`、`output`；6.3 已明确离线局限。

结论：**PASS，93 / 100，零一票否决项。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，88 / 100（0 个一票否决，但有 5 个 P0）

P0 问题：

1. `claude-sonnet-4-5` 已 deprecated，2026-11-30 EOL，照抄示例会 404。
2. Anthropic 2026-10-21 API 已移除 `temperature` / `top_p` / `top_k`，示例发送会 400。
3. `anthropic-version` 写死为 `2023-06-01`，应使用当前 `2026-10-21`。
4. 缺失 `anthropic-version` 被误归为 401，实际是 400。
5. 会议结构化提示词缺失值写「记录未提及」，与输出契约「待确认」冲突，且第 6 条规则落在输出格式区。

另有 P1：1.3 路径错误、`.env` 的 `OPENAI_MODEL` 不生效、CoT 未提内置思考模型、XML 因果推测、`max_completion_tokens` 未同步、pip 无镜像提示、`anthropic_preview.py` 不加载 `.env`、lint 输出缺后缀。

### 第二轮：PASS，94 / 100

逐条实测确认：

- `claude-sonnet-5-5` 在官方模型枚举中有效；`2026-10-21` 为当前版本；Anthropic 请求体已无 `temperature`。
- `.env` 的 `OPENAI_MODEL` 实测生效。
- `tool_use` / `tool_result` 配对、`system` 顶层、`max_tokens` 命名差异均正确。
- 仅剩预期输出点号、旧版本兼容措辞、`max_tokens` thinking 余量等非阻塞项，已在本轮修复。

结论：**PASS，94 / 100。**

> 说明：关于 Anthropic 模型与 API 版本的两条关键结论，已由评审方对照 `platform.claude.com/docs/en/api/versioning` 与 Messages API 模型列表核实，非猜测。

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，84 / 100

一票否决项：文档三次提到 `--dry-run`，但 `compare.py` 没有该参数，读者按「默认模式」执行会得到 `exit 2`。

必须修改：合同 mock 第 11 条引用漏掉「任何一方」、与样本不一致；会议样本行数写成 8 行、实际 10 行；缓存与 `out/` 残留。

### 第二轮：PASS，93 / 100

实测确认：

- `--dry-run` 已实现，与 `--live` 互斥，新增第 9 条测试。
- 合同第 3/5/8/11/14 条原文全部可在样本中命中；934 字符 / 583 Token 与文档一致。
- `audit` 16 文件、0 错误、0 警告；`pytest` 9 passed。
- 代码围栏全为偶数，链接无断链，无真实密钥。

结论：**PASS，93 / 100。**

---

## 五、主要整改记录

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| `python` 不可用 | 全阶段命令统一 `python3`，含 `python3 -c` 与 `which python3` | A 严格 grep |
| 三处路径断裂 | 1.1 改为仓库根目录复制；1.3 用仓库路径；实战声明在根目录执行 | A/B 实跑 |
| `pip install -e` 构建失败 | `pyproject.toml` 补 `[build-system]` 与 `py-modules` | A/B 实测 |
| 黑话未解释 | 补 Hallucination、Temperature、Max Tokens、SDK、Overfitting、Top-K、schema、MCP；GLOSSARY 同步 | A 逐条 grep |
| 6.3 离线假阳性 | 明确离线读 mock、不重新调用模型；给出 `--live` 与手改 mock 两条路 | A/C 复核 |
| Anthropic 模型退役 | `claude-sonnet-4-5` → `claude-sonnet-5-5`，并说明别名会变 | B 对照官方列表 |
| Anthropic 参数移除 | 删除 `temperature`；说明 2026-10-21 发送即 400 | B 对照官方版本历史 |
| 版本头过旧 | `anthropic-version` 改 `2026-10-21` | B 实测 |
| 401/400 混淆 | 401 只讲凭据；缺版本头归 400 | B 复核 |
| 会议提示词矛盾 | 缺失值统一「待确认」，第 6 条移回约束区 | B 复核 |
| `--dry-run` 不存在 | 增加真实参数与测试；`--live` 互斥 | C 实测 |
| mock 引用缺「任何一方」 | 补全原文，字数 926→934、Token 578→583，文档同步 | C 实测 |
| 会议样本行数 | 8 行 → 10 行 | C 实测 |
| `.env` 模型不生效 | 先加载 `.env` 再构造 parser | B 实测 |
| `usage` 承诺未落地 | `call_openai` 返回 usage，`result.json` 每行保存 | A 复核 |
| 预期输出偏差 | lint 后缀、9 个点、render 空行、`which python3` 全部对齐 | A/B/C 复跑 |

---

## 六、最终决议

| 评审方 | 结论 | 评分 | 一票否决项 |
| :--- | :---: | ---: | :---: |
| 子代理 A（零基础学习者） | PASS | 93 | 0 |
| 子代理 B（技术标准合规） | PASS | 94 | 0 |
| 子代理 C（可运行性审计） | PASS | 93 | 0 |
| 自动化质检 | PASS | —— | 0 错误 / 0 警告 |

**最终决议：PASS。** 阶段 1 达到放行标准，可在 `PROGRESS.md` 勾选并进入阶段 2。

### 遗留的非阻塞事项

1. `audit_phase.py` 的 `py_compile` 会在交付目录生成 `__pycache__`，交付前需清理（本记录完成时已清理）。
2. Anthropic 模型与 API 版本会继续演进，阶段 6 前建议再核对一次官方模型列表。
3. 可考虑为 `compare.py` 的 live 模式增加超时与重试参数，便于网络不稳定时复现。
