"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { opportunities, ai, matches } from "@/lib/api";
import type { Opportunity, OutreachDraft, MatchResult, ScoreResult } from "@/lib/api";

function Section({ title, color, children }: { title: string; color?: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 18 }}>
      <div style={{
        fontSize: 9, fontWeight: 700, letterSpacing: 1.5, color: color || "var(--text-muted)",
        marginBottom: 8, display: "flex", alignItems: "center", gap: 8,
      }}>
        <div style={{ flex: 1, height: 1, background: `${color || "var(--text-muted)"}30` }} />
        {title}
        <div style={{ flex: 1, height: 1, background: `${color || "var(--text-muted)"}30` }} />
      </div>
      {children}
    </div>
  );
}

function InfoRow({ label, value, mono }: { label: string; value?: string | number | null; mono?: boolean }) {
  if (!value && value !== 0) return null;
  return (
    <div style={{ display: "flex", gap: 10, marginBottom: 7, alignItems: "flex-start" }}>
      <span style={{ fontSize: 10, color: "var(--text-muted)", width: 100, flexShrink: 0, paddingTop: 1 }}>{label}</span>
      <span style={{ fontSize: 13, color: "var(--text)", fontFamily: mono ? "var(--mono)" : "inherit", lineHeight: 1.4 }}>{value}</span>
    </div>
  );
}

function ScoreBar({ label, value, max = 25, color = "var(--accent)" }: { label: string; value: number; max?: number; color?: string }) {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 7 }}>
      <div style={{ width: 100, fontSize: 11, color: "var(--text-sub)", textTransform: "capitalize" }}>{label.replace(/_/g, " ")}</div>
      <div style={{ flex: 1, background: "var(--border)", borderRadius: 3, height: 5 }}>
        <div style={{ width: `${Math.min(100, (value / max) * 100)}%`, background: color, height: 5, borderRadius: 3, transition: "width 0.4s" }} />
      </div>
      <div style={{ fontSize: 11, color, fontFamily: "var(--mono)", width: 24, textAlign: "right" }}>{value}</div>
    </div>
  );
}

