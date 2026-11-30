from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field, field_validator
from typing import Optional

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.modules.ai.service import ai_service
from app.modules.market_data.live import get_price, STOCK_TICKERS, STOCK_NAMES, AI_SYMBOLS

router = APIRouter()


class PredictionOut(BaseModel):
    symbol: str
    current_price: float
    predicted_price_short: float
    predicted_price_medium: float
    direction: str
    confidence: str
    confidence_score: float
    status: str
    explanation: str
    key_factors: list[str]
    risk_factors: list[str]
    generated_at: str
    is_mock: bool
    probabilities: Optional[dict[str, float]] = None


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[dict] = Field(default_factory=list, max_length=200)   # only used for the demo account
    context: dict = Field(default_factory=dict)

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Message cannot be blank")
        return v


class ChatResponse(BaseModel):
    content: str
    context_used: list[str]
    is_mock: bool
    ai: bool = False          # True when the language model wrote the answer


class ChatStatus(BaseModel):
    ai_enabled: bool
    provider: Optional[str] = None    # "Groq" | "Gemini"
    model: Optional[str] = None
    history_saved: bool


class ChatMessage(BaseModel):
    role: str
    content: str
    timestamp: Optional[str] = None


@router.get("/predict/{symbol}", response_model=PredictionOut)
async def predict(
    symbol: str,
    current_user: User = Depends(get_current_user),
):
    symbol = symbol.upper()
    if symbol not in AI_SYMBOLS:
        raise HTTPException(status_code=404, detail=f"No AI model for {symbol}: the models cover 10 specific stocks")
    price = get_price(symbol)
    result = await ai_service.get_prediction(symbol=symbol, current_price=price) if price else None
    if result is None or result.is_mock:       # never serve placeholder output as a prediction
        raise HTTPException(status_code=503, detail=f"No prediction for {symbol} right now: live price history is unavailable")
    return result.__dict__


@router.get("/model-performance")
async def model_performance(current_user: User = Depends(get_current_user)):
    """
    Honest, held-out scores for both models (measured on data after the training cutoff),
    next to the naive baselines they have to beat. Read from each model's config.json.
    """
    from app.modules.ai.ml_service import MODEL1_CONFIG, MODEL2_CONFIG, MODEL3_CONFIG, _read_json

    c1, c2, c3 = _read_json(MODEL1_CONFIG), _read_json(MODEL2_CONFIG), _read_json(MODEL3_CONFIG)
    m1, m2, m3 = c1.get("metrics", {}), c2.get("metrics", {}), c3.get("metrics", {})
    return {
        "model3": {
            "task": "Will volatility rise over the next 10 days?",
            "base_rate": c3.get("base_rate"),
            "accuracy": m3.get("test_accuracy"), "baseline_accuracy": m3.get("baseline_accuracy_majority_class"),
            "auc": m3.get("test_auc"), "naive_auc": m3.get("naive_single_feature_auc"),
            "walk_forward_auc": m3.get("walk_forward_mean_auc"),
            "top_quintile_rise_rate": m3.get("rise_rate_when_top_quintile"),
            "bottom_quintile_rise_rate": m3.get("rise_rate_when_bottom_quintile"),
            "test_period": f"{m3.get('test_start', '')} to {m3.get('test_end', '')}",
            "samples": m3.get("test_samples"), "evaluation": c3.get("evaluation_protocol"),
        },
        "model1": {
            "task": "5-day direction (UP / DOWN)",
            "accuracy": m1.get("test_accuracy"), "baseline_accuracy": m1.get("baseline_accuracy_always_up"),
            "auc": m1.get("test_auc"), "walk_forward_auc": m1.get("walk_forward_mean_auc"),
            "test_period": f"{m1.get('test_start', '')} to {m1.get('test_end', '')}",
            "samples": m1.get("test_samples"), "evaluation": c1.get("evaluation_protocol"),
        },
        "model2": {
            "task": "5-day BUY / HOLD / SELL (+/-1.5% bands)",
            "accuracy": m2.get("test_accuracy"), "baseline_accuracy": m2.get("baseline_accuracy_majority_class"),
            "buy_auc": m2.get("buy_auc"), "sell_auc": m2.get("sell_auc"),
            "buy_precision": m2.get("buy_precision"), "sell_precision": m2.get("sell_precision"),
            "avg_return_after_buy_pct": m2.get("avg_fwd_return_pct_after_buy"),
            "avg_return_after_sell_pct": m2.get("avg_fwd_return_pct_after_sell"),
            "avg_return_all_days_pct": m2.get("avg_fwd_return_pct_all_days"),
            "test_period": f"{m2.get('test_start', '')} to {m2.get('test_end', '')}",
            "samples": m2.get("test_samples"), "evaluation": c2.get("evaluation_protocol"),
        },
    }


