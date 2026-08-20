import React, { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  Cell,
} from "recharts";
import api from "../api";

const TYPE_LABELS = {
  fight: "Fight",
  weapon: "Weapon",
  intrusion: "Intrusion",
  abandoned_object: "Abandoned object",
};

const TYPE_COLORS = {
  fight: "#EF4444",
  weapon: "#DC2626",
  intrusion: "#F59E0B",
  abandoned_object: "#14B8A6",
};

export default function Analytics() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    api.get("/api/stats").then((res) => setStats(res.data));
  }, []);

  if (!stats) return <p className="hud-label">Loading…</p>;

  const byType = Object.entries(stats.incidents_by_type || {}).map(([type, count]) => ({
    type: TYPE_LABELS[type] || type,
    count,
    color: TYPE_COLORS[type] || "#22D3EE",
  }));

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold">Analytics</h1>

      <div className="glass-panel p-5">
        <p className="hud-label mb-4">Incidents — last 7 days</p>
        <ResponsiveContainer width="100%" height={240}>
          <AreaChart data={stats.timeline_7d}>
            <defs>
              <linearGradient id="fillCyan" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#22D3EE" stopOpacity={0.35} />
                <stop offset="100%" stopColor="#22D3EE" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1B2A3A" vertical={false} />
            <XAxis dataKey="date" stroke="#7E93A7" fontSize={11} tickLine={false} />
            <YAxis stroke="#7E93A7" fontSize={11} tickLine={false} allowDecimals={false} />
            <Tooltip
              contentStyle={{ background: "#0D1420", border: "1px solid #1B2A3A", borderRadius: 8, fontSize: 12 }}
              labelStyle={{ color: "#E6EEF5" }}
            />
            <Area type="monotone" dataKey="count" stroke="#22D3EE" fill="url(#fillCyan)" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="glass-panel p-5">
        <p className="hud-label mb-4">Incidents by type — all time</p>
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={byType}>
            <CartesianGrid stroke="#1B2A3A" vertical={false} />
            <XAxis dataKey="type" stroke="#7E93A7" fontSize={11} tickLine={false} />
            <YAxis stroke="#7E93A7" fontSize={11} tickLine={false} allowDecimals={false} />
            <Tooltip
              contentStyle={{ background: "#0D1420", border: "1px solid #1B2A3A", borderRadius: 8, fontSize: 12 }}
              labelStyle={{ color: "#E6EEF5" }}
            />
            <Bar dataKey="count" radius={[6, 6, 0, 0]}>
              {byType.map((entry, i) => (
                <Cell key={i} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
