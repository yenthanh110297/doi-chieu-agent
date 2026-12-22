"""Kết nối mô hình ngôn ngữ (Claude qua Anthropic API).

Muốn đổi sang nhà cung cấp khác (OpenAI, Gemini...) thì chỉ cần viết lại file này
sao cho `goi_llm` trả về đối tượng có cùng dạng `content` / `stop_reason`.
"""
from __future__ import annotations

import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv là tùy chọn
    pass

MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
_client = None


def co_llm() -> bool:
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def lay_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.Anthropic()
    return _client


def dat_client(client) -> None:
    """Cho phép thay client (dùng khi test với LLM giả)."""
    global _client
    _client = client


def goi_llm(*, system: str, messages: list, tools: list | None = None,
            tool_choice: dict | None = None, max_tokens: int = 4096):
    kwargs = dict(model=MODEL, max_tokens=max_tokens, system=system, messages=messages)
    if os.getenv("LLM_TEMPERATURE"):  # một số model mới không nhận tham số này, nên để tùy chọn
        kwargs["temperature"] = float(os.environ["LLM_TEMPERATURE"])
    if tools:
        kwargs["tools"] = tools
    if tool_choice:
        kwargs["tool_choice"] = tool_choice
    return lay_client().messages.create(**kwargs)


def lay_text(resp) -> str:
    return "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
