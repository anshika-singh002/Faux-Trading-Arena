"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import {
  TrendingUp, TrendingDown, Minus, RefreshCw, Info, Cpu,
} from "lucide-react";
import { formatCurrency } from "@/lib/format";
import {
  apiPredict, apiModel1PredictAll, apiModelPerformance, apiRiskForecastAll,
  type PredictionResult, type Model1Prediction, type ModelPerformance, type RiskForecast,
} from "@/lib/api";

const COMPANIES: Record<string, string> = {
  SBIN: "State Bank of India", RELIANCE: "Reliance Industries", HDFCBANK: "HDFC Bank",
  ABCAPITAL: "Aditya Birla Capital", ICICIBANK: "ICICI Bank", INFY: "Infosys", TCS: "TCS",
  ITC: "ITC", LT: "Larsen & Toubro", BHARTIARTL: "Bharti Airtel",
};
const SYMBOLS = Object.keys(COMPANIES);

const pct = (v: number | null | undefined, digits = 1) => (v == null ? "n/a" : `${(v * 100).toFixed(digits)}%`);

// ─── Honest scores: measured on data the models never saw ────────────────────

function PerformanceNote({ perf }: { perf: ModelPerformance | null }) {
  if (!perf) return null;
  const { model1: m1, model2: m2 } = perf;
  return (
    <div style={{ marginBottom: "1.5rem", padding: "0.875rem 1rem", background: "var(--color-warning-dim)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", fontSize: "0.8125rem", color: "var(--color-text-2)", lineHeight: 1.55 }}>
      <strong style={{ color: "var(--color-text)" }}>How good are these signals? Honest, held-out numbers.</strong>{" "}
      Tested on {m1.test_period} (data after training ended). Model 1 called the 5-day direction right{" "}
      <strong>{pct(m1.accuracy)}</strong> of the time (always guessing UP scores {pct(m1.baseline_accuracy)}; AUC {m1.auc?.toFixed(2)}, where 0.50 is a coin flip).
      Model 2 scored <strong>{pct(m2.accuracy)}</strong> against {pct(m2.baseline_accuracy)} for always picking the most common outcome.
      Price direction is mostly noise, so treat those two as weak evidence. The Risk Forecast is different: it scored{" "}
      <strong>{pct(perf.model3.accuracy)}</strong> against {pct(perf.model3.baseline_accuracy)} (AUC {perf.model3.auc?.toFixed(2)}, positive in every year tested).
    </div>
  );
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

type Dir2 = "UP" | "DOWN" | "NEUTRAL";
type Dir3 = "UP" | "DOWN" | "NEUTRAL";

function dirFrom(d: string): Dir2 {
  const u = d.toUpperCase();
  if (u === "BULLISH") return "UP";
  if (u === "BEARISH") return "DOWN";
  return "NEUTRAL";
}

function SignalBadge({ dir, large }: { dir: Dir2 | Dir3; large?: boolean }) {
  const map: Record<string, { color: string; bg: string; icon: React.ReactNode; label: string }> = {
    UP:      { color: "var(--color-positive)", bg: "var(--color-positive-dim)", icon: <TrendingUp size={large ? 13 : 11} />,  label: large ? "BULLISH" : "BUY" },
    DOWN:    { color: "var(--color-negative)", bg: "var(--color-negative-dim)", icon: <TrendingDown size={large ? 13 : 11} />, label: large ? "BEARISH" : "SELL" },
    NEUTRAL: { color: "var(--color-text-3)",   bg: "var(--color-border)",       icon: <Minus size={large ? 13 : 11} />,        label: "NEUTRAL" },
    BUY:     { color: "var(--color-positive)", bg: "var(--color-positive-dim)", icon: <TrendingUp size={11} />,  label: "BUY" },
    SELL:    { color: "var(--color-negative)", bg: "var(--color-negative-dim)", icon: <TrendingDown size={11} />, label: "SELL" },
    HOLD:    { color: "var(--color-warning)",  bg: "var(--color-warning-dim)",  icon: <Minus size={11} />,        label: "HOLD" },
  };
  const c = map[dir] ?? map.NEUTRAL;
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 4,
      padding: large ? "4px 12px" : "3px 10px",
      borderRadius: "var(--radius-full)",
      background: c.bg, color: c.color,
      fontSize: large ? "0.8125rem" : "0.75rem", fontWeight: 700,
    }}>
      {c.icon} {c.label}
    </span>
  );
}

