import { api } from "../api.js";
import { clearSession, hasSession, login, mfaVerify, requestPasswordReset, updatePassword } from "../auth.js";
import { button, el, field } from "../common.js";
import { onSubmit } from "../validation.js";

const box = document.getElementById("content");
const params = new URLSearchParams(location.search);
const hash = new URLSearchParams(location.hash.slice(1));

async function enter() {
  const me = await api.get("/auth/me");
  const next = params.get("next");
  // Only same-site paths, so a crafted link cannot send people elsewhere.
  const safe = next && /^\/(?![/\\])/.test(next) ? next : null;
  location.replace(safe || (me.is_admin ? "/admin/dashboard.html" : "/member/dashboard.html"));
}

function screen(heading, intro, form, ...after) {
  box.replaceChildren(el("h1", {}, heading), intro && el("p", { class: "muted" }, intro), form, ...after);
}

function signIn(notice) {
  const form = el("form", {},
    field(["email", "Email address", "email", { required: true, autocomplete: "username" }]),
    field(["password", "Password", "password", { required: true, autocomplete: "current-password" }]),
    button("Sign in", null, { type: "submit" }));
  onSubmit(form, async (data) => {
    const factor = await login(data.email, data.password);
    if (factor) return twoStep(factor);
    try { await enter(); } catch (error) { clearSession(); throw error; }
  });
  screen("Sign in", "For RDWSA members and administrators.", form,
    el("p", {}, button("I forgot my password", forgot, { kind: "secondary", small: true })),
    el("p", { class: "small" }, "New here? Accounts are by invitation. ", el("a", { href: "/register.html" }, "Use your invitation")));
  if (notice) form.before(el("div", { class: "alert ok" }, notice));
}

function twoStep(factor) {
  const form = el("form", {}, field(["code", "6-digit code", "text", { required: true, autocomplete: "one-time-code", max: 6 }]),
    button("Verify", null, { type: "submit" }));
  onSubmit(form, async (data) => { await mfaVerify(factor.id, data.code); await enter(); });
  screen("Two-step verification", "Enter the code from your authenticator app.", form);
}

function forgot() {
  const form = el("form", {}, field(["email", "Email address", "email", { required: true }]),
    button("Send reset link", null, { type: "submit" }));
  onSubmit(form, async (data) => {
    await requestPasswordReset(data.email);
    screen("Check your email", "If an account exists for that address, a link to set a new password is on its way.",
      button("Back to sign in", () => signIn(), { kind: "secondary" }));
  });
  screen("Reset your password", "We will email you a link.", form, el("p", {}, button("Back to sign in", () => signIn(), { kind: "secondary", small: true })));
}

function newPassword(token) {
  const form = el("form", {}, field(["password", "New password", "password", { required: true, minlength: 10, autocomplete: "new-password", hint: "At least 10 characters." }]),
    button("Save password", null, { type: "submit" }));
  onSubmit(form, async (data) => {
    await updatePassword(token, data.password);
    history.replaceState(null, "", "/login.html");
    signIn("Your password was changed. Sign in with the new one.");
  });
  screen("Choose a new password", null, form);
}

if (hash.get("type") === "recovery" && hash.get("access_token")) {
  newPassword(hash.get("access_token"));
  history.replaceState(null, "", "/login.html");
} else {
  if (location.hash) history.replaceState(null, "", location.pathname + location.search);
  if (hasSession() && !params.has("verified")) enter().catch(() => { clearSession(); signIn(); });
  else signIn(params.has("verified") ? "Your email address is confirmed. You can sign in now." : null);
}
