import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api, { getErrorMessage } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [authError, setAuthError] = useState("");

  const clearSession = useCallback(() => {
    sessionStorage.removeItem("foodloop_token");
    setUser(null);
  }, []);

  useEffect(() => {
    const token = sessionStorage.getItem("foodloop_token");
    if (!token) {
      setLoading(false);
      return;
    }
    api.get("/auth/me")
      .then(({ data }) => setUser(data))
      .catch((error) => {
        if (error.response?.status === 401 || error.response?.status === 403) clearSession();
        else setAuthError(getErrorMessage(error));
      })
      .finally(() => setLoading(false));
  }, [clearSession]);

  const establishSession = useCallback((data) => {
    sessionStorage.setItem("foodloop_token", data.access_token);
    setAuthError("");
    setUser(data.user);
  }, []);

  const logout = useCallback(() => clearSession(), [clearSession]);

  const value = useMemo(() => ({ user, loading, authError, establishSession, logout, setUser }), [user, loading, authError, establishSession, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
