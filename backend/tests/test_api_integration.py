"""
End-to-end API tests against a throw-away SQLite database.

The real dev database is never touched: get_db is overridden and the matcher's
session factory is patched. Live market data is faked by seeding the quote cache.
"""
import asyncio
import time

import numpy as np
import pandas as pd
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.modules.market_data import live
from app.modules.trading import matcher


@pytest_asyncio.fixture
async def client(tmp_path, monkeypatch):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    async with engine.begin() as conn:
        from app.models import (  # noqa: F401
            user, asset, order, position, transaction, strategy, backtest,
            ai_model, notification, audit_log, snapshot,
        )
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(matcher, "AsyncSessionLocal", session_factory)
    monkeypatch.setattr(settings, "LIVE_MARKET_DATA", True)
    monkeypatch.setattr(settings, "INITIAL_VIRTUAL_BALANCE", 10_000_000.0)
    monkeypatch.setattr(settings, "SLIPPAGE_PERCENT", 0.0)          # tests that need slippage set it themselves
    monkeypatch.setattr(live, "_quotes", {})
    monkeypatch.setattr(live, "_quotes_at", 0.0)
    monkeypatch.setattr(live, "_daily", {})

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

    app.dependency_overrides.clear()
    await engine.dispose()


def quote(symbol, price, prev=None):
    live._quotes[symbol] = {"price": price, "previous_close": prev or price}
    live._quotes_at = time.time()


_counter = 0


async def signup(client, name="alice"):
    """Register a user and return auth headers."""
    global _counter
    _counter += 1
    r = await client.post("/api/v1/auth/register", json={
        "email": f"{name}{_counter}@example.com", "username": f"{name}{_counter}",
        "display_name": name.title(), "password": "correct-horse-battery",
    })
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def order(symbol="SBIN", side="buy", qty=10, order_type="market", price=None):
    return {"symbol": symbol, "side": side, "order_type": order_type, "quantity": qty, "price": price}


# ── 1. starting balance bug ──────────────────────────────────────────────────

async def test_new_account_shows_zero_return(client):
    h = await signup(client)
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["total_value"] == pytest.approx(10_000_000.0)
    assert p["total_return"] == pytest.approx(0.0)
    assert p["total_return_percent"] == pytest.approx(0.0)


