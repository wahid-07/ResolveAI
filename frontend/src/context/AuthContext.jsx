import { createContext, useContext, useEffect, useState } from "react";
import {
  authAPI,
  clearStoredToken,
  getStoredToken,
  setOnUnauthorized,
  setStoredToken,
} from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = () => {
    clearStoredToken();
    setUser(null);
  };

  useEffect(() => {
    setOnUnauthorized(() => {
      setUser(null);
    });

    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return;
    }

    authAPI
      .me()
      .then((res) => setUser(res.data))
      .catch(() => {
        clearStoredToken();
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email, password) => {
    const res = await authAPI.login({ email, password });
    setStoredToken(res.data.access_token);
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (name, email, password) => {
    const res = await authAPI.register({ name, email, password });
    return res.data;
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