class RiskForecastOut(BaseModel):
    symbol: str
    company: str
    p_rise: float
    outlook: str                      # "rising" | "steady" | "falling"
    base_rate: Optional[float] = None
    current_volatility_pct: Optional[float] = None
    generated_at: str


@router.get("/risk-forecast", response_model=list[RiskForecastOut])
async def risk_forecast_all(current_user: User = Depends(get_current_user)):
    """Model 3 for all 10 AI stocks: chance that volatility rises over the next 10 trading days (highest first)."""
    from app.modules.ai.ml_service import risk_forecast_service

    rows = [r for r in (risk_forecast_service.predict(sym) for sym in sorted(AI_SYMBOLS)) if r]
    rows.sort(key=lambda r: r["p_rise"], reverse=True)
    return rows


@router.get("/risk-forecast/{symbol}", response_model=RiskForecastOut)
async def risk_forecast_symbol(symbol: str, current_user: User = Depends(get_current_user)):
    from app.modules.ai.ml_service import risk_forecast_service

    symbol = symbol.upper()
    if symbol not in AI_SYMBOLS:
        raise HTTPException(status_code=404, detail=f"No AI model for {symbol}: the models cover 10 specific stocks")
    row = risk_forecast_service.predict(symbol)
    if row is None:
        raise HTTPException(status_code=503, detail=f"Not enough live price history for {symbol} yet")
    return row


