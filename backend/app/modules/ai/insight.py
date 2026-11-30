"""Portfolio insight computed from the user's actual holdings (facts, not a model forecast)."""
from datetime import datetime, timezone

from app.modules.ai.service import InsightResult
from app.modules.market_data.live import STOCK_SECTORS

SINGLE_STOCK_LIMIT = 25      # percent of the portfolio
SECTOR_LIMIT = 50


def portfolio_insight(positions: list[dict], cash: float) -> InsightResult:
    """`positions` need symbol and market_value."""
    total = cash + sum(p["market_value"] for p in positions)
    share = (lambda value: value / total * 100) if total > 0 else (lambda value: 0.0)
    factors = [f"Cash: {share(cash):.1f}% of the portfolio", f"Holdings: {len(positions)}"]
    flags: list[str] = []

    if not positions:
        title = "No holdings yet"
        summary = f"All of your \u20b9{total:,.0f} is in cash."
    else:
        largest = max(positions, key=lambda p: p["market_value"])
        sectors: dict[str, float] = {}
        for p in positions:
            name = STOCK_SECTORS.get(p["symbol"], "Other")
            sectors[name] = sectors.get(name, 0.0) + p["market_value"]
        sector, sector_value = max(sectors.items(), key=lambda kv: kv[1])
        title = "Portfolio summary"
        summary = (
            f"{len(positions)} holding(s) in a portfolio worth \u20b9{total:,.0f}. "
            f"Largest holding: {largest['symbol']} at {share(largest['market_value']):.1f}%. "
            f"Largest sector: {sector} at {share(sector_value):.1f}%."
        )
        factors.append(f"Sectors held: {len(sectors)}")
        if share(largest["market_value"]) > SINGLE_STOCK_LIMIT:
            flags.append(f"{largest['symbol']} is more than {SINGLE_STOCK_LIMIT}% of the portfolio, so one stock drives your results.")
        if share(sector_value) > SECTOR_LIMIT:
            flags.append(f"More than {SECTOR_LIMIT}% is in {sector}.")

    return InsightResult(
        insight_type="portfolio_advice", title=title, summary=summary,
        detail=" ".join(flags) or "No concentration limits are exceeded.",
        confidence="high", confidence_score=1.0, status="available", factors=factors,
        generated_at=datetime.now(timezone.utc).isoformat(), is_mock=False,
    )
