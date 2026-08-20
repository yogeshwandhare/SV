import axios from "axios";

// In production (Docker/Caddy) the frontend and API share one origin, so
// relative paths work out of the box. VITE_API_URL lets local `npm run dev`
// point at a backend running elsewhere.
const baseURL = import.meta.env.VITE_API_URL || "";

export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("sv_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("sv_token");
      localStorage.removeItem("sv_user");
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

export function wsBase() {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return import.meta.env.VITE_WS_URL || `${proto}//${window.location.host}`;
}

export default api;
