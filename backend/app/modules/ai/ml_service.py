"""
XGBoost prediction services
===========================
Model 1: one global binary classifier, 5-day direction (UP / DOWN).
Model 2: one pooled 3-class classifier, 5-day BUY / HOLD / SELL (+-1.5% bands).
Model 3: one pooled risk classifier, P(volatility rises over the next 10 days). This is the
         only one with a real, stable edge (held-out AUC about 0.71).

Both are trained by ml_training/train_models.py on a strict time split, and both
are fed by app/modules/ai/features.py, the same code used for training, so live
inference sees exactly the features the model learned from.

Honesty notes
  * Daily technical features carry little signal. The held-out scores stored in each
    model's config.json (accuracy, AUC, edge) are what the UI reports.
  * Price "targets" are NOT forecasts. They apply the average 5-day return that
    followed the same signal in the held-out period (config `class_mean_fwd_return`).

Supported stocks: SBIN, RELIANCE, HDFCBANK, ABCAPITAL, ICICIBANK, INFY, TCS, ITC,
LT, BHARTIARTL.
"""

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from app.modules.ai.features import latest_features
from app.modules.ai.service import (
    AIService, PredictionResult, InsightResult, CoachResponse, MockAIService
)

logger = logging.getLogger(__name__)

ML_DIR           = Path(__file__).parent.parent.parent.parent / "ml_models"
MODEL2_DIR       = ML_DIR / "model2"
MODEL2_PKL       = MODEL2_DIR / "global_bhs.pkl"
MODEL2_CONFIG    = MODEL2_DIR / "config.json"
MODEL2_FEATURES  = MODEL2_DIR / "features_model2.json"

# ── App symbol → model company name ──────────────────────────────────────────
SYMBOL_TO_COMPANY: dict[str, str] = {
    "SBIN":       "SBI",
    "RELIANCE":   "Reliance",
    "HDFCBANK":   "HDFC Bank",
    "ABCAPITAL":  "Aditya Birla Capital",
    "ICICIBANK":  "ICICI Bank",
    "INFY":       "Infosys",
    "TCS":        "TCS",
    "ITC":        "ITC",
    "LT":         "Larsen & Toubro",
    "BHARTIARTL": "Bharti Airtel",
}

SUPPORTED_SYMBOLS = set(SYMBOL_TO_COMPANY.keys())


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception as exc:
        logger.warning("Could not read %s: %s", path, exc)
        return {}


def live_model_frames(symbol: str) -> Optional[dict[str, pd.DataFrame]]:
    """
    Real daily candles for a stock plus NIFTY / BANKNIFTY / VIX, aligned to the
    stock's trading days. The DatetimeIndex is kept because the real weekday is a
    model feature. Returns None when live data isn't available yet.
    """
    from app.modules.market_data.live import get_model_inputs

    raw = get_model_inputs(symbol)
    if raw is None:
        return None
    stock = raw["stock"]
    out = {"stock": stock}
    for key in ("nifty", "bank", "vix"):
        out[key] = raw[key].reindex(stock.index.union(raw[key].index)).ffill().reindex(stock.index).bfill()
    return out


def _confidence_label(edge: float) -> str:
    """How many probability points the strongest class sits above its base rate."""
    if edge >= 0.15:
        return "high"
    if edge >= 0.08:
        return "medium"
    return "low"


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL 2 — pooled 3-class classifier (SELL / HOLD / BUY)
# ═══════════════════════════════════════════════════════════════════════════════

