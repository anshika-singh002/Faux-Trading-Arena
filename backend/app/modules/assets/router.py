"""
Asset directory for the tradable universe (Nifty 50 + ABCAPITAL), served from the same
live universe the market and trading modules use, so it never disagrees with them.
"""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from app.modules.market_data import live

router = APIRouter()


class AssetOut(BaseModel):
    symbol: str
    name: str
    asset_type: str = "stock"
    sector: Optional[str] = None
    exchange: str = "NSE"
    currency: str = "INR"
    ai_supported: bool = False


class QuoteOut(BaseModel):
    symbol: str
    price: float
    previous_close: Optional[float] = None
    change: float
    change_percent: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    volume: Optional[int] = None
    avg_volume: Optional[int] = None
    market_cap: Optional[float] = None
    pe: Optional[float] = None
    eps: Optional[float] = None
    week52_high: Optional[float] = None
    week52_low: Optional[float] = None
    is_live: bool = True


def _asset(symbol: str) -> AssetOut:
    return AssetOut(
        symbol=symbol, name=live.STOCK_NAMES[symbol], sector=live.STOCK_SECTORS.get(symbol),
        ai_supported=symbol in live.AI_SYMBOLS,
    )


@router.get("/", response_model=list[AssetOut])
async def list_assets(
    q: Optional[str] = Query(None, max_length=50),
    sector: Optional[str] = Query(None, max_length=50),
):
    """Search the universe by symbol/name, optionally within one sector."""
    needle = (q or "").strip().lower()
    out = []
    for symbol in live.STOCK_TICKERS:
        a = _asset(symbol)
        if needle and needle not in a.symbol.lower() and needle not in a.name.lower():
            continue
        if sector and (a.sector or "").lower() != sector.lower():
            continue
        out.append(a)
    return out


@router.get("/{symbol}", response_model=AssetOut)
async def get_asset(symbol: str):
    symbol = symbol.upper()
    if symbol not in live.STOCK_TICKERS:
        raise HTTPException(status_code=404, detail="Asset not found")
    return _asset(symbol)


@router.get("/{symbol}/quote", response_model=QuoteOut)
async def get_asset_quote(symbol: str):
    symbol = symbol.upper()
    if symbol not in live.STOCK_TICKERS:
        raise HTTPException(status_code=404, detail="Asset not found")
    full = live.get_full_quote(symbol)
    if full is None:
        raise HTTPException(status_code=503, detail=f"Live quote for {symbol} is unavailable right now")
    return QuoteOut(**full)
