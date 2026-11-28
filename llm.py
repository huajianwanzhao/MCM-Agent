from openai import OpenAI, APIError, APITimeoutError, RateLimitError

from dataclasses import dataclass

from config import Settings, get_settings


class LLMError(RuntimeError):
    """可安全写入Agent的调用失败"""


class LLMTruncatedError(LLMError):
    pass


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class LLMResponse:
    text: str
    usage: dict | None
    model: str
    tool_calls: tuple[ToolCall, ...] = ()
    message: dict | None = None


class LLM:
    def __init__(self, settings: Settings | None = None):

        s = settings or get_settings()
        self.thinking = s.thinking
        self.model = s.model
        self.max_tokens = s.max_tokens
        self.client = OpenAI(
            api_key=s.api_key,
            base_url=s.base_url,
            timeout=s.timeout,
            max_retries=s.max_retries,
        )

    def generate(
            self,
            system_prompt: str,
            user_prompt: str,
            *,
            json_mode: bool = False,
    ) -> LLMResponse:
        return self.chat(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            json_mode=json_mode,
        )

    def chat(
            self,
            messages: list[dict],
            *,
            tools: list[dict] | None = None,
            json_mode: bool = False,
    ) -> LLMResponse:
        extra = {"response_format": {
            "type": "json_object"}} if json_mode else {}

        kwargs = {
            "model": self.model,
            "messages": messages,
            "extra_body": {"thinking": {"type": self.thinking}},
            "max_tokens": self.max_tokens,
            **extra,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            resp = self.client.chat.completions.create(**kwargs)
        except RateLimitError as exc:
            raise LLMError(f"触发限流{exc}") from exc
        except APITimeoutError as exc:
            raise LLMError("请求超时") from exc
        except APIError as exc:
            raise LLMError(f"API错误：{exc}") from exc

        choice = resp.choices[0]
        msg = choice.message
        text = (msg.content or "").strip()

        if choice.finish_reason == "length":
            raise LLMTruncatedError(
                f"输出被截断（max_tokens={self.max_tokens})，请调大或拆分任务"
            )

        calls = tuple(
            ToolCall(
                id=call.id,
                name=call.function.name,
                arguments=call.function.arguments or "{}",
            )
            for call in (msg.tool_calls or [])
        )

        if not text and not calls:
            raise LLMError(f"空回复，finish_reason={choice.finish_reason}")

        message = {"role": "assistant", "content": msg.content or ""}
        if calls:
            message["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.name,
                        "arguments": call.arguments,
                    },
                }
                for call in calls
            ]

        usage = resp.usage.model_dump() if resp.usage else None
        return LLMResponse(
            text=text,
            usage=usage,
            model=resp.model,
            tool_calls=calls,
            message=message,
        )
