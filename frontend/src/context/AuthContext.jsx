import { createContext, useCallback, useEffect, useMemo, useState } from "react";

import { setAccessToken, setUnauthorizedHandler } from "../api/httpClient";
import { authService } from "../services/authService";

export const AuthContext = createContext(null);

const TOKEN_KEY = "fitness.access_token";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setAccessToken(null);
    setUser(null);
  }, []);

  // If the API says our token is no longer valid, drop the session.
  useEffect(() => {
    setUnauthorizedHandler(clearSession);
  }, [clearSession]);

  // On first load, restore the session from a saved token.
  useEffect(() => {
    const token = localStorage.getItem(TOKEN_KEY);

    if (!token) {
      setLoading(false);
      return undefined;
    }

    setAccessToken(token);

    let cancelled = false;

    authService
      .fetchCurrentUser()
      .then((currentUser) => {
        if (!cancelled) setUser(currentUser);
      })
      .catch(() => {
        if (!cancelled) clearSession();
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [clearSession]);

  // Save the token from a successful login (password or Google).
  const startSession = useCallback((data) => {
    localStorage.setItem(TOKEN_KEY, data.access_token);
    setAccessToken(data.access_token);
    setUser(data.user);

    return data.user;
  }, []);

  const login = useCallback(
    async (email, password) => startSession(await authService.login(email, password)),
    [startSession]
  );

  const loginWithGoogle = useCallback(
    async (credential) => startSession(await authService.loginWithGoogle(credential)),
    [startSession]
  );

  const register = useCallback(
    async (name, email, password) => {
      await authService.register(name, email, password);

      return login(email, password);
    },
    [login]
  );

  const value = useMemo(
    () => ({ user, loading, login, loginWithGoogle, register, logout: clearSession, setUser }),
    [user, loading, login, loginWithGoogle, register, clearSession]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