async def test_login_token_fetches_portfolio_through_frontend_path(client):
    credentials = {
        "email": "login-portfolio@example.com",
        "username": "login_portfolio",
        "display_name": "Login Portfolio",
        "password": "correct-horse-battery",
    }
    registered = await client.post("/api/v1/auth/register", json=credentials)
    assert registered.status_code == 201, registered.text
    login = await client.post("/api/v1/auth/login", json={
        "email": credentials["email"],
        "password": credentials["password"],
    })
    assert login.status_code == 200, login.text

    response = await client.get(
        "/api/v1/portfolio",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["positions"] == []
    assert response.json()["cash"] == pytest.approx(10_000_000.0)


async def test_portfolio_paths_are_authenticated_and_scoped_to_user(client):
    assert (await client.get("/api/v1/portfolio")).status_code == 403
    assert (await client.get(
        "/api/v1/portfolio",
        headers={"Authorization": "Bearer invalid.token.value"},
    )).status_code == 401

    alice, bob = await signup(client, "portfolio_alice"), await signup(client, "portfolio_bob")
    quote("TCS", 2000.0)
    placed = await client.post("/api/v1/trading/order", json=order("TCS", qty=5), headers=alice)
    assert placed.status_code == 201, placed.text

    for path in ("/api/v1/portfolio", "/api/v1/portfolio/"):
        alice_response = await client.get(path, headers=alice)
        bob_response = await client.get(path, headers=bob)
        assert alice_response.status_code == 200, alice_response.text
        assert bob_response.status_code == 200, bob_response.text
        assert alice_response.json()["positions"][0]["symbol"] == "TCS"
        assert alice_response.json()["positions"][0]["quantity"] == pytest.approx(5)
        assert bob_response.json()["positions"] == []


# ── 2. live prices drive P&L ────────────────────────────────────────────────

async def test_portfolio_value_follows_live_price(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    r = await client.post("/api/v1/trading/order", json=order(qty=100), headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["avg_fill_price"] == pytest.approx(1000.0)

    quote("SBIN", 1100.0)   # price rises 10%
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    pos = p["positions"][0]
    assert pos["current_price"] == pytest.approx(1100.0)
    fee = 100.0 * 1000.0 * settings.TRADING_FEE_PERCENT
    assert pos["unrealized_pnl"] == pytest.approx(10_000.0 - fee)      # cost basis includes the buy fee
    assert p["total_return"] == pytest.approx(10_000.0 - 100.0 * 1000.0 * settings.TRADING_FEE_PERCENT)


# ── 3. notifications ─────────────────────────────────────────────────────────

async def test_filled_order_creates_notification_and_mark_read(client):
    h = await signup(client)
    quote("TCS", 2000.0)
    await client.post("/api/v1/trading/order", json=order("TCS", qty=5), headers=h)

    notes = (await client.get("/api/v1/notifications/", headers=h)).json()
    assert len(notes) == 1
    assert notes[0]["title"] == "Order Filled" and "TCS BUY 5" in notes[0]["message"]
    assert notes[0]["is_read"] is False and notes[0]["related_symbol"] == "TCS"

    await client.post(f"/api/v1/notifications/{notes[0]['id']}/read", headers=h)
    notes = (await client.get("/api/v1/notifications/", headers=h)).json()
    assert notes[0]["is_read"] is True


async def test_notifications_are_private_per_user(client):
    a, b = await signup(client, "ann"), await signup(client, "bob")
    quote("ITC", 264.0)
    await client.post("/api/v1/trading/order", json=order("ITC", qty=10), headers=a)
    assert len(await_json(await client.get("/api/v1/notifications/", headers=a))) == 1
    assert await_json(await client.get("/api/v1/notifications/", headers=b)) == []


def await_json(resp):
    return resp.json()


# ── race conditions ──────────────────────────────────────────────────────────

async def test_simultaneous_orders_cannot_overdraw_balance(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    # Each order costs ~60% of the 1 crore balance; only one can possibly succeed.
    qty = 6_000
    results = await asyncio.gather(*[
        client.post("/api/v1/trading/order", json=order(qty=qty), headers=h) for _ in range(5)
    ])
    codes = sorted(r.status_code for r in results)
    assert codes.count(201) == 1 and codes.count(400) == 4

    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["cash"] >= 0
    assert p["positions"][0]["quantity"] == qty


async def test_insufficient_balance_message_uses_rupees(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    r = await client.post("/api/v1/trading/order", json=order(qty=100_000), headers=h)
    assert r.status_code == 400
    assert "₹" in r.json()["detail"] and "$" not in r.json()["detail"]


# ── limit orders ─────────────────────────────────────────────────────────────

async def test_limit_buy_fills_only_when_price_reaches_limit(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    r = await client.post("/api/v1/trading/order", json=order(qty=10, order_type="limit", price=950.0), headers=h)
    assert r.status_code == 201 and r.json()["status"] == "open"

    assert await matcher.match_open_orders() == 0          # 1000 > 950: not yet
    quote("SBIN", 940.0)
    assert await matcher.match_open_orders() == 1          # 940 <= 950: fills

    orders = (await client.get("/api/v1/orders/", headers=h)).json()
    assert orders[0]["status"] == "filled" and orders[0]["avg_fill_price"] == pytest.approx(940.0)
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["positions"][0]["quantity"] == 10
    titles = [n["title"] for n in (await client.get("/api/v1/notifications/", headers=h)).json()]
    assert "Limit Order Filled" in titles


async def test_limit_sell_fills_when_price_rises(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=10, order_type="limit", price=1050.0), headers=h)

    quote("SBIN", 1040.0)
    assert await matcher.match_open_orders() == 0
    quote("SBIN", 1060.0)
    assert await matcher.match_open_orders() == 1
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["positions"] == []


async def test_limit_order_never_fills_on_simulated_prices(client):
    h = await signup(client)
    await client.post("/api/v1/trading/order", json=order(qty=1, order_type="limit", price=999_999.0), headers=h)
    live._quotes_at = 0.0     # no live data
    assert await matcher.match_open_orders() == 0


async def test_open_limit_orders_reserve_cash(client):
    """Two limit buys that each need ~60% of the cash cannot both be accepted."""
    h = await signup(client)
    quote("SBIN", 1000.0)
    first = await client.post("/api/v1/trading/order", json=order(qty=6_000, order_type="limit", price=950.0), headers=h)
    assert first.status_code == 201
    second = await client.post("/api/v1/trading/order", json=order(qty=6_000, order_type="limit", price=950.0), headers=h)
    assert second.status_code == 400 and "Insufficient virtual balance" in second.text
    # the reserved cash cannot be spent by a market order either
    market = await client.post("/api/v1/trading/order", json=order(qty=5_000), headers=h)
    assert market.status_code == 400
    quote("SBIN", 900.0)
    await matcher.match_open_orders()
    statuses = [o["status"] for o in (await client.get("/api/v1/orders/", headers=h)).json()]
    assert statuses == ["filled"]


async def test_open_limit_sells_reserve_shares(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    ok = await client.post("/api/v1/trading/order", json=order(side="sell", qty=6, order_type="limit", price=1500.0), headers=h)
    assert ok.status_code == 201
    again = await client.post("/api/v1/trading/order", json=order(side="sell", qty=6, order_type="limit", price=1500.0), headers=h)
    assert again.status_code == 400 and "Insufficient shares" in again.text
    market = await client.post("/api/v1/trading/order", json=order(side="sell", qty=5), headers=h)
    assert market.status_code == 400          # only 4 shares are free


async def test_invalid_orders_are_rejected_cleanly(client):
    h = await signup(client)
    quote("SBIN", 1000.0)

    async def post(**kw):
        return (await client.post("/api/v1/trading/order", json=order(**kw), headers=h)).status_code

    assert await post(order_type="stop") == 422            # used to be a 500
    assert await post(order_type="limit", price=-5) == 422
    assert await post(order_type="limit", price=0) == 422
    assert await post(order_type="limit") in (400, 422)    # limit order without a price
    assert await post(qty=0) == 422
    assert await post(qty=-1) == 422
    assert await post(qty=1e-12) == 400                    # below the minimum quantity
    assert await post(side="hold") == 422


async def test_selling_everything_leaves_no_float_dust(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    for _ in range(3):
        await client.post("/api/v1/trading/order", json=order(qty=0.1), headers=h)
    r = await client.post("/api/v1/trading/order", json=order(side="sell", qty=0.3), headers=h)
    assert r.status_code == 201
    assert (await client.get("/api/v1/portfolio/", headers=h)).json()["positions"] == []


async def test_realized_pnl_includes_fees_and_survives_closing_the_position(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=100), headers=h)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=100), headers=h)   # same price: only fees lost
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    fees = 2 * 100 * 1000.0 * settings.TRADING_FEE_PERCENT
    assert p["positions"] == []
    assert p["realized_pnl"] == pytest.approx(-fees)
    assert p["total_return"] == pytest.approx(-fees)          # realized P&L reconciles with cash actually lost
    tx = (await client.get("/api/v1/orders/transactions", headers=h)).json()
    assert sum(t["realized_pnl"] or 0 for t in tx) == pytest.approx(-fees)


async def test_market_orders_apply_slippage_against_the_trader(client, monkeypatch):
    monkeypatch.setattr(settings, "SLIPPAGE_PERCENT", 0.01)
    h = await signup(client)
    quote("SBIN", 1000.0)
    buy = (await client.post("/api/v1/trading/order", json=order(qty=1), headers=h)).json()
    assert buy["avg_fill_price"] == pytest.approx(1010.0)
    sell = (await client.post("/api/v1/trading/order", json=order(side="sell", qty=1), headers=h)).json()
    assert sell["avg_fill_price"] == pytest.approx(990.0)


async def test_portfolio_history_starts_at_opening_balance(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    hist = (await client.get("/api/v1/portfolio/history", headers=h)).json()
    assert hist and hist[-1]["value"] > 0
    assert all(a["date"] <= b["date"] for a, b in zip(hist, hist[1:]))


async def test_demo_account_cannot_be_reset_or_locked_out(client):
    token = (await client.post("/api/v1/auth/demo")).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert (await client.post("/api/v1/portfolio/reset", headers=h)).status_code == 403
    pw = await client.post("/api/v1/auth/change-password", headers=h,
                           json={"current_password": "x", "new_password": "newpassword1"})
    assert pw.status_code == 403
    assert (await client.patch("/api/v1/users/me?display_name=Hacked", headers=h)).status_code == 403


async def test_registration_validation_and_case_insensitive_email(client):
    base = {"email": "Case@Example.com", "username": "caseuser", "display_name": "Case", "password": "password123"}
    assert (await client.post("/api/v1/auth/register", json={**base, "password": "a"})).status_code == 422
    assert (await client.post("/api/v1/auth/register", json={**base, "username": ""})).status_code == 422
    assert (await client.post("/api/v1/auth/register", json={**base, "display_name": "   "})).status_code == 422
    assert (await client.post("/api/v1/auth/register", json={**base, "display_name": "x" * 500})).status_code == 422
    assert (await client.post("/api/v1/auth/register", json={**base, "username": "bad name!"})).status_code == 422
    assert (await client.post("/api/v1/auth/register", json=base)).status_code == 201
    dup = await client.post("/api/v1/auth/register", json={**base, "email": "case@example.com", "username": "other"})
    assert dup.status_code == 400
    dup_user = await client.post("/api/v1/auth/register", json={**base, "email": "n@example.com", "username": "CASEUSER"})
    assert dup_user.status_code == 400
    login = await client.post("/api/v1/auth/login", json={"email": "CASE@example.com", "password": "password123"})
    assert login.status_code == 200


async def test_logout_revokes_the_token(client):
    token = (await client.post("/api/v1/auth/register", json={
        "email": "lo@example.com", "username": "logout1", "display_name": "L", "password": "password123"})).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert (await client.get("/api/v1/users/me", headers=h)).status_code == 200
    assert (await client.post("/api/v1/auth/logout", headers=h)).status_code == 200
    assert (await client.get("/api/v1/users/me", headers=h)).status_code == 401


async def test_auth_rate_limit(client, monkeypatch):
    from app.core import ratelimit
    ratelimit._hits.clear()
    monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_PER_MINUTE", 3)
    codes = [(await client.post("/api/v1/auth/login", json={"email": "no@example.com", "password": "x"})).status_code
             for _ in range(5)]
    assert codes[:3] == [401, 401, 401] and codes[3:] == [429, 429]
    ratelimit._hits.clear()


async def test_chart_data_for_unknown_symbol_is_404_not_fake_candles(client):
    assert (await client.get("/api/v1/market/ohlcv/ZZZZ?range=1M")).status_code == 404


async def test_assets_endpoints_use_the_live_universe(client):
    listing = (await client.get("/api/v1/assets/")).json()
    assert any(a["symbol"] == "TCS" for a in listing)
    assert (await client.get("/api/v1/assets/TCS")).json()["name"]
    assert (await client.get("/api/v1/assets/ZZZ")).status_code == 404
    assert (await client.get("/api/v1/assets/?q=infos")).json()[0]["symbol"] == "INFY"


async def test_leaderboard_skips_accounts_that_never_traded(client):
    trader, _idle = await signup(client, "active"), await signup(client, "idle")
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=trader)
    rows = (await client.get("/api/v1/leaderboard/", headers=trader)).json()
    assert len(rows) == 1 and rows[0]["is_current_user"]


async def test_portfolio_reset_clears_notifications_and_history(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    assert (await client.post("/api/v1/portfolio/reset", headers=h)).status_code == 200
    assert (await client.get("/api/v1/notifications/", headers=h)).json() == []
    assert (await client.get("/api/v1/portfolio/", headers=h)).json()["positions"] == []


async def test_backtest_rejects_bad_inputs_and_strategy_rules(client):
    h = await signup(client)
    bad_rule = await client.post("/api/v1/strategies/", headers=h, json={"name": "x", "rules": [{"foo": 1}]})
    assert bad_rule.status_code == 422
    sid = (await client.post("/api/v1/strategies/", headers=h, json={"name": "ok", "rules": []})).json()["id"]
    base = {"strategy_id": sid, "symbol": "TCS", "start_date": "2025-01-01", "end_date": "2025-12-01"}
    for override in ({"starting_capital": 0}, {"fee_percent": -50}, {"slippage_percent": -1}, {"benchmark_symbol": "ZZZ"}):
        r = await client.post("/api/v1/backtesting/", headers=h, json={**base, **override})
        assert r.status_code in (400, 422), (override, r.status_code)


async def test_cancel_open_limit_order(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    placed = (await client.post("/api/v1/trading/order", json=order(order_type="limit", price=900.0), headers=h)).json()
    r = await client.delete(f"/api/v1/trading/order/{placed['id']}", headers=h)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    quote("SBIN", 800.0)
    assert await matcher.match_open_orders() == 0


# ── leaderboard ──────────────────────────────────────────────────────────────

async def test_leaderboard_ranks_by_live_portfolio_value(client):
    winner, loser = await signup(client, "win"), await signup(client, "lose")
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=1000), headers=winner)
    await client.post("/api/v1/trading/order", json=order(qty=1000), headers=loser)
    # loser sells later at a loss; winner keeps the position as price rises
    quote("SBIN", 900.0)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=1000), headers=loser)
    quote("SBIN", 1200.0)

    rows = (await client.get("/api/v1/leaderboard/", headers=winner)).json()
    assert [r["username"][:3] for r in rows] == ["win", "los"]
    assert rows[0]["is_current_user"] is True and rows[1]["is_current_user"] is False
    # open position valued at the live price, not just cash
    assert rows[0]["portfolio_value"] > 10_000_000.0 + 190_000
    assert rows[0]["total_return_percent"] > 0 > rows[1]["total_return_percent"]
    assert rows[1]["total_trades"] == 2 and rows[1]["win_rate"] == 0.0
    assert rows[0]["total_trades"] == 1


async def test_leaderboard_win_rate(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=100), headers=h)
    quote("SBIN", 1100.0)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=50), headers=h)   # win
    quote("SBIN", 900.0)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=50), headers=h)   # loss
    row = (await client.get("/api/v1/leaderboard/", headers=h)).json()[0]
    assert row["win_rate"] == 50.0 and row["total_trades"] == 3


