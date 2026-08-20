import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

const links = [
  { to: "/", label: "Live grid", exact: true },
  { to: "/incidents", label: "Incidents" },
  { to: "/zones", label: "Zones" },
  { to: "/analytics", label: "Analytics" },
];

export default function Navbar() {
  const { username, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <header className="sticky top-0 z-30 border-b border-edge bg-void/80 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan/15 border border-cyan/40">
            <span className="font-mono text-sm text-cyan">SV</span>
          </div>
          <div>
            <p className="font-display text-sm font-semibold leading-none">SmartVision</p>
            <p className="hud-label leading-none mt-1">Multi-camera activity watch</p>
          </div>
        </div>

        <nav className="hidden md:flex items-center gap-1">
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.exact}
              className={({ isActive }) =>
                `rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                  isActive ? "bg-cyan/10 text-cyan" : "text-ink-muted hover:text-ink"
                }`
              }
            >
              {l.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <span className="hud-label hidden sm:inline">{username}</span>
          <button
            className="btn-ghost !px-3 !py-2 text-xs"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Log out
          </button>
        </div>
      </div>
      <nav className="flex md:hidden gap-1 px-4 pb-3 overflow-x-auto">
        {links.map((l) => (
          <NavLink
            key={l.to}
            to={l.to}
            end={l.exact}
            className={({ isActive }) =>
              `whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium ${
                isActive ? "bg-cyan/10 text-cyan" : "text-ink-muted"
              }`
            }
          >
            {l.label}
          </NavLink>
        ))}
      </nav>
    </header>
  );
}
