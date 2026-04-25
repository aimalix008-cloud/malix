"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { opportunities } from "@/lib/api";
import type { Opportunity } from "@/lib/api";

const TYPE_OPTS = ["all", "buy_request", "sell_offer", "rfq", "price_surge", "shortage", "trend_signal"];
const URGENCY_OPTS = ["all", "critical", "high", "medium", "low"];
const SCORE_OPTS = [{ label: "All", min: 0 }, { label: "Hot 85+", min: 85 }, { label: "70+", min: 70 }, { label: "50+", min: 50 }];

function typeBadge(type: string) {
  const map: Record<string, string> = { buy_request: "buy", sell_offer: "sell", price_surge: "surge", rfq: "rfq", shortage: "short", trend_signal: "rfq" };
  const label: Record<string, string> = { buy_request: "BUY", sell_offer: "SELL", price_surge: "SURGE", rfq: "RFQ", shortage: "SHORT", trend_signal: "TREND" };
  return <span className={`badge badge-${map[type] || "rfq"}`}>{label[type] || type}</span>;
}

function tierColor(score: number) {
  if (score >= 85) return "var(--red)";
  if (score >= 70) return "var(--amber)";
  if (score >= 50) return "var(--blue)";
  return "var(--text-muted)";
}

export default function OpportunitiesPage() {
  const [items, setItems] = useState<Opportunity[]>([]);
  const [filtered, setFiltered] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState("all");
  const [urgFilter, setUrgFilter] = useState("all");
  const [scoreFilter, setScoreFilter] = useState(0);
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newType, setNewType] = useState("buy_request");
  const [rawText, setRawText] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    opportunities.list().then(r => { setItems(r.items); setFiltered(r.items); }).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    let out = items;
    if (typeFilter !== "all") out = out.filter(o => o.type === typeFilter);
    if (urgFilter !== "all") out = out.filter(o => o.urgency === urgFilter);
    if (scoreFilter > 0) out = out.filter(o => o.score >= scoreFilter);
    if (search) out = out.filter(o => o.title.toLowerCase().includes(search.toLowerCase()));
    setFiltered(out);
  }, [items, typeFilter, urgFilter, scoreFilter, search]);

  async function create() {
    if (!newTitle.trim() && !rawText.trim()) return;
    setBusy(true);
    try {
      const res = await opportunities.create({ title: newTitle || "New Opportunity", type: newType, raw_text: rawText || undefined });
      const refreshed = await opportunities.list();
      setItems(refreshed.items);
      setCreating(false);
      setNewTitle(""); setNewType("buy_request"); setRawText("");
    } finally { setBusy(false); }
  }

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading...</div>;

  return (
    <div className="fade-up">
      <div className="page-header">
        <div>
          <div className="page-title">Opportunities</div>
          <div className="page-sub">{filtered.length} of {items.length} shown</div>
        </div>
        <button className="btn btn-primary" onClick={() => setCreating(!creating)}>
          {creating ? "✕ Cancel" : "⚡ Add Opportunity"}
        </button>
      </div>

      {/* Create panel */}
      {creating && (
        <div style={{ margin: "16px 24px", padding: 16 }} className="card">
          <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 12 }}>NEW OPPORTUNITY</div>
          <div className="two-col" style={{ marginBottom: 10 }}>
            <div>
              <label>TITLE</label>
              <input value={newTitle} onChange={e => setNewTitle(e.target.value)} placeholder="e.g. iPhone 15 Bulk Buy — 200 units" />
            </div>
            <div>
              <label>TYPE</label>
              <select value={newType} onChange={e => setNewType(e.target.value)}>
                {TYPE_OPTS.filter(t => t !== "all").map(t => <option key={t} value={t}>{t.replace(/_/g, " ")}</option>)}
              </select>
            </div>
          </div>
          <div style={{ marginBottom: 12 }}>
            <label>RAW TEXT (optional — paste WhatsApp message, listing, or RFQ for AI extraction)</label>
            <textarea value={rawText} onChange={e => setRawText(e.target.value)} placeholder="Paste raw message here for AI agents to extract and score..." style={{ height: 80 }} />
          </div>
          <button className="btn btn-primary" onClick={create} disabled={busy || (!newTitle.trim() && !rawText.trim())}>
            {busy ? "⚡ Processing..." : "⚡ Create + Score with AI"}
          </button>
        </div>
      )}

      {/* Filters */}
      <div style={{ padding: "12px 24px", background: "var(--surface)", borderBottom: "1px solid var(--border)", display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
        <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search..." style={{ width: 200 }} />
        {[["Type", TYPE_OPTS, typeFilter, setTypeFilter], ["Urgency", URGENCY_OPTS, urgFilter, setUrgFilter]].map(([label, opts, val, setter]: any) => (
          <div key={label} style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ fontSize: 10, color: "var(--text-muted)" }}>{label}:</span>
            <select value={val} onChange={e => setter(e.target.value)} style={{ width: "auto" }}>
              {opts.map((o: string) => <option key={o} value={o}>{o === "all" ? "All" : o.replace(/_/g, " ")}</option>)}
            </select>
          </div>
        ))}
        <div style={{ display: "flex", gap: 4 }}>
          {SCORE_OPTS.map(opt => (
            <button key={opt.min} className={`btn btn-small ${scoreFilter === opt.min ? "btn-primary" : "btn-ghost"}`} onClick={() => setScoreFilter(opt.min)}>{opt.label}</button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div style={{ padding: "16px 24px" }}>
        <div className="card" style={{ overflow: "hidden" }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: 60 }}>SCORE</th>
                <th>OPPORTUNITY</th>
                <th>TYPE</th>
                <th>URGENCY</th>
                <th>PRICE</th>
                <th>CONFIDENCE</th>
                <th>STATUS</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(o => (
                <tr key={o.id}>
                  <td><span className="score-num" style={{ color: tierColor(o.score) }}>{o.score}</span></td>
                  <td style={{ maxWidth: 320 }}>
                    <div style={{ fontWeight: 500 }}>{o.title.slice(0, 55)}{o.title.length > 55 ? "…" : ""}</div>
                    {o.needs_review && <span style={{ fontSize: 9, color: "var(--amber)", fontWeight: 700 }}>⚠ NEEDS REVIEW</span>}
                  </td>
                  <td>{typeBadge(o.type)}</td>
                  <td><span style={{ fontSize: 11, fontWeight: 600, color: o.urgency === "critical" ? "var(--red)" : o.urgency === "high" ? "var(--amber)" : "var(--text-sub)" }}>{o.urgency}</span></td>
                  <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>{o.quoted_price ? `$${Number(o.quoted_price).toLocaleString()}` : "—"}</td>
                  <td style={{ fontFamily: "var(--mono)", fontSize: 11, color: "var(--text-muted)" }}>{Math.round((o.confidence || 0) * 100)}%</td>
                  <td><span style={{ fontSize: 10, color: o.status === "new" ? "var(--accent)" : "var(--text-muted)" }}>{o.status}</span></td>
                  <td><Link href={`/opportunities/${o.id}`} style={{ fontSize: 11, color: "var(--accent)" }}>View →</Link></td>
                </tr>
              ))}
              {filtered.length === 0 && (
                <tr><td colSpan={8} style={{ textAlign: "center", color: "var(--text-muted)", padding: 40 }}>No opportunities match filters</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