# ── demo account, reset, strategies ──────────────────────────────────────────

async def test_demo_login_returns_a_working_token_for_the_same_account(client):
    first = (await client.post("/api/v1/auth/demo")).json()
    second = (await client.post("/api/v1/auth/demo")).json()
    assert first["user_id"] == second["user_id"] and first["username"] == "demo_trader"
    h = {"Authorization": f"Bearer {first['access_token']}"}
    assert (await client.get("/api/v1/portfolio/", headers=h)).status_code == 200


async def test_demo_account_cannot_be_logged_into_directly(client):
    await client.post("/api/v1/auth/demo")
    r = await client.post("/api/v1/auth/login", json={"email": "demo@fauxtrading.app", "password": "demo"})
    assert r.status_code == 401


async def test_reset_portfolio_restores_balance_and_clears_trades(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=100), headers=h)
    r = await client.post("/api/v1/portfolio/reset", headers=h)
    assert r.json()["virtual_balance"] == pytest.approx(10_000_000.0)
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["positions"] == [] and p["cash"] == pytest.approx(10_000_000.0)
    assert (await client.get("/api/v1/orders/transactions", headers=h)).json() == []


async def test_strategy_create_list_delete(client):
    h = await signup(client)
    rule = {"indicator": "rsi_14", "operator": "less_than", "value": 30, "action": "buy",
            "positionSizeType": "percent_cash", "positionSizeValue": 50}
    r = await client.post("/api/v1/strategies/", json={"name": "RSI dip", "symbol": "SBIN", "rules": [rule]}, headers=h)
    assert r.status_code == 201, r.text
    listed = (await client.get("/api/v1/strategies/", headers=h)).json()
    assert len(listed) == 1 and listed[0]["name"] == "RSI dip"
    assert (await client.delete(f"/api/v1/strategies/{listed[0]['id']}", headers=h)).status_code == 204
    assert (await client.get("/api/v1/strategies/", headers=h)).json() == []


