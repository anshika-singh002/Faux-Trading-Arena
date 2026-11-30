import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import String, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.core.money import Money, Quantity, UnitCost


def utcnow():
    return datetime.now(timezone.utc)


class Position(Base):
    """Open position for a user in a specific asset."""
    __tablename__ = "positions"

    __table_args__ = (
        UniqueConstraint("user_id", "symbol", name="uq_position_user_symbol"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    quantity: Mapped[Decimal] = mapped_column(Quantity, nullable=False, default=0)
    avg_cost: Mapped[Decimal] = mapped_column(UnitCost, nullable=False, default=0)    # cost_basis / quantity
    cost_basis: Mapped[Decimal] = mapped_column(Money, nullable=False, default=0)     # what the holding cost, exact
    realized_pnl: Mapped[Decimal] = mapped_column(Money, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    user = relationship("User", back_populates="positions")
