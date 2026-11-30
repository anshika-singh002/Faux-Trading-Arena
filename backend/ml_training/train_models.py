"""
Retrain Model 1 (UP/DOWN), Model 2 (BUY/HOLD/SELL) and Model 3 (risk forecast) with a
leak-free protocol.

Run from the backend folder:
    python ml_training/train_models.py            # all three
    python ml_training/train_models.py model3     # just one

Model 3 exists because it is the one thing these features CAN forecast: whether a stock's
volatility will rise over the next 10 days (walk-forward AUC about 0.72 in every year tested),
while the direction of price (Models 1 and 2) stays close to a coin flip.

Protocol
  * Data: Yahoo Finance daily candles (split-adjusted Close, same source as the live app).
  * Features: app/modules/ai/features.py, the exact code the live API uses.
  * Label at day t: the return from close[t] to close[t+5] (5 trading days ahead).
  * Split by TIME, never at random:
        train      up to 2023-12-31
        validation 2024            (early stopping only)
        test       2025-01-01 ->   (touched once, reported as the honest score)
    A 5-day gap is dropped before each boundary so labels never straddle a split.
  * Small, heavily regularised trees: daily technical features carry very little
    signal, so a large model only memorises noise.
  * The deployed model is refit on ALL data with the number of trees chosen above.
    Reported metrics always come from the held-out stage, never from the refit.
"""
from __future__ import annotations

import json
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, balanced_accuracy_score, log_loss, roc_auc_score

warnings.filterwarnings("ignore")
BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

from app.modules.ai.features import FEATURE_COLUMNS, build_feature_frame  # noqa: E402

ML_DIR = BACKEND / "ml_models"
HORIZON = 5
VOL_HORIZON = 10
BAND = 0.015                       # Model 2: BUY above +1.5%, SELL below -1.5%
TRAIN_END = pd.Timestamp("2023-12-31")
VAL_END = pd.Timestamp("2024-12-31")
START = "2012-01-01"

TICKERS = {
    "SBI": "SBIN.NS", "Reliance": "RELIANCE.NS", "HDFC Bank": "HDFCBANK.NS",
    "Aditya Birla Capital": "ABCAPITAL.NS", "ICICI Bank": "ICICIBANK.NS",
    "Infosys": "INFY.NS", "TCS": "TCS.NS", "ITC": "ITC.NS",
    "Larsen & Toubro": "LT.NS", "Bharti Airtel": "BHARTIARTL.NS",
}
BENCH = {"nifty": "^NSEI", "bank": "^NSEBANK", "vix": "^INDIAVIX"}

PARAMS = dict(
    max_depth=3, learning_rate=0.03, subsample=0.7, colsample_bytree=0.6,
    min_child_weight=60, reg_lambda=15.0, reg_alpha=1.0, gamma=0.5,
    tree_method="hist", n_jobs=4, random_state=7,
)


def download() -> dict[str, pd.DataFrame]:
    import yfinance as yf

    symbols = list(TICKERS.values()) + list(BENCH.values())
    raw = yf.download(symbols, start=START, interval="1d", progress=False,
                      auto_adjust=False, threads=True, group_by="ticker")
    out = {}
    for sym in symbols:
        df = raw[sym].rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
        out[sym] = df.dropna(subset=["close"])
    return out


