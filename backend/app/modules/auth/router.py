import asyncio
import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.database import get_db
from app.core.mailer import email_configured, send_no_account_notice, send_reset_token
from app.core.ratelimit import auth_rate_limit
from app.core.security import (
    create_access_token, verify_password, hash_password, get_current_user, bearer_scheme, revoke_token,
)
from app.models.user import User
from app.modules.users.service import UserService
from app.modules.trading.locks import user_lock
from app.core.config import settings

router = APIRouter()
logger = logging.getLogger("faux.auth")


class RegisterRequest(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    display_name: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8, max_length=72)   # bcrypt only reads the first 72 bytes

    @field_validator("display_name")
    @classmethod
    def _display_name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Display name cannot be blank")
        return v

    @field_validator("password")
    @classmethod
    def _password_fits_bcrypt(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("Password must be at most 72 bytes")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    username: str
    display_name: str
    virtual_balance: float


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED,
             dependencies=[Depends(auth_rate_limit)])
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    # Check duplicates
    if await UserService.get_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if await UserService.get_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="Username already taken")

    try:
        user = await UserService.create(
            db,
            email=payload.email.strip().lower(),
            username=payload.username,
            display_name=payload.display_name,
            hashed_password=await asyncio.to_thread(hash_password, payload.password),
            virtual_balance=settings.INITIAL_VIRTUAL_BALANCE,
        )
    except IntegrityError:          # another request took the email or username a moment ago
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email or username already taken")

    token = create_access_token(user.id, user.hashed_password)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        virtual_balance=user.virtual_balance,
    )


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = await UserService.get_by_email(db, payload.email)
    if not user or not await asyncio.to_thread(verify_password, payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended")

    await UserService.update_last_login(db, user.id)

    token = create_access_token(user.id, user.hashed_password)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        virtual_balance=user.virtual_balance,
    )


DEMO_EMAIL = "demo@fauxtrading.app"


@router.post("/demo", response_model=TokenResponse, dependencies=[Depends(auth_rate_limit)])
async def demo_login(db: AsyncSession = Depends(get_db)):
    """
    Sign in to the shared demo account (created on first use). It is a real
    account with a real token, so every feature works; its password is random
    and never disclosed, so it cannot be logged into directly.
    """
    # Only one request may create the shared account; the others wait and then find it
    async with user_lock("demo-account"):
        user = await UserService.get_by_email(db, DEMO_EMAIL)
        if not user:
            try:
                user = await UserService.create(
                    db,
                    email=DEMO_EMAIL,
                    username="demo_trader",
                    display_name="Demo Trader",
                    hashed_password=await asyncio.to_thread(hash_password, secrets.token_urlsafe(32)),
                    virtual_balance=settings.INITIAL_VIRTUAL_BALANCE,
                )
                await db.commit()
            except IntegrityError:          # created by another server process
                await db.rollback()
                user = await UserService.get_by_email(db, DEMO_EMAIL)
                if not user:
                    raise HTTPException(status_code=503, detail="The demo account is not available. Please register instead.")
    token = create_access_token(user.id, user.hashed_password)
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        username=user.username,
        display_name=user.display_name,
        virtual_balance=user.virtual_balance,
    )


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password", dependencies=[Depends(auth_rate_limit)])
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.email == DEMO_EMAIL:
        raise HTTPException(status_code=403, detail="The shared demo account's password cannot be changed")
    if not await asyncio.to_thread(verify_password, payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(payload.new_password) < 8 or len(payload.new_password.encode()) > 72:
        raise HTTPException(status_code=422, detail="New password must be 8 to 72 characters")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=422, detail="New password must differ from the current one")
    current_user.hashed_password = await asyncio.to_thread(hash_password, payload.new_password)
    current_user.password_reset_token = None
    current_user.password_reset_expires = None
    await db.flush()
    # Every older token is now invalid, so hand this session a fresh one
    return {"message": "Password updated",
            "access_token": create_access_token(current_user.id, current_user.hashed_password)}


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
):
    # The token is revoked server-side as well as discarded by the client
    await revoke_token(db, credentials.credentials)
    return {"message": "Logged out"}


# ── Forgot / Reset password ──────────────────────────────────────────────────

class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=64)
    new_password: str = Field(min_length=8, max_length=72)


@router.post("/forgot-password", status_code=200, dependencies=[Depends(auth_rate_limit)])
async def forgot_password(
    payload: ForgotPasswordRequest,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a password-reset token and email it to the account's owner. With no email
    account configured it goes to the server log, for whoever runs the server to pass on.
    It is never returned to the requester: that would let anyone who knows an
    e-mail address take over the account. The reply is the same for every address.
    With email configured, an address that has no account is mailed a notice saying so.
    """
    user = await UserService.get_by_email(db, payload.email)

    if user and user.is_active and user.email != DEMO_EMAIL:
        token = secrets.token_hex(32)          # 64-char hex string
        user.password_reset_token   = token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(minutes=30)
        await db.flush()
        if email_configured():
            # After the response, so its timing does not reveal whether the address exists
            background.add_task(send_reset_token, user.email, token)
        else:
            logger.warning("Password reset token for %s (valid 30 minutes): %s", user.email, token)
    elif not user and payload.email.lower() != DEMO_EMAIL and email_configured():
        background.add_task(send_no_account_notice, payload.email)

    if email_configured():
        return {"message": "We have sent an email to that address. If it has an account, the email "
                           "contains a reset token. Check your inbox and spam folder."}
    return {"message": "If that email is registered, a reset token has been issued. "
                       "Ask the server administrator for it."}


@router.post("/reset-password", status_code=200, dependencies=[Depends(auth_rate_limit)])
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """Reset password using the token from /forgot-password."""
    from datetime import timezone as _tz
    from sqlalchemy import select

    result = await db.execute(
        select(User).where(User.password_reset_token == payload.token)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")

    if user.password_reset_expires is None or \
       datetime.now(_tz.utc) > user.password_reset_expires.replace(tzinfo=_tz.utc):
        raise HTTPException(status_code=400, detail="Reset token has expired. Please request a new one.")

    if len(payload.new_password.encode()) > 72:
        raise HTTPException(status_code=422, detail="Password must be at most 72 characters.")

    user.hashed_password        = await asyncio.to_thread(hash_password, payload.new_password)
    user.password_reset_token   = None
    user.password_reset_expires = None
    await db.flush()

    return {"message": "Password reset successfully. You can now log in with your new password."}