# ── backtest endpoint on (fake) real history ─────────────────────────────────

def fake_history(start, end):
    idx = pd.bdate_range(pd.Timestamp(start), pd.Timestamp(end))
    t = np.arange(len(idx))
    close = 100 + 20 * np.sin(2 * np.pi * t / 60) + t * 0.05
    opens = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": opens, "high": close * 1.01, "low": close * 0.99,
                         "close": close, "volume": np.full(len(idx), 1e6)}, index=idx)


async def test_backtest_endpoint_runs_strategy_on_history(client, monkeypatch):
    async def fake_get_history(symbol, start, end):
        return fake_history(start, end)
    monkeypatch.setattr(live, "get_history_between", fake_get_history)

    h = await signup(client)
    rule = {"indicator": "sma_20", "operator": "crosses_above", "value": "sma_50", "action": "buy",
            "positionSizeType": "percent_cash", "positionSizeValue": 100}
    sell = {**rule, "operator": "crosses_below", "action": "sell"}
    strat = (await client.post("/api/v1/strategies/", json={"name": "x", "symbol": "SBIN", "rules": [rule, sell]}, headers=h)).json()

    r = await client.post("/api/v1/backtesting/", headers=h, json={
        "strategy_id": strat["id"], "symbol": "SBIN", "start_date": "2025-01-01", "end_date": "2025-12-31",
        "starting_capital": 1_000_000, "fee_percent": 0.1, "slippage_percent": 0.05, "benchmark_symbol": "NIFTY",
    })
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "completed" and body["results"]["data_source"] == "yahoo_finance"
    assert body["results"]["rules_used"] == "strategy"
    assert body["results"]["portfolio_values"][0]["date"] >= "2025-01-01"
    again = (await client.get(f"/api/v1/backtesting/{body['id']}", headers=h)).json()
    assert again["total_trades"] == body["total_trades"]


