"use client";

import { useSession, signOut } from "next-auth/react";
import { useRouter } from "next/navigation";
import { useEffect, useState, useCallback, useRef } from "react";
import { apiFetch } from "@/lib/api";

// ─── Types ────────────────────────────────────────────────────────────────────
type UserMe = {
  id: number;
  name: string;
  email: string;
  picture: string;
  profile_complete: boolean;
  profile: {
    profile_summary: string;
    current_role: string;
    current_company: string;
    skills: string;
    preferred_topics: string;
  } | null;
};

type Post = {
  id: number;
  paper_title: string;
  technical_breakthrough: string;
  resume_connection: string;
  draft_post: string;
  score: number | null;
  user_score: number | null;
  user_feedback_text: string | null;
  tokens_used: number | null;
  created_at: string;
};

// ─── Star Rating ──────────────────────────────────────────────────────────────
function StarRating({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  const [hover, setHover] = useState(0);
  return (
    <div style={{ display: "flex", gap: 3, flexWrap: "wrap" }}>
      {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
        <span
          key={n}
          className="star"
          style={{ fontSize: 20, color: n <= (hover || value) ? "#f59e0b" : "#334155" }}
          onMouseEnter={() => setHover(n)}
          onMouseLeave={() => setHover(0)}
          onClick={() => onChange(n)}
        >★</span>
      ))}
    </div>
  );
}

// ─── Score Badge ──────────────────────────────────────────────────────────────
function ScoreBadge({ score }: { score: number | null }) {
  if (!score) return null;
  const cls = score >= 8 ? "score-high" : score >= 6 ? "score-mid" : "score-low";
  return <span className={`score-badge ${cls}`} title="AI Quality Score">{score}</span>;
}

