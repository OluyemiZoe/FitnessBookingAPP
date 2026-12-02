import { http } from "../api/httpClient";

export const authService = {
  login: (email, password) =>
    http.post("/login", { email, password }, { auth: false }),

  register: (name, email, password) =>
    http.post("/register", { name, email, password }, { auth: false }),

  loginWithGoogle: (credential) =>
    http.post("/auth/google", { credential }, { auth: false }),

  forgotPassword: (email) =>
    http.post("/auth/forgot-password", { email }, { auth: false }),

  resetPassword: (email, code, newPassword) =>
    http.post(
      "/auth/reset-password",
      { email, code, new_password: newPassword },
      { auth: false }
    ),

  fetchCurrentUser: () => http.get("/users/me")
};
