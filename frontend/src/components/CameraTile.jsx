import React, { useState, useRef } from "react";

const CLASS_COLORS = {
  person: "#22D3EE",
  knife: "#EF4444",
  backpack: "#14B8A6",
  suitcase: "#14B8A6",
  handbag: "#14B8A6",
};

export default function CameraTile({ camera, live, onOpen }) {
  const [dims, setDims] = useState({ w: 16, h: 9 });
  const imgRef = useRef(null);
  const isOnline = camera.is_online;
  const image = live?.image;
  const detections = live?.detections || [];

  return (
    <button
      onClick={() => onOpen?.(camera)}
      className="glass-panel relative aspect-video w-full overflow-hidden text-left transition hover:border-cyan/40"
    >
      {image ? (
        <img
          ref={imgRef}
          src={`data:image/jpeg;base64,${image}`}
          alt={camera.name}
          className="absolute inset-0 h-full w-full object-cover"
          onLoad={(e) => setDims({ w: e.target.naturalWidth || 16, h: e.target.naturalHeight || 9 })}
        />
      ) : (
        <div className="absolute inset-0 flex items-center justify-center bg-void/60">
          <span className="hud-label">{isOnline ? "Waiting for frames…" : "No signal"}</span>
        </div>
      )}

      {image && (
        <svg viewBox={`0 0 ${dims.w} ${dims.h}`} className="absolute inset-0 h-full w-full">
          {detections.map((d, i) => {
            const [x1, y1, x2, y2] = d.bbox;
            const color = CLASS_COLORS[d.class] || "#F59E0B";
            const bw = (x2 - x1) * 0.18;
            const bh = (y2 - y1) * 0.18;
            return (
              <g key={i} stroke={color} strokeWidth={Math.max(dims.w, dims.h) * 0.003} fill="none">
                <path d={`M${x1},${y1 + bh} L${x1},${y1} L${x1 + bw},${y1}`} />
                <path d={`M${x2 - bw},${y1} L${x2},${y1} L${x2},${y1 + bh}`} />
                <path d={`M${x1},${y2 - bh} L${x1},${y2} L${x1 + bw},${y2}`} />
                <path d={`M${x2 - bw},${y2} L${x2},${y2} L${x2},${y2 - bh}`} />
              </g>
            );
          })}
        </svg>
      )}

      {isOnline && (
        <div className="scan-overlay">
          <div className="scan-line opacity-60" />
        </div>
      )}

      <div className="absolute inset-x-0 top-0 flex items-center justify-between p-3">
        <div className="glass rounded-full px-2.5 py-1 flex items-center gap-1.5">
          {isOnline && <span className="live-dot" />}
          <span className="font-mono text-[11px] text-ink">{isOnline ? "LIVE" : "OFFLINE"}</span>
        </div>
      </div>

      <div className="absolute inset-x-0 bottom-0 p-3">
        <p className="text-sm font-medium text-ink">{camera.name}</p>
        {camera.location && <p className="hud-label">{camera.location}</p>}
      </div>
    </button>
  );
}