async def test_backtest_rejects_bad_requests(client, monkeypatch):
    h = await signup(client)
    base = {"strategy_id": "nope", "symbol": "SBIN", "start_date": "2025-01-01", "end_date": "2025-06-01"}
    assert (await client.post("/api/v1/backtesting/", headers=h, json={**base, "end_date": "2024-01-01"})).status_code == 400
    assert (await client.post("/api/v1/backtesting/", headers=h, json={**base, "symbol": "AAPL"})).status_code == 400
    assert (await client.post("/api/v1/backtesting/", headers=h, json=base)).status_code == 404   # unknown strategy
    monkeypatch.setattr(settings, "LIVE_MARKET_DATA", False)
    assert (await client.post("/api/v1/backtesting/", headers=h, json=base)).status_code == 503


# ── market endpoints ─────────────────────────────────────────────────────────

async def test_market_quotes_endpoint_is_live_when_cache_is_warm(client):
    quote("SBIN", 940.0, 954.0)
    rows = (await client.get("/api/v1/market/quotes")).json()
    by = {r["symbol"]: r for r in rows}
    assert by["SBIN"]["is_live"] is True and by["SBIN"]["change_percent"] == pytest.approx(-1.47, abs=0.01)
    assert "TCS" not in by                        # no live quote cached: left out, never faked
    assert (await client.get("/api/v1/market/indices")).json() == []   # no live index data either
    assert (await client.get("/api/v1/market/status")).json()["exchange"] == "NSE"


