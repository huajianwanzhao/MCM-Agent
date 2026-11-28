from pathlib import Path

from agents.base import BaseAgent
from agents.coding_agent import CodingAgent
from agents.model_agent import ModelAgent
from agents.data_agent import DataAgent
from agents.critic_agent import CriticAgent
from core.contracts import (
    AgentName,
    AgentRunStatus,
    AttachmentInfo,
    IssueStatus,
    Phase,
    ProjectState,
    ProjectStatus,
    ReviewIssue,

)
from core.project_state import (
    create_project,
    save_state,
    update_project_status,
)
from llm import LLM

MAX_REVIEW_ROUNDS = 3

PHASE_OF = {
    AgentName.MODEL: Phase.MODELING,
    AgentName.DATA: Phase.DATA,
    AgentName.CODING: Phase.CODING,
    AgentName.CRITIC: Phase.REVIEW,
}

INVALIDATES = {
    # 被点名的 Agent 自己也要重跑，否则返工是空操作
    AgentName.MODEL: ("model", "data", "coding", "critic"),
    AgentName.DATA: ("data", "critic"),
    AgentName.CODING: ("coding", "critic"),
}

RUN_ORDER = [AgentName.MODEL, AgentName.DATA, AgentName.CODING]


def load_team_profile() -> str:
    path = Path(__file__).resolve().parent.parent / \
        "knowledge" / "team_profile.md"
    return path.read_text(encoding="utf-8")


def solve(
    problem: str,
    problem_dir: str = "",
    attachments: list[AttachmentInfo] | None = None,
) -> ProjectState:
    state = create_project(
        problem,
        load_team_profile(),
        problem_dir,
        attachments,
    )
    state.status = ProjectStatus.RUNNING
    save_state(state)

    llm = LLM()
    agents: dict[AgentName, BaseAgent] = {
        AgentName.MODEL: ModelAgent(),
        AgentName.DATA: DataAgent(),
        AgentName.CODING: CodingAgent(),
    }

    _run_pending(state, agents, llm)

    critic = CriticAgent()
    reviewed_clean = False

    while state.review_round < MAX_REVIEW_ROUNDS:
        state.review_round += 1
        print(f"\n[审查 {state.review_round}/{MAX_REVIEW_ROUNDS}] critic正在审查...")

        result = critic.run(state, llm)
        state.critic = result
        save_state(state)

        if result.status != AgentRunStatus.SUCCEEDED:
            state.status = ProjectStatus.FAILED
            save_state(state)
            raise RuntimeError(f"critic 阶段失败：{result.error}")

        new_issues = [
            ReviewIssue.model_validate(item)
            for item in (result.structured or {}).get("issues", [])
        ]
        state.issues.extend(new_issues)
        _apply_critic_verdict(state, result.structured or {})
        save_state(state)

        blocking = state.blocking_issues()
        if not blocking:
            reviewed_clean = True
            break

        print(f"  {len(blocking)} 个 blocking 问题，开始返工")
        _apply_revision(state, blocking, agents, llm)

    if reviewed_clean and state.can_finish():
        update_project_status(state, ProjectStatus.COMPLETED, Phase.DONE)
    else:
        state.status = ProjectStatus.NEED_REVISION

    save_state(state)
    return state


def _run_pending(

    state: ProjectState,
    agents: dict[AgentName, BaseAgent],
    llm: LLM,
) -> None:
    """按依赖顺序重跑所有空槽位的 agent。"""
    for name in RUN_ORDER:
        if getattr(state, name.value) is not None:
            continue
        print(f"  运行 {name.value} ...")
        result = agents[name].run(state, llm)
        setattr(state, name.value, result)
        state.phase = PHASE_OF[name]
        save_state(state)

        if result.status != AgentRunStatus.SUCCEEDED:
            state.status = ProjectStatus.FAILED
            save_state(state)
            raise RuntimeError(f"{name.value} 阶段失败：{result.error}")


def _apply_critic_verdict(
    state: ProjectState,
    structured: dict,
) -> None:
    """把 critic 的复核结论落到历史问题上。

    REVISED 的问题被点名则复核通过；没被点名则退回 OPEN，等待下一轮返工。
    """
    resolved_ids = set(structured.get("resolved_issue_ids") or [])

    for issue in state.issues:
        if issue.status != IssueStatus.REVISED:
            continue
        if issue.issue_id in resolved_ids:
            issue.resolution = f"第 {state.review_round} 轮 critic 复核通过"
            issue.status = IssueStatus.RESOLVED
        else:
            issue.status = IssueStatus.OPEN
            issue.resolution = None

    known_ids = {issue.issue_id for issue in state.issues}
    unknown = resolved_ids - known_ids
    if unknown:
        print(f"  critic 引用了不存在的问题编号，已忽略：{sorted(unknown)}")


def _apply_revision(
    state: ProjectState,
    blocking: list[ReviewIssue],
    agents: dict[AgentName, BaseAgent],
    llm: LLM,
) -> None:
    """标记问题、失效下游、按依赖重跑。"""
    touched = {issue.target_agent for issue in blocking}

    for name in touched:
        for slot in INVALIDATES[name]:
            setattr(state, slot, None)

    for issue in blocking:
        # ReviewIssue 开了 validate_assignment，必须先写 resolution 再改 status
        issue.resolution = f"第 {state.review_round} 轮已按要求重写，待复核"
        issue.status = IssueStatus.REVISED

    save_state(state)
    _run_pending(state, agents, llm)
