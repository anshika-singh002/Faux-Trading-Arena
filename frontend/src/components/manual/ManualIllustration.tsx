"use client";

import {
  Search, Bell, ShieldCheck, Scale, Flame,
  Cpu, Newspaper, MessageSquare, BookOpen, User, AlertTriangle,
  FlaskConical, Compass, CheckCircle2, Eye, Lock, RefreshCw,
} from "lucide-react";
import type { ManualIllustrationId } from "@/lib/manual-data";

function Frame({
  title,
  badge,
  children,
}: {
  title: string;
  badge?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      style={{
        background: "var(--color-bg-elevated)",
        border: "1px solid var(--color-border)",
        borderRadius: "var(--radius-xl)",
        overflow: "hidden",
        marginBottom: "1.5rem",
      }}
    >
      {/* Window bar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0.625rem 1rem",
          borderBottom: "1px solid var(--color-border)",
          background: "var(--color-surface)",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
          <div style={{ display: "flex", gap: 5 }}>
            <span style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--color-border)" }} />
            <span style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--color-border)" }} />
            <span style={{ width: 8, height: 8, borderRadius: "50%", background: "var(--color-border)" }} />
          </div>
          <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--color-text-2)", marginLeft: 4 }}>
            {title}
          </span>
        </div>
        {badge && (
          <span
            style={{
              fontSize: "0.625rem",
              fontWeight: 700,
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              padding: "2px 8px",
              borderRadius: "var(--radius-full)",
              background: "var(--color-brand-muted)",
              color: "var(--color-brand)",
            }}
          >
            {badge}
          </span>
        )}
      </div>
      <div style={{ padding: "1.125rem" }}>{children}</div>
    </div>
  );
}

export function ManualIllustration({ id }: { id: ManualIllustrationId }) {
  switch (id) {
    case "intro":
      return (
        <Frame title="App Shell & Navigation" badge="UI Guide">
          <div style={{ display: "grid", gridTemplateColumns: "150px 1fr", gap: "0.875rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", padding: "0.75rem", fontSize: "0.75rem" }}>
              <div style={{ fontWeight: 700, marginBottom: "0.5rem", color: "var(--color-text)" }}>
                Faux<span style={{ color: "var(--color-brand)" }}>.</span>
              </div>
              {["Dashboard", "Market", "Portfolio", "Orders", "Advisor", "AI Insights", "User Manual"].map((item, idx) => (
                <div
                  key={item}
                  style={{
                    padding: "4px 8px",
                    borderRadius: 6,
                    marginBottom: 2,
                    background: idx === 0 ? "var(--color-surface-2)" : "transparent",
                    color: idx === 0 ? "var(--color-brand)" : "var(--color-text-3)",
                    fontWeight: idx === 0 ? 600 : 400,
                  }}
                >
                  {item}
                </div>
              ))}
              <div style={{ marginTop: "0.625rem", paddingTop: "0.5rem", borderTop: "1px solid var(--color-border-dim)" }}>
                <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>VIRTUAL CASH</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, color: "var(--color-brand)" }}>₹1,00,00,000</div>
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.625rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.5rem 0.75rem" }}>
                <Search size={13} style={{ color: "var(--color-text-3)" }} />
                <span style={{ fontSize: "0.75rem", color: "var(--color-text-3)", flex: 1 }}>Search stocks…</span>
                <span style={{ fontSize: "0.625rem", fontFamily: "var(--font-mono)", background: "var(--color-surface-2)", padding: "1px 5px", borderRadius: 4, color: "var(--color-text-3)" }}>⌘K</span>
                <span style={{ fontSize: "0.6875rem", color: "var(--color-positive)", marginLeft: 6 }}>● Market Open</span>
                <Bell size={13} style={{ color: "var(--color-text-2)" }} />
              </div>
              <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.875rem" }}>
                <div style={{ fontSize: "0.75rem", fontWeight: 600, marginBottom: 6 }}>51 NSE Stocks · Simulated ₹1 Crore Capital</div>
                <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                  {["Trade Market & Limit", "Backtest Strategies", "MPT Advisor", "XGBoost Risk Forecast"].map((tag) => (
                    <span key={tag} className="badge badge-neutral" style={{ fontSize: "0.6875rem" }}>{tag}</span>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </Frame>
      );

    case "auth":
      return (
        <Frame title="Login & Account Registration" badge="Auth Flow">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "0.875rem" }}>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", padding: "0.875rem" }}>
              <div style={{ fontSize: "0.8125rem", fontWeight: 700, marginBottom: "0.5rem" }}>Welcome back (/login)</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", marginBottom: 6 }}>Email &amp; Password + Forgot password?</div>
              <div style={{ background: "var(--color-brand)", color: "var(--color-text-inv)", textAlign: "center", padding: "0.4rem", borderRadius: 6, fontSize: "0.75rem", fontWeight: 700, marginBottom: 6 }}>
                Sign in →
              </div>
              <div style={{ border: "1px solid var(--color-border)", textAlign: "center", padding: "0.375rem", borderRadius: 6, fontSize: "0.75rem", color: "var(--color-text-2)" }}>
                Continue with demo account
              </div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-lg)", padding: "0.875rem" }}>
              <div style={{ fontSize: "0.8125rem", fontWeight: 700, marginBottom: "0.5rem" }}>Start trading for free (/register)</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-2)", background: "var(--color-brand-subtle)", border: "1px solid var(--color-brand)", borderRadius: 6, padding: "0.375rem 0.5rem", marginBottom: 6 }}>
                ✓ ₹1,00,00,000 virtual starting balance
              </div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>
                Fields: First Name · Username · Email · Password (8+ chars) + Virtual-funds checkbox
              </div>
            </div>
          </div>
        </Frame>
      );

    case "dashboard":
      return (
        <Frame title="Dashboard Overview (/dashboard)" badge="Live every 30s">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.625rem", marginBottom: "0.75rem" }}>
            {[
              { l: "PORTFOLIO VALUE", v: "₹1,01,24,500", c: "var(--color-text)" },
              { l: "TOTAL RETURN", v: "+₹1,24,500", c: "var(--color-positive)" },
              { l: "UNREALIZED P&L", v: "+₹48,200", c: "var(--color-positive)" },
            ].map((tile) => (
              <div key={tile.l} style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.625rem 0.75rem" }}>
                <div style={{ fontSize: "0.5625rem", color: "var(--color-text-3)", letterSpacing: "0.05em" }}>{tile.l}</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "0.875rem", color: tile.c, marginTop: 2 }}>{tile.v}</div>
              </div>
            ))}
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: "0.625rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.75rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 600, marginBottom: 4 }}>Performance &amp; Holdings</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>
                90-day equity chart · Open positions · AI Sell Signals · Portfolio Risk Alert
              </div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.75rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 600, marginBottom: 4 }}>Indices &amp; Quick Actions</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>
                Browse stocks · View AI signals · Read market news
              </div>
            </div>
          </div>
        </Frame>
      );

    case "market":
      return (
        <Frame title="Market Explorer (/market)" badge="51 NSE Stocks">
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "0.75rem" }}>
            <div style={{ flex: 1, minWidth: 160, background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.375rem 0.625rem", fontSize: "0.75rem", color: "var(--color-text-3)", display: "flex", alignItems: "center", gap: 6 }}>
              <Search size={12} /> Search symbol or company…
            </div>
            {["All", "Banking", "IT", "Energy", "FMCG"].map((s, i) => (
              <span key={s} style={{ fontSize: "0.6875rem", padding: "3px 10px", borderRadius: 999, border: `1px solid ${i === 0 ? "var(--color-brand)" : "var(--color-border)"}`, color: i === 0 ? "var(--color-brand)" : "var(--color-text-3)", background: i === 0 ? "var(--color-brand-muted)" : "transparent" }}>
                {s}
              </span>
            ))}
          </div>
          <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.625rem 0.75rem", fontSize: "0.75rem", display: "grid", gridTemplateColumns: "1.2fr 1fr 1fr 1fr auto", gap: "0.5rem", alignItems: "center" }}>
            <div>
              <strong>RELIANCE</strong>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>Reliance Industries</div>
            </div>
            <div style={{ fontFamily: "var(--font-mono)" }}>₹2,945.00</div>
            <div style={{ color: "var(--color-positive)", fontFamily: "var(--font-mono)" }}>+1.42%</div>
            <div style={{ fontSize: "0.6875rem", color: "var(--color-text-2)" }}>52W Range · Risk</div>
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <Eye size={13} style={{ color: "var(--color-brand)" }} />
              <span style={{ fontSize: "0.6875rem", padding: "2px 8px", borderRadius: 5, background: "var(--color-positive-dim)", color: "var(--color-positive)", fontWeight: 600 }}>Trade</span>
            </div>
          </div>
        </Frame>
      );

    case "stock-detail":
      return (
        <Frame title="Stock Detail View (/market/[symbol])" badge="Charts + Stats">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.625rem", flexWrap: "wrap", gap: "0.5rem" }}>
            <div style={{ display: "flex", gap: 4 }}>
              {["1D", "1W", "1M", "3M", "6M", "1Y", "5Y"].map((r, i) => (
                <span key={r} style={{ fontSize: "0.6875rem", padding: "2px 7px", borderRadius: 4, border: `1px solid ${i === 2 ? "var(--color-brand)" : "var(--color-border)"}`, color: i === 2 ? "var(--color-brand)" : "var(--color-text-3)" }}>{r}</span>
              ))}
            </div>
            <div style={{ display: "flex", gap: 4, background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 5, padding: 2, fontSize: "0.6875rem" }}>
              <span style={{ padding: "1px 8px", background: "var(--color-surface-2)", borderRadius: 3 }}>Line</span>
              <span style={{ padding: "1px 8px", color: "var(--color-text-3)" }}>Candle</span>
            </div>
          </div>
          <div style={{ height: 64, background: "var(--color-bg)", border: "1px solid var(--color-border-dim)", borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center", fontSize: "0.75rem", color: "var(--color-text-3)", marginBottom: "0.625rem" }}>
            Interactive OHLCV Price &amp; Volume Chart (Crosshair Hover)
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.625rem", fontSize: "0.6875rem", color: "var(--color-text-2)" }}>
            <div style={{ background: "var(--color-surface)", padding: "0.5rem 0.75rem", borderRadius: 6, border: "1px solid var(--color-border)" }}>
              Key Statistics: Open · High · Low · Prev. Close · P/E · EPS · 52W High
            </div>
            <div style={{ background: "var(--color-surface)", padding: "0.5rem 0.75rem", borderRadius: 6, border: "1px solid var(--color-border)" }}>
              XGBoost AI Prediction (10 covered stocks): Direction · Accuracy · ROC-AUC
            </div>
          </div>
        </Frame>
      );

    case "buy-sell":
    case "order-types":
      return (
        <Frame title="Trade Ticket & Two-Step Confirmation" badge="0.1% Fee">
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.75rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: "var(--radius-md)", padding: "0.75rem" }}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", borderRadius: 6, overflow: "hidden", border: "1px solid var(--color-border)", marginBottom: "0.5rem", fontSize: "0.75rem", fontWeight: 700, textAlign: "center" }}>
                <div style={{ background: "var(--color-positive)", color: "#fff", padding: "4px 0" }}>BUY</div>
                <div style={{ background: "var(--color-bg-elevated)", color: "var(--color-text-3)", padding: "4px 0" }}>SELL</div>
              </div>
              <div style={{ display: "flex", gap: 6, marginBottom: "0.5rem", fontSize: "0.6875rem" }}>
                <span style={{ border: "1px solid var(--color-brand)", color: "var(--color-brand)", padding: "2px 8px", borderRadius: 4 }}>Market</span>
                <span style={{ border: "1px solid var(--color-border)", color: "var(--color-text-3)", padding: "2px 8px", borderRadius: 4 }}>Limit</span>
                <span style={{ marginLeft: "auto", color: "var(--color-text-3)" }}>Shares: 10</span>
              </div>
              <div style={{ background: "var(--color-bg-elevated)", padding: "0.5rem", borderRadius: 6, fontSize: "0.6875rem", color: "var(--color-text-2)" }}>
                Trade impact estimate: Fee (0.1%) · Cash after trade · Avg buying price
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem", justifyContent: "center" }}>
              <div style={{ background: "var(--color-warning-dim)", border: "1px solid var(--color-warning)", borderRadius: 6, padding: "0.5rem 0.75rem", fontSize: "0.6875rem", color: "var(--color-text-2)", display: "flex", gap: 6 }}>
                <AlertTriangle size={14} style={{ color: "var(--color-warning)", flexShrink: 0 }} />
                <span>Risk Warning Modal appears if Model 1 flags DOWN or price history looks risky.</span>
              </div>
              <div style={{ background: "var(--color-positive)", color: "#fff", textAlign: "center", padding: "0.45rem", borderRadius: 6, fontSize: "0.75rem", fontWeight: 700 }}>
                Review Buy → Confirm Buy
              </div>
            </div>
          </div>
        </Frame>
      );

    case "orders-tx":
      return (
        <Frame title="Orders (/orders) & Transactions (/transactions)" badge="Lifecycle">
          <div style={{ display: "flex", gap: "1rem", borderBottom: "1px solid var(--color-border)", paddingBottom: "0.375rem", marginBottom: "0.625rem", fontSize: "0.75rem" }}>
            <span style={{ color: "var(--color-brand)", fontWeight: 600 }}>All</span>
            <span style={{ color: "var(--color-text-3)" }}>Open (can Cancel)</span>
            <span style={{ color: "var(--color-text-3)" }}>Filled (→ Transactions)</span>
            <span style={{ color: "var(--color-text-3)" }}>Cancelled</span>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "0.625rem", fontSize: "0.75rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem" }}>
              <div style={{ fontWeight: 600, marginBottom: 3 }}>Open Limit Order</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>Reserves cash (BUY) or shares (SELL). Click <strong>Cancel</strong> anytime to release.</div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem" }}>
              <div style={{ fontWeight: 600, marginBottom: 3 }}>Filled Transaction</div>
              <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>Records exact Fill Price, Fees, Total, and Realized P&amp;L on sells.</div>
            </div>
          </div>
        </Frame>
      );

    case "portfolio":
    case "cash-balance":
    case "pnl":
      return (
        <Frame title="Portfolio Summary (/portfolio)" badge="Valuation">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 6, marginBottom: "0.625rem" }} className="manual-illus-4">
            {[
              { l: "TOTAL VALUE", v: "₹1.01 Cr" },
              { l: "TOTAL RETURN", v: "+1.25%" },
              { l: "UNREALIZED", v: "+₹48.2K" },
              { l: "CASH", v: "₹72.4L" },
            ].map((x) => (
              <div key={x.l} style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem" }}>
                <div style={{ fontSize: "0.5625rem", color: "var(--color-text-3)" }}>{x.l}</div>
                <div style={{ fontFamily: "var(--font-mono)", fontWeight: 700, fontSize: "0.8125rem" }}>{x.v}</div>
              </div>
            ))}
          </div>
          <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem 0.75rem", fontSize: "0.6875rem", color: "var(--color-text-2)", display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
            <span>Holdings Columns: Stock · Qty · Avg Cost · Current · Value · P&amp;L · Alloc. %</span>
            <span style={{ color: "var(--color-text-3)" }}>Footer: Realized P&amp;L · Invested</span>
          </div>
        </Frame>
      );

    case "strategies":
      return (
        <Frame title="Strategy Builder (/strategies)" badge="WHEN / THEN">
          <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.75rem", fontSize: "0.75rem" }}>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginBottom: "0.5rem" }}>
              <span style={{ color: "var(--color-text-3)", fontWeight: 600 }}>WHEN</span>
              <span className="badge badge-neutral">50-Day SMA</span>
              <span className="badge badge-neutral">crosses above</span>
              <span className="badge badge-neutral">200-Day SMA</span>
              <span style={{ color: "var(--color-brand)", fontSize: "0.6875rem" }}>toggle type</span>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
              <span style={{ color: "var(--color-text-3)", fontWeight: 600 }}>THEN</span>
              <span className="badge badge-positive">BUY</span>
              <span className="badge badge-neutral">100 % of portfolio</span>
              <span style={{ marginLeft: "auto", color: "var(--color-brand)", display: "inline-flex", alignItems: "center", gap: 4 }}>
                <FlaskConical size={12} /> Backtest
              </span>
            </div>
          </div>
        </Frame>
      );

    case "backtesting":
      return (
        <Frame title="Historical Backtesting (/backtesting)" badge="Yahoo Finance OHLCV">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(110px, 1fr))", gap: 6, marginBottom: "0.625rem" }}>
            {["Total Return", "CAGR", "Sharpe Ratio", "Sortino", "Max Drawdown", "Win Rate"].map((m) => (
              <div key={m} style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.4rem 0.6rem", fontSize: "0.6875rem", color: "var(--color-text-2)" }}>
                {m}
              </div>
            ))}
          </div>
          <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem" }}>
            Signals evaluated at close → executed at next day&apos;s open · Compares against NIFTY 50, NIFTY Bank, or SENSEX
          </div>
        </Frame>
      );

    case "advisor":
    case "risk-profiles":
      return (
        <Frame title="Virtual Investment Advisor (/advisor)" badge="MPT Optimizer">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.625rem" }} className="manual-illus-3">
            {[
              { name: "Conservative", goal: "Protect capital", cap: "Max 15% stock · 30% sector · Vol ≤ 26%", icon: <ShieldCheck size={15} style={{ color: "var(--color-positive)" }} /> },
              { name: "Balanced", goal: "Balance risk & return", cap: "Max 15% stock · 35% sector · Max diversification", icon: <Scale size={15} style={{ color: "var(--color-brand)" }} /> },
              { name: "Aggressive", goal: "Maximum return", cap: "Max 25% stock · 45% sector · Higher volatility", icon: <Flame size={15} style={{ color: "var(--color-negative)" }} /> },
            ].map((p, idx) => (
              <div key={p.name} style={{ background: "var(--color-surface)", border: `1px solid ${idx === 1 ? "var(--color-brand)" : "var(--color-border)"}`, borderRadius: 8, padding: "0.625rem" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, fontSize: "0.75rem", marginBottom: 3 }}>
                  {p.icon} {p.name}
                </div>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-2)", marginBottom: 2 }}>{p.goal}</div>
                <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>{p.cap}</div>
              </div>
            ))}
          </div>
        </Frame>
      );

    case "ai-insights":
      return (
        <Frame title="AI Insights (/insights)" badge="3 XGBoost Models">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6, marginBottom: "0.625rem" }} className="manual-illus-3">
            <div style={{ background: "var(--color-brand-subtle)", border: "1px solid var(--color-brand)", borderRadius: 6, padding: "0.5rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--color-brand)" }}>Risk Forecast</div>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-2)" }}>10-day volatility · Reliable edge</div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 700 }}>Model 1</div>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>5-day UP / DOWN</div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem" }}>
              <div style={{ fontSize: "0.75rem", fontWeight: 700 }}>Model 2</div>
              <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>BUY / HOLD / SELL</div>
            </div>
          </div>
          <div style={{ fontSize: "0.6875rem", color: "var(--color-text-2)", display: "flex", alignItems: "center", gap: 6 }}>
            <Cpu size={13} style={{ color: "var(--color-brand)" }} />
            Honest held-out scores shown at the top so you never mistake weak directional signals for forecasts.
          </div>
        </Frame>
      );

    case "news-analysis":
      return (
        <Frame title="Market News & Sentiment (/news-analysis)" badge="GNews + Curated">
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: "0.625rem", fontSize: "0.6875rem" }}>
            <span className="badge badge-positive">LIVE / CURATED</span>
            <span className="badge badge-brand">All</span>
            <span className="badge badge-neutral">SBIN · RELIANCE · TCS · INFY …</span>
          </div>
          <div style={{ display: "flex", gap: "1rem", fontSize: "0.75rem", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem" }}>
            <Newspaper size={14} style={{ color: "var(--color-brand)", flexShrink: 0, marginTop: 2 }} />
            <div style={{ color: "var(--color-text-2)" }}>
              Filter headlines by <strong>Bullish</strong>, <strong>Bearish</strong>, or <strong>Neutral</strong> sentiment tabs.
            </div>
          </div>
        </Frame>
      );

    case "ai-coach":
      return (
        <Frame title="AI Trading Coach (/coach)" badge="Read-Only Tools">
          <div style={{ display: "grid", gridTemplateColumns: "1.5fr 1fr", gap: "0.625rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem", fontSize: "0.6875rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 5, marginBottom: 4, fontWeight: 600 }}>
                <MessageSquare size={12} style={{ color: "var(--color-brand)" }} /> Chat Thread
              </div>
              <div style={{ color: "var(--color-text-2)" }}>
                Ask &ldquo;How is TCS looking?&rdquo; or &ldquo;Analyze my portfolio risk&rdquo;. Cannot place orders.
              </div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem", fontSize: "0.6875rem", color: "var(--color-text-3)" }}>
              <strong>Quick Questions</strong> · Context &amp; Provider status · Reset conversation
            </div>
          </div>
        </Frame>
      );

    case "leaderboard":
      return (
        <Frame title="Leaderboard (/leaderboard)" badge="Refreshes 60s">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 6, textAlign: "center", fontSize: "0.75rem" }}>
            {[
              { medal: "🥈 #2", label: "Runner-up" },
              { medal: "🏆 #1", label: "Top Trader" },
              { medal: "🥉 #3", label: "Third Place" },
            ].map((p, idx) => (
              <div key={p.medal} style={{ background: "var(--color-surface)", border: `1px solid ${idx === 1 ? "var(--color-brand)" : "var(--color-border)"}`, borderRadius: 6, padding: "0.5rem" }}>
                <div>{p.medal}</div>
                <div style={{ fontSize: "0.6875rem", color: "var(--color-text-3)" }}>{p.label}</div>
              </div>
            ))}
          </div>
        </Frame>
      );

    case "learn":
      return (
        <Frame title="Learning Modules (/learn)" badge="Interactive Lessons">
          <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: "0.75rem" }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem" }}>
              <span style={{ display: "flex", alignItems: "center", gap: 6 }}><BookOpen size={13} style={{ color: "var(--color-positive)" }} /> Market Basics · Reading Charts · Risk Management</span>
              <span className="badge badge-positive" style={{ fontSize: "0.625rem" }}>UNLOCKED</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem", opacity: 0.65 }}>
              <span style={{ display: "flex", alignItems: "center", gap: 6 }}><Lock size={13} /> Strategies · Portfolio Building</span>
              <span className="badge badge-neutral" style={{ fontSize: "0.625rem" }}>COMING SOON</span>
            </div>
          </div>
        </Frame>
      );

    case "profile":
    case "settings":
      return (
        <Frame title="Profile & Account Settings (/profile)" badge="Account">
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1.4fr", gap: "0.625rem", fontSize: "0.6875rem" }} className="manual-illus-split">
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, marginBottom: 4 }}>
                <User size={13} style={{ color: "var(--color-brand)" }} /> Profile &amp; Achievements
              </div>
              <div style={{ color: "var(--color-text-3)" }}>First Trade · First Profit · Strategist · Top 10</div>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.625rem" }}>
              <div style={{ fontWeight: 700, marginBottom: 4 }}>Settings &amp; Danger Zone</div>
              <div style={{ color: "var(--color-text-3)" }}>Edit Display Name · Update Password · Reset Portfolio</div>
            </div>
          </div>
        </Frame>
      );

    case "faq":
    case "troubleshooting":
      return (
        <Frame title="Quick Diagnostics & Verification" badge="Help">
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 6, fontSize: "0.6875rem" }}>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem", display: "flex", alignItems: "center", gap: 6 }}>
              <CheckCircle2 size={14} style={{ color: "var(--color-positive)", flexShrink: 0 }} />
              <span>Check TopBar Live / Offline feed badge</span>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem", display: "flex", alignItems: "center", gap: 6 }}>
              <RefreshCw size={14} style={{ color: "var(--color-brand)", flexShrink: 0 }} />
              <span>Verify Open Orders if cash or shares are reserved</span>
            </div>
            <div style={{ background: "var(--color-surface)", border: "1px solid var(--color-border)", borderRadius: 6, padding: "0.5rem 0.75rem", display: "flex", alignItems: "center", gap: 6 }}>
              <Compass size={14} style={{ color: "var(--color-info)", flexShrink: 0 }} />
              <span>Ensure backend is running on port 8000</span>
            </div>
          </div>
        </Frame>
      );
  }
}