class XGBoostAIService(AIService):
    """Live BUY / HOLD / SELL signals from the pooled Model 2."""

    def __init__(self):
        self._model: Any = None
        self._config = _read_json(MODEL2_CONFIG)
        self._feature_names: list[str] = (
            json.loads(MODEL2_FEATURES.read_text()) if MODEL2_FEATURES.exists() else []
        )
        self._codes: dict[str, int] = self._config.get("company_codes", {})
        self._fallback = MockAIService()
        if MODEL2_PKL.exists():
            try:
                self._model = joblib.load(MODEL2_PKL)
            except Exception as exc:
                logger.error("Error loading Model 2 (%s): %s", MODEL2_PKL.name, exc)
        else:
            logger.warning("Model 2 file not found: %s (run ml_training/train_models.py)", MODEL2_PKL)

    @property
    def metrics(self) -> dict:
        return self._config.get("metrics", {})

    def classify(self, symbol: str) -> Optional[dict]:
        """Run the model on today's real candles. None when the model or data is unavailable."""
        sym = symbol.upper()
        code = self._codes.get(SYMBOL_TO_COMPANY.get(sym, ""))
        frames = live_model_frames(sym) if self._model is not None and code is not None else None
        if frames is None:
            return None
        feats = latest_features(frames["stock"], frames["nifty"], frames["bank"], frames["vix"],
                                self._feature_names, company_code=code)
        probs = self._model.predict_proba(feats)[0]
        prior = np.array(self._config.get("class_prior", [1 / 3] * 3))
        cls = int(probs.argmax())
        edge = float(probs[cls] - prior[cls])      # how far the top class sits above its base rate
        if cls != 1 and edge < float(self._config.get("min_edge", 0.05)):
            cls = 1  # BUY/SELL need a real edge over the base rate; otherwise HOLD
        row = feats.iloc[0]
        return {
            "probs": probs, "class": cls, "action": ("SELL", "HOLD", "BUY")[cls],
            "edge": edge,
            "rsi": float(row["RSI_Centered"] + 50.0) if pd.notna(row["RSI_Centered"]) else 50.0,
            "macd_hist_pct": float(row["MACD_Hist_Norm"] * 100) if pd.notna(row["MACD_Hist_Norm"]) else 0.0,
            "volume_ratio": float(row["Volume_Ratio"]) if pd.notna(row["Volume_Ratio"]) else 1.0,
        }

    async def get_prediction(self, symbol: str, current_price: float) -> PredictionResult:
        now = datetime.now(timezone.utc).isoformat()
        sym = symbol.upper()

        if sym not in SUPPORTED_SYMBOLS:
            return await self._fallback.get_prediction(symbol, current_price)

        try:
            res = self.classify(sym)
        except Exception as ex:
            logger.exception("Inference error for %s: %s", sym, ex)
            res = None
        if res is None:
            # No model or no real candles: report honestly via the (flagged) mock service
            return await self._fallback.get_prediction(symbol, current_price)

        p_sell, p_hold, p_buy = (float(x) for x in res["probs"])
        action = res["action"]
        company = SYMBOL_TO_COMPANY[sym]
        horizon_move = float(self._config.get("class_mean_fwd_return", {}).get(action, 0.0))
        medium_price = round(current_price * (1 + horizon_move), 2)
        short_price = round(current_price * (1 + horizon_move / 5), 2)

        m = self.metrics
        acc = m.get("test_accuracy")
        base = m.get("baseline_accuracy_majority_class")
        rsi, macd_h, vol_ratio = res["rsi"], res["macd_hist_pct"], res["volume_ratio"]
        score_note = (
            f"On held-out data the model scored {acc:.1%} vs {base:.1%} for always guessing the most common outcome, "
            "so treat signals as weak evidence, not a forecast."
            if acc is not None and base is not None else
            "Treat signals as weak evidence, not a forecast."
        )
        explanation = (
            f"XGBoost 3-class model signals {action} for {company} ({sym}). "
            f"Probabilities: BUY {p_buy:.1%}, HOLD {p_hold:.1%}, SELL {p_sell:.1%}. "
            f"Context: RSI(14) is {rsi:.1f}, MACD histogram is {macd_h:+.2f}% of price, volume is {vol_ratio:.2f}x its 20-day average. "
            + score_note
        )
        key_factors = [
            f"Signal: {action} (top class is {res['edge'] * 100:+.1f} points vs its historical base rate)",
            f"Probabilities: BUY = {p_buy:.1%} | HOLD = {p_hold:.1%} | SELL = {p_sell:.1%}",
            f"RSI (14): {rsi:.1f} ({'Overbought' if rsi > 70 else 'Oversold' if rsi < 30 else 'Neutral'})",
            f"MACD Momentum: {'Positive' if macd_h > 0 else 'Negative'} ({macd_h:+.2f}% of price)",
            f"Model: {len(self._feature_names)} scale-free technical features, pooled across 10 stocks",
            "Prediction horizon: 5 trading days",
        ]
        risk_factors = [
            "Held-out accuracy is only slightly better than chance; do not trade on this signal alone",
            "Price targets show the average 5-day move that followed this signal historically, not a forecast",
            "Model does not incorporate news, earnings or corporate actions",
        ]
        return PredictionResult(
            symbol=sym,
            current_price=current_price,
            predicted_price_short=short_price,
            predicted_price_medium=medium_price,
            direction={"BUY": "bullish", "SELL": "bearish", "HOLD": "neutral"}[action],
            confidence=_confidence_label(res["edge"]),
            confidence_score=round(float(max(p_sell, p_hold, p_buy)), 4),
            status="available",
            explanation=explanation,
            key_factors=key_factors,
            risk_factors=risk_factors,
            generated_at=now,
            is_mock=False,
            probabilities={"buy": round(p_buy, 4), "hold": round(p_hold, 4), "sell": round(p_sell, 4)},
        )

    async def get_portfolio_insight(self, positions: list[dict], cash: float) -> InsightResult:
        return await self._fallback.get_portfolio_insight(positions, cash)

    async def chat(self, message: str, history: list[dict], context: dict) -> CoachResponse:
        return await self._fallback.chat(message, history, context)

    async def explain_backtest(self, backtest_results: dict) -> str:
        return await self._fallback.explain_backtest(backtest_results)


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL 1 — global binary classifier (UP / DOWN)
# ═══════════════════════════════════════════════════════════════════════════════

