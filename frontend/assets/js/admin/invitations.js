import { api } from "../api.js";
import { badge, button, confirmDialog, el, fail, field, fmtDate, linkButton, load, pager, portal, table, title, toast } from "../common.js";
import { formData } from "../validation.js";

const { main } = await portal({ admin: true, permission: "invitations.manage" });
const results = el("div");
const form = el("form", { class: "filters", role: "search" },
  field(["status", "Show", "select", { options: [["", "All"], "pending", "used", "expired", "revoked", ["failed", "Email failed"]] }]),
  field(["q", "Name or email"]), button("Search", null, { type: "submit", iconName: "search" }));

async function act(path, message, confirmTitle, text) {
  if (!(await confirmDialog(confirmTitle, text, confirmTitle.split(" ")[0]))) return;
  try { await api.post(path); toast(message); show(); } catch (e) { fail(e); }
}

const show = (page = 1) => load(results, async () => {
  const data = await api.get("/invitations", { ...formData(form), page });
  return [
    !data.email_configured && el("div", { class: "alert warn" }, "Email is not set up on the server. Generate invitations and share the exported links yourself."),
    table(["Member", "State", "Email delivery", "Created", "Expires", ""], data.items.map((i) => [
      el("div", {}, el("strong", {}, i.full_name), el("div", { class: "muted small" }, i.email)),
      badge(i.state), el("div", {}, badge(i.delivery_status), i.delivery_error && el("div", { class: "small muted" }, i.delivery_error)),
      fmtDate(i.created_at), fmtDate(i.expires_at),
      el("div", { class: "actions" },
        i.state === "pending" && button("Revoke", () => act(`/invitations/${i.id}/revoke`, "Invitation revoked", "Revoke invitation", `The link and code sent to ${i.email} will stop working.`), { kind: "danger", small: true }),
        i.state !== "used" && data.email_configured && button("Resend", () => act(`/invitations/${i.id}/resend`, "A new invitation is on its way", "Send a new invitation", `A fresh link and code will be emailed to ${i.email}. Earlier ones stop working.`), { kind: "secondary", small: true })),
    ]), "No invitations yet. Select members on the Members page to invite them."),
    pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); show(); });
main.append(title("Invitations", "Links and codes are shown only when they are generated.", linkButton("Choose members to invite", "/admin/members.html", "", "send")), form, results);
show();
