const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Metrics = {
  unique_visitors: number;
  active_sessions: number;
  conversion_rate: number;
  queue_depth: number;
  abandonment_rate: number;
  total_transactions: number;
  avg_dwell_by_zone: Record<string, number>;
};

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(String(r.status));
  return r.json();
}

export const api = {
  metrics: (id: string) => get<Metrics>(`/stores/${id}/metrics`),
  funnel: (id: string) => get<{ stages: { stage: string; count: number; drop_off_pct: number | null }[]; total_sessions: number }>(`/stores/${id}/funnel`),
  heatmap: (id: string) => get<{ zones: { zone_id: string; normalized_score: number; visit_frequency: number; avg_dwell_ms: number }[]; data_confidence: boolean }>(`/stores/${id}/heatmap`),
  anomalies: (id: string) => get<{ anomaly_type: string; severity: string; explanation: string; suggested_action: string }[]>(`/stores/${id}/anomalies`),
  health: () => get<{ status: string; stores: { store_id: string; status: string }[] }>("/health"),
};
