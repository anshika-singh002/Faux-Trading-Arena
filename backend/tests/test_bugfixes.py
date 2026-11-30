"""Regression tests for bugs found in the full test pass."""
import asyncio
import math
import pathlib

import pytest

from app.core.config import settings
from test_api_integration import client, order, quote, signup  # noqa: F401  (client is a fixture)

API = "/api/v1"


async def test_simultaneous_portfolio_reads_do_not_collide_on_the_daily_snapshot(client):
    for i in range(6):
        h = await signup(client, f"snap{i}")
        responses = await asyncio.gather(*[
            client.get(API + path, headers=h)
            for path in ("/portfolio/", "/portfolio/history", "/portfolio/", "/portfolio/history")
        ])
        assert [r.status_code for r in responses] == [200] * 4, [r.text for r in responses if r.status_code != 200]
        history = (await client.get(API + "/portfolio/history", headers=h)).json()
        assert len({p["date"] for p in history}) == len(history)


async def test_snapshot_is_updated_not_duplicated(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.get(API + "/portfolio/", headers=h)
    await client.post(API + "/trading/order", json=order(qty=10), headers=h)
    quote("SBIN", 1100.0)
    await client.get(API + "/portfolio/", headers=h)
    history = (await client.get(API + "/portfolio/history", headers=h)).json()
    assert history[-1]["value"] == pytest.approx(10_000_000 - 10 + 1000, abs=0.01)


async def test_simultaneous_first_demo_logins_all_succeed(client):
    responses = await asyncio.gather(*[client.post(API + "/auth/demo") for _ in range(6)])
    assert [r.status_code for r in responses] == [200] * 6
    assert len({r.json()["user_id"] for r in responses}) == 1


async def test_double_submitted_registration_never_500s(client):
    body = {"email": "twice@example.com", "username": "twice", "display_name": "T", "password": "password123"}
    responses = await asyncio.gather(*[client.post(API + "/auth/register", json=body) for _ in range(4)])
    assert sorted(r.status_code for r in responses) == [201, 400, 400, 400]


@pytest.mark.parametrize("path,body", [
    ("/trading/order", '{"symbol":"TCS","side":"buy","order_type":"market","quantity":NaN}'),
    ("/trading/order", '{"symbol":"TCS","side":"buy","order_type":"limit","quantity":1,"price":Infinity}'),
    ("/backtesting/", '{"strategy_id":"x","symbol":"TCS","start_date":"2025-01-01","end_date":"2025-06-01","starting_capital":NaN}'),
    ("/advisor/recommend", '{"amount":NaN,"risk":"balanced"}'),
    ("/advisor/recommend", '{"amount":Infinity,"risk":"balanced"}'),
    ("/advisor/notify", '{"amount":NaN,"risk":"balanced"}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":"price","operator":"greater_than","value":NaN,"action":"buy"}]}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":"price","operator":"greater_than","value":Infinity,"action":"buy"}]}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":["a"],"operator":"greater_than","value":1,"action":"buy"}]}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":"price","operator":{"a":1},"value":1,"action":"buy"}]}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":"price","operator":"greater_than","value":1,"action":"buy","x":NaN}]}'),
    ("/strategies/", '{"name":"n","rules":[{"indicator":"price","operator":"greater_than","value":1' + "0" * 400 + ',"action":"buy"}]}'),
])
async def test_malformed_numbers_and_types_are_422(client, path, body):
    h = {**await signup(client), "Content-Type": "application/json"}
    r = await client.post(API + path, headers=h, content=body)
    assert r.status_code == 422, (r.status_code, r.text[:200])


async def test_validation_errors_do_not_echo_the_password(client):
    r = await client.post(API + "/auth/register", json={
        "email": "e@example.com", "username": "ab", "display_name": "A", "password": "s3cret!"})
    assert r.status_code == 422 and "s3cret!" not in r.text
    assert {tuple(e["loc"]) for e in r.json()["detail"]} == {("body", "username"), ("body", "password")}


async def test_advisor_notify_creates_a_notification(client, monkeypatch):
    from app.modules.advisor import router as advisor

    monkeypatch.setattr(advisor, "recommend", lambda amount, risk: {
        "allocations": [{"symbol": "TCS", "weight_pct": 12.0}],
        "portfolio": {"expected_return_pct": 10.0, "volatility_pct": 15.0}})
    h = await signup(client)
    r = await client.post(API + "/advisor/notify", headers=h, json={"amount": 100000, "risk": "balanced"})
    assert r.status_code == 201, r.text
    assert "TCS (12%)" in (await client.get(API + "/notifications/", headers=h)).json()[0]["message"]


async def test_marking_someone_elses_notification_is_404(client):
    a, b = await signup(client, "aa"), await signup(client, "bb")
    quote("SBIN", 1000.0)
    await client.post(API + "/trading/order", json=order(qty=1), headers=a)
    note = (await client.get(API + "/notifications/", headers=a)).json()[0]
    assert (await client.post(f"{API}/notifications/{note['id']}/read", headers=b)).status_code == 404
    assert (await client.get(API + "/notifications/", headers=a)).json()[0]["is_read"] is False


async def test_list_limits_must_be_positive(client):
    h = await signup(client)
    for path in ("/orders/?limit=-1", "/orders/transactions?limit=0", "/leaderboard/?limit=-5"):
        assert (await client.get(API + path, headers=h)).status_code == 422


async def test_no_placeholder_ai_output(client):
    h = await signup(client)
    quote("WIPRO", 190.0)
    quote("TCS", 2600.0)
    assert (await client.get(API + "/ai/predict/WIPRO", headers=h)).status_code == 404
    assert (await client.get(API + "/ai/predict/TCS", headers=h)).status_code == 503       # no price history in tests
    await client.post(API + "/trading/order", json=order("TCS", qty=1500), headers=h)
    insight = (await client.get(API + "/ai/portfolio-insight", headers=h)).json()
    assert insight["is_mock"] is False and "TCS at 39.0%" in insight["summary"] and "one stock" in insight["detail"]
    assert "MOCK" not in str(insight)


def test_coach_is_told_there_are_no_stop_orders():
    from app.modules.ai.chat_service import system_instruction

    text = system_instruction()
    assert "no stop-loss or stop orders" in text and "stopped out" in text
    assert "SELL limit fills when the price is AT OR ABOVE" in text
    assert "can therefore NEVER work as a stop-loss" in text and "SELLS IMMEDIATELY" in text
    assert "do NOT mention limit orders at all" in text and "or placing a limit order" not in text


async def test_a_sell_limit_below_the_price_fills_at_once(client):
    """The rule the coach is told: such an order is not a stop-loss."""
    from app.modules.trading import matcher

    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post(API + "/trading/order", json=order(qty=10), headers=h)
    await client.post(API + "/trading/order", json=order(side="sell", qty=10, order_type="limit", price=900.0), headers=h)
    assert await matcher.match_open_orders() == 1


def test_docker_images_exclude_secrets_and_data():
    root = pathlib.Path(__file__).resolve().parents[2]
    backend = (root / "backend/.dockerignore").read_text().split()
    assert {".env", "*.db", "*.db.*", "venv/"} <= set(backend)
    assert {".env", "node_modules/"} <= set((root / "frontend/.dockerignore").read_text().split())