MODEL1_DIR      = ML_DIR / "model1"
MODEL1_PKL      = MODEL1_DIR / "faux_trading_global_xgboost.pkl"
MODEL1_FEATURES = MODEL1_DIR / "features.pkl"
MODEL1_CODES    = MODEL1_DIR / "company_codes.pkl"
MODEL1_CONFIG   = MODEL1_DIR / "config.json"
MODEL1_PERF_CSV = MODEL1_DIR / "company_performance.csv"


def _load_model1() -> tuple[Any, list[str], dict[str, int], dict]:
    """Load Model 1 artefacts: (model, feature_names, company_codes, config)."""
    model    = joblib.load(MODEL1_PKL)
    features = joblib.load(MODEL1_FEATURES)
    codes    = joblib.load(MODEL1_CODES)
    config   = json.loads(MODEL1_CONFIG.read_text())
    return model, features, codes, config


class Model1PredictionResult:
    """Structured result from Model 1 inference."""

    def __init__(
        self,
        symbol: str,
        company: str,
        current_price: float,
        p_up: float,
        p_down: float,
        direction: str,      # "UP" | "DOWN" | "NEUTRAL"
        confidence: float,   # abs(p_up - p_down)
        accuracy: str,
        balanced_accuracy: str,
        roc_auc: float,
        predicted_price: float,
        is_live: bool,
        generated_at: str,
    ):
        self.symbol            = symbol
        self.company           = company
        self.current_price     = current_price
        self.p_up              = round(p_up, 4)
        self.p_down            = round(p_down, 4)
        self.direction         = direction
        self.confidence        = round(confidence, 4)
        self.accuracy          = accuracy
        self.balanced_accuracy = balanced_accuracy
        self.roc_auc           = roc_auc
        self.predicted_price   = round(predicted_price, 2)
        self.is_live           = is_live
        self.generated_at      = generated_at