async def test_deleting_a_strategy_also_removes_its_backtests(client, monkeypatch):
    """Regression: a strategy that had been backtested used to fail to delete (500)."""
    async def fake_get_history(symbol, start, end):
        return fake_history(start, end)
    monkeypatch.setattr(live, "get_history_between", fake_get_history)

    h = await signup(client)
    rule = {"indicator": "sma_20", "operator": "crosses_above", "value": "sma_50", "action": "buy",
            "positionSizeType": "percent_cash", "positionSizeValue": 100}
    strat = (await client.post("/api/v1/strategies/", json={"name": "x", "symbol": "SBIN", "rules": [rule]}, headers=h)).json()
    bt = await client.post("/api/v1/backtesting/", headers=h, json={
        "strategy_id": strat["id"], "symbol": "SBIN", "start_date": "2025-01-01", "end_date": "2025-12-31",
        "starting_capital": 1_000_000, "fee_percent": 0.1, "slippage_percent": 0.05, "benchmark_symbol": "NIFTY",
    })
    assert bt.status_code == 201

    assert (await client.delete(f"/api/v1/strategies/{strat['id']}", headers=h)).status_code == 204
    assert (await client.get("/api/v1/strategies/", headers=h)).json() == []
    assert (await client.get(f"/api/v1/backtesting/{bt.json()['id']}", headers=h)).status_code == 404


