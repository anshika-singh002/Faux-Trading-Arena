"""Shared by the language-model clients (gemini.py, groq.py)."""


class LLMError(Exception):
    """`reason` is a short, user-safe explanation; `detail` is for logs only."""

    def __init__(self, reason: str, detail: str = ""):
        super().__init__(detail or reason)
        self.reason = reason
