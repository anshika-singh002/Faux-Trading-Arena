"""With an email account configured, the reset token is mailed to its owner and not logged."""
import re
import smtplib

import pytest

from app.core.config import settings
from tests.test_api_integration import client  # noqa: F401  (fixture)
from tests.test_reset_and_slashes import register, logged_token

API = "/api/v1/auth"


@pytest.fixture
def outbox(monkeypatch):
    sent = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            self.server = (host, port)
            self.encrypted = False

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def starttls(self, context=None):
            self.encrypted = True

        def login(self, user, password):
            assert self.encrypted, "password sent without encryption"
            self.credentials = (user, password)

        def send_message(self, message):
            sent.append((self, message))

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(settings, "SMTP_USER", "app@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "abcd efgh")
    return sent


async def test_token_is_mailed_to_the_owner_and_works(client, outbox, caplog):
    await register(client, "mailme@example.com", "mailme")
    r = await client.post(API + "/forgot-password", json={"email": "mailme@example.com"})

    (smtp, message), = outbox
    assert message["To"] == "mailme@example.com" and message["From"] == "app@example.com"
    assert smtp.credentials == ("app@example.com", "abcdefgh")     # Google shows app passwords with spaces
    token = re.search(r"\b[0-9a-f]{64}\b", message.get_content()).group(0)
    assert logged_token(caplog) is None and token not in r.text
    assert "email" in r.json()["message"] and "administrator" not in r.json()["message"]

    reset = await client.post(API + "/reset-password", json={"token": token, "new_password": "brand-new-password"})
    assert reset.status_code == 200, reset.text


async def test_unknown_address_is_told_it_has_no_account_and_gets_no_token(client, outbox):
    await register(client, "real@example.com", "realuser")
    known = await client.post(API + "/forgot-password", json={"email": "real@example.com"})
    unknown = await client.post(API + "/forgot-password", json={"email": "ghost@example.com"})

    assert known.json() == unknown.json()          # the page never says who has an account
    _, (_, notice) = outbox
    assert notice["To"] == "ghost@example.com"
    assert "no account" in notice.get_content()
    assert not re.search(r"\b[0-9a-f]{64}\b", notice.get_content())


async def test_demo_address_is_never_mailed(client, outbox):
    assert (await client.post(API + "/demo")).status_code == 200
    await client.post(API + "/forgot-password", json={"email": "demo@fauxtrading.app"})
    assert outbox == []


async def test_a_mail_failure_does_not_break_or_reveal_anything(client, outbox, monkeypatch, caplog):
    def refuse(*args, **kwargs):
        raise smtplib.SMTPException("refused")

    monkeypatch.setattr(smtplib, "SMTP", refuse)
    await register(client, "down@example.com", "downuser")
    r = await client.post(API + "/forgot-password", json={"email": "down@example.com"})
    assert r.status_code == 200 and "Could not email" in caplog.text and logged_token(caplog) is None
