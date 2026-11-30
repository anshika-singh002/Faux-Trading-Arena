import time
import uuid

import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db

bearer_scheme = HTTPBearer()

# Tokens revoked by logout: jti -> expiry (unix). In-memory, so it is per-process and
# cleared on restart; use Redis (settings.REDIS_URL) to share it across workers.
_revoked: dict[str, float] = {}

DEFAULT_SECRET_KEY = "change-this-in-production-use-a-long-random-string"
_KNOWN_WEAK_KEYS = {DEFAULT_SECRET_KEY, "dev-secret-key-change-in-production", "change-this-to-a-long-random-string-in-production"}


def secret_key_is_weak() -> bool:
    return settings.SECRET_KEY in _KNOWN_WEAK_KEYS or len(settings.SECRET_KEY) < 16


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(subject: str, expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return jwt.encode(
        {"sub": subject, "exp": expire, "jti": uuid.uuid4().hex},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def _claims(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")


def decode_token(token: str) -> str:
    """Returns user_id (subject) or raises HTTPException."""
    payload = _claims(token)
    sub = payload.get("sub")
    if sub is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    jti = payload.get("jti")
    if jti and jti in _revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session ended. Please sign in again.")
    return sub


def revoke_token(token: str) -> None:
    """Invalidate a token (logout). Also forgets revocations whose tokens have expired anyway."""
    now = time.time()
    for k in [k for k, exp in _revoked.items() if exp < now]:
        del _revoked[k]
    payload = _claims(token)
    if payload.get("jti"):
        _revoked[payload["jti"]] = float(payload.get("exp", now))


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    from app.modules.users.service import UserService
    user_id = decode_token(credentials.credentials)
    user = await UserService.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended")
    return user