def build_dataset(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    parts = []
    for code, (company, ticker) in enumerate(TICKERS.items()):
        stock = data[ticker]
        aligned = {}
        for key, sym in BENCH.items():
            b = data[sym]
            aligned[key] = b.reindex(stock.index.union(b.index)).ffill().reindex(stock.index).bfill()
        feats = build_feature_frame(stock, aligned["nifty"], aligned["bank"], aligned["vix"])
        feats.insert(0, "Company_Code", float(code))
        feats["fwd"] = stock["close"].shift(-HORIZON) / stock["close"] - 1
        # Model 3 label: does realised volatility over the next 10 days exceed the trailing 20-day level?
        r1 = stock["close"].pct_change()
        fvol = r1.rolling(VOL_HORIZON).std().shift(-VOL_HORIZON)
        feats["vol_up"] = (fvol > r1.rolling(20).std()).astype(float).where(fvol.notna())
        feats["company"] = company
        parts.append(feats)
    ds = pd.concat(parts).sort_index()
    ds.index.name = "date"
    return ds.iloc[:]  # keep rows without a label too (used for nothing but kept explicit)


def split_masks(ds: pd.DataFrame):
    dates = ds.index
    gap = pd.Timedelta(days=HORIZON * 2)  # calendar-day cushion for 5 trading days
    train = dates <= TRAIN_END - gap
    val = (dates > TRAIN_END) & (dates <= VAL_END - gap)
    test = dates > VAL_END
    return train, val, test


def edge_stats(p: np.ndarray, fwd: np.ndarray) -> dict:
    """Average forward return of the most-bullish vs most-bearish fifth of predictions."""
    order = np.argsort(p)
    k = max(1, len(p) // 5)
    return {
        "top_quintile_fwd_return_pct": round(float(fwd[order[-k:]].mean() * 100), 3),
        "bottom_quintile_fwd_return_pct": round(float(fwd[order[:k]].mean() * 100), 3),
    }


def fit_binary(Xtr, ytr, Xva, yva, n_max=800):
    m = xgb.XGBClassifier(objective="binary:logistic", n_estimators=n_max,
                          eval_metric="logloss", early_stopping_rounds=40, **PARAMS)
    m.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False)
    return m


def train_model1(ds: pd.DataFrame) -> dict:
    cols = ["Company_Code"] + FEATURE_COLUMNS
    lab = ds.dropna(subset=["fwd"]).copy()
    lab["y"] = (lab["fwd"] > 0).astype(int)
    tr, va, te = split_masks(lab)
    Xtr, ytr, Xva, yva = lab.loc[tr, cols], lab.loc[tr, "y"], lab.loc[va, cols], lab.loc[va, "y"]
    Xte, yte, fte = lab.loc[te, cols], lab.loc[te, "y"].values, lab.loc[te, "fwd"].values

    model = fit_binary(Xtr, ytr, Xva, yva)
    best_n = int(model.best_iteration + 1)
    p_te = model.predict_proba(Xte)[:, 1]
    base = float(ytr.mean())
    metrics = {
        "test_samples": int(len(yte)),
        "test_start": str(Xte.index.min().date()), "test_end": str(Xte.index.max().date()),
        "test_accuracy": round(float(accuracy_score(yte, p_te >= 0.5)), 4),
        "test_balanced_accuracy": round(float(balanced_accuracy_score(yte, p_te >= 0.5)), 4),
        "test_auc": round(float(roc_auc_score(yte, p_te)), 4),
        "test_logloss": round(float(log_loss(yte, p_te)), 4),
        "baseline_accuracy_always_up": round(float(yte.mean()), 4),
        "train_up_rate": round(base, 4),
        "best_n_estimators": best_n,
        **edge_stats(p_te, fte),
    }

    per_company = {}
    for code, company in enumerate(TICKERS):
        mask = (Xte["Company_Code"] == code).values
        yc, pc = yte[mask], p_te[mask]
        per_company[company] = {
            "accuracy": round(float(accuracy_score(yc, pc >= 0.5)), 4),
            "balanced_accuracy": round(float(balanced_accuracy_score(yc, pc >= 0.5)), 4),
            "auc": round(float(roc_auc_score(yc, pc)), 4),
        }

    # Walk-forward: train on everything before year Y, test on year Y
    folds = {}
    for year in (2021, 2022, 2023, 2024, 2025):
        d = lab.index
        tr_y = d < pd.Timestamp(f"{year}-01-01") - pd.Timedelta(days=HORIZON * 2)
        te_y = (d >= pd.Timestamp(f"{year}-01-01")) & (d < pd.Timestamp(f"{year + 1}-01-01"))
        if te_y.sum() < 100:
            continue
        m = xgb.XGBClassifier(objective="binary:logistic", n_estimators=best_n, **PARAMS)
        m.fit(lab.loc[tr_y, cols], lab.loc[tr_y, "y"])
        pf = m.predict_proba(lab.loc[te_y, cols])[:, 1]
        folds[str(year)] = {
            "auc": round(float(roc_auc_score(lab.loc[te_y, "y"], pf)), 4),
            "accuracy": round(float(accuracy_score(lab.loc[te_y, "y"], pf >= 0.5)), 4),
        }
    metrics["walk_forward"] = folds
    metrics["walk_forward_mean_auc"] = round(float(np.mean([f["auc"] for f in folds.values()])), 4)

    up_thr, down_thr = round(base + 0.04, 4), round(base - 0.04, 4)
    sig = np.where(p_te >= up_thr, "UP", np.where(p_te <= down_thr, "DOWN", "NEUTRAL"))
    class_mean = {s: round(float(np.clip(fte[sig == s].mean(), -0.03, 0.03)), 5) if (sig == s).any() else 0.0
                  for s in ("UP", "DOWN", "NEUTRAL")}
    share = {s: round(float((sig == s).mean()), 3) for s in ("UP", "DOWN", "NEUTRAL")}

    # Deployed model: refit on all labelled data with the validated number of trees
    final = xgb.XGBClassifier(objective="binary:logistic", n_estimators=best_n, **PARAMS)
    final.fit(lab[cols], lab["y"])

    d = ML_DIR / "model1"
    d.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, d / "faux_trading_global_xgboost.pkl")
    joblib.dump(cols, d / "features.pkl")
    joblib.dump({c: i for i, c in enumerate(TICKERS)}, d / "company_codes.pkl")
    pd.DataFrame([
        {"Company": c, "Accuracy": f"{v['accuracy'] * 100:.2f}%",
         "Balanced_Accuracy": f"{v['balanced_accuracy'] * 100:.2f}%", "ROC_AUC": f"{v['auc']:.3f}"}
        for c, v in per_company.items()
    ]).to_csv(d / "company_performance.csv", index=False)
    config = {
        "model_type": "Global XGBoost (regularised)",
        "prediction_type": "5-Day Stock Direction",
        "companies": list(TICKERS), "number_of_companies": len(TICKERS),
        "number_of_features": len(cols), "features": cols,
        "training_start": START, "training_end": str(lab.index.max().date()),
        "evaluation_protocol": "time split: train<=2023, validation 2024, test 2025+ (held out)",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "UP_threshold": up_thr, "DOWN_threshold": down_thr,
        "class_mean_fwd_return": class_mean, "signal_share_test": share,
        "test_accuracy": metrics["test_accuracy"], "test_auc": metrics["test_auc"],
        "metrics": metrics, "per_company": per_company,
    }
    (d / "config.json").write_text(json.dumps(config, indent=2))
    (d / "final_predictions.csv").unlink(missing_ok=True)   # stale, pre-retrain output
    return {"metrics": metrics, "per_company": per_company, "signal_share": share, "class_mean": class_mean}


