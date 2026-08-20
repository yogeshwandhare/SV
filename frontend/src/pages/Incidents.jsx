import React, { useEffect, useState, useCallback } from "react";
import api from "../api";
import IncidentCard from "../components/IncidentCard.jsx";

const TYPES = [
  { value: "", label: "All types" },
  { value: "fight", label: "Fight" },
  { value: "weapon", label: "Weapon" },
  { value: "intrusion", label: "Intrusion" },
  { value: "abandoned_object", label: "Abandoned object" },
];

export default function Incidents() {
  const [cameras, setCameras] = useState([]);
  const [incidents, setIncidents] = useState([]);
  const [cameraFilter, setCameraFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get("/api/incidents", {
        params: { camera_id: cameraFilter || undefined, event_type: typeFilter || undefined, limit: 100 },
      });
      setIncidents(res.data);
    } finally {
      setLoading(false);
    }
  }, [cameraFilter, typeFilter]);

  useEffect(() => {
    api.get("/api/cameras").then((res) => setCameras(res.data));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function markReviewed(incident) {
    await api.patch(`/api/incidents/${incident.incident_id}/review`);
    setIncidents((prev) => prev.map((i) => (i.incident_id === incident.incident_id ? { ...i, reviewed: true } : i)));
    setSelected((prev) => (prev ? { ...prev, reviewed: true } : prev));
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-lg font-semibold">Incidents</h1>
        <div className="flex gap-3">
          <select className="input-field !w-auto" value={cameraFilter} onChange={(e) => setCameraFilter(e.target.value)}>
            <option value="">All cameras</option>
            {cameras.map((c) => (
              <option key={c.camera_id} value={c.camera_id}>{c.name}</option>
            ))}
          </select>
          <select className="input-field !w-auto" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            {TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <div className="hud-label">Loading…</div>
      ) : incidents.length === 0 ? (
        <div className="glass-panel p-10 text-center hud-label">No incidents match these filters</div>
      ) : (
        <div className="space-y-3">
          {incidents.map((inc) => (
            <IncidentCard key={inc.incident_id} incident={inc} onClick={setSelected} />
          ))}
        </div>
      )}

      {selected && (
        <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/70 backdrop-blur-sm p-6" onClick={() => setSelected(null)}>
          <div className="glass-panel w-full max-w-lg overflow-hidden" onClick={(e) => e.stopPropagation()}>
            {selected.snapshot_path && (
              <img src={`/snapshots/${selected.snapshot_path}`} alt="" className="w-full object-cover" />
            )}
            <div className="p-5 space-y-2">
              <div className="flex items-center justify-between">
                <span className={`badge-${selected.event_type}`}>{selected.event_type.replace("_", " ")}</span>
                <span className="hud-label">{(selected.confidence * 100).toFixed(0)}% confidence</span>
              </div>
              <p className="text-ink">{selected.camera_name}</p>
              <p className="hud-label">{new Date(selected.created_at).toLocaleString()}</p>
              {Object.keys(selected.details || {}).length > 0 && (
                <pre className="mt-2 rounded-lg bg-void/60 p-3 font-mono text-xs text-ink-muted overflow-x-auto">
                  {JSON.stringify(selected.details, null, 2)}
                </pre>
              )}
              <div className="flex gap-3 pt-3">
                <button className="btn-ghost flex-1" onClick={() => setSelected(null)}>Close</button>
                {!selected.reviewed && (
                  <button className="btn-primary flex-1" onClick={() => markReviewed(selected)}>Mark reviewed</button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
