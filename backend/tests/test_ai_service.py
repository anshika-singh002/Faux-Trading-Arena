"""Tests for the AI service layer."""
import pandas as pd
import pytest
from app.modules.ai.service import MockAIService


@pytest.mark.asyncio
async def test_mock_prediction_is_flagged():
    service = MockAIService()
    result = await service.get_prediction("AAPL", 192.53)
    assert result.is_mock is True
    assert result.symbol == "AAPL"
    assert result.status == "available"
    assert 0 <= result.confidence_score <= 1
    assert result.direction in ("bullish", "bearish", "neutral")


@pytest.mark.asyncio
async def test_mock_prediction_price_is_reasonable():
    service = MockAIService()
    price = 192.53
    result = await service.get_prediction("AAPL", price)
    # Prediction shouldn't be wildly off from current
    assert abs(result.predicted_price_short - price) / price < 0.10


@pytest.mark.asyncio
async def test_mock_portfolio_insight():
    service = MockAIService()
    positions = [
        {"symbol": "AAPL", "market_value": 10000, "weight": 20},
        {"symbol": "NVDA", "market_value": 15000, "weight": 30},
    ]
    result = await service.get_portfolio_insight(positions, cash=25000.0)
    assert result.is_mock is True
    assert result.status == "available"
    assert result.insight_type == "portfolio_advice"


@pytest.mark.asyncio
async def test_mock_chat_responds():
    service = MockAIService()
    result = await service.chat("What is RSI?", [], {})
    assert result.is_mock is True
    assert len(result.content) > 0
    assert "RSI" in result.content or "rsi" in result.content.lower()


@pytest.mark.asyncio
async def test_mock_chat_handles_unknown_question():
    service = MockAIService()
    result = await service.chat("What is the meaning of life?", [], {})
    assert result.is_mock is True
    assert len(result.content) > 50  # Should return some content


@pytest.mark.asyncio
async def test_explain_backtest():
    service = MockAIService()
    result_str = await service.explain_backtest({
        "total_return_percent": 25.0,
        "sharpe_ratio": 1.4,
        "max_drawdown": -8.5,
        "total_trades": 18,
    })
    assert isinstance(result_str, str)
    assert len(result_str) > 0


def _seed_real_looking_candles(monkeypatch):
    """Stand-in for the Yahoo Finance daily cache (the network is never used in tests)."""
    import numpy as np
    import pandas as pd
    from app.modules.market_data import live

    idx = pd.bdate_range("2025-01-01", periods=400)
    rng = np.random.default_rng(7)
    frames = {}
    for sym, base in (("SBIN", 800.0), ("NIFTY", 22000.0), ("BANKNIFTY", 50000.0), ("INDIAVIX", 14.0)):
        close = base * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx))))
        frames[sym] = pd.DataFrame(
            {"open": close * 0.998, "high": close * 1.01, "low": close * 0.99,
             "close": close, "volume": rng.integers(1_000_000, 5_000_000, len(idx)).astype(float)},
            index=idx)
    monkeypatch.setattr(live, "_daily", frames)
    monkeypatch.setattr(live.settings, "LIVE_MARKET_DATA", True)


@pytest.mark.asyncio
async def test_xgboost_model2_prediction(monkeypatch):
    from app.modules.ai.ml_service import XGBoostAIService
    _seed_real_looking_candles(monkeypatch)
    service = XGBoostAIService()
    result = await service.get_prediction("SBIN", 812.0)
    assert result.is_mock is False
    assert result.symbol == "SBIN"
    assert result.status == "available"
    assert result.direction in ("bullish", "bearish", "neutral")
    assert 0 <= result.confidence_score <= 1.0
    assert any("Probabilities:" in kf for kf in result.key_factors)
    assert any(kf.startswith("Signal:") for kf in result.key_factors)


@pytest.mark.asyncio
async def test_xgboost_model2_is_flagged_mock_without_real_candles(monkeypatch):
    """No market data yet: the service must say so instead of predicting from fake candles."""
    from app.modules.ai.ml_service import XGBoostAIService
    from app.modules.market_data import live
    monkeypatch.setattr(live, "_daily", {})
    result = await XGBoostAIService().get_prediction("SBIN", 812.0)
    assert result.is_mock is True


def test_model1_runs_live_on_real_candles(monkeypatch):
    from app.modules.ai.ml_service import model1_service
    _seed_real_looking_candles(monkeypatch)
    result = model1_service.predict("SBIN", 812.0)
    assert result.is_live is True
    assert result.direction in ("UP", "DOWN", "NEUTRAL")
    assert result.p_up + result.p_down == pytest.approx(1.0, abs=1e-3)


def test_model1_without_candles_reports_neutral_not_invented_direction(monkeypatch):
    from app.modules.ai.ml_service import model1_service
    from app.modules.market_data import live
    monkeypatch.setattr(live, "_daily", {})
    result = model1_service.predict("SBIN", 812.0)
    assert result.is_live is False
    assert result.direction == "NEUTRAL" and result.p_up == 0.5
    assert result.predicted_price == 812.0   # no forecast without data


def test_model1_price_target_is_the_historical_average_not_a_made_up_move(monkeypatch):
    """The 'target' must come from held-out stats (config), never p_up * 6%."""
    from app.modules.ai.ml_service import model1_service
    _seed_real_looking_candles(monkeypatch)
    model1_service._load()
    result = model1_service.predict("SBIN", 1000.0)
    mean = model1_service._config["class_mean_fwd_return"][result.direction]
    assert result.predicted_price == pytest.approx(1000.0 * (1 + mean), abs=0.01)
    assert abs(result.predicted_price / 1000.0 - 1) <= 0.03


