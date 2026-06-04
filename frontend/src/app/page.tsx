"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Activity, AlertTriangle, Radio, ShoppingBag, Users, Zap } from "lucide-react";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, type Metrics } from "@/lib/api";

const STORE = "STORE_BLR_002";

export default function Dashboard() {
  const [m, setM] = useState<Metrics | null>(null);
  const [funnel, setFunnel] = useState<{ stage: string; count: number }[]>([]);
  const [anomalies, setAnomalies] = useState<Awaited<ReturnType<typeof api.anomalies>>>([]);
  const [feed, setFeed] = useState("OK");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const [metrics, f, a, h] = await Promise.all([
        api.metrics(STORE),
        api.funnel(STORE),
        api.anomalies(STORE),
        api.health(),
      ]);
      setM(metrics);
      setFunnel(f.stages.map((s) => ({ stage: s.stage, count: s.count })));
      setAnomalies(a);
      setFeed(h.stores.find((s) => s.store_id === STORE)?.status ?? "—");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [load]);

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-50 glass border-b border-white/5">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-emerald-accent" />
            <span className="font-semibold">Apex Intelligence</span>
          </div>
          <div className="flex items-center gap-2 text-xs text-zinc-400">
            <Radio className="h-3 w-3" /> {feed}
            <span className="ml-2 h-2 w-2 rounded-full bg-emerald-accent animate-pulse" />
            Live
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-6 space-y-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: "Visitors", val: m?.unique_visitors, icon: Users },
            { label: "Active", val: m?.active_sessions, icon: Activity },
            { label: "Conversion", val: m ? `${Math.round(m.conversion_rate * 100)}%` : "—", icon: ShoppingBag, hi: true },
            { label: "Queue", val: m?.queue_depth, icon: Users },
          ].map(({ label, val, icon: Icon, hi }) => (
            <motion.div key={label} className={`glass rounded-xl p-4 ${hi ? "ring-1 ring-emerald-accent/30" : ""}`} layout>
              <div className="flex justify-between text-xs text-zinc-500 uppercase tracking-wider">
                {label} <Icon className="h-4 w-4" />
              </div>
              <p className="mt-2 font-mono text-2xl font-semibold">
                {loading ? <span className="inline-block h-8 w-12 skeleton rounded" /> : val ?? 0}
              </p>
            </motion.div>
          ))}
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          <div className="glass rounded-xl p-5">
            <h2 className="text-xs uppercase tracking-widest text-zinc-500 mb-4">Funnel</h2>
            {loading ? (
              <div className="h-48 skeleton rounded" />
            ) : (
              <ResponsiveContainer width="100%" height={200}>
                <BarChart data={funnel}>
                  <XAxis dataKey="stage" tick={{ fill: "#71717a", fontSize: 10 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#71717a", fontSize: 10 }} axisLine={false} tickLine={false} />
                  <Tooltip contentStyle={{ background: "#141419", border: "1px solid #333", fontSize: 12 }} />
                  <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
          <div className="glass rounded-xl p-5">
            <h2 className="text-xs uppercase tracking-widest text-zinc-500 mb-4">Anomalies</h2>
            {anomalies.length === 0 ? (
              <p className="text-sm text-zinc-500 py-8 text-center">All systems nominal</p>
            ) : (
              anomalies.map((a, i) => (
                <div key={i} className="mb-2 rounded-lg bg-white/5 p-3 text-sm">
                  <div className="flex gap-2 items-start">
                    <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0" />
                    <div>
                      <p className="font-medium">{a.anomaly_type.replace(/_/g, " ")}</p>
                      <p className="text-zinc-500 text-xs mt-1">{a.explanation}</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
