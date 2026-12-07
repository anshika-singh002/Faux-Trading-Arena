"use client";

import { useState } from "react";
import Link from "next/link";
import { TrendingUp, ArrowLeft, Mail, CheckCircle } from "lucide-react";
import { apiForgotPassword } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email,     setEmail]     = useState("");
  const [loading,   setLoading]   = useState(false);
  const [error,     setError]     = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [message,   setMessage]   = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiForgotPassword(email);
      setMessage(res.message);   // says whether to look in the inbox or ask the administrator
      setSubmitted(true);
    } catch {
      setError("Something went wrong. Please try again.");
    } finally {
      setLoading(false);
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
                Enter your email to request a password reset.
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
                {loading ? "Sending…" : "Request reset"}
              </button>
            </form>
          </>
        ) : (
          <>
            <div style={{ textAlign: "center", marginBottom: "1.5rem" }}>
              <CheckCircle size={48} style={{ color: "var(--color-positive)", margin: "0 auto 1rem", display: "block" }} />
              <h1 style={{ fontSize: "1.25rem", fontWeight: 700, marginBottom: "0.375rem" }}>Request received</h1>
              <p style={{ color: "var(--color-text-3)", fontSize: "0.875rem" }}>
                {message} Then enter the token on the reset password page.
              </p>
            </div>

            <Link
              href="/reset-password"
              style={{
                display: "block", textAlign: "center", padding: "0.75rem",
                background: "var(--color-brand)", color: "var(--color-text-inv)",
                borderRadius: "var(--radius-md)", fontWeight: 700, fontSize: "0.875rem",
                textDecoration: "none", marginBottom: "1rem",
              }}
            >
              Enter reset token →
            </Link>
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
