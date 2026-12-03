# 阶段 5 三方评审记录（`05-workflows-and-agents/`）

> 评审对象：阶段 5 四篇正课（Workflow/Agent 边界、五种编排、护栏与评测、画布与代码框架）与 `capstone-workflow-pipeline/`（路由、生成、评估回炉、人工确认、Trace、5 条 Eval、20 条测试）。
> 评审方式：先跑 `scripts/audit_phase.py`，再由上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 轮次：第一轮 A 76 / B 88 / C 72，均 REJECT；整改后 A 91、B 94、C 93，全票 PASS。

---

## 一、自动化质检（最终真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 05-workflows-and-agents
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `05-workflows-and-agents/01-workflow-vs-agent.md` | 3781 | 8496 | PASS | 通过 |
| `05-workflows-and-agents/02-orchestration-patterns.md` | 4665 | 10388 | PASS | 通过 |
| `05-workflows-and-agents/03-guardrails-tracing-evals.md` | 3840 | 9747 | PASS | 通过 |
| `05-workflows-and-agents/04-visual-and-code-frameworks.md` | 4055 | 10182 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/README.md` | 6170 | 14801 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/evals/cases.json` | 0 | 1795 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/evals/run_evals.py` | 0 | 1685 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/evaluator.py` | 0 | 1594 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/generator.py` | 0 | 2970 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/guardrails.py` | 0 | 539 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/models.py` | 0 | 756 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/router.py` | 0 | 425 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/sample_data/requests.json` | 0 | 425 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/sample_data/requests_edge.json` | 0 | 168 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/sample_data/requests_eval.json` | 0 | 275 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/tests/test_workflow.py` | 0 | 6301 | PASS | 通过 |
| `05-workflows-and-agents/capstone-workflow-pipeline/workflow.py` | 0 | 4824 | PASS | 通过 |

## 汇总
- 检查文件数：17
- 错误总数（阻塞项）：0
- 警告总数：0
- 总体判定：PASS
EXIT=0
```

补充实跑：

```text
$ python3 -m pytest -q
....................                                                     [100%]
20 passed in 0.13s

$ python3 workflow.py
t1 rewrite 1 10.0 pending_approval
t2 summarize 2 10.0 pending_approval
t3 proofread 1 10.0 pending_approval

$ python3 workflow.py --input sample_data/requests_edge.json
拒绝 edge-style  1 validation error for Request
拒绝 edge-short  1 validation error for Request
共 0 个任务通过入口；2 条被护栏拒绝，已跳过

$ python3 evals/run_evals.py
formal-rewrite                rewrite        1  10.0  PASS
concise-summarize             summarize      2  10.0  PASS
friendly-proofread            proofread      1  10.0  PASS
long-summarize-needs-review   summarize      2   7.2  PASS
secret-input-rejected         拒绝             -     -  PASS
结果：5/5 通过
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，76 / 100

一票否决项：

1. 阶段成品的「评估回炉」没有消费 `feedback`：`workflow.py` 只把反馈写进 Trace，`generator.py` 没有 `feedback` 参数，第二轮只是固定补 `must_keep`。
2. 第 5.2 课并行超时示例用了 `with ThreadPoolExecutor`，超时后仍等待线程，实测 2 秒任务耗时 2 秒，与「到点收工」不符。
3. 未解释黑话：`SLA`、`Trace`、`jq`、`Google ADK` 首现未给全称或解释。

### 第二轮：PASS，91 / 100

实测确认：

- `workflow.py` 把 `evaluation.feedback` 传给 `generate`；`_apply_feedback` 处理事实、篇幅、口语词；live 提示词包含 feedback。
- 长文用例第 1 轮 4.8、第 2 轮 7.2，`optimize` 只在第 1 轮出现。
- 2 秒慢任务 + 0.1 秒超时，函数 0.1 秒返回，三项均为 `"超时"`。
- `SLA`、`Trace`、`jq`、`ADK` 已在首现处解释并同步 `GLOSSARY.md`。

结论：**PASS，91 / 100。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，88 / 100

无五项硬否决（无 Skill/MCP 混淆、无 Workflow/Agent 颠倒、无错误协议字段、无从零水 Python、无硬编码密钥），但 P2 问题叠加：

