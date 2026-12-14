// Shared invitation actions: generate, show the secrets once, export them.
import { api, saveFile } from "../api.js";
import { button, el, formDialog, infoDialog, table, toast } from "../common.js";

const csvCell = (v) => `"${String(/^[=+\-@\t\r]/.test(v) ? "'" + v : v).replaceAll('"', '""')}"`;

function exportCsv(rows) {
  const lines = [["full_name", "email", "link", "code", "expires_at"], ...rows.map((r) => [r.full_name, r.email, r.link, r.code, r.expires_at])];
  saveFile(new Blob(["﻿" + lines.map((l) => l.map(csvCell).join(",")).join("\r\n")], { type: "text/csv" }), "rdwsa-invitations.csv");
}

export async function inviteMembers(ids) {
  const total = { created: [], skipped: [], queued: 0 };
  const done = await formDialog(`Invite ${ids.length} ${ids.length === 1 ? "member" : "members"}`, [
    ["expires_in_days", "Valid for (days)", "number", { value: 7, min: 1, required: true }],
    ["send_email", "Email each member their invitation", "checkbox", { wide: true }],
  ], {}, "Generate invitations", async (data) => {
    for (let i = 0; i < ids.length; i += 500) {
      const r = await api.post("/invitations", { member_ids: ids.slice(i, i + 500), send_email: data.send_email, expires_in_days: Number(data.expires_in_days) });
      total.created.push(...r.created);
      total.skipped.push(...r.skipped);
      total.queued += r.queued;
    }
  });
  if (!done) return false;
  const copy = (text) => button("Copy link", async () => {
    try { await navigator.clipboard.writeText(text); toast("Link copied"); } catch { toast("Copy is not available. Export the CSV instead.", "error"); }
  }, { kind: "secondary", small: true });
  await infoDialog(`${total.created.length} created, ${total.skipped.length} skipped`,
    total.created.length ? el("div", { class: "alert warn" }, "Save the links and codes now. For security they are not stored and cannot be shown again.") : null,
    total.queued ? el("p", {}, `${total.queued} emails are being sent. Check the delivery column on the Invitations page.`) : null,
    total.created.length ? el("p", {}, button("Export CSV", () => exportCsv(total.created), { iconName: "download" })) : null,
    total.created.length ? table(["Member", "Code", ""], total.created.slice(0, 50).map((r) => [el("div", {}, r.full_name, el("div", { class: "muted small" }, r.email)), r.code, copy(r.link)])) : null,
    total.skipped.length ? el("ul", {}, [...new Set(total.skipped.map((s) => s.reason))].map((r) => el("li", {}, r))) : null);
  return true;
}
