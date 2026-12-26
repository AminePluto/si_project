const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
export const AUTH_PREFIX = "/api/v1/auth";

const TOKEN_KEY = "lsl_tokens";
const SESSION_KEY = "lsl_session_user";
let refreshPromise = null;

export function readTokens() {
  try {
    return JSON.parse(localStorage.getItem(TOKEN_KEY) || "null") || { access: "", refresh: "" };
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
  localStorage.setItem(TOKEN_KEY, JSON.stringify(next));
  return next;
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(SESSION_KEY);
}

export function readSessionUser() {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
  } catch {
    return null;
  }
}

export function writeSessionUser(user) {
  if (user) localStorage.setItem(SESSION_KEY, JSON.stringify(user));
  else localStorage.removeItem(SESSION_KEY);
}

function endpoint(path) {
  const clean = path.startsWith("/") ? path : `/${path}`;
  return `${API_BASE_URL}${AUTH_PREFIX}${clean}`;
}

async function parseResponse(response) {
  if (response.status === 204) return null;
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

function errorMessage(payload, status) {
  if (typeof payload === "string" && payload.trim()) return `${payload} (HTTP ${status})`;
  if (payload?.detail) return `${payload.detail} (HTTP ${status})`;
  if (payload && typeof payload === "object") {
    const messages = [];
    Object.entries(payload).forEach(([key, value]) => {
      const normalized = Array.isArray(value)
        ? value.map((item) => typeof item === "string" ? item : JSON.stringify(item)).join(" ")
        : typeof value === "string" ? value : JSON.stringify(value);
      messages.push(`${key.replaceAll("_", " ")}: ${normalized}`);
    });
    if (messages.length) return `${messages.join(" · ")} (HTTP ${status})`;
  }
  return `The request could not be completed (HTTP ${status}).`;
}

async function send(path, options, accessToken) {
  const { method = "GET", data, headers = {} } = options;
  const requestHeaders = { ...headers };
  let body;
  if (data instanceof FormData) {
    body = data;
  } else if (data !== undefined) {
    requestHeaders["Content-Type"] = "application/json";
    body = JSON.stringify(data);
  }
  if (accessToken) requestHeaders.Authorization = `Bearer ${accessToken}`;

  let response;
  try {
    response = await fetch(endpoint(path), { method, headers: requestHeaders, body });
  } catch {
    throw new Error(`Cannot connect to ${API_BASE_URL}. Check that Django is running and CORS allows this frontend.`);
  }
  const payload = await parseResponse(response);
  return { response, payload };
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    const tokens = readTokens();
    if (!tokens.refresh) throw new Error("Your session has expired. Please sign in again.");
    const { response, payload } = await send("/token/refresh/", {
      method: "POST",
      data: { refresh: tokens.refresh },
    }, "");
    if (!response.ok || !payload?.access) {
      clearTokens();
      throw new Error("Your session has expired. Please sign in again.");
    }
    return writeTokens(payload);
  })();
  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

export async function apiRequest(path, options = {}) {
  const { auth = true } = options;
  let tokens = readTokens();
  let { response, payload } = await send(path, options, auth ? tokens.access : "");

  if (response.status === 401 && auth && tokens.refresh && !path.includes("/token/refresh/")) {
    tokens = await refreshAccessToken();
    ({ response, payload } = await send(path, options, tokens.access));
  }

  if (!response.ok) throw new Error(errorMessage(payload, response.status));
  return payload;
}

export async function downloadFile(path, fallbackName = "document") {
  let tokens = readTokens();
  let response;
  try {
    response = await fetch(endpoint(path), {
      headers: tokens.access ? { Authorization: `Bearer ${tokens.access}` } : {},
    });
  } catch {
    throw new Error(`Cannot connect to ${API_BASE_URL}. Check that Django is running and CORS allows this frontend.`);
  }

  if (response.status === 401 && tokens.refresh) {
    tokens = await refreshAccessToken();
    response = await fetch(endpoint(path), {
      headers: tokens.access ? { Authorization: `Bearer ${tokens.access}` } : {},
    });
  }

  if (!response.ok) {
    const payload = await parseResponse(response);
    throw new Error(errorMessage(payload, response.status));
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
