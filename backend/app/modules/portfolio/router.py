"""
Portfolio router — all P&L calculated server-side from database state.
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from pydantic import BaseModel
from typing import Optional

from app.core.config import settings
from app.core.database import get_db
from app.core.money import D, ZERO, money
from app.core.security import get_current_user
from app.models.user import User
from app.models.order import Order, Transaction
from app.models.position import Position
from app.models.notification import Notification
from app.models.snapshot import PortfolioSnapshot
from app.modules.market_data.live import get_price, STOCK_SECTORS
from app.modules.portfolio.snapshots import record_snapshot, today_ist


def get_sector(symbol: str) -> str:
    return STOCK_SECTORS.get(symbol, "Other")

router = APIRouter()


class PositionOut(BaseModel):
    symbol: str
    quantity: float
    avg_cost: float
    cost_basis: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    realized_pnl: float
    weight: float


class PortfolioSummary(BaseModel):
    total_value: float
    cash: float
    invested: float
    total_return: float
    total_return_percent: float
    unrealized_pnl: float
    realized_pnl: float
    positions: list[PositionOut]


@router.get("", response_model=PortfolioSummary, include_in_schema=False)
@router.get("/", response_model=PortfolioSummary)
async def get_portfolio(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Position).where(Position.user_id == current_user.id)
    )
    positions = result.scalars().all()

    pos_out = []
    total_invested = ZERO
    total_market_value = ZERO
    total_unrealized_pnl = ZERO

    for p in positions:
        current_price = D(get_price(p.symbol) or p.avg_cost)
        market_value = money(p.quantity * current_price)
        unrealized_pnl = market_value - p.cost_basis
        unrealized_pnl_pct = (unrealized_pnl / p.cost_basis * 100) if p.cost_basis > 0 else 0

        total_invested += p.cost_basis
        total_market_value += market_value
        total_unrealized_pnl += unrealized_pnl

        pos_out.append(PositionOut(
            symbol=p.symbol,
            quantity=p.quantity,
            avg_cost=p.avg_cost,
            cost_basis=p.cost_basis,
            current_price=current_price,
            market_value=market_value,
            unrealized_pnl=unrealized_pnl,
            unrealized_pnl_percent=unrealized_pnl_pct,
            realized_pnl=p.realized_pnl,
            weight=0,  # filled below
        ))

    # Realized P&L comes from the transaction log: closed positions are deleted, their P&L must survive
    total_realized_pnl = D((await db.execute(
        select(func.coalesce(func.sum(Transaction.realized_pnl), 0)).where(Transaction.user_id == current_user.id)
    )).scalar_one())

    total_value = D(current_user.virtual_balance) + total_market_value
    initial_balance = money(settings.INITIAL_VIRTUAL_BALANCE)
    await record_snapshot(db, current_user)

    # Calculate weights
    if total_value > 0:
        for p in pos_out:
            p.weight = p.market_value / float(total_value) * 100

    total_return = total_value - initial_balance
    total_return_pct = (total_return / initial_balance) * 100

    return PortfolioSummary(
        total_value=total_value,
        cash=current_user.virtual_balance,
        invested=total_invested,
        total_return=total_return,
        total_return_percent=total_return_pct,
        unrealized_pnl=total_unrealized_pnl,
        realized_pnl=total_realized_pnl,
        positions=pos_out,
    )


@router.post("/reset")
async def reset_portfolio(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Wipe positions, orders and transactions and restore the starting balance."""
    from app.modules.trading.locks import user_lock
    from app.modules.auth.router import DEMO_EMAIL

    if current_user.email == DEMO_EMAIL:
        raise HTTPException(status_code=403, detail="The shared demo account cannot be reset. Create your own account to start fresh.")

    async with user_lock(current_user.id):
        for model in (Position, Transaction, Order, Notification, PortfolioSnapshot):
            await db.execute(delete(model).where(model.user_id == current_user.id))
        current_user.virtual_balance = money(settings.INITIAL_VIRTUAL_BALANCE)
        await db.commit()
    return {"virtual_balance": current_user.virtual_balance}


class HistoryPoint(BaseModel):
    date: str
    value: float


@router.get("/history", response_model=list[HistoryPoint])
async def get_portfolio_history(
    days: int = Query(90, ge=1, le=730),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Daily portfolio value, starting from the account's opening balance."""
    await record_snapshot(db, current_user)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
    snaps = (await db.execute(
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.user_id == current_user.id, PortfolioSnapshot.day >= cutoff)
        .order_by(PortfolioSnapshot.day)
    )).scalars().all()
    points = [HistoryPoint(date=s.day, value=round(s.total_value, 2)) for s in snaps]
    opened = current_user.created_at.strftime("%Y-%m-%d") if current_user.created_at else today_ist()
    if opened >= cutoff and (not points or points[0].date > opened):
        points.insert(0, HistoryPoint(date=opened, value=settings.INITIAL_VIRTUAL_BALANCE))
    return points


