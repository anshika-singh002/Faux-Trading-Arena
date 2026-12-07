"""The server must not start until an AI Coach key is configured."""
import pytest

from app import main
from app.core.config import settings


@pytest.fixture
def startup(monkeypatch):
    async def no_migration():
        pass

    monkeypatch.setattr(main, "migrate_database", no_migration)
    monkeypatch.setattr(main, "ensure_secret_key", lambda: None)
    monkeypatch.setattr(settings, "LIVE_MARKET_DATA", False)

    async def run(groq="", gemini=""):
        monkeypatch.setattr(settings, "GROQ_API_KEY", groq)
        monkeypatch.setattr(settings, "GEMINI_API_KEY", gemini)
        async with main.lifespan(main.app):
            pass

    return run


@pytest.mark.parametrize("blank", ["", "   "])
async def test_startup_fails_without_a_key_and_says_what_to_do(startup, blank):
    with pytest.raises(RuntimeError, match=r"GROQ_API_KEY.*backend/\.env"):
        await startup(groq=blank)


@pytest.mark.parametrize("keys", [{"groq": "test-key"}, {"gemini": "test-key"}])
async def test_startup_succeeds_with_either_key(startup, keys):
    await startup(**keys)