def train_model2(ds: pd.DataFrame) -> dict:
    cols = ["Company_Code"] + FEATURE_COLUMNS
    lab = ds.dropna(subset=["fwd"]).copy()
    lab["y"] = np.where(lab["fwd"] > BAND, 2, np.where(lab["fwd"] < -BAND, 0, 1))   # 0 SELL 1 HOLD 2 BUY
    tr, va, te = split_masks(lab)
    Xtr, ytr, Xva, yva = lab.loc[tr, cols], lab.loc[tr, "y"], lab.loc[va, cols], lab.loc[va, "y"]
    Xte, yte, fte = lab.loc[te, cols], lab.loc[te, "y"].values, lab.loc[te, "fwd"].values

    kw = dict(objective="multi:softprob", num_class=3, **PARAMS)
    model = xgb.XGBClassifier(n_estimators=800, eval_metric="mlogloss", early_stopping_rounds=40, **kw)
    model.fit(Xtr, ytr, eval_set=[(Xva, yva)], verbose=False)
    best_n = int(model.best_iteration + 1)

    prior = np.array([(ytr == c).mean() for c in range(3)])
    P = model.predict_proba(Xte)

    def decide(probs: np.ndarray, min_edge: float) -> np.ndarray:
        """BUY/SELL only when that class is the most likely AND beats its base rate by min_edge; else HOLD."""
        cls = probs.argmax(axis=1)
        edge = probs[np.arange(len(probs)), cls] - prior[cls]
        cls[(cls != 1) & (edge < min_edge)] = 1
        return cls

    min_edge = 0.05
    pred = decide(P, min_edge)
    majority = float(np.bincount(yte).max() / len(yte))
    buy, sell = pred == 2, pred == 0
    metrics = {
        "test_samples": int(len(yte)),
        "test_start": str(Xte.index.min().date()), "test_end": str(Xte.index.max().date()),
        "test_accuracy": round(float(accuracy_score(yte, pred)), 4),
        "test_accuracy_argmax": round(float(accuracy_score(yte, P.argmax(axis=1))), 4),
        "baseline_accuracy_majority_class": round(majority, 4),
        "test_logloss": round(float(log_loss(yte, P)), 4),
        "buy_auc": round(float(roc_auc_score(yte == 2, P[:, 2])), 4),
        "sell_auc": round(float(roc_auc_score(yte == 0, P[:, 0])), 4),
        "signal_share": {"SELL": round(float(sell.mean()), 3), "HOLD": round(float((pred == 1).mean()), 3),
                         "BUY": round(float(buy.mean()), 3)},
        "avg_fwd_return_pct_after_buy": round(float(fte[buy].mean() * 100), 3) if buy.any() else None,
        "avg_fwd_return_pct_after_sell": round(float(fte[sell].mean() * 100), 3) if sell.any() else None,
        "avg_fwd_return_pct_all_days": round(float(fte.mean() * 100), 3),
        "buy_precision": round(float((yte[buy] == 2).mean()), 4) if buy.any() else None,
        "sell_precision": round(float((yte[sell] == 0).mean()), 4) if sell.any() else None,
        "best_n_estimators": best_n,
    }
    class_mean = {
        "SELL": round(float(np.clip(fte[sell].mean(), -0.03, 0.03)), 5) if sell.any() else 0.0,
        "HOLD": round(float(np.clip(fte[pred == 1].mean(), -0.03, 0.03)), 5),
        "BUY": round(float(np.clip(fte[buy].mean(), -0.03, 0.03)), 5) if buy.any() else 0.0,
    }

    final = xgb.XGBClassifier(n_estimators=best_n, **kw)
    final.fit(lab[cols], lab["y"])

    d = ML_DIR / "model2"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*_bhs.pkl"):
        old.unlink()                              # per-stock models replaced by one pooled model
    joblib.dump(final, d / "global_bhs.pkl")
    (d / "features_model2.json").write_text(json.dumps(cols, indent=2))
    config = {
        "model_type": "XGBoost 3-Class Classifier (pooled across stocks, regularised)",
        "objective": "multi:softprob", "classes": ["SELL", "HOLD", "BUY"],
        "label_map": {"SELL": 0, "HOLD": 1, "BUY": 2},
        "buy_threshold": BAND, "sell_threshold": -BAND, "horizon_trading_days": HORIZON,
        "n_features": len(cols), "stocks": list(TICKERS),
        "company_codes": {c: i for i, c in enumerate(TICKERS)},
        "training_start": START, "training_end": str(lab.index.max().date()),
        "train_period": f"{START} to {lab.index.max().date()}",
        "evaluation_protocol": "time split: train<=2023, validation 2024, test 2025+ (held out)",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "class_prior": [round(float(x), 4) for x in prior], "min_edge": min_edge,
        "class_mean_fwd_return": class_mean,
        "model_version": "Model2_pooled_v2", "metrics": metrics,
    }
    (d / "config.json").write_text(json.dumps(config, indent=2))
    return metrics


