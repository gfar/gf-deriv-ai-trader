/* eslint-disable react-refresh/only-export-components */
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchMe, getToken, setToken } from "../api/client";

interface AuthState {
  authenticated: boolean;
  email: string | null;
  loading: boolean;
  signIn: (token: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [authenticated, setAuthenticated] = useState(false);
  const [email, setEmail] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) {
      setLoading(false);
      return;
    }
    fetchMe()
      .then((me) => {
        setAuthenticated(true);
        setEmail(me.email);
      })
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  async function signIn(token: string) {
    setToken(token);
    const me = await fetchMe();
    setAuthenticated(true);
    setEmail(me.email);
  }

  function signOut() {
    setToken(null);
    setAuthenticated(false);
    setEmail(null);
  }

  return (
    <AuthContext.Provider value={{ authenticated, email, loading, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