// ─── Post Card ────────────────────────────────────────────────────────────────
function PostCard({ post, token, onFeedbackSaved }: { post: Post; token: string; onFeedbackSaved: () => void }) {
  const [copied, setCopied] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [score, setScore] = useState(post.user_score ?? 0);
  const [feedbackText, setFeedbackText] = useState(post.user_feedback_text ?? "");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(!!post.user_score);

  const dateStr = new Date(post.created_at).toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric",
  });

  async function copyDraft() {
    await navigator.clipboard.writeText(post.draft_post);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  async function saveFeedback() {
    if (!score) return;
    setSaving(true);
    try {
      await apiFetch(`/feedback/${post.id}`, token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ score, feedback_text: feedbackText }),
      });
      setSaved(true);
      onFeedbackSaved();
    } catch (e) { console.error(e); }
    setSaving(false);
  }

  return (
    <div className="glass" style={{ padding: "24px", marginBottom: 16, transition: "border-color 0.2s", borderColor: expanded ? "rgba(124,58,237,0.5)" : undefined }}>
      {/* Header row */}
      <div style={{ display: "flex", alignItems: "flex-start", gap: 12, marginBottom: 14 }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6, flexWrap: "wrap" }}>
            <span style={{ fontSize: 12, color: "var(--muted)" }}>{dateStr}</span>
            {post.tokens_used && (
              <span style={{ fontSize: 11, color: "var(--muted)", marginLeft: "auto" }}>🪙 {post.tokens_used.toLocaleString()} tokens</span>
            )}
            {saved && <span style={{ fontSize: 11, color: "#10b981", fontWeight: 600 }}>✓ Rated {post.user_score}/10</span>}
          </div>
          <h3 style={{ margin: 0, fontSize: 15, fontWeight: 700, lineHeight: 1.4 }}>{post.paper_title}</h3>
        </div>
        <ScoreBadge score={post.score} />
      </div>

      {/* Insight pills */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10, marginBottom: 14 }}>
        <div style={{ background: "rgba(124,58,237,0.08)", borderRadius: 8, padding: "10px 12px", border: "1px solid rgba(124,58,237,0.2)" }}>
          <div style={{ fontSize: 10, color: "#a78bfa", fontWeight: 700, marginBottom: 4, letterSpacing: ".05em" }}>🔬 BREAKTHROUGH</div>
          <div style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>{post.technical_breakthrough}</div>
        </div>
        <div style={{ background: "rgba(16,185,129,0.06)", borderRadius: 8, padding: "10px 12px", border: "1px solid rgba(16,185,129,0.2)" }}>
          <div style={{ fontSize: 10, color: "#10b981", fontWeight: 700, marginBottom: 4, letterSpacing: ".05em" }}>🎯 YOUR HOOK</div>
          <div style={{ fontSize: 12, color: "var(--muted)", lineHeight: 1.5 }}>{post.resume_connection}</div>
        </div>
      </div>

      {/* Draft */}
      <div style={{ background: "rgba(245,158,11,0.05)", border: "1px solid rgba(245,158,11,0.2)", borderRadius: 8, padding: "14px", marginBottom: 14, position: "relative", overflow: "hidden" }}>
        <div style={{ fontSize: 10, color: "#f59e0b", fontWeight: 700, marginBottom: 8, letterSpacing: ".05em" }}>✍️ YOUR DRAFT</div>
        <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontFamily: "Inter, sans-serif", fontSize: 13, lineHeight: 1.75, color: "var(--text)", maxHeight: expanded ? "none" : "88px", overflow: "hidden" }}>
          {post.draft_post}
        </pre>
        {!expanded && (
          <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: 44, background: "linear-gradient(to top, rgba(10,10,18,0.95), transparent)" }} />
        )}
      </div>

      {/* Action row */}
      <div style={{ display: "flex", gap: 8, marginBottom: expanded ? 16 : 0 }}>
        <button className="btn-primary" onClick={copyDraft} style={{ fontSize: 13, padding: "8px 18px" }}>
          {copied ? "✅ Copied!" : "📋 Copy Draft"}
        </button>
        <button className="btn-ghost" onClick={() => setExpanded(e => !e)}>
          {expanded ? "▲ Collapse" : "▼ Expand & Rate"}
        </button>
      </div>

      {/* Feedback (shown when expanded) */}
      {expanded && (
        <div style={{ borderTop: "1px solid var(--border)", paddingTop: 16 }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: "var(--muted)", marginBottom: 10 }}>
            {saved ? "✅ Feedback saved — agent will improve based on this" : "Rate this draft to improve tomorrow's posts"}
          </div>
          <StarRating value={score} onChange={setScore} />
          <textarea
            placeholder='What could be better? e.g. "Too formal — make it more direct and conversational"'
            value={feedbackText}
            onChange={e => setFeedbackText(e.target.value)}
            rows={2}
            style={{ marginTop: 10 }}
          />
          <button className="btn-primary" onClick={saveFeedback} disabled={saving || !score} style={{ marginTop: 10, fontSize: 13 }}>
            {saving ? "Saving..." : "Save Feedback"}
          </button>
        </div>
      )}
    </div>
  );
}

