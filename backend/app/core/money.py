"""
Exact money and quantity handling.

Account data is held as `decimal.Decimal` in Python and as scaled integers in the
database, so no binary floating point ever touches a balance (SQLite has no exact
decimal type, and the same integers work unchanged on PostgreSQL):

    Money     2 places   balances, trade values, fees, P&L          (paise)
    Price     4 places   quoted and fill prices
    Quantity  4 places   share quantities
    UnitCost  8 places   average cost per share (a derived ratio)

Rounding of trade values never favours the trader: a buy's value rounds up to the
paisa and a sell's rounds down, so tiny orders cannot create money.

Market-data and analytics code (charts, indicators, backtests, ML) stays in float.
Convert at the boundary with D().
"""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP

from sqlalchemy import BigInteger
from sqlalchemy.types import TypeDecorator

MONEY_PLACES = 2
PRICE_PLACES = 4
QUANTITY_PLACES = 4
UNIT_COST_PLACES = 8

ZERO = Decimal(0)


def D(value) -> Decimal:
    """Decimal from a Decimal, int, str or float. Floats use their shortest repr (0.1 -> Decimal('0.1'))."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        return Decimal(repr(float(value)))   # float() also normalises numpy float types
    return Decimal(value)


def to_places(value, places: int, rounding=ROUND_HALF_UP) -> Decimal:
    return D(value).quantize(Decimal(1).scaleb(-places), rounding=rounding)


def money(value) -> Decimal:
    return to_places(value, MONEY_PLACES)


def trade_amounts(side: str, price, quantity, fee_rate) -> tuple[Decimal, Decimal]:
    """(trade value, fee) in paise for a fill. Buys round the value up, sells round it down."""
    rounding = ROUND_CEILING if side == "buy" else ROUND_FLOOR
    total = to_places(D(price) * D(quantity), MONEY_PLACES, rounding)
    return total, money(total * D(fee_rate))


class FixedPoint(TypeDecorator):
    """A Decimal with a fixed number of places, stored as an integer count of 10^-places."""

    impl = BigInteger
    cache_ok = True
    places = MONEY_PLACES

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return int(to_places(value, self.places).scaleb(self.places))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return Decimal(int(value)).scaleb(-self.places)

    def coerce_compared_value(self, op, value):
        # Literals compared with or combined with these columns are scaled the same way
        return self


class Money(FixedPoint):
    cache_ok = True
    places = MONEY_PLACES


class Price(FixedPoint):
    cache_ok = True
    places = PRICE_PLACES


class Quantity(FixedPoint):
    cache_ok = True
    places = QUANTITY_PLACES


class UnitCost(FixedPoint):
    cache_ok = True
    places = UNIT_COST_PLACES
