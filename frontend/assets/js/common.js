import { api } from "./api.js";
import { hasSession, logout } from "./auth.js";
import { onSubmit } from "./validation.js";

/** Builds DOM without innerHTML, so stored data can never become markup. */
export function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else if (k === "class") node.className = v;
    else if (k === "value") node.value = v;
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat(Infinity)) if (c !== null && c !== undefined && c !== false) node.append(c);
  return node;
}

export function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `/assets/icons/sprite.svg#${name}`);
  svg.append(use);
  return svg;
}

export function button(label, onclick, { kind = "", iconName, small, type = "button", title } = {}) {
  return el("button", { type, title, class: ["btn", kind, small ? "sm" : ""].join(" ").trim(), onclick },
    iconName && icon(iconName), label);
}
export const linkButton = (label, href, kind = "", iconName) =>
  el("a", { href, class: `btn ${kind}`.trim() }, iconName && icon(iconName), label);

export const fmtDate = (v) => (v ? new Date(v).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }) : "");
export const fmtDateTime = (v) => (v ? new Date(v).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit", hour12: true }) : "");
export const pretty = (v) => String(v ?? "").replaceAll("_", " ");
export const sentence = (v) => pretty(v).replace(/^./, (c) => c.toUpperCase());

const TONE = { active: "ok", used: "ok", sent: "ok", imported: "ok", valid: "ok", published: "ok", pending: "warn",
  pending_verification: "warn", queued: "warn", duplicate: "warn", draft: "warn", captured: "warn", inactive: "",
  suspended: "bad", disabled: "bad", revoked: "bad", expired: "bad", failed: "bad", invalid: "bad" };
export const badge = (v) => el("span", { class: `badge ${TONE[v] ?? ""}` }, pretty(v));

export function toast(message, kind = "ok") {
  let box = document.getElementById("toasts");
  if (!box) document.body.append((box = el("div", { id: "toasts", "aria-live": "polite" })));
  const t = el("div", { class: `alert ${kind}` }, message);
  box.append(t);
  setTimeout(() => t.remove(), kind === "error" ? 8000 : 4500);
}
export const fail = (error) => toast(error.message, "error");

export const loading = () => el("div", { class: "loading", role: "status" }, "Loading");
export const empty = (text, action) => el("div", { class: "empty" }, el("p", {}, text), action);

/** Shows a loading state, then the result, or an error with a retry button. */
export async function load(target, task) {
  target.replaceChildren(loading());
  try {
    const out = await task();
    target.replaceChildren(...[out].flat().filter(Boolean));
  } catch (error) {
    target.replaceChildren(el("div", { class: "alert error", role: "alert" }, error.message, " ",
      button("Try again", () => load(target, task), { kind: "secondary", small: true })));
  }
}

function dialog(build) {
  return new Promise((resolve) => {
    const d = el("dialog");
    let result = null;
    const close = (value = null) => { result = value; d.close(); };
    d.append(...[build(close)].flat());
    d.addEventListener("close", () => { d.remove(); resolve(result); });
    document.body.append(d);
    d.showModal();
  });
}
export const confirmDialog = (title, message, action = "Confirm", danger = false) =>
  dialog((close) => [el("h2", {}, title), el("p", {}, message), el("div", { class: "actions" },
    button(action, () => close(true), { kind: danger ? "danger" : "" }), button("Cancel", () => close(false), { kind: "secondary" }))]);

export const infoDialog = (title, ...content) =>
  dialog((close) => [el("h2", {}, title), ...content, el("div", { class: "actions" }, button("Close", () => close(), { kind: "secondary" }))]);

/** field: [name, label, type, options] */
export function field([name, label, type = "text", o = {}], value) {
  const id = `f-${name}`;
  const attrs = { id, name, required: o.required, maxlength: o.max, minlength: o.minlength, min: o.min, step: o.step,
    autocomplete: o.autocomplete, placeholder: o.placeholder };
  const v = value ?? o.value ?? "";
  if (type === "checkbox") {
    return el("div", { class: `field ${o.wide ? "wide" : ""}` }, el("label", { class: "check" },
      el("input", { ...attrs, type, checked: Boolean(value ?? o.value) }), label));
  }
  let input;
  if (type === "select") {
    input = el("select", attrs, o.options.map((opt) => {
      const [val, text] = Array.isArray(opt) ? opt : [opt, sentence(opt)];
      return el("option", { value: val }, text);
    }));
    if (v !== "") input.value = v; // otherwise keep the first option selected
  } else if (type === "textarea") {
    input = el("textarea", { ...attrs, rows: o.rows });
    input.value = v;
  } else if (type === "file") {
    input = el("input", { ...attrs, type, accept: o.accept });
  } else {
    input = el("input", { ...attrs, type });
    input.value = v;
  }
  return el("div", { class: `field ${o.wide ? "wide" : ""}` }, el("label", { for: id }, label), input,
    o.hint && el("span", { class: "hint" }, o.hint));
}

export function formDialog(title, fields, values, submitLabel, save) {
  return dialog((close) => {
    const form = el("form", {}, el("div", { class: "grid-form" }, fields.map((f) => field(f, values?.[f[0]]))),
      el("div", { class: "actions" }, button(submitLabel, null, { type: "submit" }),
        button("Cancel", () => close(), { kind: "secondary" })));
    onSubmit(form, async (data, f) => close((await save(data, f)) ?? true));
    return [el("h2", {}, title), form];
  });
}

export function table(headers, rows, emptyText = "Nothing to show yet.") {
  if (!rows.length) return empty(emptyText);
  return el("div", { class: "table-wrap" }, el("table", {},
    el("thead", {}, el("tr", {}, headers.map((h) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c) => el("td", {}, c ?? "")))))));
}

