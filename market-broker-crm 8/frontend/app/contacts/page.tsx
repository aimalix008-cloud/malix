"use client";
import { useEffect, useState } from "react";
import { contacts, ai } from "@/lib/api";
import type { Contact } from "@/lib/api";

const ROLE_COLOR: Record<string, string> = {
  buyer: "var(--accent)", seller: "var(--amber)", broker: "var(--blue)", unknown: "var(--text-muted)"
};

export default function ContactsPage() {
  const [items, setItems]       = useState<Contact[]>([]);
  const [loading, setLoading]   = useState(true);
  const [selected, setSelected] = useState<Contact | null>(null);
  const [research, setResearch] = useState<any>(null);
  const [resBusy, setResBusy]   = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch]     = useState("");

  // Form fields
  const [name, setName]       = useState("");
  const [phone, setPhone]     = useState("");
  const [email, setEmail]     = useState("");
  const [company, setCompany] = useState("");
  const [role, setRole]       = useState("buyer");
  const [rawBio, setRawBio]   = useState("");
  const [busy, setBusy]       = useState(false);

  const load = () =>
    contacts.list()
      .then(r => setItems(r.items))
      .finally(() => setLoading(false));

  useEffect(() => { load(); }, []);

  const filtered = items.filter(c => {
    const q = search.toLowerCase();
    return !q ||
      (c.full_name || "").toLowerCase().includes(q) ||
      (c.company_name || "").toLowerCase().includes(q) ||
      (c.phone || "").includes(q);
  });

  async function createContact() {
    if (!name.trim() && !rawBio.trim()) return;
    setBusy(true);
    try {
      await contacts.create({
        full_name: name, phone, email,
        company_name: company, role, raw_bio: rawBio || undefined,
      });
      await load();
      setShowForm(false);
      setName(""); setPhone(""); setEmail("");
      setCompany(""); setRawBio(""); setRole("buyer");
    } finally { setBusy(false); }
  }

  async function deleteContact(id: string) {
    await contacts.delete(id);
    setItems(prev => prev.filter(c => c.id !== id));
    if (selected?.id === id) { setSelected(null); setResearch(null); }
  }

  async function runResearch(c: Contact) {
    setResearch(null);
    setResBusy(true);
    const text = [c.full_name, c.company_name, c.role, c.phone].filter(Boolean).join(", ");
    try {
      const r = await ai.research(text);
      setResearch(r.result);
    } finally { setResBusy(false); }
  }

  if (loading) return <div style={{ padding: 32, color: "var(--text-muted)" }}>Loading contacts...</div>;

  return (
    <div className="fade-up" style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Header */}
      <div className="page-header">
        <div>
          <div className="page-title">Contacts</div>
          <div className="page-sub">{items.length} contacts · {items.filter(c => c.consent_status === "opted_in").length} opted-in</div>
        </div>
        <button className="btn btn-primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? "✕ Cancel" : "＋ Add Contact"}
        </button>
      </div>

      {/* Create form */}
      {showForm && (
        <div style={{ margin: "0 24px 0", padding: "14px 16px", background: "var(--card)", border: "1px solid var(--border)", borderRadius: 8, marginTop: 16 }}>
          <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 12 }}>NEW CONTACT</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 10, marginBottom: 10 }}>
            <div><label>FULL NAME</label><input value={name} onChange={e => setName(e.target.value)} placeholder="Jane Smith" /></div>
            <div><label>PHONE</label><input value={phone} onChange={e => setPhone(e.target.value)} placeholder="+1 305 000 0000" /></div>
            <div><label>EMAIL</label><input value={email} onChange={e => setEmail(e.target.value)} placeholder="jane@company.com" /></div>
            <div><label>COMPANY</label><input value={company} onChange={e => setCompany(e.target.value)} placeholder="Acme Distributors" /></div>
            <div>
              <label>ROLE</label>
              <select value={role} onChange={e => setRole(e.target.value)}>
                {["buyer", "seller", "broker", "unknown"].map(r => <option key={r} value={r}>{r}</option>)}
              </select>
            </div>
          </div>
          <div style={{ marginBottom: 12 }}>
            <label>RAW BIO / DESCRIPTION (optional — AI will extract profile data)</label>
            <textarea
              value={rawBio}
              onChange={e => setRawBio(e.target.value)}
              placeholder="Paste a WhatsApp message, LinkedIn bio, or any text about this contact..."
              style={{ height: 64, resize: "none" }}
            />
          </div>
          <button className="btn btn-primary" onClick={createContact} disabled={busy || (!name.trim() && !rawBio.trim())}>
            {busy ? "Creating..." : "Create Contact"}
          </button>
        </div>
      )}

      {/* Body split */}
      <div style={{ display: "flex", flex: 1, overflow: "hidden", padding: "16px 24px", gap: 16 }}>
        {/* List */}
        <div style={{ flex: 1, overflow: "hidden", display: "flex", flexDirection: "column" }}>
          <div style={{ marginBottom: 10 }}>
            <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search by name, company, or phone…" />
          </div>
          <div className="card" style={{ overflow: "auto", flex: 1 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>NAME</th>
                  <th>COMPANY</th>
                  <th>PHONE</th>
                  <th>ROLE</th>
                  <th>CONSENT</th>
                  <th>ADDED</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(c => (
                  <tr
                    key={c.id}
                    onClick={() => { setSelected(c); setResearch(null); }}
                    style={{ cursor: "pointer", background: selected?.id === c.id ? "var(--accent-dim)" : "transparent" }}
                  >
                    <td style={{ fontWeight: 500, color: selected?.id === c.id ? "var(--accent)" : "var(--text)" }}>
                      {c.full_name || <span style={{ color: "var(--text-muted)" }}>—</span>}
                    </td>
                    <td style={{ color: "var(--text-sub)", fontSize: 12 }}>{c.company_name || "—"}</td>
                    <td style={{ fontFamily: "var(--mono)", fontSize: 11 }}>{c.phone || "—"}</td>
                    <td>
                      <span style={{ fontSize: 10, fontWeight: 700, color: ROLE_COLOR[c.role || "unknown"] }}>
                        {(c.role || "?").toUpperCase()}
                      </span>
                    </td>
                    <td>
                      <span style={{ fontSize: 10, color: c.consent_status === "opted_in" ? "var(--accent)" : "var(--text-muted)" }}>
                        {c.consent_status}
                      </span>
                    </td>
                    <td style={{ fontSize: 11, color: "var(--text-muted)" }}>
                      {c.created_at ? new Date(c.created_at).toLocaleDateString() : "—"}
                    </td>
                    <td>
                      <button
                        className="btn btn-ghost btn-small"
                        onClick={e => { e.stopPropagation(); deleteContact(c.id); }}
                        style={{ fontSize: 10, color: "var(--red)" }}
                      >
                        ✕
                      </button>
                    </td>
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr>
                    <td colSpan={7} style={{ textAlign: "center", color: "var(--text-muted)", padding: 40 }}>
                      {search ? "No contacts match your search" : "No contacts yet — add your first one above"}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Detail panel */}
        {selected && (
          <div style={{ width: 300, flexShrink: 0 }}>
            <div className="card" style={{ padding: 14, marginBottom: 10 }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
                <div>
                  <div style={{ fontSize: 15, fontWeight: 700 }}>{selected.full_name || "Unknown"}</div>
                  {selected.company_name && <div style={{ fontSize: 12, color: "var(--text-sub)", marginTop: 2 }}>{selected.company_name}</div>}
                </div>
                <span style={{ fontSize: 10, fontWeight: 700, color: ROLE_COLOR[selected.role || "unknown"] }}>
                  {(selected.role || "?").toUpperCase()}
                </span>
              </div>

              {[
                ["Phone", selected.phone],
                ["Email", selected.email],
                ["WhatsApp ID", selected.whatsapp_id],
                ["Consent", selected.consent_status],
              ].map(([l, v]) => v ? (
                <div key={l as string} style={{ display: "flex", gap: 8, marginBottom: 6 }}>
                  <span style={{ fontSize: 10, color: "var(--text-muted)", width: 70, flexShrink: 0 }}>{l}</span>
                  <span style={{ fontSize: 12, fontFamily: l === "Phone" ? "var(--mono)" : "inherit" }}>{v}</span>
                </div>
              ) : null)}

              {selected.tags?.length > 0 && (
                <div style={{ marginTop: 10, display: "flex", gap: 5, flexWrap: "wrap" }}>
                  {selected.tags.map((t: string) => (
                    <span key={t} style={{ fontSize: 10, background: "var(--accent-dim)", color: "var(--accent)", padding: "2px 8px", borderRadius: 3, border: "1px solid var(--accent)33" }}>{t}</span>
                  ))}
                </div>
              )}
            </div>

            <button
              className="btn btn-ghost"
              style={{ width: "100%", justifyContent: "center", marginBottom: 10 }}
              onClick={() => runResearch(selected)}
              disabled={resBusy}
            >
              {resBusy ? "⚡ Researching..." : "🔍 AI Research Profile"}
            </button>

            {resBusy && (
              <div style={{ textAlign: "center", padding: 20, color: "var(--amber)", fontSize: 12 }}>
                Analyzing signals...
              </div>
            )}

            {research && !resBusy && (
              <div className="card" style={{ padding: 14 }}>
                <div style={{ fontSize: 10, fontWeight: 700, color: "var(--accent)", letterSpacing: 1, marginBottom: 8 }}>AI RESEARCH PROFILE</div>

                {research.profile_summary && (
                  <div style={{ fontSize: 12, color: "var(--text)", lineHeight: 1.6, marginBottom: 10 }}>{research.profile_summary}</div>
                )}

                {[
                  ["Volume", research.estimated_volume],
                  ["Approach", research.recommended_approach],
                  ["Credibility", research.credibility_score ? `${research.credibility_score}/100` : null],
                ].map(([l, v]) => v ? (
                  <div key={l as string} style={{ marginBottom: 7 }}>
                    <div style={{ fontSize: 9, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 2 }}>{l as string}</div>
                    <div style={{ fontSize: 12, color: "var(--text-sub)" }}>{v as string}</div>
                  </div>
                ) : null)}

                {research.risk_flags?.length > 0 && (
                  <div style={{ marginTop: 10, background: "var(--red-dim)", border: "1px solid rgba(255,64,96,0.2)", borderRadius: 5, padding: "8px 10px" }}>
                    <div style={{ fontSize: 9, color: "var(--red)", letterSpacing: 1, marginBottom: 5 }}>RISK FLAGS</div>
                    {research.risk_flags.map((f: string, i: number) => (
                      <div key={i} style={{ fontSize: 11, color: "var(--text)", marginBottom: 3 }}>▲ {f}</div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
