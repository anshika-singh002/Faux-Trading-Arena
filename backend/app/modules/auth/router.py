import secrets

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.database import get_db
from app.core.ratelimit import auth_rate_limit
from app.core.security import (
    create_access_token, verify_password, hash_password, get_current_user, bearer_scheme, revoke_token,
)
from app.models.user import User
from app.modules.users.service import UserService
from app.modules.trading.locks import user_lock
from app.core.config import settings

router = APIRouter()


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
            hashed_password=hash_password(payload.password),
            virtual_balance=settings.INITIAL_VIRTUAL_BALANCE,
        )
    except IntegrityError:          # another request took the email or username a moment ago
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email or username already taken")

    token = create_access_token(subject=user.id)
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
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account suspended")

    await UserService.update_last_login(db, user.id)

    token = create_access_token(subject=user.id)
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
                    hashed_password=hash_password(secrets.token_urlsafe(32)),
                    virtual_balance=settings.INITIAL_VIRTUAL_BALANCE,
                )
                await db.commit()
            except IntegrityError:          # created by another server process
                await db.rollback()
                user = await UserService.get_by_email(db, DEMO_EMAIL)
                if not user:
                    raise HTTPException(status_code=503, detail="The demo account is not available. Please register instead.")
    token = create_access_token(subject=user.id)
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


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.email == DEMO_EMAIL:
        raise HTTPException(status_code=403, detail="The shared demo account's password cannot be changed")
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if len(payload.new_password) < 8 or len(payload.new_password.encode()) > 72:
        raise HTTPException(status_code=422, detail="New password must be 8 to 72 characters")
    if payload.new_password == payload.current_password:
        raise HTTPException(status_code=422, detail="New password must differ from the current one")
    current_user.hashed_password = hash_password(payload.new_password)
    await db.flush()
    return {"message": "Password updated"}


@router.post("/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    # The token is revoked server-side (in-memory denylist) as well as discarded by the client
    revoke_token(credentials.credentials)
    return {"message": "Logged out"}
