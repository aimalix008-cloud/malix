"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/dashboard",     icon: "⚡", label: "Dashboard" },
  { href: "/opportunities", icon: "📈", label: "Opportunities" },
  { href: "/contacts",      icon: "👤", label: "Contacts" },
  { href: "/sources",       icon: "🌐", label: "Sources" },
  { href: "/alerts",        icon: "🔔", label: "Alerts" },
  { href: "/settings",      icon: "⚙", label: "Settings" },
];

export default function Sidebar() {
  const path = usePathname();
  return (
    <aside style={{
      width: 220,
      background: "var(--surface)",
      borderRight: "1px solid var(--border)",
      display: "flex",
      flexDirection: "column",
      flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{ padding: "16px 14px 12px", borderBottom: "1px solid var(--border)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
          <div style={{
            width: 28, height: 28, background: "var(--accent)", borderRadius: 6,
            display: "grid", placeItems: "center", fontSize: 14, flexShrink: 0,
          }}>⚡</div>
          <div>
            <div style={{ fontSize: 12, fontWeight: 700, letterSpacing: 0.5 }}>Market Broker</div>
            <div style={{ fontSize: 9, color: "var(--text-muted)", letterSpacing: 1 }}>AI CRM</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav style={{ padding: "10px 8px", flex: 1 }}>
        {NAV.map(({ href, icon, label }) => {
          const active = path === href || path.startsWith(href + "/");
          return (
            <Link key={href} href={href} style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
              padding: "8px 10px",
              borderRadius: 6,
              marginBottom: 2,
              background: active ? "var(--accent-dim)" : "transparent",
              color: active ? "var(--accent)" : "var(--text-sub)",
              fontSize: 13,
              fontWeight: active ? 600 : 400,
              borderLeft: `2px solid ${active ? "var(--accent)" : "transparent"}`,
              transition: "all 0.12s",
            }}>
              <span style={{ fontSize: 14 }}>{icon}</span>
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div style={{ padding: "10px 14px", borderTop: "1px solid var(--border)", fontSize: 9, color: "var(--text-muted)", letterSpacing: 0.5 }}>
        <div>v2.0 · FastAPI + Next.js</div>
        <div style={{ marginTop: 2 }}>AI: Claude Sonnet</div>
      </div>
    </aside>
  );
}