def test_model_metrics_are_held_out_and_not_inflated():
    """Guards against shipping leaked metrics again: honest scores for this task sit near chance."""
    import json
    from app.modules.ai import ml_service
    cfg = json.loads(ml_service.MODEL1_CONFIG.read_text())
    assert "held out" in cfg["evaluation_protocol"]
    assert 0.40 <= cfg["test_accuracy"] <= 0.62 and 0.45 <= cfg["test_auc"] <= 0.65
    cfg2 = json.loads(ml_service.MODEL2_CONFIG.read_text())
    assert cfg2["metrics"]["test_accuracy"] < 0.70


def test_features_use_real_weekday_and_are_scale_free():
    import numpy as np
    from app.modules.ai.features import FEATURE_COLUMNS, build_feature_frame
    idx = pd.bdate_range("2025-01-01", periods=120)
    rng = np.random.default_rng(1)

    def frame(scale):
        close = scale * (1 + np.cumsum(rng.normal(0, 0.01, len(idx))))
        return pd.DataFrame({"open": close * 0.999, "high": close * 1.01, "low": close * 0.99,
                             "close": close, "volume": 1e6}, index=idx)

    base = frame(100)
    feats = build_feature_frame(base, base, base, base)
    assert list(feats.columns) == FEATURE_COLUMNS
    assert (feats["DayOfWeek"].values == idx.dayofweek.values).all()    # a Monday is 0, not a row counter
    scaled = base.copy()
    scaled[["open", "high", "low", "close"]] *= 37.0                    # same chart, 37x the share price
    f2 = build_feature_frame(scaled, base, base, base)
    for col in ("MACD_Norm", "MACD_Hist_Norm", "Mom60", "ATR_Norm", "SMA20_Ratio"):
        assert np.allclose(feats[col].dropna(), f2[col].dropna(), atol=1e-9), col


def test_features_do_not_look_ahead():
    import numpy as np
    from app.modules.ai.features import build_feature_frame
    idx = pd.bdate_range("2025-01-01", periods=150)
    close = 100 + np.cumsum(np.random.default_rng(2).normal(0, 1, len(idx)))
    df = pd.DataFrame({"open": close, "high": close + 1, "low": close - 1, "close": close, "volume": 1e6}, index=idx)
    full = build_feature_frame(df, df, df, df)
    cut = build_feature_frame(df.iloc[:100], df.iloc[:100], df.iloc[:100], df.iloc[:100])
    pd.testing.assert_frame_equal(full.iloc[:100], cut)                 # row t is unchanged by later data


@pytest.mark.asyncio
async def test_xgboost_model2_fallback_for_unsupported_symbol():
    from app.modules.ai.ml_service import XGBoostAIService
    service = XGBoostAIService()
    result = await service.get_prediction("NONEXISTENT_STOCK", 100.0)
    assert result.is_mock is True
    assert result.symbol == "NONEXISTENT_STOCK"



def test_sentiment_scores_whole_words_only():
    from app.modules.ai.router import _score_sentiment
    assert _score_sentiment("TCS Named Leader; Shares Rise 1.7%")[0] == "positive"
    assert _score_sentiment("Indian shares advance as markets head for best month in six years")[0] == "positive"
    assert _score_sentiment("Stock plunges after fraud probe")[0] == "negative"
    assert _score_sentiment("Enterprise execute counsel plan")[0] == "neutral"   # no substring hits ("rise", "cut", "sell")
    assert _score_sentiment("Nifty ends flat")[0] == "neutral"


def test_coach_finds_any_stock_by_ticker():
    """The ticker patterns for the wider universe used to hold backspace characters instead of \b."""
    from app.modules.ai.coach import _find_symbols
    assert _find_symbols("how is WIPRO doing?") == ["WIPRO"]
    assert _find_symbols("is tcs a buy") == ["TCS"]
    assert "BAJFINANCE" in _find_symbols("what about bajfinance?")


def test_risk_forecast_model_runs_and_is_honestly_scored(monkeypatch):
    import json
    from app.modules.ai import ml_service
    _seed_real_looking_candles(monkeypatch)
    out = ml_service.risk_forecast_service.predict("SBIN")
    assert out and 0 <= out["p_rise"] <= 1 and out["outlook"] in ("rising", "steady", "falling")
    cfg = json.loads(ml_service.MODEL3_CONFIG.read_text())
    m = cfg["metrics"]
    assert "held out" in cfg["evaluation_protocol"]
    assert m["test_auc"] > 0.62 and m["walk_forward_mean_auc"] > 0.62        # the edge must be real and stable
    assert all(v > 0.55 for v in m["walk_forward_auc"].values())             # positive in every tested year
    assert m["test_accuracy"] > m["baseline_accuracy_majority_class"]


def test_risk_forecast_unavailable_without_candles(monkeypatch):
    from app.modules.ai import ml_service
    from app.modules.market_data import live
    monkeypatch.setattr(live, "_daily", {})
    assert ml_service.risk_forecast_service.predict("SBIN") is None
    assert ml_service.risk_forecast_service.predict("WIPRO") is None         # no model for non-AI stocks
