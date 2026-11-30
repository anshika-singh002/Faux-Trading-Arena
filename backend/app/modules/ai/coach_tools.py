"""
What the chatbot may look up. Every tool is READ-ONLY and bound to the signed-in
user on the server: the model never supplies a user id and cannot place, change
or cancel anything. No names, email addresses or account ids are returned, because
tool results are sent to the AI provider.
"""
import logging

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, Transaction
from app.models.position import Position
from app.models.user import User
from app.modules.market_data import live, risk

logger = logging.getLogger(__name__)


def _symbol_tool(name: str, description: str) -> dict:
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {"symbol": {"type": "string", "description": "NSE ticker such as TCS, SBIN or RELIANCE"}},
            "required": ["symbol"],
        },
    }


def _plain_tool(name: str, description: str) -> dict:
    return {"type": "function", "name": name, "description": description,
            "parameters": {"type": "object", "properties": {}}}


TOOLS = [
    _symbol_tool("get_stock", "Live quote, technical indicators, rules-based risk check and recent headlines for one stock."),
    _plain_tool("get_my_portfolio", "The user's virtual cash, holdings, profit and loss, open orders and recent trades."),
    _plain_tool("get_market_overview", "Index levels, whether the market is open, and today's biggest gainers and losers."),
    _symbol_tool("get_risk_forecast", "Model estimate of whether a stock's volatility will rise over the next 10 trading days (10 stocks only)."),
    _symbol_tool("get_direction_signals", "Experimental UP/DOWN and BUY/HOLD/SELL model signals (10 stocks only). They are close to random."),
]


def _resolve(symbol: str) -> str | None:
    from app.modules.ai.coach import _find_symbols

    wanted = str(symbol or "").strip().upper()
    if wanted in live.STOCK_TICKERS:
        return wanted
    found = _find_symbols(str(symbol or ""))          # company names such as "Infosys"
    return found[0] if found else None


async def get_stock(symbol: str, user: User, db: AsyncSession) -> dict:
    from app.modules.ai.coach import _technicals
    from app.modules.ai.router import _live_headlines

    sym = _resolve(symbol)
    if not sym:
        return {"error": f"'{symbol}' is not one of the stocks this app covers (Nifty 50 plus Aditya Birla Capital)."}
    out: dict = {"symbol": sym, "name": live.STOCK_NAMES.get(sym), "sector": live.STOCK_SECTORS.get(sym)}
    out["quote"] = live.get_full_quote(sym) or "live quote unavailable right now"
    tech = _technicals(sym)
    if tech:
        out["technicals"] = {k: round(v, 2) for k, v in tech.items()}
    report = risk.assess(sym)
    if report["available"]:
        out["risk_check"] = {"level": report["level"], "kind": report["kind"],
                             "reasons": [r["text"] for r in report["reasons"]]}
    headlines = await _live_headlines(sym, 4)
    if headlines:
        out["recent_headlines_untrusted_text"] = [
            {"title": h["title"], "source": h["source"], "published": h["published_at"]} for h in headlines
        ]
    return out


async def get_my_portfolio(user: User, db: AsyncSession) -> dict:
    positions = (await db.execute(select(Position).where(Position.user_id == user.id))).scalars().all()
    cash = float(user.virtual_balance)
    holdings = []
    for p in positions:
        avg, qty = float(p.avg_cost), float(p.quantity)
        price = float(live.get_price(p.symbol) or avg)
        holdings.append({
            "symbol": p.symbol, "sector": live.STOCK_SECTORS.get(p.symbol, "Other"), "quantity": qty,
            "average_cost": round(avg, 2), "current_price": round(price, 2), "value": round(qty * price, 2),
            "unrealised_pnl": round((price - avg) * qty, 2), "unrealised_pnl_percent": round((price / avg - 1) * 100, 2),
        })
    total = cash + sum(h["value"] for h in holdings)
    for h in holdings:
        h["percent_of_portfolio"] = round(h["value"] / total * 100, 1) if total else 0.0

    open_orders = (await db.execute(
        select(Order).where(Order.user_id == user.id, Order.status == "open").limit(20)
    )).scalars().all()
    trades = (await db.execute(
        select(Transaction).where(Transaction.user_id == user.id).order_by(desc(Transaction.created_at)).limit(10)
    )).scalars().all()
    realized = (await db.execute(
        select(func.coalesce(func.sum(Transaction.realized_pnl), 0)).where(Transaction.user_id == user.id)
    )).scalar_one()
    return {
        "currency": "INR (virtual money)",
        "cash": cash, "total_value": round(total, 2), "realised_pnl": float(realized), "holdings": holdings,
        "open_limit_orders": [
            {"symbol": o.symbol, "side": o.side, "quantity": float(o.quantity), "limit_price": float(o.price or 0)}
            for o in open_orders
        ],
        "recent_trades": [
            {"symbol": t.symbol, "side": t.side, "quantity": float(t.quantity), "price": float(t.price),
             "fee": float(t.fees), "realised_pnl": None if t.realized_pnl is None else float(t.realized_pnl),
             "date": t.created_at.date().isoformat()}
            for t in trades
        ],
    }


