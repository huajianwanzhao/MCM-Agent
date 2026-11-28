import json
from pathlib import Path
from typing import Optional

from core.contracts import (
    AttachmentInfo,
    ProjectStatus,
    ProjectState,
    Phase,
)

PROJECT_DIR = Path("outputs/projects")


def get_project_dir(run_id: str) -> Path:
    """获取项目目录"""

    return PROJECT_DIR/run_id


def get_state_path(run_id: str) -> Path:
    """获取项目状态文件路径"""
    return get_project_dir(run_id)/"state.json"


def create_project(
    problem: str,
    team_profile: str = "",
    problem_dir: str = "",
    attachments: list[AttachmentInfo] | None = None,
) -> ProjectState:
    """创建一个新的数学建模项目
    run_id由ProjectState自动生成"""

    state = ProjectState(
        problem=problem,
        team_profile=team_profile,
        problem_dir=problem_dir,
        attachments=attachments or [],
        phase=Phase.PROBLEM,
        status=ProjectStatus.DRAFT,
        review_round=0
    )
    return state


def save_state(state: ProjectState) -> Path:
    """保存项目状态
    使用临时文件 + replace
    """

    project_dir = get_project_dir(state.run_id)

    project_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    state_path = get_state_path(state.run_id)
    temp_path = state_path.with_suffix(".tmp")
    json_data = state.model_dump_json(
        indent=2,
        ensure_ascii=False
    )
    temp_path.write_text(
        json_data,
        encoding="utf-8")

    temp_path.replace(state_path)
    return state_path


def load_state(run_id: str) -> ProjectState:
    """从json文件恢复项目状态
    重新经过pydantic检验"""

    state_path = get_state_path(run_id)
    if not state_path.exists():
        raise FileNotFoundError(f"项目不存在:{state_path}")
    json_data = state_path.read_text(encoding="utf-8")
    state = ProjectState.model_validate_json(json_data)

    if state.run_id != run_id:
        raise ValueError("项目ID与状态文件内容不一致")

    return state


def delete_project(run_id: str) -> None:
    """删除状态目录 这是不可逆操作"""

    project_dir = get_project_dir(run_id)
    if not project_dir.exists():
        raise FileNotFoundError(f"项目不存在:{project_dir}")
    state_path = project_dir/"state.json"
    if state_path.exists():
        state_path.unlink()
    project_dir.rmdir()


def update_project_status(
        state: ProjectState,
        status: ProjectStatus,
        phase: Optional[Phase] = None,
) -> ProjectStatus:
    """更新项目状态"""
    if (
            status == ProjectStatus.COMPLETED and not state.can_finish()
    ):
        raise ValueError("项目存在任未解决的问题")
    state.status = status
    if phase is not None:
        state.phase = phase

    return state
