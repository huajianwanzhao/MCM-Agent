from agents.base import BaseAgent, attachments_text, text_of
from pydantic import BaseModel, Field, field_validator
from core.contracts import (
    AgentName,
    ProjectState,
    IssueCategory,
    IssueStatus,
    ReviewIssue,
    Severity,
)
from core.knowledge import load_knowledge

SYSTEM_PROMPT = """
你是 TeamMate-MCM 的独立数学审查员。

你的职责不是支持其他 Agent，
而是寻找它们的错误。

你需要审查：

一、问题抽象
- 是否理解了题目？
- 是否遗漏了子问题？

二、数学假设
- 是否有不合理的假设？
- 假设是否过强？

三、数学推导
- 是否存在逻辑错误？
- 公式是否正确？
- 变量定义是否一致？

四、模型选择
- 是否存在更简单的模型？
- 复杂模型是否真的必要？

五、数据分析
- 参数能否估计？
- 数据是否支持假设？

六、编程方案
- 是否存在数值稳定性问题？
- 是否有边界情况没有考虑？

七、结论
- 结论是否超出模型能够支持的范围？



没有足够证据时，不要断言某个模型错误。
"""


class IssueDraft(BaseModel):
    target_agent: AgentName
    target: str
    category: IssueCategory
    description: str
    evidence: str = ""
    severity: Severity
    suggestion: str

    @field_validator("target_agent", mode="before")
    @classmethod
    def normalize_agent_alias(cls, value):
        # 模型常把 coding 写成 code（受 category=code 影响）
        if isinstance(value, str) and value.strip().lower() == "code":
            return AgentName.CODING.value
        return value

    @field_validator("target_agent")
    @classmethod
    def must_be_revisable(cls, value: AgentName) -> AgentName:
        if value == AgentName.CRITIC:
            raise ValueError("target_agent 只能是 model / data / coding")
        return value


class CriticDraft(BaseModel):
    summary: str = ""
    resolved_issue_ids: list[str] = Field(default_factory=list)
    issues: list[IssueDraft] = Field(default_factory=list)


JSON_RULES = """
只输出一个 JSON 对象，不要 Markdown 代码块，不要任何解释文字。

  {
    "summary": "一句话总评",
    "resolved_issue_ids": ["R1-01"],
    "issues": [
      {
        "target_agent": "model|data|coding",
        "target": "model.assumptions[2]",
        "category": "assumption|derivation|data|code|scope",
        "description": "问题是什么",
        "evidence": "原文依据",
        "severity": "blocking|major|minor",
        "suggestion": "怎么改"
      }
    ]
  }

  没有新问题时输出 {"summary": "...", "resolved_issue_ids": [], "issues": []}。

  resolved_issue_ids：历史问题中你确认已经真正修复的，填它的编号；没有就填 []。
  issues：只放本轮新发现的问题；仍未修复的历史问题不要重复放进来，
  系统会自动把它们退回给对应 Agent 重改。

  注意：target_agent 只能填 model / data / coding，编程 Agent 的值是 coding，不要写成 code。

  严重度口径：
  - blocking：会导致结论错误、无法复现或违反题目要求，必须修改
  - major：明显削弱严谨性，但结论可能仍成立
  - minor：表述、完整性、可读性问题
  """


def _strip_fence(text: str) -> str:
    """兜底：模型偶尔会把 JSON 包在 ```json 里。"""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.endswith("```"):
            text = text[:-3]
    return text.strip()


class CriticAgent(BaseAgent):
    name = AgentName.CRITIC
    system_prompt = (
        SYSTEM_PROMPT
        + "\n\n# 论文审查清单\n\n"
        + load_knowledge("paper_style.md", sections={13})
        + "\n\n# 数据质量审查清单\n\n"
        + load_knowledge("data_sources.md", sections={6})
        + "\n"
        + JSON_RULES
    )
    json_mode = True

    def build_user_prompt(self, state: ProjectState) -> str:
        history = "\n".join(
            f"- {issue.issue_id} [{issue.severity.value}] "
            f"{issue.target}（{issue.status.value}）：{issue.description}"
            for issue in state.issues
        ) or "（无）"
        return f"""
    原始题目：

    {state.problem}

    题目附件：

    {attachments_text(state)}

    数学建模方案：

    {text_of(state.model)}

    数据分析方案：

    {text_of(state.data)}

    编程方案：

    {text_of(state.coding)}

    历史问题（revised 的请复核是否真的修复；open 的请继续追踪；resolved 的已确认，不必再报）：
    {history}

    审查时核对数据使用与附件是否一致。
    请进行独立审查,按JSON 格式输出。
  """

    def parse(self, text: str, state: ProjectState) -> dict:
        draft = CriticDraft.model_validate_json(_strip_fence(text))
        issues = [
            ReviewIssue(
                issue_id=f"R{state.review_round}-{index:02d}",
                round=state.review_round,
                **item.model_dump(),
            )
            for index, item in enumerate(draft.issues, start=1)
        ]
        return {
            "summary": draft.summary,
            "resolved_issue_ids": draft.resolved_issue_ids,
            "issues": [issue.model_dump(mode="json") for issue in issues],
        }
