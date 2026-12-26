const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");

export const AUTH_PREFIX = "/api/v1/auth";

export function readTokens() {
  try {
    return JSON.parse(localStorage.getItem("lsl_tokens") || "null") || {
      access: "",
      refresh: "",
    };
  } catch {
    return { access: "", refresh: "" };
  }
}

export function writeTokens(tokens) {
  const current = readTokens();
  const next = {
    access: tokens?.access || current.access || "",
    refresh: tokens?.refresh || current.refresh || "",
  };
  localStorage.setItem("lsl_tokens", JSON.stringify(next));
  return next;
}

export function clearTokens() {
  localStorage.removeItem("lsl_tokens");
}

function formatError(payload, status) {
  if (typeof payload === "string" && payload.trim()) return payload;
  if (payload?.detail) return `${payload.detail} (HTTP ${status})`;
  if (payload && typeof payload === "object") {
    const parts = Object.entries(payload).map(([key, value]) => {
      const message = Array.isArray(value) ? value.join(" ") : typeof value === "string" ? value : JSON.stringify(value);
      return `${key}: ${message}`;
    });
    if (parts.length) return `${parts.join(" | ")} (HTTP ${status})`;
  }
  return `Request failed (HTTP ${status})`;
}

export async function apiRequest(path, options = {}) {
  const {
    method = "GET",
    data,
    accessToken,
    auth = true,
    headers = {},
  } = options;

  const requestHeaders = { ...headers };
  let body;

  if (data instanceof FormData) {
    body = data;
  } else if (data !== undefined) {
    requestHeaders["Content-Type"] = "application/json";
    body = JSON.stringify(data);
  }

  if (auth && accessToken) {
    requestHeaders.Authorization = `Bearer ${accessToken}`;
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: requestHeaders,
      body,
    });
  } catch {
    throw new Error(`Cannot reach ${API_BASE_URL}. Check that Django is running and CORS is configured.`);
  }

  const text = await response.text();
  let payload = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = text;
    }
  }

  if (!response.ok) {
    throw new Error(formatError(payload, response.status));
  }

  return payload;
}

export async function downloadFile(path, accessToken, fallbackName = "download") {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    });
  } catch {
    throw new Error(`Cannot reach ${API_BASE_URL}. Check that Django is running and CORS is configured.`);
  }

  if (!response.ok) {
    const text = await response.text();
    let payload = text;
    try { payload = JSON.parse(text); } catch { /* response is not JSON */ }
    throw new Error(formatError(payload, response.status));
  }

  const blob = await response.blob();
  const contentDisposition = response.headers.get("content-disposition") || "";
  const match = contentDisposition.match(/filename\*?=(?:UTF-8''|\")?([^\";]+)/i);
  const filename = match ? decodeURIComponent(match[1].replace(/\"/g, "")) : fallbackName;
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
