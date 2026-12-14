import { getToken, clearSession } from "./auth.js";

const BASE = window.RDWSA_CONFIG.API_BASE_URL + "/api/v1";

export class ApiError extends Error {
  constructor(message, status = 0, code = "network", details = []) {
    super(message);
    Object.assign(this, { status, code, details });
  }
}

export function query(params = {}) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== "" && v != null) q.set(k, v);
  const s = q.toString();
  return s ? `?${s}` : "";
}

async function send(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = await getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(BASE + path, { method, headers, body: form ?? (body !== undefined ? JSON.stringify(body) : undefined) });
  } catch {
    throw new ApiError("We cannot reach the server. Check your connection and try again. It may take a minute to wake up.");
  }
  if (!response.ok) {
    let error = {};
    try { error = (await response.json()).error || {}; } catch { /* not JSON */ }
    if (response.status === 401 && token) clearSession();
    throw new ApiError(error.message || "The request failed.", response.status, error.code, error.details || []);
  }
  return response;
}

async function json(path, options) {
  const response = await send(path, options);
  return response.status === 204 ? null : response.json();
}

export const api = {
  get: (path, params) => json(path + query(params)),
  post: (path, body = {}) => json(path, { method: "POST", body }),
  put: (path, body) => json(path, { method: "PUT", body }),
  patch: (path, body) => json(path, { method: "PATCH", body }),
  delete: (path) => json(path, { method: "DELETE" }),
  upload(path, file) {
    const form = new FormData();
    form.append("file", file);
    return json(path, { method: "POST", form });
  },
  async download(path, filename) {
    const response = await send(path);
    saveFile(await response.blob(), filename);
  },
};

export function saveFile(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