@router.get("/portfolio-insight")
async def portfolio_insight(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Fetch portfolio to build context
    from sqlalchemy import select
    from app.models.position import Position

    result = await db.execute(
        select(Position).where(Position.user_id == current_user.id)
    )
    positions = result.scalars().all()
    positions_data = [
        {
            "symbol": p.symbol,
            "quantity": float(p.quantity),
            "avg_cost": float(p.avg_cost),
            "market_value": float(p.quantity) * float(get_price(p.symbol) or p.avg_cost),
            "weight": 0.0,
        }
        for p in positions
    ]
    cash = float(current_user.virtual_balance)
    total_value = cash + sum(p["market_value"] for p in positions_data)
    for p in positions_data:
        p["weight"] = (p["market_value"] / total_value * 100) if total_value > 0 else 0.0
    from app.modules.ai.insight import portfolio_insight as build_insight

    return build_insight(positions_data, cash).__dict__


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.modules.ai import chat_service

    return await chat_service.reply(payload.message, payload.history, current_user, db)


@router.get("/chat/status", response_model=ChatStatus)
async def chat_status(current_user: User = Depends(get_current_user)):
    from app.modules.ai import chat_service

    provider = chat_service.active_provider()
    return ChatStatus(
        ai_enabled=provider is not None,
        provider=provider[0] if provider else None,
        model=provider[1] if provider else None,
        history_saved=not chat_service._is_demo(current_user),
    )


@router.get("/chat/history", response_model=list[ChatMessage])
async def chat_history(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.modules.ai import chat_service

    return await chat_service.history_for(db, current_user)


@router.delete("/chat/history", status_code=204)
async def clear_chat_history(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.modules.ai import chat_service

    await chat_service.clear_history(db, current_user)


# ── News Analysis ─────────────────────────────────────────────────────────────

import re
from datetime import datetime, timezone


class NewsItem(BaseModel):
    id: str
    headline: str
    summary: str
    source: str
    url: str = ""
    sentiment: str
    sentiment_score: float
    symbols_mentioned: list[str]
    category: str
    published_at: str


class NewsAnalysisOut(BaseModel):
    symbol: str
    company: str
    overall_sentiment: str
    sentiment_score: float
    bullish_signals: int
    bearish_signals: int
    neutral_signals: int
    news_items: list[NewsItem]
    analyst_summary: str
    last_updated: str
    is_live: bool = False


class MarketSentimentOut(BaseModel):
    overall: str
    score: float
    bullish_count: int
    bearish_count: int
    neutral_count: int
    top_movers: list[dict]
    last_updated: str
    is_live: bool = False


_COMPANY_NAMES = dict(STOCK_NAMES)   # whole universe; market-wide sentiment samples the AI stocks only


def _headline_category(title: str) -> str:
    t = title.lower()
    if any(w in t for w in ("q1", "q2", "q3", "q4", "result", "profit", "earnings", "revenue")):
        return "earnings"
    if any(w in t for w in ("rbi", "gst", "budget", "nifty", "sensex", "inflation", "rate")):
        return "macro"
    return "company"


async def _live_headlines(symbol: str, limit: int = 10) -> list[dict]:
    """Real recent headlines for a stock, each scored for sentiment. [] if unavailable."""
    from app.modules.ai.news_feed import fetch_headlines

    query = _SYMBOL_QUERIES.get(symbol, f"{symbol} share price")
    rows = await fetch_headlines(query, limit)
    for row in rows:
        row["sentiment"], row["score"] = _score_sentiment(row["title"])
    return rows


def _overall(avg: float) -> str:
    return "positive" if avg > 0.15 else "negative" if avg < -0.15 else "neutral"


def _summary_from_headlines(company: str, rows: list[dict], avg: float) -> str:
    pos = sum(1 for r in rows if r["sentiment"] == "positive")
    neg = sum(1 for r in rows if r["sentiment"] == "negative")
    latest = rows[0]
    return (
        f"Based on {len(rows)} recent headlines about {company}: {pos} positive, {neg} negative, "
        f"{len(rows) - pos - neg} neutral. Average sentiment {avg:+.2f} ({_overall(avg)}). "
        f"Latest: \u201c{latest['title']}\u201d ({latest['source']}). "
        "Sentiment is scored automatically from headline wording and is not investment advice."
    )


@router.get("/news-analysis/market/sentiment", response_model=MarketSentimentOut)
async def market_sentiment(
    current_user: User = Depends(get_current_user),
):
    """Aggregate sentiment across all 10 supported stocks."""
    import asyncio as _asyncio

    symbols = sorted(AI_SYMBOLS)   # a fixed, cheap sample: 10 feeds, cached for 10 minutes
    fetched = await _asyncio.gather(*[_live_headlines(sym) for sym in symbols])
    per_symbol = {sym: rows for sym, rows in zip(symbols, fetched) if rows}
    if len(per_symbol) >= 5:  # enough coverage to be meaningful
        avgs = {sym: sum(r["score"] for r in rows) / len(rows) for sym, rows in per_symbol.items()}
        mean = sum(avgs.values()) / len(avgs)
        return MarketSentimentOut(
            overall="bullish" if mean > 0.15 else "bearish" if mean < -0.10 else "neutral",
            score=round(mean, 3),
            bullish_count=sum(1 for a in avgs.values() if _overall(a) == "positive"),
            bearish_count=sum(1 for a in avgs.values() if _overall(a) == "negative"),
            neutral_count=sum(1 for a in avgs.values() if _overall(a) == "neutral"),
            top_movers=sorted(
                [{"symbol": sym, "company": _COMPANY_NAMES[sym], "sentiment": _overall(a), "score": round(a, 3)}
                 for sym, a in avgs.items()],
                key=lambda x: abs(x["score"]), reverse=True,
            )[:5],
            last_updated=datetime.now(timezone.utc).isoformat(),
            is_live=True,
        )

    # Too few stocks returned headlines to say anything meaningful: report that, don't invent a mood
    return MarketSentimentOut(
        overall="neutral", score=0.0, bullish_count=0, bearish_count=0, neutral_count=0,
        top_movers=[], last_updated=datetime.now(timezone.utc).isoformat(), is_live=False,
    )


@router.get("/news-analysis/{symbol}", response_model=NewsAnalysisOut)
async def news_analysis(
    symbol: str,
    current_user: User = Depends(get_current_user),
):
    """Return sentiment-tagged news for a single supported stock."""
    symbol = symbol.upper()
    rows = await _live_headlines(symbol) if symbol in _COMPANY_NAMES else []
    if rows:
        company = _COMPANY_NAMES[symbol]
        avg = sum(r["score"] for r in rows) / len(rows)
        return NewsAnalysisOut(
            symbol=symbol,
            company=company,
            overall_sentiment=_overall(avg),
            sentiment_score=round(avg, 3),
            bullish_signals=sum(1 for r in rows if r["sentiment"] == "positive"),
            bearish_signals=sum(1 for r in rows if r["sentiment"] == "negative"),
            neutral_signals=sum(1 for r in rows if r["sentiment"] == "neutral"),
            news_items=[
                NewsItem(
                    id=f"live_{symbol}_{i}", headline=r["title"], summary=r["title"],
                    source=r["source"], url=r.get("url", ""), sentiment=r["sentiment"],
                    sentiment_score=round(r["score"], 3), symbols_mentioned=[symbol],
                    category=_headline_category(r["title"]), published_at=r["published_at"],
                )
                for i, r in enumerate(rows)
            ],
            analyst_summary=_summary_from_headlines(company, rows, avg),
            last_updated=datetime.now(timezone.utc).isoformat(),
            is_live=True,
        )

    if symbol not in _COMPANY_NAMES:
        raise HTTPException(status_code=404, detail=f"No news data for symbol {symbol}")
    return NewsAnalysisOut(
        symbol=symbol, company=_COMPANY_NAMES[symbol], overall_sentiment="neutral",
        sentiment_score=0.0, bullish_signals=0, bearish_signals=0, neutral_signals=0,
        news_items=[],
        analyst_summary="Live headlines for this stock could not be fetched right now. No sentiment is shown rather than an invented one.",
        last_updated=datetime.now(timezone.utc).isoformat(), is_live=False,
    )


# ── Live News Feed ─────────────────────────────────────────────────────────────
# Fetches real articles from GNews API (https://gnews.io).
# Falls back to curated headlines if no API key is set.

import httpx as _httpx
from app.core.config import settings as _settings

# Map app symbol → GNews search query
_SYMBOL_QUERIES: dict[str, str] = {
    "SBIN":       "SBI State Bank India stock",
    "RELIANCE":   "Reliance Industries stock NSE",
    "HDFCBANK":   "HDFC Bank stock NSE",
    "ABCAPITAL":  "Aditya Birla Capital stock",
    "ICICIBANK":  "ICICI Bank stock NSE",
    "INFY":       "Infosys stock NSE",
    "TCS":        "TCS Tata Consultancy stock",
    "ITC":        "ITC Ltd stock NSE",
    "LT":         "Larsen Toubro stock NSE",
    "BHARTIARTL": "Bharti Airtel stock NSE",
}

# Default placeholder image per category (Unsplash, free, no key needed)
_DEFAULT_IMAGES: dict[str, str] = {
    "SBIN":       "https://images.unsplash.com/photo-1541354329998-f4d9a9f9297f?w=400&q=70",
    "RELIANCE":   "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&q=70",
    "HDFCBANK":   "https://images.unsplash.com/photo-1501167786227-4cba60f6d58f?w=400&q=70",
    "ABCAPITAL":  "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=400&q=70",
    "ICICIBANK":  "https://images.unsplash.com/photo-1600880292089-90a7e086ee0c?w=400&q=70",
    "INFY":       "https://images.unsplash.com/photo-1515378791036-0648a3ef77b2?w=400&q=70",
    "TCS":        "https://images.unsplash.com/photo-1522071820081-009f0129c71c?w=400&q=70",
    "ITC":        "https://images.unsplash.com/photo-1542744094-3a31f272c490?w=400&q=70",
    "LT":         "https://images.unsplash.com/photo-1486325212027-8081e485255e?w=400&q=70",
    "BHARTIARTL": "https://images.unsplash.com/photo-1534536281715-e28d76689b4d?w=400&q=70",
    "MARKET":     "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=400&q=70",
}


class LiveArticle(BaseModel):
    id: str
    title: str
    description: str
    content: str
    url: str
    image: str
    source_name: str
    source_url: str
    published_at: str
    symbol: str
    sentiment: str
    sentiment_score: float


class LiveNewsResponse(BaseModel):
    symbol: str
    company: str
    articles: list[LiveArticle]
    total: int
    last_updated: str
    is_live: bool  # True = real headlines, False = none available


class MarketNewsResponse(BaseModel):
    articles: list[LiveArticle]
    total: int
    last_updated: str
    is_live: bool


_POS_WORDS = [
    "profit", "profits", "growth", "rise", "rises", "rising", "surge", "surges", "gain", "gains", "beat", "beats",
    "strong", "rally", "rallies", "upgrade", "upgrades", "record", "win", "wins", "launch", "expand", "expands",
    "positive", "bullish", "buy", "outperform", "robust", "improvement", "jump", "jumps", "soar", "soars",
    "climb", "climbs", "boost", "boosts", "dividend", "advance", "advances", "higher", "upbeat", "optimism",
    "best", "highs", "top gainer", "order win", "all-time high", "recovery", "rebound", "rebounds",
]
_NEG_WORDS = [
    "loss", "losses", "fall", "falls", "falling", "drop", "drops", "decline", "declines", "miss", "misses",
    "weak", "cut", "cuts", "pressure", "risk", "concern", "concerns", "warning", "debt", "struggle", "bearish",
    "sell", "underperform", "disappoint", "disappoints", "slowdown", "delay", "slump", "plunge", "plunges",
    "tank", "tanks", "crash", "52-week low", "top loser", "probe", "fraud", "penalty", "lower", "downgrade",
    "downgrades", "selloff", "sell-off", "worst", "lows",
]
_POS_RE = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in _POS_WORDS) + r")\b")
_NEG_RE = re.compile(r"\b(?:" + "|".join(re.escape(w) for w in _NEG_WORDS) + r")\b")


def _score_sentiment(text: str) -> tuple[str, float]:
    """Keyword sentiment on whole words (so "execute" or "enterprise" don't trigger "cut" / "rise")."""
    text_lower = text.lower()
    pos = len(_POS_RE.findall(text_lower))
    neg = len(_NEG_RE.findall(text_lower))
    if pos > neg:
        score = min(0.3 + (pos - neg) * 0.1, 0.9)
        return "positive", round(score, 2)
    if neg > pos:
        score = max(-0.3 - (neg - pos) * 0.1, -0.9)
        return "negative", round(score, 2)
    return "neutral", 0.0



async def _fetch_gnews(query: str, max_results: int = 8) -> list[dict]:
    """Fetch articles from GNews API."""
    url = "https://gnews.io/api/v4/search"
    params = {
        "q": query,
        "lang": "en",
        "country": "in",
        "max": max_results,
        "apikey": _settings.GNEWS_API_KEY,
    }
    async with _httpx.AsyncClient(timeout=8.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json().get("articles", [])


@router.get("/news/{symbol}", response_model=LiveNewsResponse)
async def live_news_for_symbol(
    symbol: str,
    current_user: User = Depends(get_current_user),
):
    """Live news articles for a single stock, with images."""
    symbol = symbol.upper()
    company = _COMPANY_NAMES.get(symbol, symbol)
    now_iso = datetime.now(timezone.utc).isoformat()

    # Try GNews if key is configured
    if _settings.GNEWS_API_KEY:
        try:
            query = _SYMBOL_QUERIES.get(symbol, f"{symbol} stock India")
            raw = await _fetch_gnews(query, max_results=10)
            articles = []
            for i, a in enumerate(raw):
                sentiment, score = _score_sentiment(
                    (a.get("title") or "") + " " + (a.get("description") or "")
                )
                articles.append(LiveArticle(
                    id=f"gn_{symbol}_{i}",
                    title=a.get("title", ""),
                    description=a.get("description") or a.get("title", ""),
                    content=a.get("content") or a.get("description") or "",
                    url=a.get("url", "#"),
                    image=a.get("image") or _DEFAULT_IMAGES.get(symbol, _DEFAULT_IMAGES["MARKET"]),
                    source_name=a.get("source", {}).get("name", "Unknown"),
                    source_url=a.get("source", {}).get("url", "#"),
                    published_at=a.get("publishedAt", now_iso),
                    symbol=symbol,
                    sentiment=sentiment,
                    sentiment_score=score,
                ))
            return LiveNewsResponse(
                symbol=symbol, company=company,
                articles=articles, total=len(articles),
                last_updated=now_iso, is_live=True,
            )
        except Exception:
            pass  # fall through to curated

    # Keyless live headlines (Google News RSS)
    rows = await _live_headlines(symbol)
    if rows:
        articles = [
            LiveArticle(
                id=f"rss_{symbol}_{i}", title=r["title"], description=r["title"],
                content=r["title"], url=r["url"],
                image=_DEFAULT_IMAGES.get(symbol, _DEFAULT_IMAGES["MARKET"]),
                source_name=r["source"], source_url=r["source_url"],
                published_at=r["published_at"], symbol=symbol,
                sentiment=r["sentiment"], sentiment_score=r["score"],
            )
            for i, r in enumerate(rows)
        ]
        return LiveNewsResponse(
            symbol=symbol, company=company, articles=articles,
            total=len(articles), last_updated=now_iso, is_live=True,
        )

    # No live headlines: say so, never invent articles
    return LiveNewsResponse(
        symbol=symbol, company=company,
        articles=[], total=0,
        last_updated=now_iso, is_live=False,
    )


@router.get("/news/market/top", response_model=MarketNewsResponse)
async def live_market_news(
    current_user: User = Depends(get_current_user),
):
    """Top market news across all 10 stocks, mixed together."""
    now_iso = datetime.now(timezone.utc).isoformat()

    if _settings.GNEWS_API_KEY:
        try:
            raw = await _fetch_gnews("Indian stock market NSE Nifty", max_results=12)
            articles = []
            for i, a in enumerate(raw):
                sentiment, score = _score_sentiment(
                    (a.get("title") or "") + " " + (a.get("description") or "")
                )
                articles.append(LiveArticle(
                    id=f"gn_mkt_{i}",
                    title=a.get("title", ""),
                    description=a.get("description") or a.get("title", ""),
                    content=a.get("content") or a.get("description") or "",
                    url=a.get("url", "#"),
                    image=a.get("image") or _DEFAULT_IMAGES["MARKET"],
                    source_name=a.get("source", {}).get("name", "Unknown"),
                    source_url=a.get("source", {}).get("url", "#"),
                    published_at=a.get("publishedAt", now_iso),
                    symbol="MARKET",
                    sentiment=sentiment,
                    sentiment_score=score,
                ))
            return MarketNewsResponse(articles=articles, total=len(articles),
                                      last_updated=now_iso, is_live=True)
        except Exception:
            pass

    # Keyless live headlines (Google News RSS)
    from app.modules.ai.news_feed import fetch_headlines

    rows = await fetch_headlines("Indian stock market Nifty Sensex", 12)
    if rows:
        articles = []
        for i, r in enumerate(rows):
            sentiment, score = _score_sentiment(r["title"])
            articles.append(LiveArticle(
                id=f"rss_mkt_{i}", title=r["title"], description=r["title"],
                content=r["title"], url=r["url"], image=_DEFAULT_IMAGES["MARKET"],
                source_name=r["source"], source_url=r["source_url"],
                published_at=r["published_at"], symbol="MARKET",
                sentiment=sentiment, sentiment_score=score,
            ))
        return MarketNewsResponse(articles=articles, total=len(articles),
                                  last_updated=now_iso, is_live=True)

    # No live headlines: say so, never invent articles
    return MarketNewsResponse(articles=[], total=0, last_updated=now_iso, is_live=False)


# ── Model 1 — Binary UP/DOWN prediction endpoint ─────────────────────────────

class Model1PredictionOut(BaseModel):
    symbol: str
    company: str
    current_price: float
    predicted_price: float
    p_up: float
    p_down: float
    direction: str          # "UP" | "DOWN" | "NEUTRAL"
    confidence: float       # abs(p_up - p_down)
    accuracy: str           # e.g. "81.22%"
    balanced_accuracy: str
    roc_auc: float
    is_live: bool
    generated_at: str


class Model1AllOut(BaseModel):
    model_config = {"protected_namespaces": ()}

    predictions: list[Model1PredictionOut]
    model_info: dict
    generated_at: str


@router.get("/model1/predict/{symbol}", response_model=Model1PredictionOut)
async def model1_predict_symbol(
    symbol: str,
    current_user: User = Depends(get_current_user),
):
    """
    Model 1 — Global XGBoost binary classifier.
    Returns UP / DOWN / NEUTRAL direction with probabilities for a single stock.
    """
    from app.modules.ai.ml_service import model1_service
    symbol = symbol.upper()
    if symbol not in AI_SYMBOLS:
        raise HTTPException(status_code=404, detail=f"No AI model for {symbol}: the models cover 10 specific stocks")
    price  = get_price(symbol)
    if not price:
        raise HTTPException(status_code=503, detail=f"Live price for {symbol} is unavailable right now")

    result = model1_service.predict(symbol, price)
    return Model1PredictionOut(
        symbol=result.symbol, company=result.company,
        current_price=result.current_price, predicted_price=result.predicted_price,
        p_up=result.p_up, p_down=result.p_down, direction=result.direction,
        confidence=result.confidence, accuracy=result.accuracy,
        balanced_accuracy=result.balanced_accuracy, roc_auc=result.roc_auc,
        is_live=result.is_live, generated_at=result.generated_at,
    )


@router.get("/model1/predict", response_model=Model1AllOut)
async def model1_predict_all(
    current_user: User = Depends(get_current_user),
):
    """
    Model 1 — Run prediction for all 10 supported Indian stocks at once.
    """
    from app.modules.ai.ml_service import model1_service
    from app.modules.ai.ml_service import MODEL1_DIR
    import json as _json

    results = []

    for sym in sorted(AI_SYMBOLS):
        price = get_price(sym)
        if not price:
            continue  # no live price: skip the stock rather than score a made-up one
        r = model1_service.predict(sym, price)
        results.append(Model1PredictionOut(
            symbol=r.symbol, company=r.company,
            current_price=r.current_price, predicted_price=r.predicted_price,
            p_up=r.p_up, p_down=r.p_down, direction=r.direction,
            confidence=r.confidence, accuracy=r.accuracy,
            balanced_accuracy=r.balanced_accuracy, roc_auc=r.roc_auc,
            is_live=r.is_live, generated_at=r.generated_at,
        ))

    # Sort by confidence descending
    results.sort(key=lambda x: x.confidence, reverse=True)

    cfg_path = MODEL1_DIR / "config.json"
    cfg = _json.loads(cfg_path.read_text()) if cfg_path.exists() else {}

    m = cfg.get("metrics", {})
    model_info = {
        "model_type":       cfg.get("model_type", "Global XGBoost"),
        "n_features":       cfg.get("number_of_features", 0),
        "train_period":     f"{cfg.get('training_start','')} to {cfg.get('training_end','')}",
        "test_accuracy":    f"{cfg.get('test_accuracy', 0)*100:.1f}%",
        "test_auc":         round(cfg.get("test_auc", 0), 3),
        "baseline_accuracy": f"{m.get('baseline_accuracy_always_up', 0)*100:.1f}%",
        "test_period":      f"{m.get('test_start', '')} to {m.get('test_end', '')}",
        "walk_forward_auc": m.get("walk_forward_mean_auc"),
        "evaluation":       cfg.get("evaluation_protocol", ""),
        "prediction_type":  cfg.get("prediction_type", "5-Day Stock Direction"),
        "classes":          ["DOWN", "UP"],
    }

    return Model1AllOut(
        predictions=results,
        model_info=model_info,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
