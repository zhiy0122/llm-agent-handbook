# 阶段 4 三方评审记录（`04-mcp-protocol/`）

> 评审对象：阶段 4 四篇课程、`capstone-custom-mcp-server/task-schedule-mcp/`（6 工具、2 资源、1 提示词、Pydantic 校验、11 条测试）。
> 评审方式：先跑 `scripts/audit_phase.py`，再由上下文隔离的独立子代理分别从「零基础学习者」「技术标准合规」「可运行性」三个视角独立打分；主作者不得自审放行。
> 轮次：第一轮 A 76 / B 78 / C 68，均 REJECT；整改后 A 88 / B 88 / C 87；继续修复后 A 93、B 91、C 95，全票 PASS。

---

## 一、自动化质检（最终真实输出）

命令：

```bash
cd /home/zhiy/tutorial/model-tutorial
python3 scripts/audit_phase.py --phase 04-mcp-protocol
echo "EXIT=$?"
```

输出：

```text
# 阶段自动化质检报告

| 文件路径 | 汉字数 | 非空白字符 | 状态 | 说明 |
| :--- | ---: | ---: | :---: | :--- |
| `04-mcp-protocol/01-mcp-architecture.md` | 3622 | 9654 | PASS | 通过 |
| `04-mcp-protocol/02-using-mcp-servers.md` | 3598 | 8479 | PASS | 通过 |
| `04-mcp-protocol/03-building-stdio-mcp.md` | 3609 | 9996 | PASS | 通过 |
| `04-mcp-protocol/04-building-http-mcp-and-security.md` | 3489 | 7968 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/README.md` | 5532 | 14236 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/sample_data/events.json` | 0 | 195 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/sample_data/tasks.json` | 0 | 357 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/server.py` | 0 | 2514 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/store.py` | 0 | 3795 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/tests/test_server.py` | 0 | 1796 | PASS | 通过 |
| `04-mcp-protocol/capstone-custom-mcp-server/task-schedule-mcp/tests/test_store.py` | 0 | 1980 | PASS | 通过 |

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
...........                                                              [100%]
11 passed in 2.31s

$ python3 markdown...（不适用）
$ python3 -c "..."  # 时间边界
9:00→10:00 通过；10:00→9:30 被拒绝
```

---

## 二、子代理 A：零基础学习者代表

### 第一轮：REJECT，76 / 100

一票否决项：

1. 核心验收与实际不符：`complete_task` 的错误提示被 SDK 脱敏成 `Error executing tool ...`，文档声称模型能看到「先调用 list_tasks」，但成品没有抛 `ToolError`。
2. 4.4 的 HTTP 客户端没有激活虚拟环境；capstone 7.1/7.2 配置用裸 `python3`，与「必须写虚拟环境绝对路径」自相矛盾。
3. SSE、Bearer、OAuth、SSRF、mTLS、NTP、JWT 等术语首现未解释。

### 第二轮：REJECT，88 / 100

上述问题已修，剩余：

- 02 课仍缺 OAuth/Bearer 术语解释；`${VAR}` 与 `{env:VAR}` 写法冲突。
- 01 小标题仍写「60 行」；测试条数（8/10/11）未同步；缓存残留。

### 第三轮：PASS，93 / 100

实测确认：

- 6 工具、2 资源、1 提示词；错误 id 返回带「先调用 list_tasks」的 `ToolError` 内容。
- `list_events("bad")` 返回中文日期格式提示；9:00/10:00 排序正确。
- 4.1/4.3/4.4 输出与文档一致；11 条测试通过。

结论：**PASS，93 / 100。**

---

## 三、子代理 B：技术架构与官方标准合规官

### 第一轮：REJECT，78 / 100

1. 协议版本标错：把 `2026-07-28` 当成 `initialize` 的版本；SDK 2.3.0 实际协商 `2025-11-25`，新版规范改用 `_meta` + `server/discover`，并移除协议级会话。
2. OpenCode 配置是 V1 旧写法：V2 使用 `mcp.servers.<name>`、`disabled`，环境变量用 `{env:...}`。
3. ToolError：普通 `ValueError` 会被 SDK 脱敏，文档的「错误自愈」不成立。
4. 依赖版本、Nginx 端口、时间字符串比较等细节。

### 第二轮：REJECT，88 / 100

