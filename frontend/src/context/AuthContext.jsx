import React, { createContext, useContext, useState, useCallback } from "react";
import api from "../api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("sv_token"));
  const [username, setUsername] = useState(() => localStorage.getItem("sv_user"));

  const login = useCallback(async (u, p) => {
    const res = await api.post("/api/auth/login", { username: u, password: p });
    localStorage.setItem("sv_token", res.data.access_token);
    localStorage.setItem("sv_user", res.data.username);
    setToken(res.data.access_token);
    setUsername(res.data.username);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("sv_token");
    localStorage.removeItem("sv_user");
    setToken(null);
    setUsername(null);
  }, []);

  return (
    <AuthContext.Provider value={{ token, username, login, logout, isAuthenticated: !!token }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