1. 失败用例最后一轮仍写 `optimize` 事件，Trace「说做了没做的事」。
2. 第 5.2 课把 `cannot schedule new futures after shutdown` 归因于「在 with 外调用 `result()`」；实际是 shutdown 后再次 `submit`。
3. Eval 只断言路由、通过与否、状态，README 却宣称断言了轮次与事实分。
4. 第 5.1 课用 `if` 模拟 Agent，未说明这不是真实模型决策。
5. `fact` 只做子串包含，存在关键词堆叠绕过风险。

### 第二轮：PASS，94 / 100

实测确认：

- 失败用例 trace 的 `optimize` 轮次为 `[1]`，最后一轮失败后不再写 `optimize`。
- 02 课最小复现：`future.result()` 返回 42，`shutdown` 后 `submit` 才抛 `RuntimeError`。
- Eval 增加 `expected_rounds` / `expected_fact` / `expect_contains` / `expect_forbidden`；篡改任一项都会 FAIL；护栏漏拦时输出 FAIL 而非 `KeyError`。
- 01 课已注明 `if` 是模拟，真实 Agent 由模型 tool call/文本决定。
- README 3.3 已注明离线 `fact` 只是子串近似，生产需独立 evaluator/人工复核。

结论：**PASS，94 / 100。**

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，72 / 100

一票否决项：

1. `pip install -e ".[dev]"` 在干净环境失败：`pyproject.toml` 缺少 `[build-system]` 与包声明。
2. `.env` 从未被加载，README 的 `--live` 指引无效。
3. `--approve` 会把评估未通过的稿件标成 `approved`，HITL 语义失效。

### 第二轮：PASS，93 / 100

实测确认：

- 干净 venv 中 `pip install -e ".[dev]"` 成功，安装 `workflow-pipeline-0.1.0`。
- `.env` 假 Key 下 `--live` 越过 Key 检查，进入真实连接阶段。
- 失败稿件 + `--approve` 状态为 `needs_review`；新增测试与 Eval 用例均通过。
- 20 条测试、5 条 Eval、主流程、边界样本与 README 逐行一致。
- 清理缓存后 audit 17 个文件 0 错误 0 警告。

结论：**PASS，93 / 100。**

---

## 五、主要整改记录

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| 回炉不消费 feedback | `generate(..., feedback=...)`；mock 处理事实/篇幅/口语词/clarity；live 拼入提示词 | A/B 实跑，第 1 轮 4.8、第 2 轮 7.2 |
| 并行超时被 `with` 阻塞 | 改 `shutdown(wait=False, cancel_futures=True)`，注明线程不可强杀 | 0.1 秒返回 |
| Trace 伪造 optimize | 仅 `round_no < max_rounds` 时写 optimize | 失败用例 optimize 轮次 `[1]` |
| 02 报错归因错误 | 改为 shutdown 后 `submit`；`result()` 合法 | 最小复现 |
| Eval 断言太弱 | 增加 rounds/fact/contains/forbidden；缺失即 FAIL | 篡改任一项均 FAIL |
| 01 模拟 Agent 未说明 | 明确 `if` 只是模拟，真实决策来自模型 | A/B 复核 |
| fact 子串检查局限 | README 标注离线近似，生产需独立 evaluator/人工 | B 复核 |
| 安装失败 | `[build-system]` + `py-modules` | C 干净 venv 安装成功 |
| `.env` 不加载 | 移到 CLI `--live` 分支；`.env.example` 补超时 | 假 Key 实测 |
| HITL 放行失败稿 | 评估失败强制 `needs_review` | 测试 + Eval |
| 批量护栏崩溃 | 逐条捕获，坏样本跳过，其余继续 | 混合样本实测 |
| schema 拒绝无 Trace | 写 `validation_rejected`，补 `input_len`/`elapsed_ms` | 边界样本 trace |
| 术语缺失 | 补 SLA/Trace/jq/ADK/JSONL/ThreadPoolExecutor | A 复核 |
| 文档与代码不一致 | 轮次口径、覆盖写、数据流顺序、报错归因统一 | B/A 复核 |
| 交付目录污染 | 清理 `__pycache__`、`.pytest_cache`、`traces`、egg-info | 最终 audit 0 警告 |

---

## 六、最终决议

- 子代理 A：**PASS，91 / 100**
- 子代理 B：**PASS，94 / 100**
- 子代理 C：**PASS，93 / 100**
- 自动化质检：**PASS，17 个文件，0 错误，0 警告**
- 运行验证：**20 passed，Eval 5/5，主流程与边界样本均符合预期**

三方均无剩余一票否决项，综合评分均 ≥ 90。**阶段 5 总决议：PASS。**
