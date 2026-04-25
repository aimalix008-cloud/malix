"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { opportunities, alerts, matches, sources } from "@/lib/api";
import type { Opportunity, Alert } from "@/lib/api";

function StatCard({ label, value, color, sub }: { label: string; value: any; color?: string; sub?: string }) {
  return (
    <div className="card" style={{ padding: "16px 20px" }}>
      <div style={{ fontSize: 9, color: "var(--text-muted)", letterSpacing: 1.2, marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 800, color: color || "var(--text)", fontFamily: "var(--mono)", lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

function tierColor(tier?: string) {
  return { hot: "var(--red)", warm: "var(--amber)", cool: "var(--blue)", cold: "var(--text-muted)" }[tier || ""] || "var(--text-muted)";
}

function actionLabel(action?: string) {
  const map: Record<string, string> = { call_now: "📞 Call Now", message_now: "✉ Message", research_more: "🔍 Research", wait: "⏳ Wait", archive: "📁 Archive" };
  return map[action || ""] || action || "—";
}

export default function DashboardPage() {
  const [opps, setOpps] = useState<Opportunity[]>([]);
  const [unreadAlerts, setUnreadAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [matchCount, setMatchCount] = useState(0);

  useEffect(() => {
    Promise.all([
      opportunities.list(),
      alerts.unread(),
      matches.list(),
    ]).then(([o, a, m]) => {
      setOpps(o.items);
      setUnreadAlerts(a.items.slice(0, 5));
      setMatchCount(m.items.length);
    }).finally(() => setLoading(false));
  }, []);

  const hot = opps.filter(o => o.score >= 85).length;
  const surges = opps.filter(o => o.type === "price_surge").length;
  const shortages = opps.filter(o => o.type === "shortage").length;
  const avgScore = opps.length ? Math.round(opps.reduce((a, b) => a + b.score, 0) / opps.length) : 0;
  const topOpps = [...opps].sort((a, b) => b.score - a.score).slice(0, 8);

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading dashboard...</div>;

  return (
    <div className="fade-up">
      <div className="page-header">
        <div>
          <div className="page-title">Dashboard</div>
          <div className="page-sub">{opps.length} opportunities in pipeline · {unreadAlerts.length} unread alerts</div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Link href="/opportunities" className="btn btn-ghost">View Pipeline →</Link>
        </div>
      </div>

      <div style={{ padding: 24 }}>
        {/* Stats */}
        <div className="stat-grid" style={{ marginBottom: 20 }}>
          <StatCard label="TOTAL OPPORTUNITIES" value={opps.length} />
          <StatCard label="HOT LEADS" value={hot} color="var(--red)" sub="Score ≥ 85" />
          <StatCard label="PRICE SURGES" value={surges} color="var(--amber)" />
          <StatCard label="AVG SCORE" value={avgScore} color="var(--accent)" sub="/ 100" />
        </div>
        <div className="stat-grid" style={{ marginBottom: 24 }}>
          <StatCard label="SHORTAGES" value={shortages} color="var(--purple)" />
          <StatCard label="MATCHES FOUND" value={matchCount} color="var(--blue)" />
          <StatCard label="UNREAD ALERTS" value={unreadAlerts.length} color={unreadAlerts.length > 0 ? "var(--red)" : "var(--text-muted)"} />
          <StatCard label="NEEDS REVIEW" value={opps.filter(o => o.needs_review).length} color="var(--amber)" />
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 340px", gap: 20 }}>
          {/* Top Opportunities */}
          <div>
            <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>TOP OPPORTUNITIES</div>
            <div className="card" style={{ overflow: "hidden" }}>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>SCORE</th>
                    <th>OPPORTUNITY</th>
                    <th>TYPE</th>
                    <th>URGENCY</th>
                    <th>PRICE</th>
                    <th>ACTION</th>
                  </tr>
                </thead>
                <tbody>
                  {topOpps.map(o => (
                    <tr key={o.id}>
                      <td>
                        <span className="score-num" style={{ color: tierColor(o.tier) }}>{o.score}</span>
                      </td>
                      <td>
                        <Link href={`/opportunities/${o.id}`} style={{ color: "var(--text)", fontWeight: 500 }}>
                          {o.title.slice(0, 48)}{o.title.length > 48 ? "…" : ""}
                        </Link>
                      </td>
                      <td><span className={`badge badge-${o.type === "buy_request" ? "buy" : o.type === "sell_offer" ? "sell" : o.type === "price_surge" ? "surge" : o.type === "rfq" ? "rfq" : "short"}`}>{o.type.replace(/_/g, " ").toUpperCase().slice(0, 5)}</span></td>
                      <td style={{ color: o.urgency === "critical" ? "var(--red)" : o.urgency === "high" ? "var(--amber)" : "var(--text-sub)", fontSize: 11, fontWeight: 600 }}>{o.urgency}</td>
                      <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>{o.quoted_price ? `$${Number(o.quoted_price).toLocaleString()}` : "—"}</td>
                      <td style={{ fontSize: 11, color: "var(--text-sub)" }}>{actionLabel(o.score >= 85 ? "call_now" : o.score >= 70 ? "message_now" : "research_more")}</td>
                    </tr>
                  ))}
                  {topOpps.length === 0 && (
                    <tr><td colSpan={6} style={{ textAlign: "center", color: "var(--text-muted)", padding: 32 }}>No opportunities yet — add some from the pipeline</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Alerts sidebar */}
          <div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1 }}>RECENT ALERTS</div>
              <Link href="/alerts" style={{ fontSize: 10, color: "var(--accent)" }}>View all →</Link>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {unreadAlerts.length === 0 && (
                <div className="card" style={{ padding: 16, textAlign: "center", color: "var(--text-muted)", fontSize: 12 }}>No unread alerts</div>
              )}
              {unreadAlerts.map(a => {
                const sColor = a.severity === "critical" ? "var(--red)" : a.severity === "high" ? "var(--amber)" : "var(--accent)";
                return (
                  <div key={a.id} className="card" style={{ padding: "10px 12px", borderLeft: `2px solid ${sColor}` }}>
                    <div style={{ fontSize: 12, fontWeight: 600, color: sColor, marginBottom: 3 }}>{a.title.slice(0, 50)}{a.title.length > 50 ? "…" : ""}</div>
                    {a.body && <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{a.body.slice(0, 80)}</div>}
                    <div style={{ fontSize: 9, color: "var(--text-muted)", marginTop: 4, fontFamily: "var(--mono)" }}>{a.alert_type.toUpperCase()} · {a.severity.toUpperCase()}</div>
                  </div>
                );
              })}
            </div>

            {/* Quick ingest */}
            <div style={{ marginTop: 20 }}>
              <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>QUICK ACTIONS</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <Link href="/opportunities" className="btn btn-primary" style={{ justifyContent: "center" }}>⚡ Add Opportunity</Link>
                <Link href="/sources" className="btn btn-ghost" style={{ justifyContent: "center" }}>🌐 Manage Sources</Link>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
