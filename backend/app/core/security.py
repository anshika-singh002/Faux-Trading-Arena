import hashlib
import hmac
import logging
import secrets
import time
import uuid
from pathlib import Path

import bcrypt
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.revoked_token import RevokedToken

bearer_scheme = HTTPBearer()
logger = logging.getLogger("faux.security")
SECRET_KEY_FILE = Path(__file__).resolve().parents[2] / ".secret_key"

DEFAULT_SECRET_KEY = "change-this-in-production-use-a-long-random-string"
_KNOWN_WEAK_KEYS = {DEFAULT_SECRET_KEY, "dev-secret-key-change-in-production", "change-this-to-a-long-random-string-in-production"}


def secret_key_is_weak() -> bool:
    return settings.SECRET_KEY in _KNOWN_WEAK_KEYS or len(settings.SECRET_KEY) < 16


def ensure_secret_key(key_file: Path = SECRET_KEY_FILE) -> None:
    """
    With no strong SECRET_KEY configured, use a random one kept in a private file,
    so tokens cannot be forged with a key that is published in the source code.
    """
    if not secret_key_is_weak():
        return
    try:
        with open(key_file, "x") as f:            # "x": never overwrite a key another process made
            f.write(secrets.token_hex(32))
        key_file.chmod(0o600)
    except FileExistsError:
        pass
    settings.SECRET_KEY = key_file.read_text().strip()
    logger.warning("SECRET_KEY is not set or is a known default; using the random key in %s", key_file)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def password_fingerprint(password_hash: str) -> str:
    """Stored in each token, so changing or resetting the password ends every older session."""
    return hmac.new(settings.SECRET_KEY.encode(), password_hash.encode(), hashlib.sha256).hexdigest()[:16]


def create_access_token(subject: str, password_hash: str = "", expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return jwt.encode(
        {"sub": subject, "exp": expire, "jti": uuid.uuid4().hex, "pv": password_fingerprint(password_hash)},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def _claims(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    if payload.get("sub") is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return payload


def decode_token(token: str) -> str:
    """Returns user_id (subject) or raises HTTPException. Logout is checked in get_current_user."""
    return _claims(token)["sub"]


def _session_ended() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session ended. Please sign in again.")


async def revoke_token(db: AsyncSession, token: str) -> None:
    """Invalidate a token (logout). Also forgets revocations whose tokens have expired anyway."""
    payload = _claims(token)
    await db.execute(delete(RevokedToken).where(RevokedToken.expires_at < int(time.time())))
    if payload.get("jti"):
        await db.merge(RevokedToken(jti=payload["jti"], expires_at=int(payload["exp"])))
        await db.flush()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    from app.modules.users.service import UserService
    payload = _claims(credentials.credentials)
    if payload.get("jti") and await db.get(RevokedToken, payload["jti"]):
        raise _session_ended()
    user = await UserService.get_by_id(db, payload["sub"])
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not hmac.compare_digest(str(payload.get("pv", "")), password_fingerprint(user.hashed_password)):
        raise _session_ended()
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended")
    return user