export function pager(result, go) {
  if (!result.total) return null;
  return el("nav", { class: "pager", "aria-label": "Pages" },
    el("span", { class: "muted small" }, `Page ${result.page} of ${result.pages}, ${result.total} in total`),
    el("button", { type: "button", class: "btn secondary sm", disabled: result.page <= 1, onclick: () => go(result.page - 1) }, "Previous"),
    el("button", { type: "button", class: "btn secondary sm", disabled: result.page >= result.pages, onclick: () => go(result.page + 1) }, "Next"));
}

export function avatar(name, url, large) {
  const cls = `avatar${large ? " lg" : ""}`;
  if (url) return el("img", { class: cls, src: url, alt: "", loading: "lazy" });
  const initials = (name || "?").split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase();
  return el("span", { class: cls, "aria-hidden": "true" }, initials);
}

export function personCard(p, extra) {
  const study = [p.department, p.university].filter(Boolean).join(", ");
  const work = [p.profession, p.organization].filter(Boolean).join(" at ");
  const batch = sentence([p.batch && `Batch ${p.batch}`, p.graduation_year && `graduated ${p.graduation_year}`].filter(Boolean).join(", "));
  const contact = Object.entries(p.contact || {}).map(([k, v]) =>
    el("p", { class: "small" }, icon(k === "email" ? "mail" : k === "phone" ? "phone" : "map-pin"), " ", v));
  return el("article", { class: "person" }, avatar(p.full_name, p.photo_url), el("div", {},
    el("h3", {}, p.full_name), study && el("p", {}, study), work && el("p", {}, work),
    batch && el("p", { class: "muted small" }, batch), contact, extra));
}

export const facts = (pairs) => el("dl", { class: "facts" },
  pairs.map(([k, v]) => [el("dt", {}, k), el("dd", {}, v === 0 || v ? v : el("span", { class: "muted" }, "Not added"))]));

export const brand = () => el("a", { class: "brand", href: "/index.html" },
  el("img", { src: "/assets/images/logo.svg", alt: "" }),
  el("div", {}, el("b", {}, "RDWSA"), el("span", {}, "Rangpur Division Students’ Welfare Association")));

// ---------- public chrome ----------
const NAV = [["About", "/about.html"], ["Alumni", "/alumni.html"], ["Committee", "/committee.html"],
  ["News", "/news.html"], ["Events", "/events.html"], ["Contact", "/contact.html"]];

export async function publicChrome() {
  const nav = el("nav", { class: "site-nav", id: "site-nav", "aria-label": "Main" },
    NAV.map(([t, h]) => el("a", { href: h, "aria-current": location.pathname.endsWith(h) ? "page" : false }, t)),
    hasSession() ? linkButton("My portal", "/member/dashboard.html") : linkButton("Member sign in", "/login.html"));
  const toggle = el("button", { class: "btn secondary menu-toggle", type: "button", "aria-controls": "site-nav",
    "aria-expanded": "false", "aria-label": "Menu", onclick: () => toggle.setAttribute("aria-expanded", nav.classList.toggle("open")) }, icon("menu"));
  document.body.prepend(el("a", { class: "skip", href: "#main" }, "Skip to content"),
    el("header", { class: "site-header" }, el("div", { class: "wrap" }, brand(), toggle, nav), el("div", { class: "weave" })));

  let site = {};
  try { site = await api.get("/public/site"); } catch { /* the page body reports connection problems */ }
  const socials = [["Facebook", site.facebook_url], ["LinkedIn", site.linkedin_url], ["YouTube", site.youtube_url]]
    .filter(([, u]) => u?.startsWith("https://"));
  const contact = [site.contact_address, site.contact_email, site.contact_phone].filter(Boolean);
  document.body.append(el("footer", { class: "site-footer" }, el("div", { class: "wrap" },
    el("div", { class: "cols" },
      el("div", {}, el("h2", {}, "Rangpur Division Students’ Welfare Association"), el("p", {}, site.mission || "")),
      el("div", {}, el("h2", {}, "Explore"), el("ul", {}, NAV.map(([t, h]) => el("li", {}, el("a", { href: h }, t))))),
      el("div", {}, el("h2", {}, "Get in touch"), el("ul", {},
        contact.map((c) => el("li", {}, c)),
        socials.map(([t, u]) => el("li", {}, el("a", { href: u, rel: "noopener noreferrer", target: "_blank" }, t))),
        el("li", {}, el("a", { href: "/contact.html" }, "Send us a message"))))),
    el("p", { class: "legal" }, `© ${new Date().getFullYear()} RDWSA`))));
  return site;
}

