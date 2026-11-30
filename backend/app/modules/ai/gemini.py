"""
Minimal Gemini client (Interactions API over REST, no SDK).

Conversations are stateless (`store: false`): nothing is kept on Google's side for
chaining, and while a turn is using tools every model step (including `thought`
steps, which carry signatures) is sent back exactly as received.

Docs: https://ai.google.dev/gemini-api/docs/function-calling
"""
import json
import logging
from typing import Any, Awaitable, Callable

import httpx

from app.core.config import settings
from app.modules.ai.llm_errors import LLMError

logger = logging.getLogger(__name__)

API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_REVISION = "2026-05-20"
REQUEST_TIMEOUT_SECONDS = 45
MAX_TOOL_ROUNDS = 5
MAX_OUTPUT_TOKENS = 4096

ToolRunner = Callable[[str, dict], Awaitable[dict]]


class GeminiError(LLMError):
    pass


def user_step(text: str) -> dict:
    return {"type": "user_input", "content": [{"type": "text", "text": text}]}


def model_step(text: str) -> dict:
    return {"type": "model_output", "content": [{"type": "text", "text": text}]}


async def _post(body: dict) -> dict:
    """One API call. (Tests replace this function, so no test ever reaches Google.)"""
    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY,     # header, never the URL, so it cannot end up in logs
        "Content-Type": "application/json",
        "Api-Revision": API_REVISION,
    }
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(API_URL, headers=headers, json=body)
    except httpx.HTTPError as exc:
        raise GeminiError("the AI service could not be reached", str(exc)) from exc

    if response.status_code != 200:
        logger.warning("Gemini returned %s: %s", response.status_code, response.text[:500])
        if response.status_code == 429:
            raise GeminiError("the AI usage limit has been reached for now")
        if response.status_code in (400, 401, 403, 404):
            raise GeminiError("the AI service rejected the request (check GEMINI_API_KEY and GEMINI_MODEL)")
        raise GeminiError("the AI service had a problem")
    try:
        return response.json()
    except ValueError as exc:
        raise GeminiError("the AI service sent an unreadable reply") from exc


def _text_of(steps: list[dict]) -> str:
    parts = [
        block.get("text", "")
        for step in steps if step.get("type") == "model_output"
        for block in (step.get("content") or []) if block.get("type") == "text"
    ]
    return "\n".join(p for p in parts if p).strip()


async def converse(system_instruction: str, steps: list[dict], tools: list[dict], run_tool: ToolRunner) -> tuple[str, list[str]]:
    """
    Continue a conversation until the model answers in text.
    Returns (answer, names of the tools it used).
    """
    history = list(steps)
    used: list[str] = []

    for round_number in range(MAX_TOOL_ROUNDS + 1):
        data = await _post({
            "model": settings.GEMINI_MODEL,
            "store": False,
            "system_instruction": system_instruction,
            "input": history,
            "tools": tools,
            "generation_config": {"max_output_tokens": MAX_OUTPUT_TOKENS},
        })
        status = data.get("status")
        new_steps = data.get("steps") or []
        if status in ("failed", "cancelled"):
            logger.warning("Gemini interaction %s: %s", status, data.get("errors"))
            raise GeminiError("the AI service could not complete the answer")

        calls = [s for s in new_steps if s.get("type") == "function_call"]
        if not calls:
            answer = _text_of(new_steps)
            if not answer:
                raise GeminiError("the AI returned no answer (it may have declined this question)")
            if status in ("incomplete", "requires_continuation"):
                answer += "\n\n_(The answer was cut short.)_"
            return answer, used

        if round_number == MAX_TOOL_ROUNDS:
            break
        history += new_steps                      # verbatim, signatures included
        for call in calls:
            name = call.get("name", "")
            result = await run_tool(name, call.get("arguments") or {})
            used.append(name)
            step: dict[str, Any] = {
                "type": "function_result",
                "name": name,
                "call_id": call.get("id"),
                "result": [{"type": "text", "text": json.dumps(result, default=str, ensure_ascii=False)}],
            }
            if "error" in result:
                step["is_error"] = True
            history.append(step)

    raise GeminiError("the AI needed too many data lookups; try a narrower question")
