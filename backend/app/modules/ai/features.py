"""
Feature engineering shared by training (ml_training/train_models.py) and live
inference (ml_service.py), so the model sees identical features in both places.

Design rules that keep the features honest:
  * every feature is scale-free (ratios, returns, oscillators). The old pipeline fed
    raw rupee MACD / momentum values to a model shared by stocks priced at Rs 260 and
    Rs 3,700, which made those columns meaningless across companies;
  * the weekday is the real calendar weekday of each candle, not a positional counter;
  * a row at date t only uses candles up to and including t (no look-ahead).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Every column build_feature_frame() produces, in a fixed order.
FEATURE_COLUMNS: list[str] = [
    "R1", "R3", "R5", "R10", "R20", "R1_L1", "R1_L2", "R1_L3",
    "SMA5_Ratio", "SMA10_Ratio", "SMA20_Ratio", "SMA50_Ratio", "SMA5_SMA20", "SMA20_SMA50",
    "EMA10_Ratio", "EMA20_Ratio",
    "RSI_Centered", "RSI7", "RSI_Diff",
    "MACD_Norm", "MACD_Hist_Norm",
    "Stoch_K", "Stoch_D", "Williams_R",
    "BB_Position", "BB_Bandwidth", "ATR_Norm",
    "Vol5", "Vol10", "Vol20", "VolRatio",
    "Mom60",
    "Volume_Ratio", "Volume_Change", "OBV_Trend",
    "Daily_Return", "Daily_Range", "Close_Position", "Upper_Shadow", "Lower_Shadow",
    "Nifty_R1", "Nifty_R5", "Nifty_R20", "Nifty_Trend20", "Nifty_Trend50", "Nifty_Vol20",
    "Bank_R5", "Bank_R20", "Bank_Trend20",
    "VIX", "VIX_R5", "VIX_Relative",
    "Alpha5", "Alpha20", "Market_Interaction",
    "DayOfWeek",
]


def _rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    avg_gain = delta.clip(lower=0).rolling(period).mean()
    avg_loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50.0)


def build_feature_frame(
    stock: pd.DataFrame,
    nifty: pd.DataFrame,
    bank: pd.DataFrame,
    vix: pd.DataFrame,
) -> pd.DataFrame:
    """
    Feature matrix with one row per candle of `stock`.

    All four frames need open/high/low/close/volume columns, the same row order, and
    the stock's DatetimeIndex (the benchmarks already aligned to it). Rows early in
    the history contain NaN until each rolling window fills.
    """
    if not isinstance(stock.index, pd.DatetimeIndex):
        raise ValueError("build_feature_frame needs a DatetimeIndex (real weekday is a feature)")

    close = stock["close"].astype(float)
    open_ = stock["open"].astype(float)
    high = stock["high"].astype(float)
    low = stock["low"].astype(float)
    vol = stock["volume"].astype(float)
    idx = stock.index
    nc = pd.Series(nifty["close"].astype(float).values, index=idx)
    bc = pd.Series(bank["close"].astype(float).values, index=idx)
    vc = pd.Series(vix["close"].astype(float).values, index=idx)

    r1 = close.pct_change(1)
    r5 = close.pct_change(5)
    r20 = close.pct_change(20)

    sma5, sma10, sma20, sma50 = (close.rolling(n).mean() for n in (5, 10, 20, 50))
    ema10 = close.ewm(span=10, adjust=False).mean()
    ema20 = close.ewm(span=20, adjust=False).mean()

    rsi = _rsi(close, 14)

    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    macd_hist = macd - macd.ewm(span=9, adjust=False).mean()

    low14, high14 = low.rolling(14).min(), high.rolling(14).max()
    stoch_den = (high14 - low14).replace(0, np.nan)
    stoch_k = 100 * (close - low14) / stoch_den
    williams = -100 * (high14 - close) / stoch_den

    bb_std = close.rolling(20).std()
    bb_up, bb_lo = sma20 + 2 * bb_std, sma20 - 2 * bb_std
    bb_den = (bb_up - bb_lo).replace(0, np.nan)

    true_range = pd.concat(
        [high - low, (high - close.shift(1)).abs(), (low - close.shift(1)).abs()], axis=1
    ).max(axis=1)

    ann = np.sqrt(252)
    vol5, vol10, vol20 = (r1.rolling(n).std() * ann for n in (5, 10, 20))

    vol_sma20 = vol.rolling(20).mean().replace(0, np.nan)
    obv = (np.sign(close.diff()) * vol).fillna(0).cumsum()
    obv_trend = (obv - obv.rolling(20).mean()) / obv.abs().rolling(20).mean().replace(0, np.nan)

    candle = (high - low).replace(0, np.nan)

    n_r1, n_r5, n_r20 = nc.pct_change(1), nc.pct_change(5), nc.pct_change(20)

    f = pd.DataFrame(index=idx)
    f["R1"], f["R3"], f["R5"] = r1, close.pct_change(3), r5
    f["R10"], f["R20"] = close.pct_change(10), r20
    f["R1_L1"], f["R1_L2"], f["R1_L3"] = r1.shift(1), r1.shift(2), r1.shift(3)
    f["SMA5_Ratio"], f["SMA10_Ratio"] = close / sma5, close / sma10
    f["SMA20_Ratio"], f["SMA50_Ratio"] = close / sma20, close / sma50
    f["SMA5_SMA20"], f["SMA20_SMA50"] = sma5 / sma20, sma20 / sma50
    f["EMA10_Ratio"], f["EMA20_Ratio"] = close / ema10, close / ema20
    f["RSI_Centered"], f["RSI7"], f["RSI_Diff"] = rsi - 50, _rsi(close, 7), rsi.diff()
    f["MACD_Norm"], f["MACD_Hist_Norm"] = macd / close, macd_hist / close
    f["Stoch_K"], f["Stoch_D"], f["Williams_R"] = stoch_k, stoch_k.rolling(3).mean(), williams
    f["BB_Position"], f["BB_Bandwidth"] = (close - bb_lo) / bb_den, bb_den / sma20
    f["ATR_Norm"] = true_range.rolling(14).mean() / close
    f["Vol5"], f["Vol10"], f["Vol20"] = vol5, vol10, vol20
    f["VolRatio"] = vol5 / vol20.replace(0, np.nan)
    f["Mom60"] = close / close.shift(60) - 1
    f["Volume_Ratio"] = vol / vol_sma20
    f["Volume_Change"] = vol.pct_change(1).clip(-3, 3)
    f["OBV_Trend"] = obv_trend
    f["Daily_Return"] = (close - open_) / open_.replace(0, np.nan)
    f["Daily_Range"] = (high - low) / close
    f["Close_Position"] = (close - low) / candle
    f["Upper_Shadow"] = (high - np.maximum(open_, close)) / candle
    f["Lower_Shadow"] = (np.minimum(open_, close) - low) / candle
    f["Nifty_R1"], f["Nifty_R5"], f["Nifty_R20"] = n_r1, n_r5, n_r20
    f["Nifty_Trend20"] = nc / nc.rolling(20).mean()
    f["Nifty_Trend50"] = nc / nc.rolling(50).mean()
    f["Nifty_Vol20"] = n_r1.rolling(20).std() * ann
    f["Bank_R5"], f["Bank_R20"] = bc.pct_change(5), bc.pct_change(20)
    f["Bank_Trend20"] = bc / bc.rolling(20).mean()
    f["VIX"], f["VIX_R5"] = vc, vc.pct_change(5)
    f["VIX_Relative"] = vc / vc.rolling(20).mean()
    f["Alpha5"], f["Alpha20"] = r5 - n_r5, r20 - n_r20
    f["Market_Interaction"] = r1 * n_r1
    f["DayOfWeek"] = idx.dayofweek.astype(float)

    f = f.replace([np.inf, -np.inf], np.nan)
    return f[FEATURE_COLUMNS]


def latest_features(
    stock: pd.DataFrame,
    nifty: pd.DataFrame,
    bank: pd.DataFrame,
    vix: pd.DataFrame,
    feature_names: list[str],
    company_code: int | None = None,
) -> pd.DataFrame:
    """One-row frame (the most recent candle) in the column order a model was trained on."""
    frame = build_feature_frame(stock, nifty, bank, vix).iloc[[-1]].copy()
    if company_code is not None:
        frame["Company_Code"] = float(company_code)
    return frame.reindex(columns=feature_names)