function ProbBar3({ buy, hold, sell }: { buy: number; hold: number; sell: number }) {
  return (
    <div>
      <div style={{ display: "flex", height: 6, borderRadius: 3, overflow: "hidden", gap: 1 }}>
        <div style={{ width: `${Math.round(buy*100)}%`,  background: "var(--color-positive)" }} />
        <div style={{ width: `${Math.round(hold*100)}%`, background: "var(--color-warning)" }} />
        <div style={{ width: `${Math.round(sell*100)}%`, background: "var(--color-negative)" }} />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 4 }}>
        <span style={{ fontSize: "0.625rem", color: "var(--color-positive)", fontFamily: "var(--font-mono)" }}>{Math.round(buy*100)}% buy</span>
        <span style={{ fontSize: "0.625rem", color: "var(--color-warning)",  fontFamily: "var(--font-mono)" }}>{Math.round(hold*100)}% hold</span>
        <span style={{ fontSize: "0.625rem", color: "var(--color-negative)", fontFamily: "var(--font-mono)" }}>{Math.round(sell*100)}% sell</span>
      </div>
    </div>
  );
}

function ProbBar2({ up, down }: { up: number; down: number }) {
  return (
    <div>
      <div style={{ display: "flex", height: 6, borderRadius: 3, overflow: "hidden", gap: 1 }}>
        <div style={{ width: `${Math.round(up*100)}%`,   background: "var(--color-positive)" }} />
        <div style={{ width: `${Math.round(down*100)}%`, background: "var(--color-negative)" }} />
      </div>
      <div style={{ display: "flex", justifyContent: "space-between", marginTop: 4 }}>
        <span style={{ fontSize: "0.6875rem", color: "var(--color-positive)", fontFamily: "var(--font-mono)" }}>↑ {Math.round(up*100)}% up</span>
        <span style={{ fontSize: "0.6875rem", color: "var(--color-negative)", fontFamily: "var(--font-mono)" }}>↓ {Math.round(down*100)}% down</span>
      </div>
    </div>
  );
}

// ─── Card data types ──────────────────────────────────────────────────────────

interface Card2 {
  symbol: string; company: string; direction: Dir3;
  score: number; priceCurrent: number; priceMedium: number;
  pBuy?: number; pHold?: number; pSell?: number;
  pUp?: number; pDown?: number; isLive: boolean;
}

// ─── Model 2 tab ──────────────────────────────────────────────────────────────

