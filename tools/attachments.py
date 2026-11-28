from pathlib import Path

from core.attachments import read_attachment_preview, scan_attachments
from tools.base import Tool, ToolRegistry


def build_attachment_tools(problem_dir: str) -> ToolRegistry:
    root = str(Path(problem_dir).expanduser().resolve())

    def list_attachments() -> dict:
        items = scan_attachments(root)
        return {
            "problem_dir": root,
            "count": len(items),
            "attachments": [
                {
                    "name": item.name,
                    "path": item.path,
                    "size": item.size,
                    "kind": item.kind,
                }
                for item in items
            ],
        }

    def read_attachment(path: str, max_chars: int = 4000) -> dict:
        return read_attachment_preview(root, path, max_chars)

    return ToolRegistry([
        Tool(
            name="list_attachments",
            description="列出题目附件目录中的文件（名称、相对路径、大小、类型）。",
            parameters={
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
            handler=list_attachments,
        ),
        Tool(
            name="read_attachment",
            description=(
                "读取题目附件预览，支持 CSV/TSV/JSON/文本/XLSX，"
                "最多返回 10000 字符。"
            ),
            parameters={
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "相对题目目录的附件路径，如 attachments/data.csv",
                    },
                    "max_chars": {
                        "type": "integer",
                        "minimum": 500,
                        "maximum": 10000,
                        "default": 4000,
                    },
                },
                "required": ["path"],
                "additionalProperties": False,
            },
            handler=read_attachment,
        ),
    ])
