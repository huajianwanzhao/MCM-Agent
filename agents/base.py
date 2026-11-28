from llm import LLM, LLMError
from abc import ABC, abstractmethod
from pydantic import ValidationError

from core.contracts import (
    AgentName,
    AgentResult,
    AgentRunStatus,
    ProjectState,
    IssueStatus,
)


def text_of(result: AgentResult | None) -> str:
    """取上一个Agent的正文；还没跑完就返回占位符"""
    return result.raw_text if result else "（还未生成）"


MAX_PARSE_ATTEMPTS = 3


class BaseAgent(ABC):
    name: AgentName
    system_prompt: str
    json_mode: bool = False

    @abstractmethod
    def build_user_prompt(self, state: ProjectState) -> str:
        """子类唯一必须实现的方法：把state拼成user prompt。"""

    def parse(self, text: str, state: ProjectState) -> dict | None:
        """结构化输出的解析钩子，普通agent不覆盖"""
        return None

    def feedback(self, state: ProjectState) -> str:
        """上一轮针对本agent的未解决问题。"""
        issues = [
            issue
            for issue in state.issues
            if issue.target_agent == self.name
            and issue.status in {IssueStatus.OPEN, IssueStatus.REVISED}
        ]
        if not issues:
            return "(无)"
        return "\n".join(
            f"-[{issue.severity.value}] {issue.target}:{issue.description}\n"
            f"修改建议:{issue.suggestion}"
            for issue in issues
        )

    def run(self, state: ProjectState, llm: LLM) -> AgentResult:
        user_prompt = self.build_user_prompt(state)
        last_error: ValidationError | None = None

        for attempt in range(1, MAX_PARSE_ATTEMPTS + 1):
            try:
                resp = llm.generate(
                    self.system_prompt,
                    user_prompt,
                    json_mode=self.json_mode,
                )
            except LLMError as exc:
                return AgentResult(
                    agent=self.name,
                    status=AgentRunStatus.FAILED,
                    error=str(exc),
                )

            try:
                structured = self.parse(resp.text, state)
            except ValidationError as exc:
                last_error = exc
                if attempt == MAX_PARSE_ATTEMPTS:
                    break
                user_prompt = (
                    f"{self.build_user_prompt(state)}\n\n"
                    f"上一次输出未通过结构校验，错误如下：\n{exc}\n"
                    "请修正上述字段后，重新只输出合法 JSON。"
                )
                continue

            return AgentResult(
                agent=self.name,
                raw_text=resp.text,
                structured=structured,
                status=AgentRunStatus.SUCCEEDED,
                usage=resp.usage,
            )

        return AgentResult(
            agent=self.name,
            status=AgentRunStatus.FAILED,
            error=(
                f"结构化输出校验失败（已重试 {MAX_PARSE_ATTEMPTS - 1} 次）："
                f"{last_error}"
            ),
        )
