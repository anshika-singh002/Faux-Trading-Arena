import uuid
from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import String, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.core.money import Money, Price, Quantity


def utcnow():
    return datetime.now(timezone.utc)


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint("side IN ('buy', 'sell')", name="ck_order_side"),
        CheckConstraint(
            "order_type IN ('market', 'limit', 'stop', 'stop_limit')",
            name="ck_order_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'open', 'partial', 'filled', 'cancelled', 'rejected', 'expired')",
            name="ck_order_status",
        ),
        CheckConstraint("quantity > 0", name="ck_order_qty_positive"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    order_type: Mapped[str] = mapped_column(String(20), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Quantity, nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(Quantity, default=0)
    price: Mapped[Decimal | None] = mapped_column(Price, nullable=True)       # limit price
    stop_price: Mapped[Decimal | None] = mapped_column(Price, nullable=True)
    avg_fill_price: Mapped[Decimal | None] = mapped_column(Price, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    estimated_total: Mapped[Decimal] = mapped_column(Money, default=0)
    estimated_fees: Mapped[Decimal] = mapped_column(Money, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    filled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", back_populates="orders")
    transactions = relationship("Transaction", back_populates="order")


class Transaction(Base):
    """Represents an actual fill (executed trade)."""
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id: Mapped[str] = mapped_column(String(36), ForeignKey("orders.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Quantity, nullable=False)
    price: Mapped[Decimal] = mapped_column(Price, nullable=False)
    fees: Mapped[Decimal] = mapped_column(Money, default=0)
    total: Mapped[Decimal] = mapped_column(Money, nullable=False)
    realized_pnl: Mapped[Decimal | None] = mapped_column(Money, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)

    # Relationships
    order = relationship("Order", back_populates="transactions")
