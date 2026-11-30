"""Tiny in-memory sliding-window rate limiter (per client IP). Single-process; use Redis for multi-worker deployments."""
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.core.config import settings

_hits: dict[str, deque] = defaultdict(deque)
WINDOW_SECONDS = 60


def auth_rate_limit(request: Request) -> None:
    """FastAPI dependency for login/register/demo: HTTP 429 once an IP exceeds the per-minute budget."""
    limit = settings.RATE_LIMIT_AUTH_PER_MINUTE
    if limit <= 0:
        return
    ip = request.client.host if request.client else "unknown"
    key = f"{request.url.path}:{ip}"
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > WINDOW_SECONDS:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(status_code=429, detail="Too many attempts. Please wait a minute and try again.")
    q.append(now)
