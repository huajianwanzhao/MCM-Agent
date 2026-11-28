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
from core.attachments import manifest_text
from tools.base import ToolRegistry


def text_of(result: AgentResult | None) -> str:
    """取上一个Agent的正文；还没跑完就返回占位符"""
    return result.raw_text if result else "（还未生成）"


def attachments_text(state: ProjectState) -> str:
    """把题目附件清单和预览拼成 prompt 片段。"""
    return manifest_text(state.problem_dir, state.attachments)


MAX_PARSE_ATTEMPTS = 3
MAX_TOOL_STEPS = 6


class BaseAgent(ABC):
    name: AgentName
    system_prompt: str
    json_mode: bool = False
    tools: ToolRegistry | None = None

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
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": self.build_user_prompt(state)},
        ]
        tool_steps = 0
        parse_attempts = 0
        last_error: ValidationError | None = None

        while True:
            try:
                resp = llm.chat(
                    messages,
                    tools=self.tools.schemas() if self.tools else None,
                    json_mode=self.json_mode,
                )
            except LLMError as exc:
                return AgentResult(
                    agent=self.name,
                    status=AgentRunStatus.FAILED,
                    error=str(exc),
                )

            if resp.tool_calls:
                if self.tools is None:
                    return AgentResult(
                        agent=self.name,
                        status=AgentRunStatus.FAILED,
                        error="模型请求了未注册的工具",
                    )
                if tool_steps >= MAX_TOOL_STEPS:
                    return AgentResult(
                        agent=self.name,
                        status=AgentRunStatus.FAILED,
                        error=f"工具调用超过 {MAX_TOOL_STEPS} 步，已中止",
                    )

                messages.append(
                    resp.message or {"role": "assistant", "content": resp.text}
                )
                for call in resp.tool_calls:
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": self.tools.execute(
                            call.name, call.arguments
                        ),
                    })
                tool_steps += 1
                continue

            try:
                structured = self.parse(resp.text, state)
            except ValidationError as exc:
                last_error = exc
                parse_attempts += 1
                if parse_attempts >= MAX_PARSE_ATTEMPTS:
                    break
                messages.append({"role": "assistant", "content": resp.text})
                messages.append({
                    "role": "user",
                    "content": (
                        f"上一次输出未通过结构校验，错误如下：\n{exc}\n"
                        "请修正上述字段后，重新只输出合法 JSON。"
                    ),
                })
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
