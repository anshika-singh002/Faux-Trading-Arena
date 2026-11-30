"""The coach with Groq. The HTTP call is always faked: no test reaches Groq."""
import json

import pytest

from app.core.config import settings
from app.modules.ai import chat_service, gemini, groq
from test_api_integration import client, order, quote, signup  # noqa: F401  (client is a fixture)

CHAT = "/api/v1/ai/chat"


def ok(content=None, tool_calls=None, finish="stop"):
    message = {"role": "assistant", "content": content, "reasoning": "private thoughts"}
    if tool_calls:
        message["tool_calls"] = tool_calls
    return 200, {"choices": [{"index": 0, "message": message, "finish_reason": "tool_calls" if tool_calls else finish}]}, {}


def call(name, arguments="{}", call_id="call_1"):
    return [{"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}]


def error(status, message="nope", headers=None):
    return status, {"error": {"message": message, "type": "invalid_request_error"}}, headers or {}


@pytest.fixture
def model(monkeypatch):
    class Fake:
        def __init__(self):
            self.replies, self.requests = [], []

    fake = Fake()

    async def send(body):
        fake.requests.append(json.loads(json.dumps(body)))
        return fake.replies.pop(0)

    async def not_gemini(body):
        raise AssertionError("Gemini must not be called when a Groq key is set")

    async def no_headlines(*args, **kwargs):
        return []

    chat_service._calls.clear()
    monkeypatch.setattr(settings, "COACH_RATE_LIMIT_PER_MINUTE", 100)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_not_real")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "also-set")
    monkeypatch.setattr(groq, "_send", send)
    monkeypatch.setattr(gemini, "_post", not_gemini)
    monkeypatch.setattr("app.modules.ai.router._live_headlines", no_headlines)
    return fake


async def test_status_names_groq_when_its_key_is_set(client, model):
    h = await signup(client)
    status = (await client.get(CHAT + "/status", headers=h)).json()
    assert status == {"ai_enabled": True, "provider": "Groq", "model": settings.GROQ_MODEL, "history_saved": True}


async def test_tool_loop_uses_the_openai_message_format(client, model):
    h = await signup(client, "groqer")
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    model.replies = [ok(tool_calls=call("get_my_portfolio")), ok("You hold 10 SBIN.")]

    r = (await client.post(CHAT, headers=h, json={"message": "How am I doing?"})).json()
    assert r == {"content": "You hold 10 SBIN.", "context_used": ["my portfolio"], "is_mock": False, "ai": True}

    first, second = model.requests
    assert first["model"] == settings.GROQ_MODEL and first["parallel_tool_calls"] is False
    assert first["reasoning_effort"] == "low" and first["include_reasoning"] is False
    assert [m["role"] for m in first["messages"]] == ["system", "user"]
    assert first["tools"][0]["type"] == "function" and set(first["tools"][0]["function"]) == {"name", "description", "parameters"}
    assistant, result = second["messages"][-2:]
    assert assistant["role"] == "assistant" and "reasoning" not in assistant and assistant["tool_calls"][0]["id"] == "call_1"
    assert result["role"] == "tool" and result["tool_call_id"] == "call_1"
    assert json.loads(result["content"])["holdings"][0]["symbol"] == "SBIN"
    sent = json.dumps(model.requests)
    assert "@example.com" not in sent and "groqer" not in sent.lower() and "gsk_" not in sent


async def test_history_is_sent_and_kept_within_budget(client, model):
    h = await signup(client)
    model.replies = [ok("a" * 5000), ok("b" * 5000), ok("c" * 5000), ok("d" * 5000), ok("e" * 5000), ok("done")]
    for i in range(6):
        await client.post(CHAT, headers=h, json={"message": f"question {i}"})
    sent = model.requests[-1]["messages"]
    earlier = sent[1:-1]
    assert earlier and earlier[0]["role"] == "user" and sent[-1]["content"] == "question 5"
    assert sum(len(m["content"]) for m in earlier) <= groq.HISTORY_CHAR_BUDGET
    assert earlier[-2]["content"] == "question 4"                      # newest turns are the ones kept


async def test_short_rate_limit_is_retried_once(client, model):
    h = await signup(client)
    model.replies = [error(429, headers={"retry-after": "0"}), ok("after retry")]
    r = (await client.post(CHAT, headers=h, json={"message": "hi"})).json()
    assert r["ai"] is True and r["content"] == "after retry" and len(model.requests) == 2


async def test_long_rate_limit_falls_back_without_waiting(client, model):
    h = await signup(client)
    model.replies = [error(429, headers={"retry-after": "600"})]
    r = (await client.post(CHAT, headers=h, json={"message": "explain RSI"})).json()
    assert r["ai"] is False and "usage limit" in r["content"] and "RSI" in r["content"] and len(model.requests) == 1


async def test_bad_key_gives_a_clear_message(client, model):
    h = await signup(client)
    model.replies = [error(401, "Invalid API Key")]
    r = (await client.post(CHAT, headers=h, json={"message": "explain RSI"})).json()
    assert r["ai"] is False and "GROQ_API_KEY" in r["content"]


async def test_invalid_tool_call_from_the_model_is_retried(client, model):
    h = await signup(client)
    model.replies = [error(400, "Invalid tool call generated"), ok("recovered")]
    r = (await client.post(CHAT, headers=h, json={"message": "hi"})).json()
    assert r["content"] == "recovered"


async def test_bad_arguments_and_unknown_tools_become_error_results(client, model):
    h = await signup(client)
    model.replies = [
        ok(tool_calls=call("get_stock", "{not json", "c1")),
        ok(tool_calls=call("place_order", '{"symbol": "TCS"}', "c2")),
        ok("I cannot trade for you."),
    ]
    r = (await client.post(CHAT, headers=h, json={"message": "buy TCS"})).json()
    assert r["ai"] is True
    results = [m for m in model.requests[-1]["messages"] if m["role"] == "tool"]
    assert all("error" in json.loads(m["content"]) for m in results) and len(results) == 2
    assert (await client.get("/api/v1/orders/", headers=h)).json() == []


async def test_cut_off_answers_are_marked(client, model):
    h = await signup(client)
    model.replies = [ok("half an answ", finish="length")]
    r = (await client.post(CHAT, headers=h, json={"message": "hi"})).json()
    assert "cut short" in r["content"]