async def test_order_is_refused_without_a_live_price(client, monkeypatch):
    """With live data on and no quote cached, trading must not fall back to an invented price."""
    monkeypatch.setattr(live, "_fetch_one_blocking", lambda symbol: None)   # simulate Yahoo being down
    token = (await client.post("/api/v1/auth/demo")).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    r = await client.post("/api/v1/trading/order", headers=h,
                          json={"symbol": "TCS", "side": "buy", "order_type": "market", "quantity": 1})
    assert r.status_code == 503 and "unavailable" in r.json()["detail"]
    r = await client.post("/api/v1/trading/order", headers=h,
                          json={"symbol": "NOPE", "side": "buy", "order_type": "market", "quantity": 1})
    assert r.status_code == 404


async def test_risk_endpoint(client):
    r = await client.get("/api/v1/market/risk/TCS")
    assert r.status_code == 200 and r.json()["available"] is False   # no history cached
    assert (await client.get("/api/v1/market/risk/NOPE")).status_code == 404
    assert len((await client.get("/api/v1/market/risk")).json()) == len(live.STOCK_TICKERS) >= 50


async def test_assets_lists_nifty_50_with_ai_flag(client):
    rows = (await client.get("/api/v1/market/assets")).json()
    by = {r["symbol"]: r for r in rows}
    assert len(rows) >= 50 and by["TCS"]["ai_supported"] is True and by["WIPRO"]["ai_supported"] is False
    assert all(r["sector"] for r in rows)


async def test_market_order_uses_a_fresh_price(client, monkeypatch):
    """A cached quote older than 15s is replaced by a just-fetched price before a market order fills."""
    import time as _t
    live._quotes["WIPRO"] = {"price": 100.0, "previous_close": 100.0, "date": "2026-10-07", "fetched_at": _t.time() - 60}
    live._quotes_at = _t.time()
    monkeypatch.setattr(live, "_fetch_one_blocking", lambda s: {"price": 111.0, "previous_close": 100.0, "date": "2026-10-07", "fetched_at": _t.time()})
    token = (await client.post("/api/v1/auth/demo")).json()["access_token"]
    r = await client.post("/api/v1/trading/order", headers={"Authorization": f"Bearer {token}"},
                          json={"symbol": "WIPRO", "side": "buy", "order_type": "market", "quantity": 1})
    assert r.status_code == 201 and r.json()["avg_fill_price"] == pytest.approx(111.0)


async def test_change_password_flow(client):
    reg = await client.post("/api/v1/auth/register", json={
        "email": "pw@example.com", "username": "pwuser", "display_name": "PW", "password": "oldpassword1"})
    assert reg.status_code == 201
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    bad = await client.post("/api/v1/auth/change-password", headers=h,
                            json={"current_password": "wrong", "new_password": "newpassword1"})
    assert bad.status_code == 400
    short = await client.post("/api/v1/auth/change-password", headers=h,
                              json={"current_password": "oldpassword1", "new_password": "short"})
    assert short.status_code == 422
    ok = await client.post("/api/v1/auth/change-password", headers=h,
                           json={"current_password": "oldpassword1", "new_password": "newpassword1"})
    assert ok.status_code == 200
    assert (await client.post("/api/v1/auth/login", json={"email": "pw@example.com", "password": "newpassword1"})).status_code == 200
    assert (await client.post("/api/v1/auth/login", json={"email": "pw@example.com", "password": "oldpassword1"})).status_code == 401


async def test_risk_forecast_and_performance_endpoints(client):
    h = await signup(client)
    perf = (await client.get("/api/v1/ai/model-performance", headers=h)).json()
    assert perf["model3"]["auc"] > 0.62 and perf["model1"]["accuracy"] is not None
    assert (await client.get("/api/v1/ai/risk-forecast/ZZZ", headers=h)).status_code == 404
    assert (await client.get("/api/v1/ai/risk-forecast/TCS", headers=h)).status_code == 503   # no candles in tests
    assert (await client.get("/api/v1/ai/risk-forecast", headers=h)).json() == []
    assert (await client.get("/api/v1/ai/risk-forecast")).status_code in (401, 403)