// ─── Onboarding Modal ─────────────────────────────────────────────────────────
function OnboardingModal({ token, onComplete }: { token: string; onComplete: () => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [linkedinUrl, setLinkedinUrl] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleUpload() {
    if (!file) { setError("Please select a PDF resume."); return; }
    setUploading(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("linkedin_url", linkedinUrl);

      const base = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
      const res = await fetch(`${base}/onboard/resume`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      });
      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail ?? "Upload failed");
      }
      onComplete();
    } catch (e: any) {
      setError(e.message);
    }
    setUploading(false);
  }

  return (
    <div style={{ position: "fixed", inset: 0, zIndex: 100, display: "flex", alignItems: "center", justifyContent: "center", background: "rgba(0,0,0,0.7)", backdropFilter: "blur(6px)" }}>
      <div className="glass" style={{ width: "100%", maxWidth: 520, padding: "40px 36px", margin: "20px" }}>
        <div style={{ textAlign: "center", marginBottom: 28 }}>
          <div style={{ fontSize: 36, marginBottom: 10 }}>🧬</div>
          <h2 style={{ margin: "0 0 8px", fontSize: 22, fontWeight: 800 }}>Welcome to PostIQ</h2>
          <p style={{ color: "var(--muted)", margin: 0, fontSize: 14, lineHeight: 1.6 }}>
            Upload your resume and we'll build your personalized content engine in seconds.
          </p>
        </div>

        {/* Resume Upload */}
        <div
          onClick={() => inputRef.current?.click()}
          onDragOver={e => { e.preventDefault(); setDragOver(true); }}
          onDragLeave={() => setDragOver(false)}
          onDrop={e => {
            e.preventDefault();
            setDragOver(false);
            const f = e.dataTransfer.files[0];
            if (f?.type === "application/pdf") setFile(f);
          }}
          style={{
            border: `2px dashed ${dragOver ? "#7c3aed" : file ? "#10b981" : "rgba(124,58,237,0.35)"}`,
            borderRadius: 12, padding: "28px 20px", textAlign: "center", cursor: "pointer",
            background: file ? "rgba(16,185,129,0.05)" : undefined,
            transition: "all 0.2s", marginBottom: 14,
          }}
        >
          <input ref={inputRef} type="file" accept=".pdf" style={{ display: "none" }} onChange={e => setFile(e.target.files?.[0] ?? null)} />
          <div style={{ fontSize: 28, marginBottom: 8 }}>{file ? "✅" : "📄"}</div>
          <div style={{ fontWeight: 600, fontSize: 14, color: file ? "#10b981" : "var(--text)" }}>
            {file ? file.name : "Click or drag your resume (PDF)"}
          </div>
          <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>Max 5MB · PDF only</div>
        </div>

        {/* LinkedIn URL */}
        <input
          type="text"
          placeholder="LinkedIn URL (optional — e.g. linkedin.com/in/yourname)"
          value={linkedinUrl}
          onChange={e => setLinkedinUrl(e.target.value)}
          style={{ marginBottom: 16 }}
        />

        {error && (
          <div style={{ padding: "10px 14px", borderRadius: 8, background: "rgba(239,68,68,0.1)", color: "#ef4444", fontSize: 13, marginBottom: 14 }}>
            {error}
          </div>
        )}

        <button className="btn-primary" onClick={handleUpload} disabled={uploading || !file} style={{ width: "100%", fontSize: 15, padding: "13px" }}>
          {uploading ? "⏳ Analyzing your resume with AI..." : "🚀 Build My Profile"}
        </button>

        <p style={{ textAlign: "center", fontSize: 12, color: "var(--muted)", marginTop: 14, marginBottom: 0 }}>
          We only use your resume to personalize your posts. It's never shared or stored publicly.
        </p>
      </div>
    </div>
  );
}

