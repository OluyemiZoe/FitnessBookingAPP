import { API_URL } from "../config/env";

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

let accessToken = null;
let unauthorizedHandler = null;

export function setAccessToken(token) {
  accessToken = token;
}

// Called when the server rejects a token we sent (expired / invalid).
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler;
}

// The API answers errors as {"detail": "text"} or, for invalid input,
// {"detail": [{"loc": [...], "msg": "text"}]}. Turn both into one sentence.
function messageFrom(data, fallback) {
  const detail = data && data.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join(". ");
  }

  return fallback;
}

export async function request(
  path,
  { method = "GET", body, params, auth = true } = {}
) {
  const url = new URL(API_URL + path);

  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        url.searchParams.set(key, value);
      }
    });
  }

  const headers = { Accept: "application/json" };

  // A FormData body (file upload) sets its own Content-Type with a boundary.
  const isForm = typeof FormData !== "undefined" && body instanceof FormData;

  if (body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  if (auth && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  let response;

  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body)
    });
  } catch {
    throw new ApiError(
      "Cannot reach the server. Check that the API is running.",
      0
    );
  }

  if (response.status === 204) return null;

  let data = null;

  try {
    data = await response.json();
  } catch {
    // Not JSON: leave data as null.
  }

  if (!response.ok) {
    if (response.status === 401 && auth && accessToken && unauthorizedHandler) {
      unauthorizedHandler();
    }

    throw new ApiError(
      messageFrom(data, `Request failed (${response.status})`),
      response.status
    );
  }

  return data;
}

export const http = {
  get: (path, params) => request(path, { params }),
  post: (path, body, options) => request(path, { method: "POST", body, ...options }),
  upload: (path, formData) => request(path, { method: "POST", body: formData }),
  put: (path, body) => request(path, { method: "PUT", body }),
  patch: (path, body) => request(path, { method: "PATCH", body }),
  delete: (path) => request(path, { method: "DELETE" })
};
