// Where the backend API lives. Set VITE_API_URL in .env to change it.
export const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

// Enables "Continue with Google". Must match GOOGLE_CLIENT_ID on the API.
export const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || "";

// Uploaded pictures come back as "/media/..." paths; external ones as full URLs.
export function mediaUrl(path) {
  if (!path) return null;

  return /^https?:\/\//.test(path) ? path : API_URL + path;
}