async def test_money_reconciles_to_the_paisa_after_many_awkward_trades(client):
    from decimal import Decimal
    h = await signup(client)
    prices = [1000.35, 999.95, 1013.05, 987.65, 1001.15, 995.55, 1007.85, 1002.45]
    for i, px in enumerate(prices * 3):
        quote("SBIN", px)
        side, qty = ("sell", 0.3333) if i % 3 == 2 else ("buy", 0.7777 + i % 4)
        r = await client.post("/api/v1/trading/order", json=order(side=side, qty=qty), headers=h)
        assert r.status_code == 201, r.text

    def check(p):
        cash, invested, realized = (Decimal(str(p[k])) for k in ("cash", "invested", "realized_pnl"))
        assert cash + invested - realized == Decimal("10000000.00")       # exact, not approximately
        return cash

    check((await client.get("/api/v1/portfolio/", headers=h)).json())
    held = (await client.get("/api/v1/portfolio/", headers=h)).json()["positions"][0]["quantity"]
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=held), headers=h)
    p = (await client.get("/api/v1/portfolio/", headers=h)).json()
    assert p["positions"] == [] and p["invested"] == 0
    check(p)
    tx = (await client.get("/api/v1/orders/transactions?limit=200", headers=h)).json()
    assert sum(Decimal(str(t["realized_pnl"])) for t in tx if t["realized_pnl"] is not None) == Decimal(str(p["realized_pnl"]))


async def test_reserved_cash_is_counted_in_rupees(client):
    """The remainder of the balance stays spendable while a limit buy is open."""
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=6_000, order_type="limit", price=950.0), headers=h)
    r = await client.post("/api/v1/trading/order", json=order(qty=4_000), headers=h)   # 4,004,000 of 4,294,300 free
    assert r.status_code == 201, r.text


async def test_limit_order_triggers_when_the_quote_equals_the_limit(client):
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10), headers=h)
    await client.post("/api/v1/trading/order", json=order(side="sell", qty=10, order_type="limit", price=1100.2), headers=h)
    quote("SBIN", 1100.2)       # 1100.2 as a float is not exactly Decimal("1100.2")
    assert await matcher.match_open_orders() == 1


# ── limit-order matcher: fresh prices and simulated mode ────────────────────

async def test_limit_order_confirms_trigger_on_a_fresh_price(client, monkeypatch):
    """A minutes-old cached quote that crosses the limit is re-checked on a fresh price first."""
    h = await signup(client)
    quote("SBIN", 1000.0)
    await client.post("/api/v1/trading/order", json=order(qty=10, order_type="limit", price=950.0), headers=h)
    live._quotes["SBIN"] = {"price": 940.0, "previous_close": 1000.0, "fetched_at": time.time() - 200}
    fetched = []

    async def fresh(symbol, max_age=15.0):
        fetched.append(symbol)
        return 990.0                               # the real price is back above the limit

    monkeypatch.setattr(live, "fresh_price", fresh)
    assert await matcher.match_open_orders() == 0
    assert fetched == ["SBIN"]

    async def fresh_low(symbol, max_age=15.0):
        return 945.0

    monkeypatch.setattr(live, "fresh_price", fresh_low)
    assert await matcher.match_open_orders() == 1
    orders = (await client.get("/api/v1/orders/", headers=h)).json()
    assert orders[0]["avg_fill_price"] == pytest.approx(945.0)
    # The order's total and fee show the fill price (10 x 945), not the 950 limit it was placed at
    assert orders[0]["estimated_total"] == pytest.approx(9450.0)
    assert orders[0]["estimated_fees"] == pytest.approx(9.45)


async def test_limit_order_fills_on_simulated_prices_when_live_data_is_off(client, monkeypatch):
    from app.modules.market_data.router import MOCK_BASE_PRICES

    monkeypatch.setattr(settings, "LIVE_MARKET_DATA", False)
    h = await signup(client)
    sim = MOCK_BASE_PRICES["SBIN"]
    r = await client.post("/api/v1/trading/order", json=order(qty=1, order_type="limit", price=sim + 10), headers=h)
    assert r.status_code == 201 and r.json()["status"] == "open"
    assert await matcher.match_open_orders() == 1
