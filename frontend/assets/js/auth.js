// Session handling against Supabase Auth's REST API. Passwords go straight to Supabase, never to our server.
const KEY = "rdwsa.session";
let memory = null;
let configPromise = null;

function read() {
  try { return JSON.parse(localStorage.getItem(KEY)) || memory; } catch { return memory; }
}
export function saveSession(data) {
  memory = {
    access_token: data.access_token,
    refresh_token: data.refresh_token,
    expires_at: data.expires_at || Math.floor(Date.now() / 1000) + (data.expires_in || 3600),
  };
  try { localStorage.setItem(KEY, JSON.stringify(memory)); } catch { /* private mode */ }
}
export function clearSession() {
  memory = null;
  try { localStorage.removeItem(KEY); } catch { /* private mode */ }
}
export const hasSession = () => Boolean(read());

function config() {
  configPromise ??= fetch(window.RDWSA_CONFIG.API_BASE_URL + "/api/v1/auth/config")
    .then((r) => { if (!r.ok) throw new Error(); return r.json(); })
    .catch(() => { configPromise = null; throw new Error("We cannot reach the server. Try again in a minute."); });
  return configPromise;
}

async function supabase(path, { method = "POST", body, token } = {}) {
  const c = await config();
  const headers = { apikey: c.supabase_anon_key, "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`${c.supabase_url}/auth/v1/${path}`, { method, headers, body: body && JSON.stringify(body) });
  } catch {
    throw new Error("We cannot reach the sign-in service. Check your connection.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error_description || data.msg || data.message || "Sign-in failed.");
    error.status = response.status;
    throw error;
  }
  return data;
}

let refreshing = null;
export async function getToken() {
  const session = read();
  if (!session) return null;
  if (session.expires_at - 60 > Date.now() / 1000) return session.access_token;
  refreshing ??= supabase("token?grant_type=refresh_token", { body: { refresh_token: session.refresh_token } })
    .then((data) => { saveSession(data); return data.access_token; })
    .catch((e) => { if (e.status >= 400 && e.status < 500) clearSession(); return null; })
    .finally(() => { refreshing = null; });
  return refreshing;
}

export async function login(email, password) {
  const data = await supabase("token?grant_type=password", { body: { email, password } });
  saveSession(data);
  return (data.user?.factors || []).find((f) => f.factor_type === "totp" && f.status === "verified") || null;
}
export async function logout() {
  const token = await getToken();
  if (token) await supabase("logout", { token }).catch(() => {});
  clearSession();
}
export function requestPasswordReset(email) {
  const back = encodeURIComponent(`${location.origin}/login.html`);
  return supabase(`recover?redirect_to=${back}`, { body: { email } });
}
export const updatePassword = (token, password) => supabase("user", { method: "PUT", body: { password }, token });

export async function mfaFactors() {
  return (await supabase("user", { method: "GET", token: await getToken() })).factors || [];
}
export async function mfaEnroll() {
  const token = await getToken();
  // An abandoned, unverified factor would block a new one.
  for (const f of await mfaFactors()) {
    if (f.status !== "verified") await supabase(`factors/${f.id}`, { method: "DELETE", token });
  }
  return supabase("factors", { body: { factor_type: "totp", friendly_name: "RDWSA" }, token });
}
export async function mfaVerify(factorId, code) {
  const token = await getToken();
  const challenge = await supabase(`factors/${factorId}/challenge`, { token });
  saveSession(await supabase(`factors/${factorId}/verify`, { body: { challenge_id: challenge.id, code }, token }));
}
