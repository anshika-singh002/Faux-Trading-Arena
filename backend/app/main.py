"""
Faux Trading — FastAPI Backend
Modular monolith. Each domain is a separate router/module.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from app.core.config import settings
from app.core.security import ensure_secret_key
from app.modules.market_data import live as live_market
from app.modules.trading import matcher as order_matcher
from app.core.database import migrate_database

# Routers
from app.modules.auth.router import router as auth_router
from app.modules.users.router import router as users_router
from app.modules.assets.router import router as assets_router
from app.modules.market_data.router import router as market_data_router
from app.modules.orders.router import router as orders_router
from app.modules.trading.router import router as trading_router
from app.modules.portfolio.router import router as portfolio_router
from app.modules.strategies.router import router as strategies_router
from app.modules.backtesting.router import router as backtesting_router
from app.modules.ai.router import router as ai_router
from app.modules.leaderboard.router import router as leaderboard_router
from app.modules.notifications.router import router as notifications_router
from app.modules.advisor.router import router as advisor_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if not (settings.GROQ_API_KEY.strip() or settings.GEMINI_API_KEY.strip()):
        raise RuntimeError(
            "AI Coach key missing. Put GROQ_API_KEY=<key> in backend/.env (copy .env.example if the file "
            "is not there), then start again. Ask the project owner to send you the key privately."
        )
    ensure_secret_key()
    await migrate_database()
    tasks = []
    if settings.LIVE_MARKET_DATA:
        tasks.append(asyncio.create_task(live_market.refresh_loop()))
    # Limit orders must fill with or without live data (simulated prices when it is off)
    tasks.append(asyncio.create_task(order_matcher.matcher_loop()))
    yield
    # Shutdown
    for task in tasks:
        task.cancel()


app = FastAPI(
    title="Faux Trading API",
    description="Virtual trading simulator backend",
    version="1.0.0",
    lifespan=lifespan,
)

@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    """422 with the field and message only. The submitted value is not echoed back."""
    return JSONResponse(status_code=422, content={"detail": [
        {"type": e.get("type"), "loc": [x if isinstance(x, int) else str(x) for x in e.get("loc", ())],
         "msg": str(e.get("msg", ""))}
        for e in exc.errors()
    ]})


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(auth_router,          prefix="/api/v1/auth",          tags=["auth"])
app.include_router(users_router,         prefix="/api/v1/users",         tags=["users"])
app.include_router(assets_router,        prefix="/api/v1/assets",        tags=["assets"])
app.include_router(market_data_router,   prefix="/api/v1/market",        tags=["market"])
app.include_router(orders_router,        prefix="/api/v1/orders",        tags=["orders"])
app.include_router(trading_router,       prefix="/api/v1/trading",       tags=["trading"])
app.include_router(portfolio_router,     prefix="/api/v1/portfolio",     tags=["portfolio"])
app.include_router(strategies_router,    prefix="/api/v1/strategies",    tags=["strategies"])
app.include_router(backtesting_router,   prefix="/api/v1/backtesting",   tags=["backtesting"])
app.include_router(ai_router,            prefix="/api/v1/ai",            tags=["ai"])
app.include_router(leaderboard_router,   prefix="/api/v1/leaderboard",   tags=["leaderboard"])
app.include_router(notifications_router, prefix="/api/v1/notifications", tags=["notifications"])
app.include_router(advisor_router,       prefix="/api/v1/advisor",       tags=["advisor"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "faux-trading-api"}