export default function OpportunityDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const [opp, setOpp]           = useState<Opportunity | null>(null);
  const [loading, setLoading]   = useState(true);
  const [tab, setTab]           = useState<"overview" | "scoring" | "outreach" | "matches">("overview");

  // AI states
  const [scoring, setScoring]   = useState<ScoreResult | null>(null);
  const [scoreBusy, setScoreBusy] = useState(false);
  const [draft, setDraft]       = useState<OutreachDraft | null>(null);
  const [draftBusy, setDraftBusy] = useState(false);
  const [oppMatches, setOppMatches] = useState<MatchResult[]>([]);
  const [matchBusy, setMatchBusy] = useState(false);

  useEffect(() => {
    if (!id) return;
    opportunities.get(id as string)
      .then(setOpp)
      .catch(() => router.push("/opportunities"))
      .finally(() => setLoading(false));
  }, [id]);

  async function rescore() {
    if (!opp || scoreBusy) return;
    setScoreBusy(true);
    try {
      const r = await ai.score({ title: opp.title, type: opp.type, urgency: opp.urgency, confidence: opp.confidence, quoted_price: opp.quoted_price });
      setScoring(r.result);
    } finally { setScoreBusy(false); }
  }

  async function genDraft() {
    if (!opp || draftBusy) return;
    setDraftBusy(true);
    setDraft(null);
    try {
      const r = await ai.outreach({ title: opp.title, type: opp.type, urgency: opp.urgency, score: opp.score, quoted_price: opp.quoted_price, currency: opp.currency });
      setDraft(r.draft);
    } finally { setDraftBusy(false); }
  }

  async function loadMatches() {
    if (!opp || matchBusy) return;
    setMatchBusy(true);
    try {
      const r = await matches.forOpportunity(opp.id);
      setOppMatches(r.items);
    } finally { setMatchBusy(false); }
  }

  useEffect(() => {
    if (tab === "matches" && opp && oppMatches.length === 0) loadMatches();
    if (tab === "scoring" && opp && !scoring) rescore();
  }, [tab, opp]);

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading…</div>;
  if (!opp)    return <div style={{ padding: 32, color: "var(--red)" }}>Opportunity not found.</div>;

  const tierColor = { hot: "var(--red)", warm: "var(--amber)", cool: "var(--blue)", cold: "var(--text-muted)" }[opp.tier || ""] || "var(--accent)";
  const typeBadge: Record<string, [string, string]> = {
    buy_request: ["BUY", "badge-buy"], sell_offer: ["SELL", "badge-sell"],
    price_surge: ["SURGE", "badge-surge"], rfq: ["RFQ", "badge-rfq"],
    shortage: ["SHORT", "badge-short"], trend_signal: ["TREND", "badge-rfq"],
  };
  const [typeLabel, typeCls] = typeBadge[opp.type] || [opp.type, "badge-rfq"];

  const TABS = [
    { id: "overview", label: "Overview" },
    { id: "scoring",  label: "⚡ AI Score" },
    { id: "outreach", label: "✉ Outreach" },
    { id: "matches",  label: "🔗 Matches" },
  ] as const;

  return (
    <div className="fade-up">
      {/* Header */}
      <div className="page-header" style={{ gap: 16 }}>
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", gap: 8, marginBottom: 6, alignItems: "center" }}>
            <Link href="/opportunities" style={{ fontSize: 11, color: "var(--text-muted)" }}>← Opportunities</Link>
            <span style={{ color: "var(--border)" }}>/</span>
            <span className={`badge ${typeCls}`}>{typeLabel}</span>
            <span style={{
              fontSize: 10, fontWeight: 700, letterSpacing: 1,
              color: opp.urgency === "critical" ? "var(--red)" : opp.urgency === "high" ? "var(--amber)" : "var(--text-muted)"
            }}>
              {opp.urgency.toUpperCase()}
            </span>
            {opp.needs_review && <span style={{ fontSize: 9, color: "var(--amber)", fontWeight: 700 }}>⚠ NEEDS REVIEW</span>}
          </div>
          <div className="page-title">{opp.title}</div>
          <div className="page-sub">ID: {opp.id.slice(-12)} · Status: {opp.status}</div>
        </div>
        <div style={{ textAlign: "center" }}>
          <div style={{ fontSize: 36, fontWeight: 800, color: tierColor, fontFamily: "var(--mono)", lineHeight: 1 }}>{opp.score}</div>
          <div style={{ fontSize: 9, color: tierColor, letterSpacing: 1, marginTop: 2 }}>
            {opp.tier ? opp.tier.toUpperCase() : opp.score >= 85 ? "HOT" : opp.score >= 70 ? "WARM" : "COOL"}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ background: "var(--surface)", borderBottom: "1px solid var(--border)", padding: "0 24px", display: "flex" }}>
        {TABS.map(t => (
          <button
            key={t.id}
            onClick={() => setTab(t.id as any)}
            style={{
              background: "none", border: "none",
              borderBottom: `2px solid ${tab === t.id ? "var(--accent)" : "transparent"}`,
              color: tab === t.id ? "var(--accent)" : "var(--text-muted)",
              padding: "11px 16px", fontSize: 11, fontWeight: 700,
              cursor: "pointer", letterSpacing: 0.8, transition: "color 0.15s",
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div style={{ padding: 24, maxWidth: 860 }}>

        {/* ── OVERVIEW ── */}
        {tab === "overview" && (
          <div className="fade-up">
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 20 }}>
              <div className="card" style={{ padding: 16 }}>
                <Section title="CORE DETAILS" color="var(--accent)">
                  <InfoRow label="Type"      value={opp.type.replace(/_/g, " ")} />
                  <InfoRow label="Urgency"   value={opp.urgency} />
                  <InfoRow label="Status"    value={opp.status} />
                  <InfoRow label="Price"     value={opp.quoted_price ? `$${Number(opp.quoted_price).toLocaleString()} ${opp.currency || ""}` : null} mono />
                  <InfoRow label="Quantity"  value={opp.quantity ? `${opp.quantity} units` : null} />
                  <InfoRow label="Confidence" value={`${Math.round((opp.confidence || 0) * 100)}%`} mono />
                </Section>
              </div>

              <div className="card" style={{ padding: 16 }}>
                <Section title="AI ASSESSMENT" color="var(--accent)">
                  {opp.score_reason ? (
                    <div style={{ fontSize: 13, color: "var(--text)", lineHeight: 1.65 }}>{opp.score_reason}</div>
                  ) : (
                    <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No AI assessment yet — go to AI Score tab.</div>
                  )}
                </Section>
              </div>
            </div>

            <div className="card" style={{ padding: 16 }}>
              <Section title="TIMELINE" color="var(--text-muted)">
                <InfoRow label="Created"  value={opp.created_at ? new Date(opp.created_at).toLocaleString() : "—"} />
                <InfoRow label="ID"       value={opp.id} mono />
              </Section>
            </div>
          </div>
        )}

        {/* ── AI SCORE ── */}
        {tab === "scoring" && (
          <div className="fade-up">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Live AI scoring via Claude Sonnet</div>
              <button className="btn btn-ghost btn-small" onClick={rescore} disabled={scoreBusy}>
                {scoreBusy ? "⚡ Scoring…" : "↺ Re-score"}
              </button>
            </div>

            {scoreBusy && <div style={{ textAlign: "center", padding: 40, color: "var(--amber)", fontSize: 12 }}>⚡ Claude is analysing this opportunity…</div>}

            {scoring && !scoreBusy && (
              <>
                <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10, marginBottom: 16 }}>
                  {[
                    ["OVERALL", scoring.overall_score, scoring.overall_score >= 85 ? "var(--red)" : scoring.overall_score >= 70 ? "var(--amber)" : "var(--blue)"],
                    ["ACTION", scoring.recommended_action.replace(/_/g, " ").toUpperCase(), "var(--accent)"],
                    ["TIER", scoring.tier?.toUpperCase() || "—", tierColor],
                  ].map(([l, v, c]: any) => (
                    <div key={l} className="card" style={{ padding: "12px 16px", borderLeft: `3px solid ${c}` }}>
                      <div style={{ fontSize: 9, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 4 }}>{l}</div>
                      <div style={{ fontSize: 20, fontWeight: 800, color: c, fontFamily: "var(--mono)" }}>{v}</div>
                    </div>
                  ))}
                </div>

                <div className="card" style={{ padding: 16, marginBottom: 14 }}>
                  <Section title="SCORE BREAKDOWN" color="var(--blue)">
                    {Object.entries(scoring.subscores).map(([k, v]) => (
                      <ScoreBar key={k} label={k} value={v as number} max={25} />
                    ))}
                  </Section>
                </div>

                <div className="card" style={{ padding: 16, marginBottom: 14 }}>
                  <Section title="REASONING" color="var(--accent)">
                    <div style={{ fontSize: 13, lineHeight: 1.7, color: "var(--text)" }}>{scoring.reason}</div>
                  </Section>
                </div>

                {scoring.risks?.length > 0 && (
                  <div className="card" style={{ padding: 16, background: "var(--red-dim)", borderColor: "rgba(255,64,96,0.25)" }}>
                    <Section title="RISK FLAGS" color="var(--red)">
                      {scoring.risks.map((r, i) => (
                        <div key={i} style={{ fontSize: 13, color: "var(--text)", marginBottom: 6, display: "flex", gap: 10 }}>
                          <span style={{ color: "var(--red)", flexShrink: 0 }}>▲</span>{r}
                        </div>
                      ))}
                    </Section>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* ── OUTREACH ── */}
        {tab === "outreach" && (
          <div className="fade-up">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <div style={{ fontSize: 12, color: "var(--text-muted)" }}>AI-drafted outreach · requires approval before sending</div>
              <button className="btn btn-primary" onClick={genDraft} disabled={draftBusy}>
                {draftBusy ? "⚡ Drafting…" : "⚡ Generate Draft"}
              </button>
            </div>

            {!draft && !draftBusy && (
              <div style={{ textAlign: "center", padding: "56px 0", color: "var(--text-muted)" }}>
                <div style={{ fontSize: 40, marginBottom: 12 }}>✉</div>
                <div style={{ fontSize: 13, color: "var(--text-sub)" }}>Click Generate Draft to create AI outreach</div>
              </div>
            )}

            {draftBusy && <div style={{ textAlign: "center", padding: 40, color: "var(--amber)", fontSize: 12 }}>⚡ Composing message…</div>}

            {draft && !draftBusy && (
              <>
                {draft.subject && (
                  <div className="card" style={{ padding: "10px 14px", marginBottom: 12 }}>
                    <label>SUBJECT</label>
                    <div style={{ fontSize: 14, fontWeight: 600, marginTop: 4 }}>{draft.subject}</div>
                  </div>
                )}

                <div style={{ marginBottom: 12 }}>
                  <label>MESSAGE</label>
                  <textarea
                    defaultValue={draft.message}
                    style={{ minHeight: 150, marginTop: 5, lineHeight: 1.7 }}
                  />
                </div>

                {draft.questions?.length > 0 && (
                  <div className="card" style={{ padding: 14, marginBottom: 14 }}>
                    <Section title="QUALIFICATION QUESTIONS" color="var(--blue)">
                      {draft.questions.map((q, i) => (
                        <div key={i} style={{ display: "flex", gap: 10, fontSize: 13, marginBottom: 6 }}>
                          <span style={{ color: "var(--accent)", fontFamily: "var(--mono)", flexShrink: 0 }}>{i + 1}.</span>
                          {q}
                        </div>
                      ))}
                    </Section>
                  </div>
                )}

                <div style={{ display: "flex", gap: 8 }}>
                  <button className="btn btn-primary">✓ Approve & Send</button>
                  <button className="btn btn-ghost" onClick={genDraft}>↺ Regenerate</button>
                </div>
                <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 8 }}>
                  ⚠ All outreach requires human approval before any message is sent
                </div>
              </>
            )}
          </div>
        )}

        {/* ── MATCHES ── */}
        {tab === "matches" && (
          <div className="fade-up">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
              <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                Cross-referenced against {opp.type === "buy_request" ? "sell offers" : "buy requests"} in the pipeline
              </div>
              <button className="btn btn-ghost btn-small" onClick={loadMatches} disabled={matchBusy}>
                {matchBusy ? "Matching…" : "↺ Refresh"}
              </button>
            </div>

            {matchBusy && <div style={{ textAlign: "center", padding: 40, color: "var(--amber)", fontSize: 12 }}>⚡ Scanning pipeline for matches…</div>}

            {!matchBusy && oppMatches.length === 0 && (
              <div style={{ textAlign: "center", padding: "56px 0", color: "var(--text-muted)" }}>
                <div style={{ fontSize: 36, marginBottom: 10 }}>🔗</div>
                <div style={{ fontSize: 13, color: "var(--text-sub)" }}>No matches found yet</div>
                <div style={{ fontSize: 11, marginTop: 5 }}>Add more opportunities to generate matches</div>
              </div>
            )}

            {oppMatches.map(m => {
              const strength = m.match_strength;
              const c = strength >= 70 ? "var(--accent)" : strength >= 50 ? "var(--amber)" : "var(--text-muted)";
              return (
                <div key={m.match_id} className="card" style={{ padding: 14, marginBottom: 10, borderLeft: `3px solid ${c}` }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12 }}>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 4 }}>
                        {m.counterpart.title || `Opportunity ${m.counterpart.id?.slice(-8)}`}
                      </div>
                      <div style={{ fontSize: 11, color: "var(--text-muted)", lineHeight: 1.5 }}>{m.match_reason}</div>
                      <div style={{ display: "flex", gap: 12, marginTop: 8 }}>
                        {m.counterpart.score !== undefined && (
                          <span style={{ fontSize: 11 }}>Score: <strong style={{ color: "var(--accent)", fontFamily: "var(--mono)" }}>{m.counterpart.score}</strong></span>
                        )}
                        {m.counterpart.quoted_price && (
                          <span style={{ fontSize: 11 }}>Price: <strong style={{ fontFamily: "var(--mono)" }}>${Number(m.counterpart.quoted_price).toLocaleString()}</strong></span>
                        )}
                      </div>
                    </div>
                    <div style={{ textAlign: "center", flexShrink: 0 }}>
                      <div style={{ fontSize: 24, fontWeight: 800, color: c, fontFamily: "var(--mono)" }}>{strength}</div>
                      <div style={{ fontSize: 9, color: c, letterSpacing: 1 }}>MATCH</div>
                    </div>
                  </div>
                  <div style={{ marginTop: 10, display: "flex", gap: 8 }}>
                    {m.counterpart.id && (
                      <Link href={`/opportunities/${m.counterpart.id}`} className="btn btn-ghost btn-small">
                        View Counterpart →
                      </Link>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
