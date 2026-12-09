import { createContext, ReactNode, useCallback, useContext, useEffect, useState } from "react";
import { api } from "./api";
import { Me } from "./types";

interface AuthCtx {
  user: Me | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshMe: () => Promise<void>;
}
const Ctx = createContext<AuthCtx>(null as unknown as AuthCtx);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null);
  const [loading, setLoading] = useState(!!localStorage.getItem("access"));

  const refreshMe = useCallback(async () => {
    const r = await api.get("/auth/me/");
    setUser(r.data);
  }, []);

  useEffect(() => {
    if (!localStorage.getItem("access")) return;
    refreshMe()
      .catch(() => localStorage.clear())
      .finally(() => setLoading(false));
  }, [refreshMe]);

  const login = async (username: string, password: string) => {
    const r = await api.post("/auth/login/", { username, password });
    localStorage.setItem("access", r.data.access);
    localStorage.setItem("refresh", r.data.refresh);
    setUser(r.data.user);
  };
  const logout = () => {
    localStorage.clear();
    setUser(null);
  };
  return <Ctx.Provider value={{ user, loading, login, logout, refreshMe }}>{children}</Ctx.Provider>;
}
