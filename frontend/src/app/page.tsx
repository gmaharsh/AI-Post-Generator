"use client";

import { signIn } from "next-auth/react";

export default function LandingPage() {
  return (
    <div style={{ minHeight: "100vh", background: "var(--bg)", display: "flex", flexDirection: "column" }}>
      {/* Ambient glow */}
      <div style={{
        position: "fixed", inset: 0, zIndex: 0, pointerEvents: "none",
        background: "radial-gradient(ellipse 80% 60% at 50% -10%, rgba(124,58,237,0.18) 0%, transparent 70%), radial-gradient(ellipse 60% 40% at 80% 80%, rgba(6,182,212,0.1) 0%, transparent 60%)",
      }} />

      {/* Nav */}
      <nav style={{
        position: "relative", zIndex: 10, display: "flex", alignItems: "center",
        justifyContent: "space-between", padding: "20px 48px",
        borderBottom: "1px solid rgba(124,58,237,0.12)",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 26 }}>🧬</span>
          <span style={{ fontSize: 20, fontWeight: 800, background: "linear-gradient(135deg,#a78bfa,#22d3ee)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
            PostIQ
          </span>
        </div>
        <button
          className="btn-primary"
          onClick={() => signIn("google", { callbackUrl: "/dashboard" })}
          style={{ fontSize: 14 }}
        >
          Sign in with Google
        </button>
      </nav>

      {/* Hero */}
      <main style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", position: "relative", zIndex: 1, padding: "60px 24px" }}>
        <div style={{ maxWidth: 800, textAlign: "center" }}>
          <div style={{
            display: "inline-block", padding: "6px 16px", borderRadius: 999,
            background: "rgba(124,58,237,0.12)", border: "1px solid rgba(124,58,237,0.3)",
            fontSize: 13, color: "#a78bfa", fontWeight: 600, marginBottom: 24,
          }}>
            🚀 AI-Powered · Built for Scientists & Engineers
          </div>

          <h1 style={{ fontSize: "clamp(36px, 6vw, 64px)", fontWeight: 900, lineHeight: 1.15, margin: "0 0 24px" }}>
            <span style={{ color: "var(--text)" }}>Turn research papers into</span>
            <br />
            <span style={{ background: "linear-gradient(135deg, #a78bfa 0%, #22d3ee 100%)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>
              LinkedIn posts that wow.
            </span>
          </h1>

          <p style={{ fontSize: "clamp(16px, 2vw, 20px)", color: "var(--muted)", lineHeight: 1.7, marginBottom: 40, maxWidth: 620, margin: "0 auto 40px" }}>
            Upload your resume. Every morning, PostIQ finds the latest papers in your field,
            writes authentic drafts in your voice, and emails them to you — ready to post with one click.
          </p>

          <div style={{ display: "flex", gap: 16, justifyContent: "center", flexWrap: "wrap" }}>
            <button
              className="btn-primary"
              onClick={() => signIn("google", { callbackUrl: "/dashboard" })}
              style={{ fontSize: 16, padding: "14px 32px", display: "flex", alignItems: "center", gap: 10 }}
            >
              <GoogleIcon />
              Continue with Google — it's free
            </button>
          </div>

          <p style={{ marginTop: 16, fontSize: 13, color: "var(--muted)" }}>
            No credit card. No setup fees. Just your resume and 30 seconds.
          </p>

          {/* Feature cards */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16, marginTop: 64 }}>
            {[
              { icon: "📄", title: "Upload Resume", desc: "We extract your skills, roles, and achievements automatically." },
              { icon: "🔬", title: "Discover Papers", desc: "AI scouts PubMed & bioRxiv for papers relevant to your work." },
              { icon: "✍️", title: "Get Drafts Daily", desc: "Receive polished, authentic LinkedIn drafts in your inbox at 6AM." },
              { icon: "⭐", title: "Rate & Improve", desc: "Score each draft — the AI learns your style over time." },
            ].map(({ icon, title, desc }) => (
              <div key={title} className="glass" style={{ padding: "22px 20px", textAlign: "left" }}>
                <div style={{ fontSize: 28, marginBottom: 10 }}>{icon}</div>
                <div style={{ fontWeight: 700, fontSize: 15, color: "var(--text)", marginBottom: 6 }}>{title}</div>
                <div style={{ fontSize: 13, color: "var(--muted)", lineHeight: 1.6 }}>{desc}</div>
              </div>
            ))}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer style={{ position: "relative", zIndex: 1, textAlign: "center", padding: "24px", fontSize: 12, color: "var(--muted)", borderTop: "1px solid rgba(255,255,255,0.05)" }}>
        PostIQ AI · Deploy free on Vercel + Render + Supabase
      </footer>
    </div>
  );
}

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
      <path d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.874 2.684-6.615z" fill="#4285F4"/>
      <path d="M9 18c2.43 0 4.467-.806 5.956-2.18l-2.908-2.259c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z" fill="#34A853"/>
      <path d="M3.964 10.71A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.71V4.958H.957A8.996 8.996 0 0 0 0 9c0 1.452.348 2.827.957 4.042l3.007-2.332z" fill="#FBBC05"/>
      <path d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.958L3.964 7.29C4.672 5.163 6.656 3.58 9 3.58z" fill="#EA4335"/>
    </svg>
  );
}
