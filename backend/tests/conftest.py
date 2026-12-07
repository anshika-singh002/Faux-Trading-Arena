import sys
import os
import pytest

# Tests register many users from one client; switch the per-IP auth rate limit off (set before app import)
os.environ.setdefault("RATE_LIMIT_AUTH_PER_MINUTE", "0")
# Tests must never use a real key from the developer's .env (environment variables win over .env)
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
# ...and must never send real email
os.environ["SMTP_HOST"] = os.environ["SMTP_USER"] = os.environ["SMTP_PASSWORD"] = ""

# Add backend root to path so `app` is importable from tests/
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"
