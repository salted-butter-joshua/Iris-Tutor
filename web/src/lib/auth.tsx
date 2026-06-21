"use client";

import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api, User } from "@/lib/api";

type AuthCtx = {
  user: User | null;
  loading: boolean;
  login: (handle: string, password: string) => Promise<void>;
  register: (handle: string, password: string) => Promise<void>;
  logout: () => void;
};

const AuthContext = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("iris_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => localStorage.removeItem("iris_token"))
      .finally(() => setLoading(false));
  }, []);

  const login = async (handle: string, password: string) => {
    const res = await api.login(handle, password);
    localStorage.setItem("iris_token", res.access_token);
    setUser(res.user);
  };

  const register = async (handle: string, password: string) => {
    const res = await api.register(handle, password);
    localStorage.setItem("iris_token", res.access_token);
    setUser(res.user);
  };

  const logout = () => {
    localStorage.removeItem("iris_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