// ─── Dashboard Page ───────────────────────────────────────────────────────────
export default function DashboardPage() {
  const { data: session, status } = useSession();
  const router = useRouter();

  const token = (session as any)?.accessToken as string | undefined;

  const [me, setMe] = useState<UserMe | null>(null);
  const [posts, setPosts] = useState<Post[]>([]);
  const [showOnboarding, setShowOnboarding] = useState(false);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [runMsg, setRunMsg] = useState<string | null>(null);
  const [topic, setTopic] = useState("");
  const [queueTopic, setQueueTopic] = useState("");
  const [queueMsg, setQueueMsg] = useState<string | null>(null);

  const fetchData = useCallback(async () => {
    if (!token) return;
    try {
      const user: UserMe = await apiFetch("/me", token);
      setMe(user);
      if (!user.profile_complete) setShowOnboarding(true);
      const postsData = await apiFetch("/posts?days=30", token);
      setPosts(postsData);
    } catch {}
    setLoading(false);
  }, [token]);

  useEffect(() => {
    if (status === "unauthenticated") router.push("/");
    if (status === "authenticated") fetchData();
  }, [status, fetchData, router]);

  async function triggerRun() {
    if (!token) return;
    setRunning(true);
    setRunMsg(null);
    try {
      const res = await apiFetch("/run", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, thread_id: "daily" }),
      });
      setRunMsg(`✅ ${res.posts_generated} post(s) generated · ${res.total_tokens?.toLocaleString()} tokens used`);
      fetchData();
    } catch (e: any) {
      setRunMsg(`❌ ${e.message}`);
    }
    setRunning(false);
  }

  async function addToQueue() {
    if (!token || !queueTopic.trim()) return;
    try {
      await apiFetch("/queue", token, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic_or_url: queueTopic }),
      });
      setQueueMsg(`✅ "${queueTopic}" queued for tomorrow.`);
      setQueueTopic("");
    } catch (e: any) { setQueueMsg(`❌ ${e.message}`); }
  }

  if (status === "loading" || loading) {
    return (
      <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg)" }}>
        <div style={{ textAlign: "center", color: "var(--muted)" }}>
          <div style={{ fontSize: 40, marginBottom: 12 }}>🧬</div>
          <div>Loading...</div>
        </div>
      </div>
    );
  }

  const totalTokens = posts.reduce((s, p) => s + (p.tokens_used ?? 0), 0);
  const ratedPosts = posts.filter(p => p.user_score);
  const avgScore = ratedPosts.length
    ? (ratedPosts.reduce((s, p) => s + (p.user_score ?? 0), 0) / ratedPosts.length).toFixed(1)
    : "–";

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg)" }}>
      {showOnboarding && token && (
        <OnboardingModal token={token} onComplete={() => { setShowOnboarding(false); fetchData(); }} />
      )}

      {/* Ambient */}
      <div style={{ position: "fixed", inset: 0, zIndex: 0, pointerEvents: "none", background: "radial-gradient(ellipse 70% 50% at 20% 10%, rgba(124,58,237,0.09) 0%, transparent 60%), radial-gradient(ellipse 50% 40% at 80% 80%, rgba(6,182,212,0.07) 0%, transparent 60%)" }} />

      {/* Nav */}
      <nav style={{ position: "relative", zIndex: 10, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "16px 32px", borderBottom: "1px solid var(--border)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <span style={{ fontSize: 22 }}>🧬</span>
          <span style={{ fontSize: 18, fontWeight: 800, background: "linear-gradient(135deg,#a78bfa,#22d3ee)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>PostIQ</span>
        </div>
        {me && (
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            {me.picture && <img src={me.picture} alt={me.name} style={{ width: 32, height: 32, borderRadius: "50%", border: "2px solid rgba(124,58,237,0.4)" }} />}
            <div>
              <div style={{ fontSize: 13, fontWeight: 600, color: "var(--text)" }}>{me.name}</div>
              {me.profile?.current_role && (
                <div style={{ fontSize: 11, color: "var(--muted)" }}>{me.profile.current_role}</div>
              )}
            </div>
            <button className="btn-ghost" style={{ fontSize: 12, padding: "6px 14px" }} onClick={() => signOut({ callbackUrl: "/" })}>
              Sign Out
            </button>
          </div>
        )}
      </nav>

      <div style={{ position: "relative", zIndex: 1, maxWidth: 940, margin: "0 auto", padding: "32px 20px" }}>

        {/* Stats */}
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12, marginBottom: 24 }}>
          {[
            { icon: "📄", label: "Posts (30 days)", value: posts.length.toString() },
            { icon: "🪙", label: "Tokens Used", value: totalTokens.toLocaleString() },
            { icon: "⭐", label: "Avg Rating", value: `${avgScore}/10` },
          ].map(({ icon, label, value }) => (
            <div key={label} className="glass" style={{ padding: "16px 20px", textAlign: "center" }}>
              <div style={{ fontSize: 22, marginBottom: 4 }}>{icon}</div>
              <div style={{ fontSize: 22, fontWeight: 800 }}>{value}</div>
              <div style={{ fontSize: 11, color: "var(--muted)", marginTop: 2 }}>{label}</div>
            </div>
          ))}
        </div>

        {/* Profile summary */}
        {me?.profile?.profile_summary && (
          <div className="glass" style={{ padding: "18px 22px", marginBottom: 20, borderColor: "rgba(6,182,212,0.25)" }}>
            <div style={{ fontSize: 11, color: "#22d3ee", fontWeight: 700, marginBottom: 6, letterSpacing: ".05em" }}>🎯 YOUR PROFILE</div>
            <p style={{ margin: 0, fontSize: 13, color: "var(--muted)", lineHeight: 1.6 }}>{me.profile.profile_summary}</p>
            <div style={{ marginTop: 8, display: "flex", gap: 6, flexWrap: "wrap" }}>
              {me.profile.skills?.split(",").slice(0, 8).map(s => (
                <span key={s} className="tag tag-pubmed">{s.trim()}</span>
              ))}
            </div>
          </div>
        )}

        {/* Run agent */}
        <div className="glass" style={{ padding: "22px", marginBottom: 16 }}>
          <h2 style={{ margin: "0 0 14px", fontSize: 16, fontWeight: 700 }}>▶ Run Agent Now</h2>
          <div style={{ display: "flex", gap: 10 }}>
            <input
              type="text"
              value={topic}
              onChange={e => setTopic(e.target.value)}
              placeholder={me?.profile?.preferred_topics ?? "e.g. Spatial Transcriptomics OR Genomics"}
              style={{ flex: 1 }}
            />
            <button className="btn-primary" onClick={triggerRun} disabled={running} style={{ whiteSpace: "nowrap", fontSize: 14 }}>
              {running ? "⏳ Running..." : "🚀 Run"}
            </button>
          </div>
          {runMsg && (
            <div style={{ marginTop: 10, padding: "10px 14px", borderRadius: 8, fontSize: 13, background: runMsg.includes("✅") ? "rgba(16,185,129,0.1)" : "rgba(239,68,68,0.1)", color: runMsg.includes("✅") ? "#10b981" : "#ef4444", border: `1px solid ${runMsg.includes("✅") ? "rgba(16,185,129,0.3)" : "rgba(239,68,68,0.3)"}` }}>
              {runMsg}
            </div>
          )}
        </div>

        {/* Queue */}
        <div className="glass" style={{ padding: "22px", marginBottom: 28 }}>
          <h2 style={{ margin: "0 0 6px", fontSize: 16, fontWeight: 700 }}>📥 Queue for Tomorrow</h2>
          <p style={{ color: "var(--muted)", fontSize: 13, margin: "0 0 12px" }}>Add a specific paper, DOI, or topic you want drafted tomorrow.</p>
          <div style={{ display: "flex", gap: 10 }}>
            <input type="text" value={queueTopic} onChange={e => setQueueTopic(e.target.value)} placeholder="Paper title, topic, or URL..." style={{ flex: 1 }} />
            <button className="btn-primary" onClick={addToQueue} style={{ whiteSpace: "nowrap", fontSize: 14 }}>Add</button>
          </div>
          {queueMsg && <div style={{ marginTop: 8, fontSize: 13, color: queueMsg.includes("✅") ? "#10b981" : "#ef4444" }}>{queueMsg}</div>}
        </div>

        {/* Posts history */}
        <h2 style={{ margin: "0 0 16px", fontSize: 18, fontWeight: 700 }}>📅 30-Day Post History</h2>
        {posts.length === 0 ? (
          <div className="glass" style={{ textAlign: "center", padding: 60, color: "var(--muted)" }}>
            <div style={{ fontSize: 36, marginBottom: 12 }}>🔬</div>
            <p>No posts yet. Run the agent above to generate your first drafts!</p>
          </div>
        ) : posts.map(post => (
          <PostCard key={post.id} post={post} token={token!} onFeedbackSaved={fetchData} />
        ))}
      </div>
    </div>
  );
}