async def get_market_overview(user: User, db: AsyncSession) -> dict:
    indices = {}
    for key, (name, _) in live.INDEX_TICKERS.items():
        quote = live.get_live_quote(key)
        if quote:
            indices[name] = {"value": quote["price"], "change_percent": round(live.day_change_percent(key) or 0, 2)}
    moves = sorted(
        ((s, pct) for s in live.STOCK_TICKERS if (pct := live.day_change_percent(s)) is not None),
        key=lambda kv: kv[1], reverse=True,
    )
    return {
        "status": live.market_status(),
        "indices": indices or "live index data unavailable right now",
        "top_gainers": [{"symbol": s, "change_percent": round(p, 2)} for s, p in moves[:5] if p > 0],
        "top_losers": [{"symbol": s, "change_percent": round(p, 2)} for s, p in moves[::-1][:5] if p < 0],
    }


async def get_risk_forecast(symbol: str, user: User, db: AsyncSession) -> dict:
    from app.modules.ai.ml_service import risk_forecast_service

    sym = _resolve(symbol)
    row = risk_forecast_service.predict(sym) if sym else None
    if row is None:
        return {"error": "No risk forecast for this stock right now (the model covers 10 stocks and needs live price history)."}
    m = risk_forecast_service.metrics
    return {**row, "how_reliable": {
        "held_out_accuracy": m.get("test_accuracy"), "baseline_accuracy": m.get("baseline_accuracy_majority_class"),
        "meaning": "Forecasts whether daily price swings get bigger. It says nothing about direction.",
    }}


async def get_direction_signals(symbol: str, user: User, db: AsyncSession) -> dict:
    from app.modules.ai.ml_service import model1_service
    from app.modules.ai.service import ai_service

    sym = _resolve(symbol)
    price = live.get_price(sym) if sym else None
    if not sym or sym not in live.AI_SYMBOLS or not price:
        return {"error": "No direction signals for this stock right now (the models cover 10 stocks)."}
    up_down = model1_service.predict(sym, price)
    three_way = await ai_service.get_prediction(symbol=sym, current_price=price)
    return {
        "symbol": sym,
        "model_1": {"signal": up_down.direction, "probability_up": up_down.p_up} if up_down.is_live else "unavailable",
        "model_2": "unavailable" if three_way.is_mock else {"signal": three_way.direction, "probabilities": three_way.probabilities},
        "warning": "On unseen data both models were about as accurate as guessing. Never present these as a reason to trade.",
    }


_RUNNERS = {
    "get_stock": get_stock,
    "get_my_portfolio": get_my_portfolio,
    "get_market_overview": get_market_overview,
    "get_risk_forecast": get_risk_forecast,
    "get_direction_signals": get_direction_signals,
}
_NEEDS_SYMBOL = {"get_stock", "get_risk_forecast", "get_direction_signals"}


def runner_for(user: User, db: AsyncSession):
    """A tool executor bound to one signed-in user. Failures become error results, never exceptions."""

    async def run(name: str, arguments: dict) -> dict:
        tool = _RUNNERS.get(name)
        if tool is None:
            return {"error": f"Unknown tool {name}"}
        try:
            if name in _NEEDS_SYMBOL:
                return await tool(str(arguments.get("symbol", ""))[:60], user, db)
            return await tool(user, db)
        except Exception:
            logger.exception("Coach tool %s failed", name)
            return {"error": "That information could not be loaded."}

    return run
