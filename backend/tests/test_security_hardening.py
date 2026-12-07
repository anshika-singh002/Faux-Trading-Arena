"""Sessions end when they should, limits are per account, defaults are not guessable."""
import pytest

from app.core import ratelimit, security
from app.core.config import settings
from app.modules.backtesting.engine import run_backtest
from tests.test_api_integration import client  # noqa: F401  (fixture)
from tests.test_backtesting import make_candles

API = "/api/v1"
PASSWORD = "correct-horse-battery"
NEW_PASSWORD = "brand-new-password"


async def register(client, name):
    r = await client.post(API + "/auth/register", json={
        "email": f"{name}@example.com", "username": name, "display_name": name, "password": PASSWORD,
    })
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def me(client, headers):
    return (await client.get(API + "/users/me", headers=headers)).status_code


async def test_password_change_ends_other_sessions_and_keeps_this_one(client):
    here = await register(client, "changer")
    login = await client.post(API + "/auth/login", json={"email": "changer@example.com", "password": PASSWORD})
    elsewhere = {"Authorization": f"Bearer {login.json()['access_token']}"}

    r = await client.post(API + "/auth/change-password", headers=here,
                          json={"current_password": PASSWORD, "new_password": NEW_PASSWORD})
    assert r.status_code == 200, r.text
    assert await me(client, elsewhere) == 401
    assert await me(client, here) == 401
    assert await me(client, {"Authorization": f"Bearer {r.json()['access_token']}"}) == 200


async def test_password_reset_ends_existing_sessions(client, caplog):
    old = await register(client, "resetter")
    await client.post(API + "/auth/forgot-password", json={"email": "resetter@example.com"})
    token = caplog.records[-1].args[1]
    r = await client.post(API + "/auth/reset-password", json={"token": token, "new_password": NEW_PASSWORD})
    assert r.status_code == 200, r.text
    assert await me(client, old) == 401


async def test_logout_is_remembered_after_a_restart(client):
    h = await register(client, "leaver")
    assert (await client.post(API + "/auth/logout", headers=h)).status_code == 200
    getattr(security, "_revoked", {}).clear()          # what a server restart does to memory
    assert await me(client, h) == 401
    assert (await client.post(API + "/auth/logout", headers=h)).status_code == 200   # twice is harmless


@pytest.fixture
def limit_of_three(monkeypatch):
    ratelimit._hits.clear()
    monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_PER_MINUTE", 3)
    yield
    ratelimit._hits.clear()


@pytest.mark.parametrize("path,body", [
    ("/auth/login", {"password": "wrong-password"}),
    ("/auth/forgot-password", {}),
])
async def test_each_account_has_its_own_limit(client, limit_of_three, path, body):
    async def attempt(email):
        return (await client.post(API + path, json={**body, "email": email})).status_code

    assert [await attempt("a@example.com") for _ in range(4)][-1] == 429
    assert await attempt("A@Example.com") == 429                  # same mailbox
    assert await attempt("b@example.com") != 429                  # others are not locked out


@pytest.mark.parametrize("path,body", [
    ("/auth/reset-password", {"token": "0" * 64, "new_password": NEW_PASSWORD}),
    ("/auth/demo", {}),
])
async def test_each_address_has_an_overall_cap(client, limit_of_three, path, body):
    codes = [(await client.post(API + path, json=body)).status_code for _ in range(31)]
    assert 429 not in codes[:30] and codes[30] == 429


def test_default_secret_key_is_replaced_by_a_private_random_one(tmp_path, monkeypatch):
    key_file = tmp_path / ".secret_key"
    monkeypatch.setattr(settings, "SECRET_KEY", security.DEFAULT_SECRET_KEY)
    security.ensure_secret_key(key_file)
    first = settings.SECRET_KEY
    assert not security.secret_key_is_weak() and key_file.read_text() == first

    monkeypatch.setattr(settings, "SECRET_KEY", security.DEFAULT_SECRET_KEY)
    security.ensure_secret_key(key_file)
    assert settings.SECRET_KEY == first                            # stable across restarts


def test_backtest_trade_profit_includes_the_buy_fee():
    candles = make_candles([100.0] * 60)
    rules = [
        {"indicator": "price", "operator": "less_than", "value": 1000, "action": "buy"},
        {"indicator": "price", "operator": "less_than", "value": 1000, "action": "sell"},
    ]
    result = run_backtest(candles, rules, 100_000.0, fee_percent=1, slippage_percent=0)
    pnl = sum(t["pnl"] for t in result["trades"] if t["action"] == "sell")
    assert pnl == pytest.approx(result["total_return"], abs=1.0)
