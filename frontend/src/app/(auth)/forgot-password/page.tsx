"use client";

import { useState } from "react";
import Link from "next/link";
import { TrendingUp, ArrowLeft, Mail, Copy, CheckCircle } from "lucide-react";
import { apiForgotPassword } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email,     setEmail]     = useState("");
  const [loading,   setLoading]   = useState(false);
  const [error,     setError]     = useState("");
  const [token,     setToken]     = useState<string | null>(null);
  const [copied,    setCopied]    = useState(false);
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiForgotPassword(email);
      setSubmitted(true);
      setToken(res.reset_token ?? null);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function copyToken() {
    if (token) {
      navigator.clipboard.writeText(token);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }

  return (
    <div style={{
      minHeight: "100vh", background: "var(--color-bg)",
      display: "flex", alignItems: "center", justifyContent: "center",
      padding: "2rem 1rem",
    }}>
      <div style={{ width: "100%", maxWidth: 400 }}>

        {/* Logo */}
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <Link href="/" style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem", textDecoration: "none" }}>
            <div style={{ width: 28, height: 28, background: "var(--color-brand)", borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <TrendingUp size={16} color="var(--color-text-inv)" strokeWidth={2.5} />
            </div>
            <span style={{ fontSize: "1rem", fontWeight: 700, color: "var(--color-text)" }}>
              Faux<span style={{ color: "var(--color-brand)" }}>.</span>
            </span>
          </Link>
        </div>

        {!submitted ? (
          <>
            <div style={{ marginBottom: "2rem" }}>
              <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.375rem" }}>Forgot password?</h1>
              <p style={{ color: "var(--color-text-3)", fontSize: "0.875rem" }}>
                Enter your email and we'll give you a reset token.
              </p>
            </div>

            <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              <div>
                <label style={{ fontSize: "0.8125rem", fontWeight: 500, color: "var(--color-text-2)", display: "block", marginBottom: 6 }}>
                  Email address
                </label>
                <div style={{ position: "relative" }}>
                  <Mail size={15} style={{ position: "absolute", left: 10, top: "50%", transform: "translateY(-50%)", color: "var(--color-text-3)" }} />
                  <input
                    type="email"
                    className="input-base"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    disabled={loading}
                    style={{ paddingLeft: 32 }}
                  />
                </div>
              </div>

              {error && (
                <div style={{ fontSize: "0.8125rem", color: "var(--color-negative)", background: "var(--color-negative-dim)", padding: "0.5rem 0.75rem", borderRadius: "var(--radius-md)", border: "1px solid var(--color-negative)" }}>
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                style={{
                  padding: "0.75rem", background: "var(--color-brand)", color: "var(--color-text-inv)",
                  border: "none", borderRadius: "var(--radius-md)", fontWeight: 700, fontSize: "0.9375rem",
                  cursor: loading ? "not-allowed" : "pointer", opacity: loading ? 0.7 : 1,
                  fontFamily: "inherit",
                }}
              >
                {loading ? "Sending…" : "Get reset token"}
              </button>
            </form>
          </>
        ) : (
          <>
            <div style={{ textAlign: "center", marginBottom: "1.5rem" }}>
              <CheckCircle size={48} style={{ color: "var(--color-positive)", margin: "0 auto 1rem", display: "block" }} />
              <h1 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "0.375rem" }}>Reset token ready</h1>
              <p style={{ color: "var(--color-text-3)", fontSize: "0.875rem" }}>
                Copy this token and use it on the reset password page.
              </p>
            </div>

            {token ? (
              <div style={{
                background: "var(--color-bg-elevated)", border: "1px solid var(--color-border)",
                borderRadius: "var(--radius-lg)", padding: "1.25rem", marginBottom: "1.5rem",
              }}>
                <div style={{ fontSize: "0.75rem", color: "var(--color-text-3)", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Your reset token
                </div>
                <div style={{ fontFamily: "var(--font-mono)", fontSize: "0.75rem", color: "var(--color-brand)", wordBreak: "break-all", lineHeight: 1.6, marginBottom: "0.875rem" }}>
                  {token}
                </div>
                <button
                  onClick={copyToken}
                  style={{
                    display: "flex", alignItems: "center", gap: 6, width: "100%",
                    padding: "0.5rem 0.875rem", background: copied ? "var(--color-positive-dim)" : "var(--color-surface-2)",
                    border: `1px solid ${copied ? "var(--color-positive)" : "var(--color-border)"}`,
                    borderRadius: "var(--radius-md)", cursor: "pointer", fontFamily: "inherit",
                    color: copied ? "var(--color-positive)" : "var(--color-text-2)", fontSize: "0.8125rem", fontWeight: 500,
                    justifyContent: "center",
                  }}
                >
                  {copied ? <><CheckCircle size={14} /> Copied!</> : <><Copy size={14} /> Copy token</>}
                </button>
              </div>
            ) : (
              <div style={{ background: "var(--color-warning-dim)", border: "1px solid var(--color-warning)", borderRadius: "var(--radius-md)", padding: "0.875rem", marginBottom: "1.5rem", fontSize: "0.875rem", color: "var(--color-text-2)" }}>
                No account found with that email address.
              </div>
            )}

            {token && (
              <Link
                href={`/reset-password?token=${token}`}
                style={{
                  display: "block", textAlign: "center", padding: "0.75rem",
                  background: "var(--color-brand)", color: "var(--color-text-inv)",
                  borderRadius: "var(--radius-md)", fontWeight: 700, fontSize: "0.875rem",
                  textDecoration: "none", marginBottom: "1rem",
                }}
              >
                Continue to reset password →
              </Link>
            )}
          </>
        )}

        <div style={{ textAlign: "center", marginTop: "1.5rem" }}>
          <Link href="/login" style={{ color: "var(--color-text-3)", fontSize: "0.875rem", display: "inline-flex", alignItems: "center", gap: 4, textDecoration: "none" }}>
            <ArrowLeft size={14} /> Back to login
          </Link>
        </div>
      </div>
    </div>
  );
}