# ── Risky stocks analysis ─────────────────────────────────────────────────────

def _real_volatility(symbol: str):
    """Annualised volatility of the last 60 sessions from real prices, or None if unavailable."""
    from app.modules.market_data import live

    df = live.get_daily(symbol)
    if df is None or len(df) < 30:
        return None
    return float(df["close"].pct_change().dropna().tail(60).std() * (252 ** 0.5))


class RiskyPositionOut(BaseModel):
    symbol: str
    risk_level: str          # "high" | "medium" | "low"
    risk_reason: str
    weight: float
    unrealized_pnl_percent: float
    current_price: float


class RiskSummaryOut(BaseModel):
    has_risk: bool
    overall_risk: str        # "high" | "medium" | "low"
    risky_positions: list[RiskyPositionOut]
    warnings: list[str]
    sector_concentration: dict[str, float]   # sector → total weight %


@router.get("/risk", response_model=RiskSummaryOut)
async def get_portfolio_risk(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Analyse the user's current portfolio for risk signals:
    - Positions with high unrealized loss (> 10%)
    - Overweight positions (> 30% of portfolio)
    - Sector concentration (> 50% in one sector)
    - High-volatility stocks
    """
    result = await db.execute(
        select(Position).where(Position.user_id == current_user.id)
    )
    positions = result.scalars().all()

    if not positions:
        return RiskSummaryOut(
            has_risk=False, overall_risk="low",
            risky_positions=[], warnings=[],
            sector_concentration={},
        )

    # Risk analysis is statistics, not bookkeeping, so it works in floats
    cash = float(current_user.virtual_balance)

    def holding(p: Position) -> tuple[float, float]:
        price = float(get_price(p.symbol) or p.avg_cost)
        return price, float(p.quantity) * price

    total_value = cash + sum(holding(p)[1] for p in positions)
    warnings: list[str] = []
    risky: list[RiskyPositionOut] = []

    # Sector concentration
    sector_weights: dict[str, float] = {}
    for p in positions:
        _, mv = holding(p)
        weight = (mv / total_value * 100) if total_value > 0 else 0
        sector = get_sector(p.symbol)
        sector_weights[sector] = sector_weights.get(sector, 0) + weight

    for sector, sw in sector_weights.items():
        if sw > 50:
            warnings.append(f"High sector concentration: {sw:.1f}% in {sector}")

    # Per-position checks
    for p in positions:
        price, mv = holding(p)
        weight = (mv / total_value * 100) if total_value > 0 else 0
        cost = float(p.cost_basis if p.cost_basis > 0 else p.avg_cost * p.quantity)
        unrealized_pct = ((mv - cost) / cost * 100) if cost > 0 else 0

        reasons = []
        risk_level = "low"

        # Loss threshold
        if unrealized_pct < -15:
            reasons.append(f"Down {unrealized_pct:.1f}% — significant loss")
            risk_level = "high"
        elif unrealized_pct < -8:
            reasons.append(f"Down {unrealized_pct:.1f}% — moderate loss")
            risk_level = "medium"

        # Overweight
        if weight > 35:
            reasons.append(f"Overweight: {weight:.1f}% of portfolio")
            risk_level = "high"
        elif weight > 25:
            reasons.append(f"Heavy position: {weight:.1f}% of portfolio")
            if risk_level == "low":
                risk_level = "medium"

        # High volatility stock
        vol = _real_volatility(p.symbol)
        if vol and vol > 0.40:
            reasons.append(f"High-volatility stock ({int(vol*100)}% annualised, last 60 sessions)")
            if risk_level == "low":
                risk_level = "medium"

        if reasons:
            risky.append(RiskyPositionOut(
                symbol=p.symbol,
                risk_level=risk_level,
                risk_reason=" · ".join(reasons),
                weight=round(weight, 1),
                unrealized_pnl_percent=round(unrealized_pct, 2),
                current_price=price,
            ))

    # Overall risk
    if any(r.risk_level == "high" for r in risky) or any("concentration" in w for w in warnings):
        overall = "high"
    elif risky or warnings:
        overall = "medium"
    else:
        overall = "low"

    # Add cash-heavy warning
    cash_weight = (cash / total_value * 100) if total_value > 0 else 100
    if cash_weight > 70 and positions:
        warnings.append(f"Portfolio is {cash_weight:.0f}% cash — consider deploying more capital")

    return RiskSummaryOut(
        has_risk=bool(risky or warnings),
        overall_risk=overall,
        risky_positions=risky,
        warnings=warnings,
        sector_concentration={k: round(v, 1) for k, v in sector_weights.items()},
    )
