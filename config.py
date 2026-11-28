import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")          # 只加载，不校验


@dataclass(frozen=True)
class Settings:
    api_key: str
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    max_tokens: int = 8192
    timeout: float = 120.0
    max_retries: int = 4
    thinking: str = "disabled"  # "disabled"|"enabled"


@lru_cache
def get_settings() -> Settings:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError(
            "未配置 DEEPSEEK_API_KEY，请复制 .env.example 为 .env 并填写"
        )
    return Settings(
        api_key=api_key,
        base_url=os.getenv("DEEPSEEK_BASE_URL",
                           "https://api.deepseek.com"),
        model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        max_tokens=int(os.getenv("DEEPSEEK_MAX_TOKENS", "8192")),
        timeout=float(os.getenv("DEEPSEEK_TIMEOUT", "120")),
        max_retries=int(os.getenv("DEEPSEEK_MAX_RETRIES", "4")),
        thinking=os.getenv("DEEPSEEK_THINKING", "disabled"),
    )
