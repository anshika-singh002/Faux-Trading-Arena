from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.models.strategy import Strategy, Backtest

router = APIRouter()

INDICATORS = {"price", "sma_20", "sma_50", "sma_200", "ema_12", "ema_26", "rsi_14", "macd", "volume",
              "bollinger_upper", "bollinger_lower", "atr"}
OPERATORS = {"crosses_above", "crosses_below", "greater_than", "less_than", "equals"}
ACTIONS = {"buy", "sell"}
SIZE_TYPES = {"percent_portfolio", "percent_cash", "fixed_amount"}


def _get(rule: dict, snake: str, default=None):
    """Rules arrive snake_case (API) or camelCase (the frontend builder)."""
    if snake in rule:
        return rule[snake]
    head, *rest = snake.split("_")
    return rule.get(head + "".join(p.title() for p in rest), default)


def _one_of(value, allowed: set) -> bool:
    return isinstance(value, str) and value in allowed      # lists and objects are unhashable


def _is_number(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return -1e15 <= value <= 1e15                            # False for NaN, infinity and absurd sizes


def _storable(value, depth: int = 0) -> bool:
    """Everything in a rule is saved and sent back, so it must be representable as JSON."""
    if depth > 4:
        return False
    if isinstance(value, dict):
        return all(_storable(v, depth + 1) for v in value.values())
    if isinstance(value, list):
        return all(_storable(v, depth + 1) for v in value)
    return value is None or isinstance(value, (str, bool)) or _is_number(value)


def validate_rule(rule: dict, n: int) -> None:
    where = f"Rule {n}"
    if not _storable(rule):
        raise ValueError(f"{where}: contains a value that is not allowed")
    if not _one_of(_get(rule, "indicator"), INDICATORS):
        raise ValueError(f"{where}: unknown indicator {_get(rule, 'indicator')!r}")
    if not _one_of(_get(rule, "operator"), OPERATORS):
        raise ValueError(f"{where}: unknown operator {_get(rule, 'operator')!r}")
    if not _one_of(_get(rule, "action"), ACTIONS):
        raise ValueError(f"{where}: action must be buy or sell")
    value = _get(rule, "value")
    if not (_is_number(value) or _one_of(value, INDICATORS)):
        raise ValueError(f"{where}: value must be a number or an indicator name")
    size_type = _get(rule, "position_size_type", "percent_cash")
    if not _one_of(size_type, SIZE_TYPES):
        raise ValueError(f"{where}: unknown position size type {size_type!r}")
    size = _get(rule, "position_size_value", 100)
    if not _is_number(size) or not (0 < size <= 1_000_000_000):
        raise ValueError(f"{where}: position size must be a positive number")
    if size_type != "fixed_amount" and size > 100:
        raise ValueError(f"{where}: a percentage position size cannot exceed 100")


class StrategyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: Optional[str] = Field(default=None, max_length=1000)
    symbol: Optional[str] = Field(default=None, max_length=20)
    rules: list[dict] = Field(max_length=20)
    is_public: bool = False

    @field_validator("rules")
    @classmethod
    def _rules_valid(cls, rules: list[dict]) -> list[dict]:
        for i, rule in enumerate(rules, 1):
            validate_rule(rule, i)
        return rules


class StrategyOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    symbol: Optional[str]
    rules: list
    is_active: bool
    is_public: bool
    created_at: datetime

    model_config = {"from_attributes": True}


@router.get("", response_model=list[StrategyOut], include_in_schema=False)
@router.get("/", response_model=list[StrategyOut])
async def list_strategies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Strategy).where(Strategy.user_id == current_user.id)
    )
    return result.scalars().all()


@router.post("", response_model=StrategyOut, status_code=201, include_in_schema=False)
@router.post("/", response_model=StrategyOut, status_code=201)
async def create_strategy(
    payload: StrategyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    strategy = Strategy(
        user_id=current_user.id,
        name=payload.name,
        description=payload.description,
        symbol=payload.symbol,
        rules=payload.rules,
        is_public=payload.is_public,
    )
    db.add(strategy)
    await db.flush()
    await db.refresh(strategy)
    return strategy


@router.delete("/{strategy_id}", status_code=204)
async def delete_strategy(
    strategy_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Strategy).where(
            Strategy.id == strategy_id,
            Strategy.user_id == current_user.id,
        )
    )
    strategy = result.scalar_one_or_none()
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    # Backtests reference the strategy (NOT NULL foreign key), so they go first
    await db.execute(delete(Backtest).where(Backtest.strategy_id == strategy_id))
    await db.execute(delete(Strategy).where(Strategy.id == strategy_id))
