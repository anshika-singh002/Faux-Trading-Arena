"""Daily portfolio valuations so the performance chart shows real history."""
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.money import D, ZERO, money
from app.models.position import Position
from app.models.snapshot import PortfolioSnapshot
from app.models.user import User
from app.modules.market_data.live import get_price

IST = ZoneInfo("Asia/Kolkata")


def today_ist() -> str:
    return datetime.now(IST).strftime("%Y-%m-%d")


async def record_snapshot(db: AsyncSession, user: User) -> None:
    """Create or update today's snapshot with the user's current valuation."""
    positions = (await db.execute(select(Position).where(Position.user_id == user.id))).scalars().all()
    holdings = sum(
        (money(D(p.quantity) * D(get_price(p.symbol) or p.avg_cost)) for p in positions), ZERO
    )
    cash = money(user.virtual_balance)
    total = cash + holdings

    # One atomic upsert: pages load the portfolio several times at once, and two
    # "check, then insert" requests would both try to create today's row
    insert = postgresql_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    statement = insert(PortfolioSnapshot).values(
        id=str(uuid.uuid4()), user_id=user.id, day=today_ist(), total_value=total, cash=cash,
    )
    await db.flush()
    await db.execute(statement.on_conflict_do_update(
        index_elements=["user_id", "day"],
        set_={"total_value": statement.excluded.total_value, "cash": statement.excluded.cash},
    ))