// ---------- signed-in chrome ----------
const MEMBER_NAV = [["Dashboard", "dashboard", "layout-dashboard"], ["Directory", "directory", "users"],
  ["My profile", "profile", "user"], ["Membership card", "membership-card", "id-card"],
  ["Notifications", "notifications", "bell"], ["Privacy and security", "privacy-settings", "shield"]];
const ADMIN_NAV = [["Overview", "dashboard", "layout-dashboard"], ["Members", "members", "users", "members.read"],
  ["Import members", "import-members", "upload", "imports.manage"], ["Invitations", "invitations", "send", "invitations.manage"],
  ["Accounts", "users", "key", "users.manage"], ["Roles", "roles", "shield", "users.manage"],
  ["News", "news", "newspaper", "content.manage"], ["Events", "events", "calendar", "content.manage"],
  ["Committees", "committees", "contact", "content.manage"], ["Website content", "content", "file-text", "content.manage"],
  ["Messages", "messages", "message-square", "messages.read"], ["Finance", "finance", "wallet", "finance.manage"],
  ["Audit log", "audit-logs", "clipboard-list", "audit.read"]];

export function goToLogin() {
  location.replace(`/login.html?next=${encodeURIComponent(location.pathname + location.search)}`);
}

/**
 * Guards a signed-in page and draws its frame. Returns { me, main }.
 * The server enforces every permission; this only decides what to show.
 */
export async function portal({ admin = false, permission, memberOnly = false } = {}) {
  if (!hasSession()) { goToLogin(); return new Promise(() => {}); }
  const root = document.getElementById("main");
  root.replaceChildren(el("div", { class: "wrap" }, loading()));
  let me;
  try {
    me = await api.get("/auth/me");
  } catch (error) {
    if (error.status === 401) { goToLogin(); return new Promise(() => {}); }
    root.replaceChildren(el("div", { class: "wrap" }, el("div", { class: "alert error" }, error.message, " ",
      button("Sign out", async () => { await logout(); location.href = "/login.html"; }, { kind: "secondary", small: true }))));
    return new Promise(() => {});
  }
  if (memberOnly && !me.membership && me.is_admin) { location.replace("/admin/dashboard.html"); return new Promise(() => {}); }

  const area = admin ? "admin" : "member";
  const current = location.pathname.split("/").pop().replace(".html", "");
  const items = admin ? ADMIN_NAV.filter((n) => !n[3] || me.permissions.includes(n[3])) : MEMBER_NAV;
  const link = ([label, page, ico]) => el("a", { href: `/${area}/${page}.html`, "aria-current": page === current ? "page" : false }, icon(ico), label);
  const sidebar = el("aside", { class: "sidebar", id: "sidebar" }, brand(), el("nav", { "aria-label": "Portal" },
    admin && el("h2", {}, "Administration"), items.map(link), el("hr"),
    !admin && me.is_admin && el("a", { href: "/admin/dashboard.html" }, icon("settings"), "Administration"),
    admin && me.membership && el("a", { href: "/member/dashboard.html" }, icon("user"), "Member portal"),
    el("a", { href: "/index.html" }, icon("external-link"), "Public website"),
    el("button", { type: "button", onclick: async () => { await logout(); location.href = "/login.html"; } }, icon("log-out"), "Sign out")));
  const content = el("div", { class: "portal-main" });
  const toggle = el("button", { class: "btn secondary sm", type: "button", "aria-controls": "sidebar", "aria-label": "Menu",
    onclick: (e) => { e.stopPropagation(); sidebar.classList.toggle("open"); } }, icon("menu"));
  document.addEventListener("click", (e) => { if (!sidebar.contains(e.target)) sidebar.classList.remove("open"); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") sidebar.classList.remove("open"); });
  root.replaceChildren(el("div", { class: "shell" }, sidebar,
    el("div", {}, el("div", { class: "topbar" }, toggle, el("strong", {}, me.full_name)), content)));

  if ((admin && !me.is_admin) || (permission && !me.permissions.includes(permission))) {
    content.append(el("div", { class: "alert error" }, "Your account does not have access to this page."));
    return new Promise(() => {});
  }
  return { me, main: content };
}

export const title = (text, sub, ...actions) => el("div", { class: "page-title" },
  el("div", {}, el("h1", {}, text), sub && el("p", {}, sub)), el("div", { class: "actions" }, actions));