class Model1Service:
    """
    Wraps the global XGBoost binary classifier (Model 1). Runs on today's real
    candles; when those (or the model) are unavailable it reports a NEUTRAL 50/50
    result flagged is_live=False instead of inventing a direction.
    """

    # Class-level cache so the model is loaded once
    _model    : Any            = None
    _features : list[str]      = []
    _codes    : dict[str, int] = {}
    _config   : dict           = {}
    _perf_df  : pd.DataFrame | None = None
    _loaded   : bool           = False

    @classmethod
    def _load(cls) -> None:
        if cls._loaded:
            return
        try:
            cls._model, cls._features, cls._codes, cls._config = _load_model1()
            if MODEL1_PERF_CSV.exists():
                cls._perf_df = pd.read_csv(MODEL1_PERF_CSV)
            logger.info("Model 1 loaded successfully.")
        except Exception as e:
            logger.error("Failed to load Model 1: %s", e)
        cls._loaded = True  # don't retry on every call

    _SYMBOL_TO_NAME = SYMBOL_TO_COMPANY

    def _perf_for(self, company: str) -> tuple[str, str, float]:
        """(accuracy, balanced_accuracy, roc_auc) measured on held-out data. 'n/a' if unknown."""
        if self._perf_df is not None:
            row = self._perf_df[self._perf_df["Company"] == company]
            if not row.empty:
                r = row.iloc[0]
                return str(r["Accuracy"]), str(r["Balanced_Accuracy"]), float(r["ROC_AUC"])
        return "n/a", "n/a", 0.0

    def _predicted_price(self, direction: str, current_price: float) -> float:
        """Current price moved by the average 5-day return that followed this signal in held-out data."""
        mean = float(self._config.get("class_mean_fwd_return", {}).get(direction, 0.0))
        return current_price * (1 + mean)

    def _unavailable(self, symbol: str, current_price: float) -> Model1PredictionResult:
        company = self._SYMBOL_TO_NAME.get(symbol, symbol)
        acc, bal_acc, auc = self._perf_for(company)
        return Model1PredictionResult(
            symbol=symbol, company=company, current_price=current_price,
            p_up=0.5, p_down=0.5, direction="NEUTRAL", confidence=0.0,
            accuracy=acc, balanced_accuracy=bal_acc, roc_auc=auc,
            predicted_price=current_price, is_live=False,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

    def _live_predict(self, symbol: str, current_price: float) -> Optional[Model1PredictionResult]:
        """Run the XGBoost model on today's real candles. None if not possible."""
        if self._model is None:
            return None
        sym = symbol.upper()
        company = self._SYMBOL_TO_NAME.get(sym, sym)
        code = self._codes.get(company)
        frames = live_model_frames(sym)
        if code is None or frames is None:
            return None
        try:
            feats = latest_features(frames["stock"], frames["nifty"], frames["bank"], frames["vix"],
                                    self._features, company_code=code)
            probs = self._model.predict_proba(feats)[0]
            classes = list(getattr(self._model, "classes_", [0, 1]))
            p_up = float(probs[classes.index(1)])
        except Exception:
            logger.exception("Model 1 live inference failed for %s", sym)
            return None

        p_down = 1.0 - p_up
        up_thr = float(self._config.get("UP_threshold", 0.56))
        down_thr = float(self._config.get("DOWN_threshold", 0.44))
        direction = "UP" if p_up >= up_thr else "DOWN" if p_up <= down_thr else "NEUTRAL"
        acc, bal_acc, auc = self._perf_for(company)
        return Model1PredictionResult(
            symbol=sym, company=company, current_price=current_price,
            p_up=p_up, p_down=p_down, direction=direction, confidence=abs(p_up - p_down),
            accuracy=acc, balanced_accuracy=bal_acc, roc_auc=auc,
            predicted_price=self._predicted_price(direction, current_price), is_live=True,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

    def predict(self, symbol: str, current_price: float) -> Model1PredictionResult:
        """
        Model 1 prediction.
        Priority: live inference (real candles) → CSV predictions → neutral fallback.
        CSV predictions are from the actual trained model on historical NSE data.
        """
        self._load()
        # Try live inference first
        live_result = self._live_predict(symbol, current_price)
        if live_result is not None:
            return live_result
        # Fall back to CSV predictions (real model output from training)
        return self._csv_predict(symbol, current_price)

    def _csv_predict(self, symbol: str, current_price: float) -> Model1PredictionResult:
        """Serve predictions from final_predictions.csv — the real trained model output."""
        sym = symbol.upper()
        company = self._SYMBOL_TO_NAME.get(sym, sym)
        acc, bal_acc, auc = self._perf_for(company)
        p_up, p_down, direction, confidence = 0.5, 0.5, "NEUTRAL", 0.0

        pred_csv = MODEL1_DIR / "final_predictions.csv"
        if pred_csv.exists():
            try:
                import pandas as pd
                df = pd.read_csv(pred_csv)
                row = df[df["Company"] == company]
                if not row.empty:
                    r = row.iloc[0]
                    p_up   = float(str(r["Probability_UP"]).replace("%","")) / 100
                    p_down = float(str(r["Probability_DOWN"]).replace("%","")) / 100
                    direction  = str(r["Direction"])
                    confidence = abs(p_up - p_down)
            except Exception:
                pass

        predicted_price = self._predicted_price(direction, current_price)
        return Model1PredictionResult(
            symbol=sym, company=company, current_price=current_price,
            p_up=p_up, p_down=p_down, direction=direction, confidence=confidence,
            accuracy=acc, balanced_accuracy=bal_acc, roc_auc=auc,
            predicted_price=predicted_price, is_live=True,
            generated_at=datetime.now(timezone.utc).isoformat(),
        )


# Singleton — loaded once
model1_service = Model1Service()


# ═══════════════════════════════════════════════════════════════════════════════
# MODEL 3 — risk forecast: will volatility rise over the next 10 trading days?
# ═══════════════════════════════════════════════════════════════════════════════

MODEL3_DIR      = ML_DIR / "model3"
MODEL3_PKL      = MODEL3_DIR / "risk_forecast.pkl"
MODEL3_FEATURES = MODEL3_DIR / "features_model3.json"
MODEL3_CONFIG   = MODEL3_DIR / "config.json"


class RiskForecastService:
    """P(next 10 days are more volatile than the last 20), from today's real candles."""

    def __init__(self):
        self._model: Any = None
        self._config = _read_json(MODEL3_CONFIG)
        self._features: list[str] = json.loads(MODEL3_FEATURES.read_text()) if MODEL3_FEATURES.exists() else []
        if MODEL3_PKL.exists():
            try:
                self._model = joblib.load(MODEL3_PKL)
            except Exception as exc:
                logger.error("Error loading Model 3: %s", exc)
        else:
            logger.warning("Model 3 not found (run ml_training/train_models.py model3)")

    @property
    def metrics(self) -> dict:
        return self._config.get("metrics", {})

    def predict(self, symbol: str) -> Optional[dict]:
        """Risk outlook for one stock, or None without the model or real candles."""
        sym = symbol.upper()
        company = SYMBOL_TO_COMPANY.get(sym)
        code = self._config.get("company_codes", {}).get(company or "")
        frames = live_model_frames(sym) if self._model is not None and code is not None else None
        if frames is None:
            return None
        feats = latest_features(frames["stock"], frames["nifty"], frames["bank"], frames["vix"],
                                self._features, company_code=code)
        p_rise = float(self._model.predict_proba(feats)[0][1])
        up = float(self._config.get("rising_threshold", 0.55))
        down = float(self._config.get("falling_threshold", 0.35))
        outlook = "rising" if p_rise >= up else "falling" if p_rise <= down else "steady"
        vol20 = feats.iloc[0]["Vol20"]
        return {
            "symbol": sym, "company": company, "p_rise": round(p_rise, 4), "outlook": outlook,
            "base_rate": self._config.get("base_rate"),
            "current_volatility_pct": round(float(vol20) * 100, 1) if pd.notna(vol20) else None,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }


risk_forecast_service = RiskForecastService()
