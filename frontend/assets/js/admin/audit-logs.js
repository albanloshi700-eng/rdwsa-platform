import { api } from "../api.js";
import { button, el, field, fmtDateTime, load, pager, portal, table, title } from "../common.js";
import { formData } from "../validation.js";

const { main } = await portal({ admin: true, permission: "audit.read" });
const box = el("div");
const form = el("form", { class: "filters" }, field(["action", "Show", "select", { options: [["", "All actions"], ["member", "Members"], ["invitation", "Invitations"], ["import", "Imports"], ["role", "Roles"], ["account", "Accounts"], ["news", "News"], ["event", "Events"], ["committee", "Committees"], ["content", "Website content"], ["finance", "Finance"]] }]),
  button("Filter", null, { type: "submit", iconName: "search" }));
const show = (page = 1) => load(box, async () => {
  const data = await api.get("/admin/audit-logs", { ...formData(form), page });
  return [table(["When", "Who", "Action", "Target", "Details"], data.items.map((a) => [fmtDateTime(a.created_at), a.actor, a.action,
    el("div", {}, a.target_type, el("div", { class: "muted small" }, a.target_id?.slice(0, 8))),
    Object.entries(a.metadata).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(", ") : v}`).join("; ")]), "No activity recorded."), pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); show(); });
main.append(title("Audit log", "Administrative actions. Entries cannot be edited or deleted."), form, box);
show();
