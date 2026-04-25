"use client";
import { useEffect, useState } from "react";
import { sources } from "@/lib/api";
import type { Source, SourceEvent } from "@/lib/api";

export default function SourcesPage() {
  const [srcs, setSrcs] = useState<Source[]>([]);
  const [events, setEvents] = useState<SourceEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [ingesting, setIngesting] = useState<string | null>(null);
  const [manualText, setManualText] = useState("");
  const [manualName, setManualName] = useState("Manual Input");
  const [manualType, setManualType] = useState("whatsapp");
  const [ebayKw, setEbayKw] = useState("iPhone 15 Pro");
  const [ebayBaseline, setEbayBaseline] = useState("800");
  const [msg, setMsg] = useState("");

  const load = () => {
    Promise.all([sources.list(), sources.events()]).then(([s, e]) => {
      setSrcs(s.items); setEvents(e.items);
    }).finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  function flash(m: string) { setMsg(m); setTimeout(() => setMsg(""), 4000); }

  async function ingestFDA() {
    setIngesting("fda");
    try { await sources.ingestFDA(); flash("✅ FDA shortages queued for ingestion"); load(); }
    catch { flash("❌ FDA ingestion failed"); }
    finally { setIngesting(null); }
  }

  async function ingestEbay() {
    const kws = ebayKw.split(",").map(k => k.trim()).filter(Boolean);
    const baselines: Record<string, number> = {};
    kws.forEach(k => { baselines[k] = parseFloat(ebayBaseline) || 0; });
    setIngesting("ebay");
    try { await sources.ingestEbay(kws, baselines); flash(`✅ eBay scan queued for: ${kws.join(", ")}`); load(); }
    catch { flash("❌ eBay scan failed"); }
    finally { setIngesting(null); }
  }

  async function ingestManual() {
    if (!manualText.trim()) return;
    setIngesting("manual");
    try {
      await sources.ingest({ source_type: manualType, source_name: manualName, raw_text: manualText });
      flash("✅ Source ingested — AI extracting opportunity");
      setManualText(""); load();
    } catch { flash("❌ Ingestion failed"); }
    finally { setIngesting(null); }
  }

  const typeColor: Record<string, string> = { whatsapp: "var(--accent)", marketplace: "var(--amber)", regulatory: "var(--purple)", social: "var(--blue)", manual: "var(--text-muted)" };

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading sources...</div>;

  return (
    <div className="fade-up">
      <div className="page-header">
        <div>
          <div className="page-title">Sources</div>
          <div className="page-sub">{srcs.length} connected · {events.length} recent events</div>
        </div>
        {msg && <div style={{ fontSize: 12, color: "var(--accent)", fontWeight: 600 }}>{msg}</div>}
      </div>

      <div style={{ padding: 24, display: "grid", gridTemplateColumns: "1fr 340px", gap: 20 }}>
        {/* Left: connectors */}
        <div>
          {/* Active sources */}
          <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>CONNECTED SOURCES</div>
          <div className="card" style={{ marginBottom: 20, overflow: "hidden" }}>
            {srcs.length === 0 ? (
              <div style={{ padding: 24, textAlign: "center", color: "var(--text-muted)", fontSize: 12 }}>No sources yet — use the connectors below to add data</div>
            ) : (
              <table className="data-table">
                <thead><tr><th>SOURCE</th><th>TYPE</th><th>EVENTS</th><th>URL</th></tr></thead>
                <tbody>
                  {srcs.map(s => (
                    <tr key={s.id}>
                      <td style={{ fontWeight: 500 }}>{s.source_name}</td>
                      <td><span style={{ fontSize: 10, fontWeight: 700, color: typeColor[s.source_type] || "var(--text-muted)" }}>{s.source_type.toUpperCase()}</span></td>
                      <td style={{ fontFamily: "var(--mono)", fontSize: 12 }}>{s.event_count}</td>
                      <td>{s.source_url ? <a href={s.source_url} target="_blank" style={{ fontSize: 11, color: "var(--accent)" }}>↗ link</a> : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          {/* FDA Connector */}
          <div className="card" style={{ padding: 16, marginBottom: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 10 }}>
              <div>
                <div style={{ fontSize: 13, fontWeight: 700, display: "flex", alignItems: "center", gap: 8 }}>
                  <span style={{ color: "var(--purple)" }}>🏥</span> FDA Drug Shortage Database
                </div>
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 3 }}>Official OpenFDA shortage data — updated daily. Creates shortage opportunities automatically.</div>
              </div>
              <button className="btn btn-ghost btn-small" onClick={ingestFDA} disabled={ingesting === "fda"}>{ingesting === "fda" ? "Scanning..." : "Sync FDA"}</button>
            </div>
            <div style={{ fontSize: 10, color: "var(--text-muted)", fontFamily: "var(--mono)" }}>api.fda.gov/drug/shortages.json · regulatory · consent-free public data</div>
          </div>

          {/* eBay Connector */}
          <div className="card" style={{ padding: 16, marginBottom: 14 }}>
            <div style={{ fontSize: 13, fontWeight: 700, display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <span style={{ color: "var(--amber)" }}>🛒</span> eBay Browse API — Price Surge Detection
            </div>
            <div style={{ display: "flex", gap: 10, marginBottom: 10 }}>
              <div style={{ flex: 2 }}>
                <label>KEYWORDS (comma-separated)</label>
                <input value={ebayKw} onChange={e => setEbayKw(e.target.value)} placeholder="iPhone 15 Pro, RTX 4090, N95 masks" />
              </div>
              <div style={{ flex: 1 }}>
                <label>BASELINE PRICE ($)</label>
                <input type="number" value={ebayBaseline} onChange={e => setEbayBaseline(e.target.value)} placeholder="800" />
              </div>
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <div style={{ fontSize: 10, color: "var(--text-muted)" }}>Detects listings at 2x+ baseline price · Requires eBay API credentials</div>
              <button className="btn btn-ghost btn-small" onClick={ingestEbay} disabled={ingesting === "ebay"}>{ingesting === "ebay" ? "Scanning..." : "Scan eBay"}</button>
            </div>
          </div>

          {/* Manual/WhatsApp ingest */}
          <div className="card" style={{ padding: 16 }}>
            <div style={{ fontSize: 13, fontWeight: 700, display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
              <span style={{ color: "var(--accent)" }}>📋</span> Manual Ingestion
            </div>
            <div className="two-col" style={{ marginBottom: 10 }}>
              <div><label>SOURCE NAME</label><input value={manualName} onChange={e => setManualName(e.target.value)} /></div>
              <div>
                <label>SOURCE TYPE</label>
                <select value={manualType} onChange={e => setManualType(e.target.value)}>
                  {["whatsapp", "marketplace", "social", "regulatory", "manual"].map(t => <option key={t} value={t}>{t}</option>)}
                </select>
              </div>
            </div>
            <label>RAW TEXT</label>
            <textarea value={manualText} onChange={e => setManualText(e.target.value)} placeholder="Paste WhatsApp message, listing, or any raw text..." style={{ height: 80, marginBottom: 10 }} />
            <button className="btn btn-primary btn-small" onClick={ingestManual} disabled={ingesting === "manual" || !manualText.trim()}>{ingesting === "manual" ? "⚡ Processing..." : "⚡ Ingest + Extract"}</button>
          </div>
        </div>

        {/* Right: recent events */}
        <div>
          <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>RECENT EVENTS</div>
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {events.length === 0 && <div className="card" style={{ padding: 20, textAlign: "center", color: "var(--text-muted)", fontSize: 12 }}>No events yet</div>}
            {events.slice(0, 12).map(e => (
              <div key={e.id} className="card" style={{ padding: "10px 12px" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                  <span style={{ fontSize: 10, fontWeight: 700, color: typeColor[e.source_type] || "var(--text-muted)" }}>{e.source_type.toUpperCase()}</span>
                  <span style={{ fontSize: 9, color: e.status === "processed" ? "var(--accent)" : "var(--text-muted)" }}>{e.status}</span>
                </div>
                <div style={{ fontSize: 11, color: "var(--text-sub)", marginTop: 4, lineHeight: 1.4 }}>{e.raw_text.slice(0, 90)}{e.raw_text.length > 90 ? "…" : ""}</div>
                {e.ingested_at && <div style={{ fontSize: 9, color: "var(--text-muted)", marginTop: 5, fontFamily: "var(--mono)" }}>{new Date(e.ingested_at).toLocaleString()}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
