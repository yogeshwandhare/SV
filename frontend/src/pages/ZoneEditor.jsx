import React, { useEffect, useRef, useState, useCallback } from "react";
import api, { wsBase } from "../api";
import { useAuth } from "../context/AuthContext.jsx";

export default function ZoneEditor() {
  const { token } = useAuth();
  const [cameras, setCameras] = useState([]);
  const [cameraId, setCameraId] = useState("");
  const [zoneName, setZoneName] = useState("");
  const [zones, setZones] = useState([]);
  const [frame, setFrame] = useState(null); // base64 jpeg
  const [points, setPoints] = useState([]); // normalized [0-1] points being drawn
  const imgRef = useRef(null);
  const wsRef = useRef(null);

  useEffect(() => {
    api.get("/api/cameras").then((res) => {
      setCameras(res.data);
      if (res.data.length && !cameraId) setCameraId(res.data[0].camera_id);
    });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const loadZones = useCallback(async () => {
    if (!cameraId) return;
    const res = await api.get("/api/zones", { params: { camera_id: cameraId } });
    setZones(res.data);
  }, [cameraId]);

  useEffect(() => {
    loadZones();
    setPoints([]);
    setFrame(null);
  }, [cameraId, loadZones]);

  useEffect(() => {
    if (!token) return;
    const ws = new WebSocket(`${wsBase()}/ws/dashboard?token=${encodeURIComponent(token)}`);
    wsRef.current = ws;
    ws.onmessage = (evt) => {
      const msg = JSON.parse(evt.data);
      if (msg.type === "frame" && msg.camera_id === cameraId) {
        setFrame(msg.image);
      }
    };
    return () => ws.close();
  }, [token, cameraId]);

  function handleImageClick(e) {
    const rect = imgRef.current.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;
    setPoints((prev) => [...prev, [Number(x.toFixed(4)), Number(y.toFixed(4))]]);
  }

  async function saveZone() {
    if (points.length < 3 || !zoneName) return;
    await api.post("/api/zones", { camera_id: cameraId, name: zoneName, points });
    setPoints([]);
    setZoneName("");
    loadZones();
  }

  async function deleteZone(zoneId) {
    await api.delete(`/api/zones/${zoneId}`);
    loadZones();
  }

  const polygonPoints = points.map(([x, y]) => `${x * 100},${y * 100}`).join(" ");

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-lg font-semibold">Restricted zones</h1>
        <select className="input-field !w-auto" value={cameraId} onChange={(e) => setCameraId(e.target.value)}>
          {cameras.map((c) => (
            <option key={c.camera_id} value={c.camera_id}>{c.name}</option>
          ))}
        </select>
      </div>

      <div className="grid gap-6 lg:grid-cols-[2fr_1fr]">
        <div className="glass-panel overflow-hidden">
          {frame ? (
            <div className="relative">
              <img
                ref={imgRef}
                src={`data:image/jpeg;base64,${frame}`}
                alt="camera feed"
                className="w-full cursor-crosshair select-none"
                onClick={handleImageClick}
              />
              <svg viewBox="0 0 100 100" preserveAspectRatio="none" className="pointer-events-none absolute inset-0 h-full w-full">
                {points.length > 0 && (
                  <polygon points={polygonPoints} fill="rgba(245,158,11,0.25)" stroke="#F59E0B" strokeWidth="0.4" vectorEffect="non-scaling-stroke" />
                )}
                {zones.map((z) => (
                  <polygon
                    key={z.zone_id}
                    points={z.points.map(([x, y]) => `${x * 100},${y * 100}`).join(" ")}
                    fill="rgba(20,184,166,0.15)"
                    stroke="#14B8A6"
                    strokeWidth="0.4"
                    vectorEffect="non-scaling-stroke"
                  />
                ))}
              </svg>
            </div>
          ) : (
            <div className="flex aspect-video items-center justify-center">
              <p className="hud-label">Waiting for a live frame from this camera — start streaming from the phone first</p>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="glass-panel p-4 space-y-3">
            <p className="hud-label">Draw a new zone</p>
            <p className="text-xs text-ink-muted">Click points on the feed to trace a restricted area, then name and save it.</p>
            <input
              className="input-field"
              placeholder="Zone name, e.g. Platform edge"
              value={zoneName}
              onChange={(e) => setZoneName(e.target.value)}
            />
            <div className="flex gap-2">
              <button className="btn-ghost flex-1" onClick={() => setPoints([])} disabled={!points.length}>Clear</button>
              <button className="btn-primary flex-1" onClick={saveZone} disabled={points.length < 3 || !zoneName}>
                Save zone
              </button>
            </div>
            <p className="hud-label">{points.length} point{points.length === 1 ? "" : "s"} placed (min. 3)</p>
          </div>

          <div className="glass-panel p-4 space-y-2">
            <p className="hud-label">Existing zones</p>
            {zones.length === 0 && <p className="text-sm text-ink-muted">None yet</p>}
            {zones.map((z) => (
              <div key={z.zone_id} className="flex items-center justify-between rounded-lg bg-void/50 px-3 py-2">
                <span className="text-sm text-ink">{z.name}</span>
                <button className="text-xs text-alert-soft hover:underline" onClick={() => deleteZone(z.zone_id)}>Remove</button>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
