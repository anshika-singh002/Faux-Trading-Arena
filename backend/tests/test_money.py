"""Exact money handling."""
from decimal import Decimal

from app.core.money import D, money, trade_amounts


def test_floats_convert_by_their_written_value():
    assert D(0.1) + D(0.2) == Decimal("0.3")          # 0.30000000000000004 in float
    assert money(2.675) == Decimal("2.68")            # round() gives 2.67 for the float


def test_trade_values_never_round_in_the_traders_favour():
    buy, _ = trade_amounts("buy", "40.00", "0.0001", 0.001)
    sell, _ = trade_amounts("sell", "40.00", "0.0001", 0.001)
    assert buy == Decimal("0.01")                     # a tiny buy is never free
    assert sell == Decimal("0.00")


def test_fee_is_whole_paise():
    total, fee = trade_amounts("buy", "2601.50", "10.5", 0.001)
    assert (total, fee) == (Decimal("27315.75"), Decimal("27.32"))
