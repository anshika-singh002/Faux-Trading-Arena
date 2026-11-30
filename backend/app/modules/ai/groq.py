"""
Minimal Groq client (OpenAI-compatible chat completions over REST, no SDK).

Groq's per-minute token limits are small, so each request is kept compact: recent
history within a character budget, shortened tool results and short reasoning.

Docs: https://console.groq.com/docs/tool-use
"""
import asyncio
import json
import logging
from typing import Awaitable, Callable

import httpx

from app.core.config import settings
from app.modules.ai.llm_errors import LLMError

logger = logging.getLogger(__name__)

API_URL = "https://api.groq.com/openai/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 45
MAX_TOOL_ROUNDS = 5
MAX_OUTPUT_TOKENS = 1500
HISTORY_CHAR_BUDGET = 6000        # earlier turns, newest kept first
TOOL_RESULT_CHAR_LIMIT = 5000
MAX_RETRY_WAIT_SECONDS = 10       # wait out a short rate limit once; longer ones fall back

ToolRunner = Callable[[str, dict], Awaitable[dict]]


async def _send(body: dict) -> tuple[int, dict, dict]:
    """One HTTP call: (status, JSON body, headers). Tests replace this, so no test reaches Groq."""
    headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY.strip()}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(API_URL, headers=headers, json=body)
    except httpx.HTTPError as exc:
        raise LLMError("the AI service could not be reached", str(exc)) from exc
    try:
        data = response.json()
    except ValueError:
        data = {}
    return response.status_code, data, dict(response.headers)


async def _post(body: dict) -> dict:
    """A call with one retry for a short rate limit or a malformed tool call from the model."""
    for attempt in (1, 2):
        status, data, headers = await _send(body)
        if status == 200:
            return data
        error = (data.get("error") or {}) if isinstance(data, dict) else {}
        message = str(error.get("message", ""))
        logger.warning("Groq returned %s: %s", status, message[:300])

        if status == 429:
            try:
                wait = float(headers.get("retry-after", ""))
            except ValueError:
                wait = None
            if attempt == 1 and wait is not None and wait <= MAX_RETRY_WAIT_SECONDS:
                await asyncio.sleep(wait)
                continue
            raise LLMError("the AI usage limit has been reached for now; try again in a minute")
        if status == 400 and "tool call" in message.lower():
            if attempt == 1:
                continue                      # the model produced an invalid tool call: ask again
            raise LLMError("the AI could not look up the data for this question")
        if status == 413:
            raise LLMError("this conversation is too long for the AI; clear the chat and try again")
        if status in (400, 401, 403, 404):
            raise LLMError("the AI service rejected the request (check GROQ_API_KEY and GROQ_MODEL)")
        raise LLMError("the AI service had a problem")
    raise LLMError("the AI service had a problem")


def _recent(history: list[dict]) -> list[dict]:
    """The newest turns that fit the budget, starting with a user turn."""
    kept: list[dict] = []
    used = 0
    for message in reversed(history):
        content = message["content"][:1500]
        if used + len(content) > HISTORY_CHAR_BUDGET:
            break
        kept.append({"role": message["role"], "content": content})
        used += len(content)
    kept.reverse()
    while kept and kept[0]["role"] != "user":
        kept.pop(0)
    return kept


def _tool_message(call: dict, result: dict) -> dict:
    text = json.dumps(result, default=str, ensure_ascii=False, separators=(",", ":"))
    if len(text) > TOOL_RESULT_CHAR_LIMIT:
        text = text[:TOOL_RESULT_CHAR_LIMIT] + " …(shortened)"
    return {"role": "tool", "tool_call_id": call.get("id"), "name": (call.get("function") or {}).get("name"), "content": text}


async def converse(
    system_instruction: str,
    history: list[dict],          # earlier {"role": "user"|"assistant", "content": str}
    question: str,
    tools: list[dict],            # coach_tools.TOOLS
    run_tool: ToolRunner,
) -> tuple[str, list[str]]:
    """Continue a conversation until the model answers in text. Returns (answer, tools used)."""
    messages = [{"role": "system", "content": system_instruction}, *_recent(history),
                {"role": "user", "content": question}]
    declared = [
        {"type": "function", "function": {k: t[k] for k in ("name", "description", "parameters")}}
        for t in tools
    ]
    used: list[str] = []

    for round_number in range(MAX_TOOL_ROUNDS + 1):
        body = {
            "model": settings.GROQ_MODEL,
            "messages": messages,
            "tools": declared,
            "tool_choice": "auto",
            "parallel_tool_calls": False,
            "temperature": 0.3,
            "max_completion_tokens": MAX_OUTPUT_TOKENS,
        }
        if settings.GROQ_MODEL.startswith("openai/gpt-oss"):
            body.update(reasoning_effort="low", include_reasoning=False)
        data = await _post(body)
        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("the AI service sent an unreadable reply") from exc

        calls = message.get("tool_calls") or []
        if not calls:
            answer = (message.get("content") or "").strip()
            if not answer:
                raise LLMError("the AI returned no answer (it may have declined this question)")
            if choice.get("finish_reason") == "length":
                answer += "\n\n_(The answer was cut short.)_"
            return answer, used

        if round_number == MAX_TOOL_ROUNDS:
            break
        # only the fields the API accepts back
        messages.append({"role": "assistant", "content": message.get("content") or "", "tool_calls": calls})
        for call in calls:
            function = call.get("function") or {}
            name = function.get("name", "")
            try:
                arguments = json.loads(function.get("arguments") or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError
            except ValueError:
                result = {"error": "The tool arguments were not valid JSON."}
            else:
                result = await run_tool(name, arguments)
            used.append(name)
            messages.append(_tool_message(call, result))

    raise LLMError("the AI needed too many data lookups; try a narrower question")
