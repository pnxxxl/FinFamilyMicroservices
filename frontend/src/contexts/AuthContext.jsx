import { createContext, useContext, useMemo, useState } from "react";
import { api, clearAuthTokens, getAccessToken, setAuthTokens } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [accessToken, setAccessToken] = useState(getAccessToken());

  async function login(payload) {
    const response = await api.login(payload);
    setAuthTokens(response.tokens);
    setAccessToken(response.tokens.access);
    return response;
  }

  async function register(payload) {
    const response = await api.register(payload);
    setAuthTokens(response.tokens);
    setAccessToken(response.tokens.access);
    return response;
  }

  function logout() {
    clearAuthTokens();
    setAccessToken("");
  }

  const value = useMemo(
    () => ({
      accessToken,
      isAuthenticated: Boolean(accessToken),
      login,
      register,
      logout,
    }),
    [accessToken]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
