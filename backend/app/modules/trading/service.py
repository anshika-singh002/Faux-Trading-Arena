"""
Trading Engine — all order validation and execution happens server-side.
The frontend is NEVER trusted for balance or position calculations.

Money rules (exact decimals, see app/core/money.py)
  * prices are rounded to the paisa, quantities to 4 decimals (MIN_ORDER_QUANTITY);
  * trade values never round in the trader's favour (buys up, sells down);
  * open limit orders RESERVE their cash (buys) or shares (sells), so the same
    funds cannot be committed twice;
  * market orders fill at the quote moved against the trader by SLIPPAGE_PERCENT;
  * a position's cost basis includes the buy fee, and a sell's realized P&L is net of
    the sell fee, so realized P&L reconciles to the paisa with the cash gained or lost.
"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException

from app.models.order import Order, Transaction
from app.models.position import Position
from app.models.user import User
from app.core.config import settings
from app.core.money import D, QUANTITY_PLACES, ZERO, money, to_places, trade_amounts, MONEY_PLACES, UNIT_COST_PLACES

SUPPORTED_ORDER_TYPES = ("market", "limit")
SUPPORTED_SIDES = ("buy", "sell")


def round_price(value) -> Decimal:
    """A tradable price: whole paise."""
    return to_places(value, MONEY_PLACES)


class TradingEngine:

    @staticmethod
    async def reserved_cash(db: AsyncSession, user_id: str) -> Decimal:
        """Cash (cost + fees) tied up by this user's open limit buy orders."""
        row = (await db.execute(
            select(
                func.coalesce(func.sum(Order.estimated_total), 0),
                func.coalesce(func.sum(Order.estimated_fees), 0),
            ).where(Order.user_id == user_id, Order.status == "open", Order.side == "buy")
        )).one()
        return D(row[0]) + D(row[1])

    @staticmethod
    async def reserved_shares(db: AsyncSession, user_id: str, symbol: str) -> Decimal:
        """Shares of `symbol` tied up by this user's open limit sell orders."""
        result = await db.execute(
            select(func.coalesce(func.sum(Order.quantity), 0)).where(
                Order.user_id == user_id, Order.status == "open",
                Order.side == "sell", Order.symbol == symbol,
            )
        )
        return D(result.scalar_one())

    @staticmethod
    async def place_order(
        db: AsyncSession,
        user: User,
        symbol: str,
        side: str,          # "buy" | "sell"
        order_type: str,    # "market" | "limit"
        quantity: float,
        price: Optional[float],  # required for limit orders
        mock_market_price: float,
    ) -> Order:
        """
        Validates and places a virtual order.
        All balance and position checks are done here — never on the client.
        """
        if side not in SUPPORTED_SIDES:
            raise HTTPException(status_code=400, detail="Invalid order side")
        if order_type not in SUPPORTED_ORDER_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported order type '{order_type}'. Use one of: {', '.join(SUPPORTED_ORDER_TYPES)}",
            )
        if quantity is None or quantity != quantity or quantity <= 0:   # also rejects NaN
            raise HTTPException(status_code=400, detail="Quantity must be positive")
        quantity = to_places(quantity, QUANTITY_PLACES)
        if quantity < D(settings.MIN_ORDER_QUANTITY):
            raise HTTPException(
                status_code=400, detail=f"Minimum order quantity is {settings.MIN_ORDER_QUANTITY:g}"
            )

        if order_type == "limit":
            if price is None or price != price or price <= 0:
                raise HTTPException(status_code=400, detail="Limit orders require a positive price")
            price = round_price(price)
            if price <= 0:
                raise HTTPException(status_code=400, detail="Limit orders require a positive price")
            exec_price = price
        else:
            price = None
            slip = D(settings.SLIPPAGE_PERCENT)
            exec_price = round_price(D(mock_market_price) * (1 + slip if side == "buy" else 1 - slip))

        total_cost, fee = trade_amounts(side, exec_price, quantity, settings.TRADING_FEE_PERCENT)

        # ---- Server-side balance validation (reserved funds are not spendable) ----
        if side == "buy":
            required = total_cost + fee
            available = D(user.virtual_balance) - D(await TradingEngine.reserved_cash(db, user.id))
            if available < required:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient virtual balance. Required: ₹{required:,.2f}, Available: ₹{max(available, 0):,.2f}",
                )

        # ---- Server-side position validation for sells (reserved shares are not sellable) ----
        if side == "sell":
            position = await TradingEngine._get_position(db, user.id, symbol)
            held = D(position.quantity) if position else ZERO
            available_shares = held - D(await TradingEngine.reserved_shares(db, user.id, symbol))
            if available_shares < quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient shares. Trying to sell {float(quantity):g}, available {float(max(available_shares, ZERO)):g}",
                )

        is_market = order_type == "market"
        order = Order(
            user_id=user.id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            estimated_total=total_cost,
            estimated_fees=fee,
            status="filled" if is_market else "open",
            avg_fill_price=exec_price if is_market else None,
            filled_quantity=quantity if is_market else 0,
            filled_at=datetime.now(timezone.utc) if is_market else None,
        )
        db.add(order)
        await db.flush()

        # Execute market orders immediately
        if is_market:
            await TradingEngine._execute_order(db, user, order, exec_price)

        await db.flush()
        return order

    @staticmethod
    async def _execute_order(
        db: AsyncSession,
        user: User,
        order: Order,
        fill_price: float,
    ) -> Transaction:
        """Execute a filled order: update balance, position, create transaction."""
        fill_price = D(fill_price)
        quantity = D(order.quantity)
        total, fee = trade_amounts(order.side, fill_price, quantity, settings.TRADING_FEE_PERCENT)
        realized_pnl = None
        # A limit order was priced at its limit when placed; record what it actually filled at
        order.estimated_total = total
        order.estimated_fees = fee

        if order.side == "buy":
            user.virtual_balance = money(D(user.virtual_balance) - total - fee)
            # The buy fee is part of what the shares cost, so it is in the cost basis
            await TradingEngine._update_position(db, user.id, order.symbol, quantity, total + fee)

        elif order.side == "sell":
            position = await TradingEngine._get_position(db, user.id, order.symbol)
            if position:
                held = D(position.quantity)
                sold = min(quantity, held)
                basis = D(position.cost_basis)
                # Selling everything removes the whole basis, so no paisa is ever left behind
                cost_removed = basis if sold >= held else money(basis * sold / held)
                realized_pnl = total - fee - cost_removed
                position.realized_pnl = money(D(position.realized_pnl) + realized_pnl)
                position.quantity = held - sold
                position.cost_basis = basis - cost_removed

                if position.quantity <= 0:
                    await db.delete(position)
            user.virtual_balance = money(D(user.virtual_balance) + total - fee)

        tx = Transaction(
            order_id=order.id,
            user_id=user.id,
            symbol=order.symbol,
            side=order.side,
            quantity=quantity,
            price=fill_price,
            fees=fee,
            total=total,
            realized_pnl=realized_pnl,
        )
        db.add(tx)
        await db.flush()
        return tx

    @staticmethod
    async def _get_position(db: AsyncSession, user_id: str, symbol: str) -> Optional[Position]:
        result = await db.execute(
            select(Position).where(
                Position.user_id == user_id,
                Position.symbol == symbol,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def _update_position(
        db: AsyncSession,
        user_id: str,
        symbol: str,
        quantity: Decimal,
        cost: Decimal,        # total paid for these shares, fee included
    ) -> None:
        position = await TradingEngine._get_position(db, user_id, symbol)
        if position:
            # Weighted average: the exact total paid divided by the shares held
            position.quantity = D(position.quantity) + quantity
            position.cost_basis = D(position.cost_basis) + cost
            position.avg_cost = to_places(position.cost_basis / position.quantity, UNIT_COST_PLACES)
        else:
            position = Position(
                user_id=user_id,
                symbol=symbol,
                quantity=quantity,
                avg_cost=to_places(cost / quantity, UNIT_COST_PLACES),
                cost_basis=cost,
                realized_pnl=ZERO,
            )
            db.add(position)

    @staticmethod
    async def cancel_order(db: AsyncSession, user: User, order_id: str) -> Order:
        result = await db.execute(
            select(Order).where(Order.id == order_id, Order.user_id == user.id)
        )
        order = result.scalar_one_or_none()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        if order.status not in ("open", "pending"):
            raise HTTPException(status_code=400, detail=f"Cannot cancel order with status: {order.status}")
        order.status = "cancelled"
        order.updated_at = datetime.now(timezone.utc)
        await db.flush()
        return order