def train_model3(ds: pd.DataFrame) -> dict:
    """Risk forecast: probability that the next 10 trading days are MORE volatile than the last 20."""
    cols = ["Company_Code"] + FEATURE_COLUMNS
    lab = ds.dropna(subset=["vol_up"]).copy()
    d = lab.index
    gap = pd.Timedelta(days=VOL_HORIZON * 2)
    tr = d <= TRAIN_END - gap
    va = (d > TRAIN_END) & (d <= VAL_END - gap)
    te = d > VAL_END
    Xtr, ytr, Xva, yva = lab.loc[tr, cols], lab.loc[tr, "vol_up"], lab.loc[va, cols], lab.loc[va, "vol_up"]
    Xte, yte = lab.loc[te, cols], lab.loc[te, "vol_up"].values

    model = fit_binary(Xtr, ytr, Xva, yva)
    best_n = int(model.best_iteration + 1)
    p = model.predict_proba(Xte)[:, 1]
    base = float(ytr.mean())
    # Naive baseline: today's volatility ranking alone (high-vol stocks tend to calm down)
    naive_auc = float(roc_auc_score(yte, -Xte["Vol20"].fillna(Xte["Vol20"].median())))
    metrics = {
        "test_samples": int(len(yte)),
        "test_start": str(Xte.index.min().date()), "test_end": str(Xte.index.max().date()),
        "test_accuracy": round(float(accuracy_score(yte, p >= base)), 4),
        "test_auc": round(float(roc_auc_score(yte, p)), 4),
        "test_logloss": round(float(log_loss(yte, p)), 4),
        "baseline_accuracy_majority_class": round(float(max(yte.mean(), 1 - yte.mean())), 4),
        "naive_single_feature_auc": round(naive_auc, 4),
        "train_rise_rate": round(base, 4), "best_n_estimators": best_n,
    }
    order = np.argsort(p)
    k = len(p) // 5
    metrics["rise_rate_when_top_quintile"] = round(float(yte[order[-k:]].mean()), 4)
    metrics["rise_rate_when_bottom_quintile"] = round(float(yte[order[:k]].mean()), 4)

    folds = {}
    for year in (2021, 2022, 2023, 2024, 2025):
        tr_y = d < pd.Timestamp(f"{year}-01-01") - gap
        te_y = (d >= pd.Timestamp(f"{year}-01-01")) & (d < pd.Timestamp(f"{year + 1}-01-01"))
        if te_y.sum() < 100:
            continue
        m = xgb.XGBClassifier(objective="binary:logistic", n_estimators=best_n, **PARAMS)
        m.fit(lab.loc[tr_y, cols], lab.loc[tr_y, "vol_up"])
        pf = m.predict_proba(lab.loc[te_y, cols])[:, 1]
        folds[str(year)] = round(float(roc_auc_score(lab.loc[te_y, "vol_up"], pf)), 4)
    metrics["walk_forward_auc"] = folds
    metrics["walk_forward_mean_auc"] = round(float(np.mean(list(folds.values()))), 4)

    final = xgb.XGBClassifier(objective="binary:logistic", n_estimators=best_n, **PARAMS)
    final.fit(lab[cols], lab["vol_up"])
    out = ML_DIR / "model3"
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, out / "risk_forecast.pkl")
    (out / "features_model3.json").write_text(json.dumps(cols, indent=2))
    config = {
        "model_type": "XGBoost volatility-regime classifier (pooled, regularised)",
        "task": "P(realised volatility over the next 10 trading days > trailing 20-day volatility)",
        "horizon_trading_days": VOL_HORIZON, "company_codes": {c: i for i, c in enumerate(TICKERS)},
        "n_features": len(cols), "training_start": START, "training_end": str(lab.index.max().date()),
        "evaluation_protocol": "time split: train<=2023, validation 2024, test 2025+ (held out)",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "base_rate": round(base, 4), "rising_threshold": round(base + 0.10, 4), "falling_threshold": round(base - 0.10, 4),
        "metrics": metrics,
    }
    (out / "config.json").write_text(json.dumps(config, indent=2))
    return metrics


def main() -> None:
    wanted = set(sys.argv[1:]) or {"model1", "model2", "model3"}
    print("Downloading candles...", flush=True)
    ds = build_dataset(download())
    print(f"Dataset: {len(ds)} rows, {ds.index.min().date()} -> {ds.index.max().date()}", flush=True)
    if "model1" in wanted:
        r1 = train_model1(ds)
        print("\n=== MODEL 1 (held-out test) ===")
        print(json.dumps(r1["metrics"], indent=2))
        print("signal share:", r1["signal_share"], "class mean fwd:", r1["class_mean"])
    if "model2" in wanted:
        r2 = train_model2(ds)
        print("\n=== MODEL 2 (held-out test) ===")
        print(json.dumps(r2, indent=2))
    if "model3" in wanted:
        r3 = train_model3(ds)
        print("\n=== MODEL 3 risk forecast (held-out test) ===")
        print(json.dumps(r3, indent=2))


if __name__ == "__main__":
    main()
