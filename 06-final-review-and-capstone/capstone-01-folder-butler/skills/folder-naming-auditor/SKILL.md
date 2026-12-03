---
name: folder-naming-auditor
description: Audit filenames inside a sandbox folder and suggest lowercase, space-free, archive-safe names. Use when scanning a messy folder before building an archive plan; strictly read-only, never moves or deletes files.
---

# Folder Naming Auditor

## 什么时候用

当你要在本地整理一个「命名混乱」的文件夹，需要先知道哪些文件名不合规、建议改成什么，再交给人工确认与归档流程时，使用本技能。

典型触发词：文件夹整理、命名规范、批量改名、归档前检查、文件名带空格、文件名大写。

## 输入与输出

- 输入：一个沙盒目录的绝对路径或相对路径。
- 输出：JSON 数组，每项包含 `path`、`issues`、`suggested`。
- 只读：不移动、不重命名、不删除任何文件。

## 执行步骤

1. 确认目标目录存在，且位于允许的沙盒内。技能本身不判断沙盒边界，调用方必须先做路径校验。
2. 运行脚本：

   ```bash
   python3 scripts/audit_names.py --root <目录> --json
   ```

3. 把输出交给上层工作流。若 `issues` 为空，说明命名已合规。
4. 需要改名的文件，必须先经过人工逐项确认，再由归档工具执行；本技能不直接改文件。

## 命名规则

- 只允许小写 ASCII 字母、数字、点、下划线、连字符。
- 不允许空格、中文、大写字母、`#`、`%`、`&`、括号等字符。
- 主文件名不超过 64 个字符。
- 不允许连续点、隐藏文件、符号链接。
- 扩展名必须在允许清单内。

完整规则见 `references/naming-rules.md`。

## 边界与失败处理

- 目录不存在：脚本返回退出码 `2`，stderr 给出原因。
- 遇到符号链接：标记为问题，不跟随链接。
- 脚本报错时不要把空结果当成「全部合规」，应显式提示调用方检查路径与权限。

## 验收

- 对一个含空格、大写、中文的目录运行，必须返回非空 `issues`。
- 对一个全部合规的目录运行，必须返回空 `issues`。
- 运行前后目录内文件列表与内容不变。
