from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User

router = APIRouter()


class UserProfile(BaseModel):
    id: str
    email: str
    username: str
    display_name: str
    avatar_url: str | None
    virtual_balance: float
    level: int
    xp: int
    is_verified: bool

    model_config = {"from_attributes": True}


@router.get("/me", response_model=UserProfile)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me")
async def update_me(
    display_name: str | None = Query(None, min_length=1, max_length=50),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if display_name is not None:
        from app.modules.auth.router import DEMO_EMAIL
        if current_user.email == DEMO_EMAIL:
            raise HTTPException(status_code=403, detail="The shared demo account's profile cannot be edited")
        name = display_name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="Display name cannot be blank")
        current_user.display_name = name
        await db.flush()
    return {"message": "Updated"}
