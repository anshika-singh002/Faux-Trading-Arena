from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    # App
    APP_NAME: str = "Faux Trading"
    DEBUG: bool = False
    SECRET_KEY: str = "change-this-in-production-use-a-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./faux_trading.db"  # use requirements-postgres.txt for PostgreSQL

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # CORS — add your machine's IP to this list if accessing from another device on the network
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "https://fauxtrading.app",
    ]

    # Virtual trading
    INITIAL_VIRTUAL_BALANCE: float = 10_000_000.0  # ₹1 crore
    TRADING_FEE_PERCENT: float = 0.001   # 0.1%
    SLIPPAGE_PERCENT: float = 0.0005     # 0.05%, applied against the trader on market orders
    MIN_ORDER_QUANTITY: float = 0.0001   # smallest tradable quantity (also the precision: 4 decimals)
    ENFORCE_MARKET_HOURS: bool = False   # True: refuse market orders while the NSE is closed

    # Abuse protection: max login/register attempts per client IP per minute (0 = off)
    RATE_LIMIT_AUTH_PER_MINUTE: int = 20

    # Live market data (yfinance). Falls back to simulated prices when unavailable.
    LIVE_MARKET_DATA: bool = True
    LIVE_REFRESH_SECONDS: int = 60
    DAILY_REFRESH_SECONDS: int = 900

    # AI service mode: "mock" uses MockAIService, "live" uses MLModelAIService
    AI_MODE: str = "mock"
    AI_MODEL_API_URL: str = ""
    AI_MODEL_API_KEY: str = ""

    # AI coach chatbot. Set ONE key in backend/.env (never in code). Groq wins if both are set;
    # with neither, only the built-in coach answers.
    GROQ_API_KEY: str = ""                            # https://console.groq.com/keys
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GEMINI_API_KEY: str = ""                          # https://aistudio.google.com
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    COACH_RATE_LIMIT_PER_MINUTE: int = 8              # AI messages per user (0 = off)
    COACH_DAILY_LIMIT: int = 100

    # Email for password-reset tokens. Leave the password empty to print tokens in the server log instead.
    SMTP_HOST: str = ""                               # Gmail: smtp.gmail.com
    SMTP_PORT: int = 587
    SMTP_USER: str = ""                               # the address the app sends from
    SMTP_PASSWORD: str = ""                           # Gmail: an app password, not the account password

    # GNews API — free tier: 100 req/day — https://gnews.io
    GNEWS_API_KEY: str = ""


settings = Settings()
