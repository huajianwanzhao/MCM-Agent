from openai import OpenAI, APIError, APITimeoutError, RateLimitError

from dataclasses import dataclass

from config import Settings, get_settings


class LLMError(RuntimeError):
    """可安全写入Agent的调用失败"""


class LLMTruncatedError(LLMError):
    pass


@dataclass(frozen=True)
class LLMResponse:
    text: str
    usage: dict | None
    model: str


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
        extra = {"response_format": {
            "type": "json_object"}} if json_mode else {}

        try:

            resp = self.client.chat.completions.create(
                model=self.model,

                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],

                extra_body={"thinking": {"type": self.thinking}},
                max_tokens=self.max_tokens,
                **extra,
            )

        except RateLimitError as exc:
            raise LLMError(f"触发限流{exc}") from exc
        except APITimeoutError as exc:
            raise LLMError("请求超时") from exc
        except APIError as exc:
            raise LLMError(f"API错误：{exc}") from exc

        choice = resp.choices[0]
        text = (choice.message.content or "").strip()
        if choice.finish_reason == "length":
            raise LLMTruncatedError(
                f"输出被截断（max_tokens={self.max_tokens})，请调大或拆分任务"
            )

        if not text:
            raise LLMError(f"空回复，finish_reason={choice.finish_reason}")
        usage = resp.usage.model_dump() if resp.usage else None
        return LLMResponse(text=text, usage=usage, model=resp.model)