上述核心已修，剩余：时间比较仍用字符串、02 表格残留 `mcp.<name>`、安装命令缺 `<3`、401 记录硬编码 `change-me`、生命周期表缺旧版限定。

### 第三轮：PASS，91 / 100

实测确认：

- `initialize` 协商 `2025-11-25`，文档已注明 2026-07-28 的差异。
- OpenCode V2 配置、`{env:...}`、`disabled` 与官方文档一致。
- `ToolError` 实测把修复提示传给客户端。
- 时间比较用 `datetime.time()`，9:00/10:00 正确、10:00/9:30 拒绝。
- 依赖 `mcp>=2.0,<3`，Nginx 8765，令牌走 `$MCP_TOKEN`。

结论：**PASS，91 / 100。**

---

## 四、子代理 C：教学质检与可运行性审计员

### 第一轮：REJECT，68 / 100

1. 7 处为凑字数追加的口语化长尾，约占正文 7%。
2. ToolError 未落地，README 的「修复提示」实测收不到。
3. capstone 配置用裸 `python3`，干净机器 `ModuleNotFoundError`。
4. `list_tasks` 默认过滤已完成（2 条）与文档「3 条」不符；端口 8000/8765 不一致；依赖约束不一致。
5. 缓存与 egg-info 残留。

### 第二轮：REJECT，87 / 100

核心已修，剩余：`04` 课尾仍写 10 条、`${VAR}` 文案、`list_events` 错误未中文化、时间排序、README 措辞、缓存。

### 第三轮：PASS，95 / 100

实测确认：

- 11 条测试通过；stdio 正常/错误调用均符合预期。
- `list_tasks` 默认 2 条、`task://all` 3 条；`list_events("bad")` 中文提示；9:00/10:00 排序正确。
- 4.1/4.3/4.4 输出逐字一致；audit 11 文件 0 警告。

结论：**PASS，95 / 100。**

---

## 五、主要整改记录

| 问题 | 整改 | 验证 |
| :--- | :--- | :--- |
| 错误提示被 SDK 脱敏 | 六工具捕获 `ValueError` 并抛 `ToolError`；补协议层断言；4.3/4.6 教学 | A/B/C 实跑 |
| OpenCode V1 配置 | 改 V2 `mcp.servers`，去掉 `enabled`，command 用 `.venv` 绝对路径 | B 对照官方文档 |
| 协议版本标错 | 示例改 `2025-11-25`，注明 2026-07-28 的 `_meta`/`server/discover` | B 实跑协商 |
| Session ID 过时 | 标注为 2025-11-25 及更早机制，新版移除协议级会话 | B 复核 |
| 环境变量写法 | `${VAR}` 改 `{env:VAR}` | A/B 复核 |
| 时间字符串比较 | 改 `datetime.strptime(...).time()`，补非零填充测试 | B/C 实跑 |
| 注水长尾 | 删除 7 处长尾，改简洁结论 | C 复核 |
| 配置裸 python3 | capstone 7.1/7.2 改 `.venv/bin/python` | A/C 复核 |
| 术语缺失 | 补 SSE/Bearer/OAuth/SSRF/mTLS/NTP/JWT/ToolError | A 复核 |
| 端口/依赖/计数 | Nginx 8765、`mcp>=2.0,<3`、11 条测试 | C 复核 |
| 缓存污染 | 清理并加 `.gitignore` | C 扫描 |

---

## 六、最终决议

| 评审方 | 结论 | 评分 | 一票否决项 |
| :--- | :---: | ---: | :---: |
| 子代理 A（零基础学习者） | PASS | 93 | 0 |
| 子代理 B（技术标准合规） | PASS | 91 | 0 |
| 子代理 C（可运行性审计） | PASS | 95 | 0 |
| 自动化质检 | PASS | —— | 0 错误 / 0 警告 |

**最终决议：PASS。** 阶段 4 达到放行标准，可在 `PROGRESS.md` 勾选并进入阶段 5。

### 遗留的非阻塞事项

1. `audit_phase.py` 的 `py_compile` 会重建 `__pycache__`；交付前最后一步清理。
2. MCP 2026-07-28 规范仍在演进，阶段 6 前建议再核对一次官方生命周期与传输文档。
3. Inspector 的手动验证依赖 `npx` 与浏览器；离线环境以 11 条测试作为等价证据。