function Model2Tab({ perf }: { perf: ModelPerformance | null }) {
  const [cards, setCards]   = useState<Card2[]>([]);
  const [loading, setLoading] = useState(true);
  const [liveCount, setLiveCount] = useState(0);
  const [fetched, setFetched] = useState<Date | null>(null);

  async function fetch(initial = false) {
    if (!initial) setLoading(true);
    const results: Card2[] = [];
    let live = 0;
    await Promise.all(SYMBOLS.map(async (sym) => {
      try {
        const r: PredictionResult = await apiPredict(sym);
        // Mock output (no real candles) carries no probabilities: show nothing rather than invent them
        if (r.is_mock || !r.probabilities) return;
        live++;
        const dir = dirFrom(r.direction);
        results.push({ symbol: sym, company: COMPANIES[sym], direction: dir, score: r.confidence_score,
          priceCurrent: r.current_price, priceMedium: r.predicted_price_medium,
          pBuy: r.probabilities.buy, pHold: r.probabilities.hold, pSell: r.probabilities.sell, isLive: true });
      } catch {
        return; // model unreachable: show nothing for this stock rather than a stored snapshot
      }
    }));
    results.sort((a, b) => b.score - a.score);
    setCards(results); setLiveCount(live); setFetched(new Date()); setLoading(false);
  }

  useEffect(() => {
    const id = setTimeout(() => fetch(), 0);
    return () => clearTimeout(id);
  }, []);

  return (
    <div>
      {/* Header row */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "1.25rem" }}>
        <div>
          <p style={{ fontSize: "0.875rem", color: "var(--color-text-3)", margin: 0 }}>
            Pooled XGBoost classifier · scale-free features · 3-class BUY / HOLD / SELL · 5-day horizon
          </p>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          {!loading && liveCount > 0 && (
            <span style={{ fontSize: "0.75rem", color: "var(--color-positive)", background: "var(--color-positive-dim)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontWeight: 600 }}>
              Live · {liveCount}/10
            </span>
          )}
          {fetched && <span style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>{fetched.toLocaleTimeString("en-IN")}</span>}
          <button onClick={() => fetch()} disabled={loading} style={{ background: "none", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.375rem 0.75rem", cursor: "pointer", color: "var(--color-text-3)", display: "flex", alignItems: "center", gap: 5, fontSize: "0.8125rem", fontFamily: "inherit", opacity: loading ? 0.5 : 1 }}>
            <RefreshCw size={12} style={{ animation: loading ? "spin 1s linear infinite" : "none" }} /> Refresh
          </button>
        </div>
      </div>

      {/* Summary */}
      {!loading && (
        <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1.5rem" }}>
          {[
            { label: "Bullish", count: cards.filter(c=>c.direction==="UP").length,      color: "var(--color-positive)" },
            { label: "Bearish", count: cards.filter(c=>c.direction==="DOWN").length,    color: "var(--color-negative)" },
            { label: "Neutral", count: cards.filter(c=>c.direction==="NEUTRAL").length, color: "var(--color-text-3)" },
          ].map(({label,count,color}) => (
            <div key={label} style={{ display: "flex", alignItems: "center", gap: 8, padding: "0.5rem 1rem", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)" }}>
              <span style={{ fontFamily: "var(--font-mono)", fontSize: "1.25rem", fontWeight: 800, color, lineHeight: 1 }}>{count}</span>
              <span style={{ fontSize: "0.8125rem", color: "var(--color-text-3)" }}>{label}</span>
            </div>
          ))}
        </div>
      )}

      {/* Cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(300px, 1fr))", gap: "1rem" }}>
        {loading
          ? SYMBOLS.map(sym => (
            <div key={sym} style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderTop: "3px solid var(--color-border)", borderRadius: "var(--radius-xl)", padding: "1.25rem" }}>
              <div style={{ display:"flex", gap:10, marginBottom:14 }}>
                <div style={{ width:36,height:36,borderRadius:8,background:"var(--color-border)" }} className="skeleton" />
                <div style={{ flex:1 }}>
                  <div style={{ height:14,width:"40%",background:"var(--color-border)",borderRadius:4,marginBottom:6 }} className="skeleton" />
                  <div style={{ height:10,width:"60%",background:"var(--color-border)",borderRadius:4 }} className="skeleton" />
                </div>
              </div>
              <div style={{ height:6,borderRadius:3,background:"var(--color-border)",marginBottom:12 }} className="skeleton" />
            </div>
          ))
          : cards.map((card) => {
            const diffPct = card.priceCurrent > 0 ? ((card.priceMedium-card.priceCurrent)/card.priceCurrent)*100 : 0;
            return (
              <div key={card.symbol} style={{
                background: "var(--color-surface)",
                border: "1px solid var(--color-border)",
                borderTop: `3px solid ${card.direction==="UP"?"var(--color-positive)":card.direction==="DOWN"?"var(--color-negative)":"var(--color-border)"}`,
                borderRadius: "var(--radius-xl)", padding: "1.25rem",
              }}>
                <div style={{ display:"flex", justifyContent:"space-between", marginBottom:"1rem" }}>
                  <div>
                    <Link href={`/market/${card.symbol}`} style={{ fontWeight:700, fontSize:"1rem", color:"var(--color-text)", textDecoration:"none" }}>{card.symbol}</Link>
                    <div style={{ fontSize:"0.75rem", color:"var(--color-text-3)", marginTop:2 }}>{card.company}</div>
                  </div>
                  <SignalBadge dir={card.direction} />
                </div>
                <div style={{ display:"flex", alignItems:"baseline", gap:"0.5rem", marginBottom:"1rem" }}>
                  <span style={{ fontFamily:"var(--font-mono)", fontSize:"1.125rem", fontWeight:700 }}>{formatCurrency(card.priceCurrent)}</span>
                  {card.priceCurrent > 0 && (
                    <span style={{ fontSize:"0.8125rem", fontFamily:"var(--font-mono)", color: diffPct>=0?"var(--color-positive)":"var(--color-negative)" }}>
                      {diffPct>=0?"+":""}{diffPct.toFixed(1)}% hist. avg
                    </span>
                  )}
                </div>
                <div style={{ marginBottom:"0.875rem" }}>
                  {card.pBuy !== undefined
                    ? <ProbBar3 buy={card.pBuy} hold={card.pHold??0} sell={card.pSell??0} />
                    : <ProbBar2 up={card.pUp??0} down={card.pDown??0} />
                  }
                </div>
                <div style={{ display:"flex", justifyContent:"space-between", paddingTop:"0.75rem", borderTop:"1px solid var(--color-border-dim)" }}>
                  <div>
                    <div style={{ fontSize:"0.625rem", color:"var(--color-text-3)", marginBottom:2 }} title="Average 5-day move that followed this signal in the held-out test period. Not a forecast.">AVG 5-DAY OUTCOME</div>
                    <div style={{ fontFamily:"var(--font-mono)", fontWeight:600, fontSize:"0.875rem", color: card.direction==="UP"?"var(--color-positive)":card.direction==="DOWN"?"var(--color-negative)":"var(--color-text-2)" }}>
                      {formatCurrency(card.priceMedium)}
                    </div>
                  </div>
                  <div style={{ textAlign:"right" }}>
                    <div style={{ fontSize:"0.625rem", color:"var(--color-text-3)", marginBottom:2 }}>HELD-OUT ACCURACY</div>
                    <div style={{ fontFamily:"var(--font-mono)", fontWeight:600, fontSize:"0.875rem", color:"var(--color-text-2)" }}>{pct(perf?.model2.accuracy)}</div>
                  </div>
                </div>
              </div>
            );
          })
        }
      </div>
    </div>
  );
}

// ─── Model 3 tab: risk forecast (the model with a real, stable edge) ──────────

function Model3Tab({ perf }: { perf: ModelPerformance | null }) {
  const [rows, setRows] = useState<RiskForecast[]>([]);
  const [loading, setLoading] = useState(true);
  const m3 = perf?.model3;

  useEffect(() => {
    apiRiskForecastAll().then(setRows).catch(() => setRows([])).finally(() => setLoading(false));
  }, []);

  const color = (o: string) => (o === "rising" ? "var(--color-negative)" : o === "falling" ? "var(--color-positive)" : "var(--color-text-3)");

  return (
    <div>
      <p style={{ fontSize: "0.875rem", color: "var(--color-text-3)", margin: "0 0 1.25rem" }}>
        Pooled XGBoost · chance that the next 10 trading days are <strong>more volatile</strong> than the last 20. It forecasts risk, not direction.
      </p>
      {m3 && (
        <div style={{ display: "flex", gap: "1px", background: "var(--color-border)", borderRadius: "var(--radius-xl)", overflow: "hidden", marginBottom: "1.5rem" }}>
          {[
            { label: "Held-out Accuracy", value: pct(m3.accuracy) },
            { label: "Baseline", value: pct(m3.baseline_accuracy) },
            { label: "Held-out AUC", value: m3.auc?.toFixed(2) ?? "n/a" },
            { label: "Walk-forward AUC", value: m3.walk_forward_auc?.toFixed(2) ?? "n/a" },
            { label: "Top-fifth hit rate", value: pct(m3.top_quintile_rise_rate, 0) },
            { label: "Bottom-fifth hit rate", value: pct(m3.bottom_quintile_rise_rate, 0) },
          ].map(({ label, value }) => (
            <div key={label} style={{ flex: 1, background: "var(--color-surface)", padding: "0.875rem 1rem", textAlign: "center" }}>
              <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "0.9375rem" }}>{value}</div>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)", marginTop: 2 }}>{label}</div>
            </div>
          ))}
        </div>
      )}
      <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-xl)", overflow: "hidden" }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Stock</th><th>Company</th>
              <th style={{ textAlign: "right" }}>Volatility now (annualised)</th>
              <th style={{ textAlign: "center" }}>Chance risk rises</th>
              <th style={{ textAlign: "center" }}>Outlook</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={5} style={{ textAlign: "center", color: "var(--color-text-3)", padding: "1.5rem" }}>Loading…</td></tr>
            ) : rows.length === 0 ? (
              <tr><td colSpan={5} style={{ textAlign: "center", color: "var(--color-text-3)", padding: "1.5rem" }}>Risk forecast unavailable until live price history loads.</td></tr>
            ) : rows.map((r) => (
              <tr key={r.symbol}>
                <td><Link href={`/market/${r.symbol}`} style={{ fontWeight: 600, color: "var(--color-text)", textDecoration: "none" }}>{r.symbol}</Link></td>
                <td style={{ color: "var(--color-text-2)", fontSize: "0.875rem" }}>{r.company}</td>
                <td style={{ textAlign: "right", fontFamily: "var(--font-mono)", fontSize: "0.875rem" }}>{r.current_volatility_pct != null ? `${r.current_volatility_pct.toFixed(1)}%` : "n/a"}</td>
                <td style={{ textAlign: "center" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, justifyContent: "center" }}>
                    <div style={{ width: 80, height: 6, borderRadius: 3, background: "var(--color-border)", overflow: "hidden" }}>
                      <div style={{ width: `${Math.round(r.p_rise * 100)}%`, height: "100%", background: color(r.outlook), borderRadius: 3 }} />
                    </div>
                    <span style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem", minWidth: 36 }}>{Math.round(r.p_rise * 100)}%</span>
                  </div>
                </td>
                <td style={{ textAlign: "center", fontWeight: 700, fontSize: "0.75rem", color: color(r.outlook), textTransform: "uppercase" }}>{r.outlook}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p style={{ fontSize: "0.75rem", color: "var(--color-text-3)", marginTop: "0.75rem" }}>
        &ldquo;Rising&rdquo; means bigger daily swings are likely, in either direction. Consider smaller position sizes. In the training data volatility rose about {pct(m3?.base_rate, 0)} of the time, so only readings well above or below that carry information.
      </p>
    </div>
  );
}

// ─── Model 1 tab ──────────────────────────────────────────────────────────────

function Model1Tab() {
  const [preds, setPreds]     = useState<Model1Prediction[]>([]);
  const [info, setInfo]       = useState<Record<string, unknown>>({});
  const [loading, setLoading] = useState(true);
  const [fetched, setFetched] = useState<Date | null>(null);

  async function fetch(initial = false) {
    if (!initial) setLoading(true);
    try {
      const r = await apiModel1PredictAll();
      setPreds(r.predictions);
      setInfo(r.model_info as Record<string, unknown>);
      setFetched(new Date());
    } catch { /* keep existing */ }
    finally { setLoading(false); }
  }

  useEffect(() => {
    const id = setTimeout(() => fetch(), 0);
    return () => clearTimeout(id);
  }, []);

  const bullish = preds.filter(p => p.direction === "UP").length;
  const bearish = preds.filter(p => p.direction === "DOWN").length;

  return (
    <div>
      {/* Header row */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "1.25rem" }}>
        <p style={{ fontSize: "0.875rem", color: "var(--color-text-3)", margin: 0 }}>
          Single global XGBoost · {(info.n_features as number) || 0} features · Binary UP / DOWN · 5-day horizon
        </p>
        <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
          {!loading && preds.length > 0 && preds[0].is_live && (
            <span style={{ fontSize: "0.75rem", color: "var(--color-positive)", background: "var(--color-positive-dim)", padding: "3px 10px", borderRadius: "var(--radius-full)", fontWeight: 600 }}>Live</span>
          )}
          {fetched && <span style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>{fetched.toLocaleTimeString("en-IN")}</span>}
          <button onClick={() => fetch()} disabled={loading} style={{ background: "none", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.375rem 0.75rem", cursor: "pointer", color: "var(--color-text-3)", display: "flex", alignItems: "center", gap: 5, fontSize: "0.8125rem", fontFamily: "inherit", opacity: loading ? 0.5 : 1 }}>
            <RefreshCw size={12} style={{ animation: loading ? "spin 1s linear infinite" : "none" }} /> Refresh
          </button>
        </div>
      </div>

      {/* Model stats strip */}
      {!loading && Object.keys(info).length > 0 && (
        <div style={{ display: "flex", gap: "1px", background: "var(--color-border)", borderRadius: "var(--radius-xl)", overflow: "hidden", marginBottom: "1.5rem" }}>
          {[
            { label: "Held-out Accuracy", value: info.test_accuracy as string },
            { label: "Baseline (always UP)", value: (info.baseline_accuracy as string) ?? "n/a" },
            { label: "Held-out AUC",   value: String(info.test_auc) },
            { label: "Features",       value: String(info.n_features) },
            { label: "Train Period",   value: info.train_period as string },
            { label: "Bullish",        value: String(bullish), color: "var(--color-positive)" },
            { label: "Bearish",        value: String(bearish), color: "var(--color-negative)" },
          ].map(({ label, value, color }) => (
            <div key={label} style={{ flex: 1, background: "var(--color-surface)", padding: "0.875rem 1rem", textAlign: "center" }}>
              <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "0.9375rem", color: color ?? "var(--color-text)" }}>{value}</div>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)", marginTop: 2 }}>{label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Table */}
      <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-xl)", overflow: "hidden" }}>
        <table className="data-table">
          <thead>
            <tr>
              <th>Stock</th>
              <th>Company</th>
              <th style={{ textAlign: "right" }}>Current Price</th>
              <th style={{ textAlign: "right" }} title="Current price moved by the average 5-day return that followed this signal in the held-out period. Not a forecast.">Avg 5-day Outcome</th>
              <th style={{ textAlign: "center" }}>UP Probability</th>
              <th style={{ textAlign: "center" }}>Signal</th>
              <th style={{ textAlign: "right" }}>Held-out Acc.</th>
              <th style={{ textAlign: "right" }}>Held-out AUC</th>
            </tr>
          </thead>
          <tbody>
            {loading
              ? Array(10).fill(0).map((_, i) => (
                <tr key={i}>
                  {[120,140,80,80,120,80,60,60].map((w,j) => (
                    <td key={j}><div style={{ height:13,width:w,borderRadius:4,background:"var(--color-border)",margin:"0 auto"}} className="skeleton" /></td>
                  ))}
                </tr>
              ))
              : preds.map((p) => (
                <tr key={p.symbol}>
                  <td>
                    <Link href={`/market/${p.symbol}`} style={{ fontWeight:600, color:"var(--color-text)", textDecoration:"none" }}>{p.symbol}</Link>
                  </td>
                  <td style={{ color:"var(--color-text-2)", fontSize:"0.875rem" }}>{p.company}</td>
                  <td style={{ textAlign:"right", fontFamily:"var(--font-mono)", fontSize:"0.875rem" }}>{formatCurrency(p.current_price)}</td>
                  <td style={{ textAlign:"right", fontFamily:"var(--font-mono)", fontSize:"0.875rem", color: p.direction==="UP"?"var(--color-positive)":p.direction==="DOWN"?"var(--color-negative)":"var(--color-text-2)" }}>
                    {formatCurrency(p.predicted_price)}
                  </td>
                  <td style={{ textAlign:"center" }}>
                    {/* Visual bar for UP probability */}
                    <div style={{ display:"flex", alignItems:"center", gap:8, justifyContent:"center" }}>
                      <div style={{ width:80, height:6, borderRadius:3, background:"var(--color-border)", overflow:"hidden" }}>
                        <div style={{ width:`${Math.round(p.p_up*100)}%`, height:"100%", background: p.p_up>0.55?"var(--color-positive)":p.p_up<0.45?"var(--color-negative)":"var(--color-warning)", borderRadius:3 }} />
                      </div>
                      <span style={{ fontFamily:"var(--font-mono)", fontSize:"0.75rem", minWidth:36 }}>{Math.round(p.p_up*100)}%</span>
                    </div>
                  </td>
                  <td style={{ textAlign:"center" }}>
                    <SignalBadge dir={p.direction} />
                  </td>
                  <td style={{ textAlign:"right", fontFamily:"var(--font-mono)", color:"var(--color-text-2)", fontWeight:600, fontSize:"0.875rem" }}>{p.accuracy}</td>
                  <td style={{ textAlign:"right", fontFamily:"var(--font-mono)", color:"var(--color-text-2)", fontSize:"0.875rem" }}>{p.roc_auc.toFixed(3)}</td>
                </tr>
              ))
            }
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

export default function InsightsPage() {
  const [activeTab, setActiveTab] = useState<"model3" | "model2" | "model1">("model3");
  const [perf, setPerf] = useState<ModelPerformance | null>(null);
  useEffect(() => { apiModelPerformance().then(setPerf).catch(() => setPerf(null)); }, []);

  const tabs = [
    { id: "model3" as const, label: "Risk Forecast", sub: "Will volatility rise? · Reliable edge" },
    { id: "model1" as const, label: "Model 1", sub: "UP / DOWN · Global model" },
    { id: "model2" as const, label: "Model 2", sub: "BUY / HOLD / SELL · Pooled model" },
  ];

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto" }}>

      {/* Page header */}
      <div style={{ marginBottom: "1.75rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginBottom: "0.25rem" }}>
          <Cpu size={18} style={{ color: "var(--color-brand)" }} />
          <h1 style={{ fontSize: "1.5rem", fontWeight: 700, margin: 0 }}>AI Insights</h1>
        </div>
        <p style={{ fontSize: "0.875rem", color: "var(--color-text-3)", margin: 0 }}>
          XGBoost models trained on 2012 to 2026 NSE data · 10 Indian stocks · scored on a held-out test period
        </p>
      </div>

      <PerformanceNote perf={perf} />

      {/* Model tabs */}
      <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1.75rem" }}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            style={{
              padding: "0.875rem 1.25rem",
              borderRadius: "var(--radius-xl)",
              border: `1px solid ${activeTab === tab.id ? "var(--color-brand)" : "var(--color-border)"}`,
              background: activeTab === tab.id ? "var(--color-brand-subtle)" : "var(--color-surface)",
              cursor: "pointer", fontFamily: "inherit", textAlign: "left",
              transition: "all var(--transition-fast)",
              flex: 1,
            }}
          >
            <div style={{ fontWeight: 700, fontSize: "0.9375rem", color: activeTab === tab.id ? "var(--color-brand)" : "var(--color-text)", marginBottom: 3 }}>
              {tab.label}
            </div>
            <div style={{ fontSize: "0.75rem", color: "var(--color-text-3)" }}>{tab.sub}</div>
          </button>
        ))}
      </div>

      {/* Tab content */}
      {activeTab === "model3" ? <Model3Tab perf={perf} /> : activeTab === "model2" ? <Model2Tab perf={perf} /> : <Model1Tab />}

      {/* Disclaimer */}
      <div style={{ marginTop: "1.5rem", display: "flex", gap: "0.5rem", fontSize: "0.75rem", color: "var(--color-text-3)", padding: "0.875rem 1rem", background: "var(--color-bg-elevated)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)" }}>
        <Info size={13} style={{ flexShrink: 0, marginTop: 1 }} />
        Predictions are for educational purposes only. Not financial advice. Past performance does not guarantee future results.
      </div>
    </div>
  );
}
