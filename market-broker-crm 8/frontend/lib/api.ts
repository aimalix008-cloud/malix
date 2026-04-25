const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`${res.status}: ${err}`);
  }
  return res.json();
}

// ─── OPPORTUNITIES ──────────────────────────────────────────────────────────
export const opportunities = {
  list: (params?: { status?: string; min_score?: number }) => {
    const q = new URLSearchParams();
    if (params?.status)    q.set("status", params.status);
    if (params?.min_score) q.set("min_score", String(params.min_score));
    return req<{ items: Opportunity[] }>(`/opportunities?${q}`);
  },
  get: (id: string) => req<Opportunity>(`/opportunities/${id}`),
  create: (body: Partial<Opportunity> & { raw_text?: string }) =>
    req<{ id: string; score: number; extracted?: any; scoring?: any }>("/opportunities", {
      method: "POST", body: JSON.stringify(body),
    }),
  update: (id: string, body: Partial<Opportunity>) =>
    req(`/opportunities/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
};

// ─── CONTACTS ───────────────────────────────────────────────────────────────
export const contacts = {
  list: (role?: string) => req<{ items: Contact[] }>(`/contacts${role ? `?role=${role}` : ""}`),
  get: (id: string) => req<Contact>(`/contacts/${id}`),
  create: (body: Partial<Contact> & { raw_bio?: string }) =>
    req<{ id: string }>("/contacts", { method: "POST", body: JSON.stringify(body) }),
  delete: (id: string) => req(`/contacts/${id}`, { method: "DELETE" }),
};

// ─── SOURCES ────────────────────────────────────────────────────────────────
export const sources = {
  list: () => req<{ items: Source[] }>("/sources"),
  events: (params?: { source_type?: string; status?: string }) => {
    const q = new URLSearchParams();
    if (params?.source_type) q.set("source_type", params.source_type);
    if (params?.status)      q.set("status", params.status);
    return req<{ items: SourceEvent[] }>(`/sources/events?${q}`);
  },
  ingest: (body: { source_type: string; source_name: string; raw_text: string; source_url?: string }) =>
    req("/sources/ingest", { method: "POST", body: JSON.stringify(body) }),
  ingestFDA: () => req("/sources/ingest/fda", { method: "POST", body: "{}" }),
  ingestEbay: (keywords: string[], baselines: Record<string, number>) =>
    req("/sources/ingest/ebay", { method: "POST", body: JSON.stringify({ keywords, baselines }) }),
};

// ─── ALERTS ─────────────────────────────────────────────────────────────────
export const alerts = {
  list: (status?: string) => req<{ items: Alert[]; total: number }>(`/alerts${status ? `?status=${status}` : ""}`),
  unread: () => req<{ items: Alert[] }>("/alerts/unread"),
  markRead: (id: string) => req(`/alerts/${id}/read`, { method: "PATCH", body: "{}" }),
  markAllRead: () => req("/alerts/read-all", { method: "PATCH", body: "{}" }),
};

// ─── MATCHES ────────────────────────────────────────────────────────────────
export const matches = {
  list: () => req<{ items: Match[] }>("/matches"),
  run: () => req("/matches/run", { method: "POST", body: "{}" }),
  forOpportunity: (id: string) => req<{ items: MatchResult[] }>(`/matches/${id}`),
};

// ─── AI SERVICES ────────────────────────────────────────────────────────────
export const ai = {
  score: (opportunity: object) =>
    req<{ status: string; result: ScoreResult }>("/scoring", {
      method: "POST", body: JSON.stringify({ opportunity }),
    }),
  outreach: (opportunity: object) =>
    req<{ status: string; draft: OutreachDraft }>("/outreach", {
      method: "POST", body: JSON.stringify({ opportunity }),
    }),
  research: (text: string) =>
    req<{ status: string; result: object }>("/research", {
      method: "POST", body: JSON.stringify({ text }),
    }),
};

// ─── HEALTH ─────────────────────────────────────────────────────────────────
export const health = () => req<{ status: string }>("/health");

// ─── TYPES ──────────────────────────────────────────────────────────────────
export interface Opportunity {
  id: string;
  title: string;
  type: string;
  score: number;
  tier?: string;
  urgency: string;
  status: string;
  confidence: number;
  quoted_price?: number | null;
  currency?: string;
  quantity?: number | null;
  score_reason?: string | null;
  needs_review: boolean;
  created_at?: string;
}

export interface Contact {
  id: string;
  full_name?: string | null;
  phone?: string | null;
  email?: string | null;
  company_name?: string | null;
  role?: string | null;
  tags: string[];
  consent_status: string;
  whatsapp_id?: string | null;
  created_at?: string;
}

export interface Source {
  id: string;
  source_type: string;
  source_name: string;
  source_url?: string | null;
  event_count: number;
  created_at?: string;
}

export interface SourceEvent {
  id: string;
  source_type: string;
  source_name: string;
  source_url?: string | null;
  external_id?: string | null;
  status: string;
  raw_text: string;
  ingested_at?: string;
}

export interface Alert {
  id: string;
  alert_type: string;
  title: string;
  body?: string | null;
  severity: string;
  status: string;
  opportunity_id?: string | null;
  created_at?: string;
}

export interface Match {
  id: string;
  opportunity_id: string;
  counterpart_opportunity_id: string;
  match_strength: number;
  match_reason?: string;
  status: string;
  created_at?: string;
}

export interface MatchResult {
  match_id: string;
  match_strength: number;
  match_reason: string;
  counterpart: Partial<Opportunity>;
}

export interface ScoreResult {
  overall_score: number;
  subscores: Record<string, number>;
  reason: string;
  risks: string[];
  recommended_action: string;
}

export interface OutreachDraft {
  channel: string;
  subject?: string | null;
  message: string;
  tone: string;
  cta: string;
  questions: string[];
  approval_required: boolean;
}
