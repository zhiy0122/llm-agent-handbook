from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guardrails import GuardrailError, check_source, check_target

SANDBOX = Path(
    os.environ.get("FOLDER_BUTLER_SANDBOX", Path(__file__).resolve().parents[1] / "sample_data")
).resolve()

mcp = MCPServer(
    "folder-butler",
    version="0.1.0",
    instructions=(
        "本地文件夹归档助手。所有操作严格限制在沙盒目录内，只允许把文件移动到 archive/ 下，"
        "不允许删除、覆盖或访问沙盒外路径。调用 archive_file 前必须由人确认。"
    ),
)


@mcp.tool()
def list_sandbox_files() -> list[dict]:
    """列出沙盒内的普通文件；返回相对路径、大小与扩展名，不读取文件内容。"""
    rows: list[dict] = []
    for path in sorted(SANDBOX.rglob("*")):
        if path.is_file() and not path.is_symlink():
            rows.append(
                {
                    "path": path.relative_to(SANDBOX).as_posix(),
                    "size": path.stat().st_size,
                    "suffix": path.suffix.lower(),
                }
            )
    return rows


@mcp.tool()
def archive_file(source: str, target: str) -> dict:
    """把沙盒内文件移动到 archive/ 下的目标路径。source/target 必须是相对路径；拒绝覆盖与越界。"""
    try:
        source_path = check_source(SANDBOX, source)
        target_path = check_target(SANDBOX, target)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        source_path.rename(target_path)
        return {"source": source, "target": target, "moved": True}
    except GuardrailError as exc:
        raise ToolError(str(exc)) from exc


@mcp.tool()
def sandbox_summary() -> dict:
    """返回沙盒文件总数、总字节数与 archive/ 下文件数。"""
    files = [path for path in SANDBOX.rglob("*") if path.is_file() and not path.is_symlink()]
    archived = [path for path in files if "archive" in path.relative_to(SANDBOX).parts]
    return {
        "root": str(SANDBOX),
        "files": len(files),
        "bytes": sum(path.stat().st_size for path in files),
        "archived": len(archived),
    }


@mcp.resource("folder://sandbox")
def sandbox_resource() -> str:
    """沙盒概览，JSON 字符串。"""
    return json.dumps(sandbox_summary(), ensure_ascii=False, indent=2)


@mcp.prompt()
def archive_review_prompt(focus: str = "") -> str:
    """生成归档前的人工复核提示词。focus 可选，用来指定本次重点。"""
    return f"""你是文件夹归档复核员。请按以下顺序工作：

1. 调用 list_sandbox_files，确认所有文件都在沙盒内。
2. 对每个待归档文件，展示原路径、目标路径与命名问题。
3. 逐项请人确认；未确认的文件不得调用 archive_file。
4. 归档只允许移动到 archive/ 下，不允许删除或覆盖。
5. 本次重点：{focus or "检查命名与分类是否正确"}。
"""


if __name__ == "__main__":
    mcp.run()
