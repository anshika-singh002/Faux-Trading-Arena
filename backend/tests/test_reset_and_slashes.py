"""
The password-reset token must never reach the requester, and the URLs the frontend
calls (no trailing slash) must answer directly instead of redirecting.
"""
import logging
import re

import pytest

from tests.test_api_integration import client, signup  # noqa: F401  (client is a fixture)

PASSWORD = "correct-horse-battery"


async def register(client, email, username):
    r = await client.post("/api/v1/auth/register", json={
        "email": email, "username": username, "display_name": "Reset", "password": PASSWORD,
    })
    assert r.status_code == 201, r.text


def logged_token(caplog):
    found = re.search(r"\b[0-9a-f]{64}\b", caplog.text)
    return found.group(0) if found else None


async def test_forgot_password_does_not_reveal_token_or_account(client, caplog):
    await register(client, "victim@example.com", "victim")

    known = await client.post("/api/v1/auth/forgot-password", json={"email": "victim@example.com"})
    unknown = await client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})

    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()
    assert list(known.json()) == ["message"]


async def test_token_from_server_log_resets_password(client, caplog):
    await register(client, "owner@example.com", "owner")
    with caplog.at_level(logging.WARNING):
        await client.post("/api/v1/auth/forgot-password", json={"email": "owner@example.com"})

    r = await client.post("/api/v1/auth/reset-password",
                          json={"token": logged_token(caplog), "new_password": "brand-new-password"})
    assert r.status_code == 200, r.text
    login = await client.post("/api/v1/auth/login",
                              json={"email": "owner@example.com", "password": "brand-new-password"})
    assert login.status_code == 200


async def test_demo_account_gets_no_reset_token(client, caplog):
    assert (await client.post("/api/v1/auth/demo")).status_code == 200
    with caplog.at_level(logging.WARNING):
        r = await client.post("/api/v1/auth/forgot-password", json={"email": "demo@fauxtrading.app"})
    assert r.status_code == 200
    assert logged_token(caplog) is None
    assert "reset_token" not in r.json()


@pytest.mark.parametrize("path", [
    "/api/v1/portfolio", "/api/v1/orders", "/api/v1/orders?status=open",
    "/api/v1/notifications", "/api/v1/leaderboard", "/api/v1/strategies",
])
async def test_frontend_get_urls_do_not_redirect(client, path):
    headers = await signup(client)
    r = await client.get(path, headers=headers)
    assert r.status_code == 200, f"{r.status_code} {r.headers.get('location')}"


async def test_frontend_post_urls_do_not_redirect(client):
    headers = await signup(client)
    created = await client.post("/api/v1/strategies", headers=headers, json={"name": "s", "rules": []})
    assert created.status_code == 201, created.status_code
    # An empty body reaching validation (422) shows the route itself matched
    backtest = await client.post("/api/v1/backtesting", headers=headers, json={})
    assert backtest.status_code == 422, backtest.status_code
