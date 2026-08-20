import React, { useEffect, useRef, useState, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import { wsBase } from "../api";

// A short timer gives a responsive feed, while the processed-frame acknowledgement
// below prevents slow inference from building up a queue of stale frames.
const SEND_INTERVAL_MS = 100;
const CAPTURE_WIDTH = 640;

export default function CameraCapture() {
  const [params] = useSearchParams();
  const [cameraId, setCameraId] = useState(params.get("id") || "");
  const [streamKey, setStreamKey] = useState(params.get("key") || "");
  const [cameraName, setCameraName] = useState(params.get("name") || "");
  const [status, setStatus] = useState("idle"); // idle | requesting | live | error | stopped
  const [error, setError] = useState("");
  const [framesSent, setFramesSent] = useState(0);
  const [startedAt, setStartedAt] = useState(null);

  const videoRef = useRef(null);
  const canvasRef = useRef(document.createElement("canvas"));
  const streamRef = useRef(null);
  const wsRef = useRef(null);
  const intervalRef = useRef(null);
  const frameInFlightRef = useRef(false);

  const hasCreds = cameraId && streamKey;

  const stop = useCallback(() => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    if (wsRef.current) wsRef.current.close();
    if (streamRef.current) streamRef.current.getTracks().forEach((t) => t.stop());
    wsRef.current = null;
    streamRef.current = null;
    frameInFlightRef.current = false;
    setStatus("stopped");
  }, []);

  useEffect(() => stop, [stop]); // release camera on unmount

  async function start() {
    setError("");
    setStatus("requesting");
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" }, width: { ideal: 960 }, height: { ideal: 540 } },
        audio: false,
      });
      streamRef.current = media;
      videoRef.current.srcObject = media;
      await videoRef.current.play();

      const ws = new WebSocket(`${wsBase()}/ws/ingest/${cameraId}?key=${encodeURIComponent(streamKey)}`);
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;

      ws.onopen = () => {
        setStatus("live");
        setStartedAt(Date.now());
        intervalRef.current = setInterval(sendFrame, SEND_INTERVAL_MS);
      };
      ws.onmessage = (event) => {
        // Avoid a stale-frame queue when inference is slower than capture.
        if (event.data === "processed") frameInFlightRef.current = false;
      };
      ws.onerror = () => setError("Connection to SmartVision server failed.");
      ws.onclose = () => {
        frameInFlightRef.current = false;
        if (status !== "stopped") setStatus("error");
        if (intervalRef.current) clearInterval(intervalRef.current);
      };
    } catch (err) {
      setError(err.message || "Camera access was denied.");
      setStatus("error");
    }
  }

  function sendFrame() {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ws = wsRef.current;
    if (!video || !ws || ws.readyState !== WebSocket.OPEN || frameInFlightRef.current) return;
    if (video.videoWidth === 0) return;

    const width = Math.min(CAPTURE_WIDTH, video.videoWidth);
    const height = Math.round((video.videoHeight / video.videoWidth) * width);
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext("2d");
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    frameInFlightRef.current = true;

    canvas.toBlob(
      (blob) => {
        if (blob && ws.readyState === WebSocket.OPEN) {
          blob.arrayBuffer().then((buf) => {
            if (ws.readyState === WebSocket.OPEN) {
              ws.send(buf);
              setFramesSent((n) => n + 1);
            }
          });
        } else {
          frameInFlightRef.current = false;
        }
      },
      "image/jpeg",
      0.7
    );
  }

  if (!hasCreds) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-void px-6">
        <div className="w-full max-w-sm glass-panel p-6 space-y-4">
          <div className="text-center">
            <h1 className="text-lg font-semibold">Connect this phone</h1>
            <p className="hud-label mt-1">Scan a camera's QR code from the dashboard, or enter its details</p>
          </div>
          <div>
            <label className="hud-label mb-1.5 block">Camera ID</label>
            <input className="input-field" value={cameraId} onChange={(e) => setCameraId(e.target.value)} />
          </div>
          <div>
            <label className="hud-label mb-1.5 block">Stream key</label>
            <input className="input-field" value={streamKey} onChange={(e) => setStreamKey(e.target.value)} />
          </div>
          <button className="btn-primary w-full" disabled={!cameraId || !streamKey} onClick={() => setCameraName(cameraName)}>
            Continue
          </button>
        </div>
      </div>
    );
  }

  const elapsed = startedAt ? Math.floor((Date.now() - startedAt) / 1000) : 0;

  return (
    <div className="relative min-h-screen bg-black overflow-hidden">
      <video
        ref={videoRef}
        playsInline
        muted
        className="absolute inset-0 h-full w-full object-cover"
      />

      {status === "live" && (
        <div className="scan-overlay">
          <div className="scan-line" />
        </div>
      )}

      {/* Top HUD bar */}
      <div className="absolute inset-x-0 top-0 flex items-center justify-between p-4">
        <div className="glass rounded-full px-3 py-1.5 flex items-center gap-2">
          {status === "live" && <span className="live-dot" />}
          <span className="font-mono text-xs uppercase tracking-wide text-ink">
            {status === "live" ? "Streaming" : status === "requesting" ? "Connecting…" : status}
          </span>
        </div>
        <div className="glass rounded-full px-3 py-1.5">
          <span className="font-mono text-xs text-ink-muted">{cameraName || cameraId}</span>
        </div>
      </div>

      {/* Bottom controls */}
      <div className="absolute inset-x-0 bottom-0 p-6 space-y-3">
        {error && (
          <div className="glass-panel px-4 py-3 text-sm text-alert-soft">{error}</div>
        )}

        {status === "live" && (
          <div className="glass-panel px-4 py-3 flex justify-between font-mono text-xs text-ink-muted">
            <span>{elapsed}s live</span>
            <span>{framesSent} frames sent</span>
          </div>
        )}

        {status === "live" ? (
          <button className="btn-primary w-full !bg-alert !text-white" onClick={stop}>
            Stop streaming
          </button>
        ) : (
          <button className="btn-primary w-full" onClick={start} disabled={status === "requesting"}>
            {status === "requesting" ? "Requesting camera…" : "Start streaming"}
          </button>
        )}
        <p className="text-center hud-label">
          Keep this tab open and the screen on while monitoring
        </p>
      </div>
    </div>
  );
}
