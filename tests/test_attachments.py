import json
from pathlib import Path

import pytest

from agents.data_agent import DataAgent
from core.attachments import (
    manifest_text,
    read_attachment_preview,
    scan_attachments,
)
from core.contracts import AgentRunStatus
from core.project_state import create_project
from llm import LLMResponse, ToolCall
from tools.attachments import build_attachment_tools


@pytest.fixture()
def problem_dir(tmp_path: Path) -> Path:
    root = tmp_path / "problem"
    files = root / "attachments"
    files.mkdir(parents=True)
    (files / "data.csv").write_text(
        "year,value\n2020,1\n2021,2\n", encoding="utf-8"
    )
    (files / "meta.json").write_text(
        '{"title": "A", "n": 2}', encoding="utf-8"
    )
    (files / "notes.txt").write_text("hello", encoding="utf-8")
    (files / ".hidden").write_text("x", encoding="utf-8")
    return root


def test_scan_attachments(problem_dir: Path):
    items = scan_attachments(problem_dir)

    paths = [item.path for item in items]
    assert paths == [
        "attachments/data.csv",
        "attachments/meta.json",
        "attachments/notes.txt",
    ]
    kinds = {item.path: item.kind for item in items}
    assert kinds["attachments/data.csv"] == "csv"
    assert kinds["attachments/meta.json"] == "json"
    assert kinds["attachments/notes.txt"] == "text"

    csv_item = next(item for item in items if item.kind == "csv")
    assert "2020" in csv_item.preview


def test_scan_ignores_missing_dir(tmp_path: Path):
    assert scan_attachments(tmp_path / "nope") == []


def test_manifest_text(problem_dir: Path):
    items = scan_attachments(problem_dir)
    text = manifest_text(str(problem_dir), items)

    assert "attachments/data.csv" in text
    assert "2020" in text


def test_read_attachment_preview(problem_dir: Path):
    data = read_attachment_preview(problem_dir, "attachments/meta.json")

    assert data["kind"] == "json"
    assert data["untrusted"] is True
    assert "title" in data["preview"]


def test_read_attachment_rejects_escape(problem_dir: Path):
    with pytest.raises(ValueError, match="越界"):
        read_attachment_preview(problem_dir, "../secret.txt")

    with pytest.raises(ValueError, match="越界"):
        read_attachment_preview(problem_dir, "/etc/passwd")


def test_read_attachment_rejects_missing(problem_dir: Path):
    with pytest.raises(ValueError, match="不存在"):
        read_attachment_preview(problem_dir, "attachments/nope.csv")


def test_xlsx_preview(problem_dir: Path):
    openpyxl = pytest.importorskip("openpyxl")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Sheet1"
    sheet.append(["城市", "人口"])
    sheet.append(["北京", 2189])
    workbook.save(problem_dir / "attachments" / "pop.xlsx")

    items = scan_attachments(problem_dir)
    xlsx = next(item for item in items if item.kind == "xlsx")
    assert "[sheet] Sheet1" in xlsx.preview
    assert "北京" in xlsx.preview


def test_attachment_tools(problem_dir: Path):
    tools = build_attachment_tools(str(problem_dir))

    listing = json.loads(tools.execute("list_attachments", "{}"))
    assert listing["count"] == 3

    preview = json.loads(
        tools.execute("read_attachment", '{"path": "attachments/data.csv"}')
    )
    assert preview["kind"] == "csv"
    assert "2020" in preview["preview"]

    blocked = json.loads(
        tools.execute("read_attachment", '{"path": "../secret.txt"}')
    )
    assert "error" in blocked


class FakeLLM:
    def __init__(self, responses: list[LLMResponse]):
        self.responses = list(responses)
        self.calls: list[tuple[list[dict], list[dict] | None]] = []

    def chat(self, messages, *, tools=None, json_mode=False):
        self.calls.append((list(messages), tools))
        return self.responses.pop(0)


def test_data_agent_uses_attachment_tools(problem_dir: Path):
    state = create_project(
        "用附件数据建模", "", str(problem_dir), scan_attachments(problem_dir)
    )
    call = ToolCall(id="call_1", name="list_attachments", arguments="{}")
    fake = FakeLLM([
        LLMResponse(
            text="",
            usage=None,
            model="fake",
            tool_calls=(call,),
            message={
                "role": "assistant",
                "content": "",
                "tool_calls": [{
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": call.arguments,
                    },
                }],
            },
        ),
        LLMResponse(text="数据方案", usage=None, model="fake"),
    ])

    result = DataAgent().run(state, fake)

    assert result.status == AgentRunStatus.SUCCEEDED
    first_tools = fake.calls[0][1]
    assert {schema["function"]["name"] for schema in first_tools} >= {
        "list_attachments",
        "read_attachment",
    }
    tool_messages = [
        message
        for message in fake.calls[1][0]
        if message.get("role") == "tool"
    ]
    assert "attachments/data.csv" in tool_messages[0]["content"]
