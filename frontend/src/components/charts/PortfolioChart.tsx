"use client";

import { useEffect, useState } from "react";
import {
  AreaChart, Area, XAxis, YAxis,
  CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { apiGetPortfolioHistory } from "@/lib/api";
import { useAuthStore } from "@/lib/auth-store";

// ─── Tooltip ─────────────────────────────────────────────────────────────────

interface CustomTooltipProps {
  active?: boolean;
  payload?: Array<{ value: number; name: string }>;
  label?: string;
}

function CustomTooltip({ active, payload, label }: CustomTooltipProps) {
  if (!active || !payload?.length) return null;
  return (
    <div style={{
      background: "var(--color-surface)", border: "1px solid var(--color-border)",
      borderRadius: "var(--radius-md)", padding: "0.5rem 0.875rem", fontSize: "0.8125rem",
    }}>
      <div style={{ color: "var(--color-text-3)", marginBottom: 4, fontSize: "0.75rem" }}>{label}</div>
      {payload.map((p, i) => (
        <div key={i} style={{ color: "var(--color-text)" }}>
          {p.name === "value" ? "Portfolio" : "Cash"}:{" "}
          <strong style={{ fontFamily: "var(--font-mono)" }}>
            ₹{p.value.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
          </strong>
        </div>
      ))}
    </div>
  );
}

// ─── Performance chart (real daily valuations stored by the backend) ──────────

interface ChartPoint {
  date: string;
  value: number;
}

function formatDay(iso: string): string {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-IN", { month: "short", day: "numeric" });
}

export function PortfolioPerformanceChart({ height = 200 }: { height?: number }) {
  const { isAuthenticated } = useAuthStore();
  const [data, setData]     = useState<ChartPoint[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) return;
    apiGetPortfolioHistory(90)
      .then((points) => {
        let series = points.map((p) => ({ date: formatDay(p.date), value: Math.round(p.value) }));
        // One point cannot draw a line: repeat it so the chart shows the (flat) starting value
        if (series.length === 1) series = [series[0], { ...series[0], date: "Today" }];
        setData(series);
      })
      .catch(() => setData([]))
      .finally(() => setLoading(false));
  }, [isAuthenticated]);

  if (loading) {
    return (
      <div style={{ height, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ width: "100%", height: 6, borderRadius: 3, background: "var(--color-border)" }} className="skeleton" />
      </div>
    );
  }

  if (data.length === 0) {
    return (
      <div style={{ height, display: "flex", alignItems: "center", justifyContent: "center", color: "var(--color-text-3)", fontSize: "0.8125rem" }}>
        Performance history is unavailable right now.
      </div>
    );
  }

  const first = data[0].value;
  const last  = data[data.length - 1].value;
  const isUp  = last >= first;
  const lineColor = isUp ? "#26C281" : "#E05252";

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 4, right: 0, left: 0, bottom: 0 }}>
        <defs>
          <linearGradient id="pfGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={lineColor} stopOpacity={0.15} />
            <stop offset="100%" stopColor={lineColor} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke="var(--color-border-dim)" strokeDasharray="3 3" />
        <XAxis
          dataKey="date"
          tick={{ fill: "var(--color-text-3)", fontSize: 10 }}
          tickLine={false} axisLine={false}
          interval="preserveStartEnd" tickCount={5}
        />
        <YAxis
          domain={["auto", "auto"]}
          tick={{ fill: "var(--color-text-3)", fontSize: 10 }}
          tickLine={false} axisLine={false}
          tickFormatter={(v: number) => `₹${(v / 100000).toFixed(1)}L`}
          width={52}
        />
        <Tooltip content={<CustomTooltip />} />
        <Area
          type="monotone" dataKey="value" name="value"
          stroke={lineColor} strokeWidth={2}
          fill="url(#pfGrad)" dot={false}
          activeDot={{ r: 4, fill: lineColor }}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}

// ─── Allocation Chart (kept simple, uses live portfolio) ─────────────────────

export function AllocationChart({ size = 240 }: { size?: number }) {
  // This is rendered only from portfolio page which passes live positions via props
  // Keeping as a no-op placeholder — portfolio page renders its own legend
  return (
    <div style={{
      width: size, height: size,
      display: "flex", alignItems: "center", justifyContent: "center",
      borderRadius: "50%",
      background: "conic-gradient(#E8A838 0% 40%, #26C281 40% 65%, #4A9EEA 65% 80%, #E05252 80% 90%, #A855F7 90% 100%)",
    }}>
      <div style={{
        width: size * 0.56, height: size * 0.56, borderRadius: "50%",
        background: "var(--color-surface)",
        display: "flex", alignItems: "center", justifyContent: "center",
        flexDirection: "column",
      }}>
        <div style={{ fontSize: "0.625rem", color: "var(--color-text-3)" }}>Allocation</div>
      </div>
    </div>
  );
}
