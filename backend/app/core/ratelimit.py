"""
Tiny in-memory sliding-window rate limiter. Single-process; use Redis for multi-worker deployments.

Behind the frontend's proxy every visitor arrives from the same address, and the
forwarded-address header can be forged, so the strict limit is per account and the
address only has a much higher overall cap.
"""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.core.config import settings

_hits: dict[str, deque] = defaultdict(deque)
WINDOW_SECONDS = 60
ADDRESS_FACTOR = 10          # one address may make this many times the per-account budget


async def _account(request: Request) -> str | None:
    """Whom this attempt targets: the e-mail in the body, else the signed-in session."""
    try:
        body = await request.json()
    except Exception:
        body = None
    email = body.get("email") if isinstance(body, dict) else None
    if isinstance(email, str) and email.strip():
        return email.strip().lower()
    return request.headers.get("authorization")


async def auth_rate_limit(request: Request) -> None:
    """FastAPI dependency for the auth endpoints: HTTP 429 once a per-minute budget is used up."""
    limit = settings.RATE_LIMIT_AUTH_PER_MINUTE
    if limit <= 0:
        return
    ip = request.client.host if request.client else "unknown"
    path = request.url.path
    budgets = [(f"{path}:ip:{ip}", limit * ADDRESS_FACTOR)]
    account = await _account(request)
    if account:
        budgets.append((f"{path}:account:{account}", limit))

    now = time.monotonic()
    for key, budget in budgets:
        q = _hits[key]
        while q and now - q[0] > WINDOW_SECONDS:
            q.popleft()
        if len(q) >= budget:
            raise HTTPException(status_code=429, detail="Too many attempts. Please wait a minute and try again.")
    for key, _ in budgets:
        _hits[key].append(now)
