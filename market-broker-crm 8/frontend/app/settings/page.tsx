"use client";
import { useEffect, useState } from "react";
import { health } from "@/lib/api";

const ENV_KEYS = [
  { key: "OPENAI_API_KEY", label: "OpenAI API Key", url: "https://platform.openai.com/api-keys", desc: "Powers extraction, scoring, and outreach drafting", required: true },
  { key: "WHATSAPP_VERIFY_TOKEN", label: "WhatsApp Verify Token", url: "https://developers.facebook.com/apps", desc: "Any secret string you choose — used for webhook verification", required: true },
  { key: "WHATSAPP_ACCESS_TOKEN", label: "WhatsApp Access Token", url: "https://developers.facebook.com/apps", desc: "From Meta Business → WhatsApp → API Setup", required: true },
  { key: "WHATSAPP_PHONE_NUMBER_ID", label: "WhatsApp Phone Number ID", url: "https://developers.facebook.com/apps", desc: "From WhatsApp Business → Phone Numbers", required: true },
  { key: "EBAY_CLIENT_ID", label: "eBay Client ID", url: "https://developer.ebay.com", desc: "From eBay Developer Program → My Apps", required: false },
  { key: "EBAY_CLIENT_SECRET", label: "eBay Client Secret", url: "https://developer.ebay.com", desc: "From eBay Developer Program → My Apps", required: false },
  { key: "DATABASE_URL", label: "Database URL", desc: "PostgreSQL connection string", required: true },
  { key: "REDIS_URL", label: "Redis URL", desc: "Redis connection string for job queue", required: false },
];

const SCORING_WEIGHTS = [
  ["Intent Signal", 25, "var(--accent)"],
  ["Urgency", 20, "var(--amber)"],
  ["Price Spread", 20, "var(--red)"],
  ["Product Specificity", 20, "var(--blue)"],
  ["Source Credibility", 15, "var(--purple)"],
];

export default function SettingsPage() {
  const [apiStatus, setApiStatus] = useState<"ok" | "error" | "checking">("checking");

  useEffect(() => {
    health().then(() => setApiStatus("ok")).catch(() => setApiStatus("error"));
  }, []);

  return (
    <div className="fade-up">
      <div className="page-header">
        <div className="page-title">Settings</div>
      </div>

      <div style={{ padding: 24, maxWidth: 800 }}>
        {/* API Status */}
        <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>SYSTEM STATUS</div>
        <div className="card" style={{ padding: 14, marginBottom: 24, display: "flex", gap: 20 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{ width: 8, height: 8, borderRadius: "50%", background: apiStatus === "ok" ? "var(--accent)" : apiStatus === "error" ? "var(--red)" : "var(--amber)" }} />
            <span style={{ fontSize: 12, fontWeight: 600 }}>Backend API</span>
            <span style={{ fontSize: 11, color: "var(--text-muted)", fontFamily: "var(--mono)" }}>{process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}</span>
          </div>
          <span style={{ fontSize: 11, color: apiStatus === "ok" ? "var(--accent)" : apiStatus === "error" ? "var(--red)" : "var(--amber)" }}>
            {apiStatus === "ok" ? "● Connected" : apiStatus === "error" ? "● Disconnected" : "● Checking..."}
          </span>
        </div>

        {/* Environment keys */}
        <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>REQUIRED ENVIRONMENT KEYS</div>
        <div className="card" style={{ overflow: "hidden", marginBottom: 24 }}>
          <table className="data-table">
            <thead><tr><th>KEY</th><th>DESCRIPTION</th><th>REQUIRED</th><th>GET IT</th></tr></thead>
            <tbody>
              {ENV_KEYS.map(k => (
                <tr key={k.key}>
                  <td><code style={{ fontFamily: "var(--mono)", fontSize: 11, color: "var(--accent)" }}>{k.key}</code></td>
                  <td style={{ color: "var(--text-sub)", fontSize: 11 }}>{k.desc}</td>
                  <td><span style={{ fontSize: 10, fontWeight: 700, color: k.required ? "var(--red)" : "var(--text-muted)" }}>{k.required ? "YES" : "optional"}</span></td>
                  <td>{k.url ? <a href={k.url} target="_blank" style={{ fontSize: 11, color: "var(--accent)" }}>↗ Get key</a> : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Scoring weights */}
        <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>SCORING ENGINE WEIGHTS</div>
        <div className="card" style={{ padding: 16, marginBottom: 24 }}>
          {SCORING_WEIGHTS.map(([label, weight, color]: any) => (
            <div key={label} style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 10 }}>
              <div style={{ width: 140, fontSize: 12, color: "var(--text-sub)" }}>{label}</div>
              <div style={{ flex: 1, background: "var(--border)", borderRadius: 3, height: 5 }}>
                <div style={{ width: `${weight * 4}%`, background: color, height: 5, borderRadius: 3 }} />
              </div>
              <div style={{ fontSize: 12, color, fontFamily: "var(--mono)", width: 28, textAlign: "right" }}>{weight}</div>
            </div>
          ))}
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 10, lineHeight: 1.5 }}>
            Score thresholds: <strong style={{ color: "var(--red)" }}>85–100</strong> call now · <strong style={{ color: "var(--amber)" }}>70–84</strong> message · <strong style={{ color: "var(--blue)" }}>50–69</strong> review · <strong>below 50</strong> archive
          </div>
        </div>

        {/* Quick setup */}
        <div style={{ fontSize: 11, fontWeight: 700, color: "var(--text-muted)", letterSpacing: 1, marginBottom: 10 }}>QUICK SETUP COMMANDS</div>
        <div className="card" style={{ padding: 16 }}>
          {[
            ["1. Copy env template", "cp .env.example .env"],
            ["2. Start infrastructure", "docker compose -f infra/docker-compose.yml up -d db redis"],
            ["3. Install backend", "cd backend && pip install -r requirements.txt"],
            ["4. Create database tables", "python scripts/setup_db.py"],
            ["5. Start backend", "uvicorn app.main:app --reload --port 8000"],
            ["6. Install frontend", "cd frontend && npm install"],
            ["7. Start frontend", "npm run dev"],
            ["8. Run smoke tests", "python scripts/smoke_test.py"],
          ].map(([label, cmd]) => (
            <div key={label} style={{ marginBottom: 12 }}>
              <div style={{ fontSize: 10, color: "var(--text-muted)", marginBottom: 3 }}>{label}</div>
              <code style={{ display: "block", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 5, padding: "7px 12px", fontFamily: "var(--mono)", fontSize: 12, color: "var(--accent)" }}>{cmd}</code>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
