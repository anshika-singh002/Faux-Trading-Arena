# Faux Trading Arena

A virtual stock trading simulator built for learning. You get ₹1 crore in fake money and can trade real Indian stocks — no real cash, no real risk.

## What it does

- **Trade Indian stocks** — buy and sell the 51 stocks of the Nifty 50 plus Aditya Birla Capital at live NSE prices (the AI models cover 10 of them: SBIN, TCS, Infosys, Reliance, HDFC Bank, ICICI Bank, ITC, L&T, Bharti Airtel, Aditya Birla Capital)
- **Live portfolio tracking** — your cash, positions, P&L (fees included), a daily performance chart and your transaction history update after every trade. Open limit orders reserve their cash or shares, and market orders include slippage
- **AI signals (experimental)** — two XGBoost models give UP/DOWN and BUY/HOLD/SELL signals with probabilities. They are scored on held-out data and the app shows those honest numbers: short-term direction is close to unpredictable, so the signals are weak evidence, not forecasts
- **Market news** — live financial headlines from GNews with sentiment analysis
- **Strategy builder & backtesting** — build rule-based strategies and test them on historical data
- **Leaderboard** — see how you rank against other traders

## Getting started

### Required first: connect the AI Coach key

**The backend will not start without an AI key.** The key is not in git: ask the project owner to send you the
Groq key privately.

1. In the `backend` folder, copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`).
2. In `backend/.env`, paste the key after `GROQ_API_KEY=` with no spaces or quotes, then save.
3. Start the backend (below), or restart it if it is already running.
4. Check it: open **AI Coach** and ask "Can I set a stop-loss here?". Setup is done only when the coach gives a
   direct answer and the page no longer says "Basic mode".

Never commit `backend/.env` or put the key in any other file.

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
# Copy .env.example to .env and fill in values
uvicorn app.main:app --reload --port 8000
```

The backend uses SQLite by default — no database setup needed.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000), create an account, and start trading.

### Accessing from another device on the same network

1. Find your machine's IP: run `ipconfig` (Windows) and note the IPv4 address (e.g. `192.168.1.10`)
2. Create `frontend/.env.local` with:
   ```
   NEXT_PUBLIC_API_URL=http://YOUR_IP:8000/api/v1
   ```
3. Add your IP to `CORS_ORIGINS` in `backend/.env`:
   ```
   CORS_ORIGINS=["http://localhost:3000","http://YOUR_IP:3000"]
   ```
4. Restart both servers
5. Open `http://YOUR_IP:3000` on the other device

## Retraining the AI models

```bash
cd backend
python ml_training/train_models.py
```

The script downloads Yahoo Finance candles, builds features with the same code the API uses (`app/modules/ai/features.py`), and trains on a strict time split (train up to 2023, validate 2024, test 2025 onward). The held-out scores are written to `ml_models/*/config.json` and shown on the AI Insights page. Reference run (Nov 2026): Model 1 held-out accuracy 50.0% vs 50.0% for always guessing UP (AUC 0.49); Model 2 42.1% vs 41.4% for the majority class (BUY/SELL AUC about 0.55). Earlier figures of about 81% did not survive a leak-free test.

| Model | Task | Held-out accuracy | Baseline | AUC |
|---|---|---|---|---|
| 1 | 5-day direction (UP/DOWN) | 50.0% | 50.0% | 0.49 |
| 2 | 5-day BUY/HOLD/SELL | 42.1% | 41.4% | about 0.55 |
| **3 (Risk Forecast)** | **will volatility rise over the next 10 days?** | **65.7%** | **51.9%** | **0.71** (0.74 walk-forward, positive in all 5 years) |

Price direction is close to unpredictable from daily technicals (longer horizons, a linear model and peer-relative targets all stayed at AUC 0.49 to 0.52), but volatility clusters, so Model 3 gives a real edge. In the held-out period, the fifth of stocks it rated riskiest saw volatility rise 71% of the time, against 19% for the calmest fifth. Use it to size positions, not to pick direction.

## Database migrations

The backend applies Alembic migrations on startup, so there is nothing to run by hand. Before it upgrades an
existing SQLite database it saves a copy next to it (`faux_trading.db.bak-<timestamp>`). Run only one backend
process during an upgrade. After changing a model in `app/models`, create a migration from the backend folder
and review it before committing:

```bash
python -m alembic revision --autogenerate -m "describe the change"
```

Balances, prices, quantities and P&L are stored as exact scaled integers (`app/core/money.py`), never as
floating point. Trade values round up on buys and down on sells.

## Password reset emails

To email reset tokens to users, set these in `backend/.env` and restart the backend:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=the-address-to-send-from@gmail.com
SMTP_PASSWORD=its-app-password
```

For Gmail, turn on 2-Step Verification and create an app password at https://myaccount.google.com/apppasswords.
An address with no account is emailed a notice saying so, without a token.
Without these settings the token is printed in the backend terminal. Never commit `backend/.env`.

## AI coach chatbot

A key is required for the backend to start (see Getting started). When the provider fails, the coach falls back to
basic answers. It reads ONE key from `backend/.env` (the key stays on the server):

- Groq: key from https://console.groq.com/keys as `GROQ_API_KEY=...` (model `GROQ_MODEL`, default
  `openai/gpt-oss-120b`). Its per-minute token limits are small, so a burst of questions can fall back to basic answers.
- Google Gemini: key from https://aistudio.google.com as `GEMINI_API_KEY=...`. Used only if no Groq key is set.

- The model can read live quotes, the market, the signed-in user's own portfolio and the AI model outputs through
  read-only tools (`app/modules/ai/coach_tools.py`). It cannot place or cancel orders.
- Chat history is saved per user and can be cleared. The shared demo account's chats are never stored.
- Limits per user: `COACH_RATE_LIMIT_PER_MINUTE` and `COACH_DAILY_LIMIT`.
- Privacy: messages and the portfolio details the coach looks up are sent to the provider. Groq states it does not
  train on them and may log them for up to 30 days for faults or abuse. On Gemini's free tier Google may use them and
  people may review them. Both require users to be 18 or over and describe their APIs as not for consumer use, so read
  the terms before offering this to other people.

## Tech stack

| Layer | What's used |
|---|---|
| Frontend | Next.js 16, React 19, Zustand, Tailwind |
| Backend | FastAPI, SQLAlchemy (async), SQLite/PostgreSQL |
| AI models | XGBoost classifiers, scikit-learn, pandas |
| News | GNews API (add `GNEWS_API_KEY` in `.env` for live headlines) |

## Environment variables

Copy `backend/.env.example` to `backend/.env`:

```
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite+aiosqlite:///./faux_trading.db
INITIAL_VIRTUAL_BALANCE=10000000.0   # ₹1 crore per user
AI_MODE=mock                          # or "live" for external ML API
GNEWS_API_KEY=                        # optional — adds live news with images
SLIPPAGE_PERCENT=0.0005               # applied against the trader on market orders
ENFORCE_MARKET_HOURS=false            # true: refuse market orders while the NSE is closed
RATE_LIMIT_AUTH_PER_MINUTE=20         # sign-in attempts per account; 10x per address (0 = off)
```

Set a long random `SECRET_KEY` before exposing the server (`openssl rand -hex 32`). If it is unset or a default, the API generates one in `backend/.secret_key`.

## Notes

- All trades use virtual funds only. No real money is ever involved.
- The XGBoost models were trained on historical OHLCV data from 2016–2026. Predictions are for educational purposes and not financial advice.
- Market prices are simulated. This is a learning tool, not a real trading platform.
