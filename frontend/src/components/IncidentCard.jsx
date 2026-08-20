import React from "react";

const LABELS = {
  fight: "Fight",
  weapon: "Weapon",
  intrusion: "Intrusion",
  abandoned_object: "Abandoned object",
};

export default function IncidentCard({ incident, onClick }) {
  const badgeClass = `badge-${incident.event_type}`;
  const time = new Date(incident.created_at).toLocaleString();

  return (
    <button
      onClick={() => onClick?.(incident)}
      className="glass-panel flex w-full items-center gap-4 p-3 text-left transition hover:border-cyan/40"
    >
      <div className="h-16 w-24 flex-shrink-0 overflow-hidden rounded-lg bg-void/60">
        {incident.snapshot_path && (
          <img
            src={`/snapshots/${incident.snapshot_path}`}
            alt={incident.event_type}
            className="h-full w-full object-cover"
          />
        )}
      </div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className={badgeClass}>{LABELS[incident.event_type] || incident.event_type}</span>
          {!incident.reviewed && <span className="h-1.5 w-1.5 rounded-full bg-cyan" />}
        </div>
        <p className="mt-1 truncate text-sm text-ink">{incident.camera_name}</p>
        <p className="hud-label mt-0.5">{time} · {(incident.confidence * 100).toFixed(0)}% confidence</p>
      </div>
    </button>
  );
}
