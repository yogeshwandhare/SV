import React, { useEffect, useRef, useState, useCallback } from "react";
import { QRCodeSVG } from "qrcode.react";
import api, { wsBase } from "../api";
import { useAuth } from "../context/AuthContext.jsx";
import CameraTile from "../components/CameraTile.jsx";
import IncidentCard from "../components/IncidentCard.jsx";

function StatCard({ label, value }) {
  return (
    <div className="glass-panel p-4">
      <p className="hud-label">{label}</p>
      <p className="mt-1 font-mono text-2xl text-ink">{value}</p>
    </div>
  );
}

function AddCameraModal({ onClose, onCreated }) {
  const [name, setName] = useState("");
  const [location, setLocation] = useState("");
  const [created, setCreated] = useState(null);
  const [saving, setSaving] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.post("/api/cameras", { name, location });
      setCreated(res.data);
      onCreated();
    } finally {
      setSaving(false);
    }
  }

  const publicOrigin = (import.meta.env.VITE_PUBLIC_URL || window.location.origin).replace(/\/$/, "");
  const streamUrl = created
    ? `${publicOrigin}/camera?id=${created.camera_id}&key=${created.stream_key}&name=${encodeURIComponent(created.name)}`
    : "";

  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 backdrop-blur-sm p-6">
      <div className="glass-panel w-full max-w-md p-6">
        {!created ? (
          <form onSubmit={submit} className="space-y-4">
            <h2 className="text-lg font-semibold">Add a camera</h2>
            <div>
              <label className="hud-label mb-1.5 block">Name</label>
              <input className="input-field" value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div>
              <label className="hud-label mb-1.5 block">Location (optional)</label>
              <input className="input-field" value={location} onChange={(e) => setLocation(e.target.value)} />
            </div>
            <div className="flex gap-3 pt-2">
              <button type="button" className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
              <button type="submit" className="btn-primary flex-1" disabled={saving}>
                {saving ? "Creating…" : "Create camera"}
              </button>
            </div>
          </form>
        ) : (
          <div className="space-y-4 text-center">
            <h2 className="text-lg font-semibold">Scan to connect a phone</h2>
            <p className="hud-label">
              Open this on the phone that will act as "{created.name}". It works over its own browser tab — no app install.
            </p>
            <div className="mx-auto w-fit rounded-xl bg-white p-4">
              <QRCodeSVG value={streamUrl} size={200} />
            </div>
            <p className="break-all font-mono text-xs text-ink-muted">{streamUrl}</p>
            <button className="btn-primary w-full" onClick={onClose}>Done</button>
          </div>
        )}
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { token } = useAuth();
  const [cameras, setCameras] = useState([]);
  const [live, setLive] = useState({}); // camera_id -> {image, detections}
  const [recentIncidents, setRecentIncidents] = useState([]);
  const [stats, setStats] = useState(null);
  const [showAdd, setShowAdd] = useState(false);
  const wsRef = useRef(null);

  const loadCameras = useCallback(async () => {
    const res = await api.get("/api/cameras");
    setCameras(res.data);
  }, []);

  const loadStats = useCallback(async () => {
    const res = await api.get("/api/stats");
    setStats(res.data);
  }, []);

  const loadIncidents = useCallback(async () => {
    const res = await api.get("/api/incidents", { params: { limit: 5 } });
    setRecentIncidents(res.data);
  }, []);

  useEffect(() => {
    loadCameras();
    loadStats();
    loadIncidents();
  }, [loadCameras, loadStats, loadIncidents]);

  useEffect(() => {
    if (!token) return;
    const ws = new WebSocket(`${wsBase()}/ws/dashboard?token=${encodeURIComponent(token)}`);
    wsRef.current = ws;

    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.type === "frame") {
        setLive((prev) => ({ ...prev, [msg.camera_id]: { image: msg.image, detections: msg.detections } }));
      } else if (msg.type === "camera_status") {
        setCameras((prev) =>
          prev.map((c) => (c.camera_id === msg.camera_id ? { ...c, is_online: msg.is_online } : c))
        );
      } else if (msg.type === "incident") {
        setRecentIncidents((prev) => [msg.incident, ...prev].slice(0, 5));
        loadStats();
      }
    };

    return () => ws.close();
  }, [token, loadStats]);

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <StatCard label="Cameras online" value={`${stats?.online_cameras ?? "–"} / ${stats?.total_cameras ?? "–"}`} />
        <StatCard label="Incidents (24h)" value={stats?.incidents_today ?? "–"} />
        <StatCard label="Fights logged" value={stats?.incidents_by_type?.fight ?? 0} />
        <StatCard label="Intrusions logged" value={stats?.incidents_by_type?.intrusion ?? 0} />
      </div>

      <section>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold">Live grid</h2>
          <button className="btn-primary" onClick={() => setShowAdd(true)}>+ Add camera</button>
        </div>

        {cameras.length === 0 ? (
          <div className="glass-panel p-10 text-center">
            <p className="text-ink">No cameras yet</p>
            <p className="hud-label mt-1">Add a camera and scan its QR code with a phone to start monitoring</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {cameras.map((cam) => (
              <CameraTile key={cam.camera_id} camera={cam} live={live[cam.camera_id]} />
            ))}
          </div>
        )}
      </section>

      <section>
        <h2 className="mb-4 text-lg font-semibold">Recent incidents</h2>
        {recentIncidents.length === 0 ? (
          <div className="glass-panel p-6 text-center hud-label">Nothing flagged yet</div>
        ) : (
          <div className="space-y-3">
            {recentIncidents.map((inc) => (
              <IncidentCard key={inc.incident_id} incident={inc} />
            ))}
          </div>
        )}
      </section>

      {showAdd && (
        <AddCameraModal
          onClose={() => setShowAdd(false)}
          onCreated={loadCameras}
        />
      )}
    </div>
  );
}
