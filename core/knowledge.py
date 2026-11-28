import re
from functools import lru_cache
from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"

_SECTION_RE = re.compile(r"^##\s+(\d+)\.")


@lru_cache(maxsize=None)
def _read_sections(name: str) -> dict[int, str]:
    text = (KNOWLEDGE_DIR / name).read_text(encoding="utf-8")
    sections: dict[int, str] = {}
    current_no: int | None = None
    current_lines: list[str] = []

    for line in text.splitlines():
        match = _SECTION_RE.match(line)
        if match:
            if current_no is not None:
                sections[current_no] = "\n".join(current_lines).strip()
            current_no = int(match.group(1))
            current_lines = [line]
        elif current_no is not None:
            current_lines.append(line)

    if current_no is not None:
        sections[current_no] = "\n".join(current_lines).strip()
    return sections


def load_knowledge(name: str, sections: set[int] | None = None) -> str:
    """加载 knowledge 下的 Markdown。

    sections=None 返回全文；否则按 ## 标题的编号抽取指定章节。
    """
    if sections is None:
        return (KNOWLEDGE_DIR / name).read_text(encoding="utf-8").strip()

    available = _read_sections(name)
    missing = sections - set(available)
    if missing:
        raise KeyError(f"{name} 缺少章节 {sorted(missing)}")
    return "\n\n".join(available[no] for no in sorted(sections))
