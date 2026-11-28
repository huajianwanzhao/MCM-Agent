from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True
    )


class AgentName(str, Enum):
    MODEL = "model"
    DATA = "data"
    CODING = "coding"
    CRITIC = "critic"


class Phase(str, Enum):
    PROBLEM = "problem"
    MODELING = "modeling"
    DATA = "data"
    CODING = "coding"
    REVIEW = "review"
    DONE = "done"


class AgentRunStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Severity(str, Enum):
    BLOCKING = "blocking"
    MAJOR = "major"
    MINOR = "minor"


class ProjectStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    NEED_REVISION = "need_revision"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueStatus(str, Enum):
    OPEN = "open"
    REVISED = "revised"          # 已按要求重写，等待 critic 复核
    RESOLVED = "resolved"
    ACCEPTED_RISK = "accepted_risk"
    DISMISSED = "dismissed"


class IssueCategory(str, Enum):
    ASSUMPTION = "assumption"
    DERIVATION = "derivation"
    DATA = "data"
    CODE = "code"
    SCOPE = "scope"


class AgentInput(ContractModel):
    agent: AgentName
    run_id: str

    problem: str
    team_profile: str = ""

    context: dict[str, Any] = Field(
        default_factory=dict
    )


class AgentResult(BaseModel):
    agent: AgentName

    raw_text: str = ""
    structured: Optional[dict[str, Any]] = None

    status: AgentRunStatus = AgentRunStatus.PENDING

    error: Optional[str] = None

    usage: Optional[dict[str, Any]] = None


class AttachmentInfo(BaseModel):
    name: str
    path: str = Field(
        description="相对题目目录的路径，例如 attachments/data.csv"
    )
    size: int = 0
    kind: str = "other"
    preview: str = ""


class ReviewIssue(ContractModel):
    issue_id: str

    target_agent: AgentName
    target: str = Field(
        description="问题定位，例如model.assumptions[2]"
    )
    category: IssueCategory

    description: str
    evidence: str = ""

    severity: Severity

    suggestion: str

    status: IssueStatus = IssueStatus.OPEN

    round: int = Field(default=1, ge=1)

    resolution: Optional[str] = None

    @model_validator(mode="after")
    def check_resolution(self):
        if self.status in {
                IssueStatus.REVISED,
                IssueStatus.RESOLVED,
                IssueStatus.ACCEPTED_RISK,
                IssueStatus.DISMISSED
        }:
            if not self.resolution:
                raise ValueError("已处理的问题必须填写resolution")
        return self


class ProjectState(BaseModel):
    schema_version: int = 1

    run_id: str = Field(
        default_factory=lambda: uuid4().hex
    )

    problem: str
    team_profile: str = ""

    problem_dir: str = ""
    attachments: list[AttachmentInfo] = Field(default_factory=list)

    phase: Phase = Phase.PROBLEM

    status: ProjectStatus = ProjectStatus.DRAFT

    review_round: int = Field(default=0, ge=0)

    model: Optional[AgentResult] = None

    data: Optional[AgentResult] = None
    coding: Optional[AgentResult] = None
    critic: Optional[AgentResult] = None
    issues: list[ReviewIssue] = Field(default_factory=list)

    def blocking_issues(self) -> list[ReviewIssue]:
        return [
            issue
            for issue in self.issues
            if (
                issue.severity == Severity.BLOCKING
                and issue.status in {IssueStatus.OPEN, IssueStatus.REVISED}
            )
        ]

    def major_issue(self) -> list[ReviewIssue]:
        return [
            issue
            for issue in self.issues
            if (
                issue.severity == Severity.MAJOR
                and issue.status == IssueStatus.OPEN
            )
        ]

    def can_finish(self) -> bool:
        return len(self.blocking_issues()) == 0
