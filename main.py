import os
import sys
from datetime import datetime
from pathlib import Path

from agents.coordinator import solve
from core.attachments import scan_attachments
from core.contracts import AgentResult, AttachmentInfo, ProjectState


def _text(result: AgentResult | None) -> str:
    text = result.raw_text if result else "(未生成)"
    return text


def _critic_text(state: ProjectState) -> str:
    if state.critic is None:
        return "(未生成)"
    summary = (state.critic.structured or {}).get("summary")
    return summary or state.critic.raw_text


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _issue_table(state: ProjectState) -> str:
    if not state.issues:
        return "(无)"
    lines = [
          "| ID | 严重度 | 目标 | 问题 | 状态 |",
          "|---|---|---|---|---|",
    ]
    lines += [
        f"| {issue.issue_id} | {issue.severity.value} | "
        f"{issue.target_agent.value} | {_cell(issue.description)} | "
        f"{issue.status.value} |"
        for issue in state.issues
    ]
    return "\n".join(lines)


def _attachment_table(state: ProjectState) -> str:
    if not state.attachments:
        return "(无)"
    lines = [
        "| 文件 | 类型 | 大小 (bytes) |",
        "|---|---|---|",
    ]
    lines += [
        f"| {item.path} | {item.kind} | {item.size} |"
        for item in state.attachments
    ]
    return "\n".join(lines)


def save_report(state: ProjectState) -> Path:
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    path = output_dir / f"report_{timestamp}.md"

    sections = [
        ("原始题目", state.problem),
        ("题目附件", _attachment_table(state)),
        ("数学建模分析", _text(state.model)),
        ("数据分析", _text(state.data)),
        ("编程方案", _text(state.coding)),
        ("独立审查", _critic_text(state)),
        ("审查问题清单", _issue_table(state)),
    ]

    with path.open("w", encoding="utf-8") as f:
        f.write("# TeamMate-MCM 建模报告\n\n")
        f.write(f"- run_id: `{state.run_id}`\n")
        f.write(f"- 状态: {state.status.value}\n")
        f.write(f"- 审查轮次: {state.review_round}\n\n")

        for title, content in sections:
            f.write(f"## {title}\n\n")
            f.write(content)
            f.write("\n\n---\n\n")

    return path


def read_problem() -> str:
    print("请输入美赛题目.")
    print("输入END结束题目输入。\n")

    lines = []
    while True:
        line = input()
        if line.strip() == "END":
            break
        lines.append(line)

    return "\n".join(lines).strip()


def read_problem_dir() -> str:
    """附件目录：优先环境变量，其次交互输入；管道输入时跳过。"""
    env_dir = os.getenv("TEAMMATE_PROBLEM_DIR", "").strip()
    if env_dir:
        return env_dir
    if not sys.stdin.isatty():
        return ""

    print("\n题目附件目录（没有附件直接回车）：")
    try:
        return input().strip().strip('"').strip("'")
    except EOFError:
        return ""


def load_attachments() -> tuple[str, list[AttachmentInfo]]:
    raw = read_problem_dir()
    if not raw:
        return "", []

    root = Path(raw).expanduser()
    if not root.is_dir():
        raise ValueError(f"附件目录不存在：{root}")

    problem_dir = str(root.resolve())
    attachments = scan_attachments(problem_dir)
    if not attachments:
        print("\n附件目录中没有可读取的文件")
        return problem_dir, []

    print(f"\n发现 {len(attachments)} 个附件：")
    for item in attachments[:10]:
        print(f"  - {item.path}（{item.kind}，{item.size} bytes）")
    if len(attachments) > 10:
        print(f"  ... 共 {len(attachments)} 个")
    return problem_dir, attachments


def main():
    print("=" * 50)
    print("          TeamMate-MCM")
    print("=" * 50)

    problem = read_problem()

    if not problem:
        print("题目不能为空")
        return

    try:

        problem_dir, attachments = load_attachments()
        state = solve(problem, problem_dir, attachments)
        path = save_report(state)

    except Exception as e:
        print(f"\n运行失败:{e}")
        return

    print("\n分析完成")
    print(f"报告保存位置：{path}")
    print(f"项目状态：outputs/projects/{state.run_id}/state.json")

    if os.getenv("TEAMMATE_AUTOPUBLISH") == "1":
        try:
            from scripts.publish_results import publish_latest

            publish_latest()
        except Exception as exc:
            print(f"成果自动上传失败：{exc}")


if __name__ == "__main__":
    main()
