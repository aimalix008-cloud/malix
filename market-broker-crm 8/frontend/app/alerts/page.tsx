"use client";
import { useEffect, useState } from "react";
import { alerts } from "@/lib/api";
import type { Alert } from "@/lib/api";

export default function AlertsPage() {
  const [items, setItems] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("unread");

  const load = () => alerts.list(filter === "all" ? undefined : filter).then(r => setItems(r.items)).finally(() => setLoading(false));
  useEffect(() => { setLoading(true); load(); }, [filter]);

  async function markRead(id: string) {
    await alerts.markRead(id);
    setItems(prev => prev.map(a => a.id === id ? { ...a, status: "read" } : a));
  }

  async function markAllRead() {
    await alerts.markAllRead();
    setItems(prev => prev.map(a => ({ ...a, status: "read" })));
  }

  const sevColor: Record<string, string> = { critical: "var(--red)", high: "var(--amber)", info: "var(--accent)" };
  const typeIcon: Record<string, string> = { hot_lead: "🔥", price_surge: "⚡", shortage: "⚠", match: "🔗" };

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading alerts...</div>;

  return (
    <div className="fade-up">
      <div className="page-header">
        <div>
          <div className="page-title">Alerts</div>
          <div className="page-sub">{items.filter(a => a.status === "unread").length} unread of {items.length} total</div>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          {["unread", "all"].map(f => (
            <button key={f} className={`btn ${filter === f ? "btn-primary" : "btn-ghost"} btn-small`} onClick={() => setFilter(f)}>{f === "unread" ? "Unread" : "All"}</button>
          ))}
          <button className="btn btn-ghost btn-small" onClick={markAllRead}>Mark All Read</button>
        </div>
      </div>

      <div style={{ padding: 24 }}>
        {items.length === 0 && (
          <div className="card" style={{ padding: 48, textAlign: "center" }}>
            <div style={{ fontSize: 32, marginBottom: 10 }}>🔔</div>
            <div style={{ fontSize: 13, color: "var(--text-sub)" }}>No {filter} alerts</div>
          </div>
        )}
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {items.map(a => {
            const c = sevColor[a.severity] || "var(--accent)";
            return (
              <div key={a.id} className="card" style={{ padding: "14px 16px", borderLeft: `3px solid ${a.status === "unread" ? c : "var(--border)"}`, opacity: a.status === "read" ? 0.6 : 1, display: "flex", gap: 14, alignItems: "flex-start" }}>
                <span style={{ fontSize: 20 }}>{typeIcon[a.alert_type] || "🔔"}</span>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 13, fontWeight: 600, color: a.status === "unread" ? "var(--text)" : "var(--text-sub)", marginBottom: 4 }}>{a.title}</div>
                  {a.body && <div style={{ fontSize: 12, color: "var(--text-muted)", lineHeight: 1.5 }}>{a.body}</div>}
                  <div style={{ display: "flex", gap: 10, marginTop: 6 }}>
                    <span style={{ fontSize: 9, fontWeight: 700, color: c, fontFamily: "var(--mono)" }}>{a.severity.toUpperCase()} · {a.alert_type.toUpperCase()}</span>
                    {a.created_at && <span style={{ fontSize: 9, color: "var(--text-muted)", fontFamily: "var(--mono)" }}>{new Date(a.created_at).toLocaleString()}</span>}
                  </div>
                </div>
                {a.status === "unread" && (
                  <button className="btn btn-ghost btn-small" onClick={() => markRead(a.id)}>Dismiss</button>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
