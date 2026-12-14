import { api } from "../api.js";
import { badge, button, confirmDialog, el, fail, field, fmtDate, formDialog, infoDialog, load, pager, portal, pretty, table, title, toast } from "../common.js";
import { formData } from "../validation.js";

const { me, main } = await portal({ admin: true, permission: "users.manage" });
const canRoles = me.permissions.includes("roles.manage");
const results = el("div");
const form = el("form", { class: "filters", role: "search" }, field(["q", "Name or email"]),
  field(["admins_only", "Administrators only", "checkbox"]), button("Search", null, { type: "submit", iconName: "search" }));
const ROLES = ["super_admin", "membership_manager", "content_manager", "finance_manager"];

async function setStatus(u) {
  const next = u.account_status === "active" ? "disabled" : "active";
  const verb = next === "disabled" ? "Disable" : "Reactivate";
  if (!(await confirmDialog(`${verb} ${u.full_name}?`, next === "disabled" ? "They will be signed out of the portal and blocked." : "They will be able to sign in again.", verb, next === "disabled"))) return;
  try { await api.put(`/roles/users/${u.id}/status`, { account_status: next }); toast("Account updated"); show(); } catch (e) { fail(e); }
}

async function changeRole(u, action) {
  const options = action === "grant" ? ROLES.filter((r) => !u.roles.includes(r)) : u.roles.filter((r) => r !== "member");
  if (!options.length) return toast(action === "grant" ? "This person already has every role." : "There is no role to remove.", "warn");
  const done = await formDialog(`${action === "grant" ? "Give a role to" : "Remove a role from"} ${u.full_name}`,
    [["role", "Role", "select", { options, value: options[0] }]], {}, action === "grant" ? "Give role" : "Remove role",
    (data) => api.post(`/roles/users/${u.id}/${action}`, data));
  if (done) { toast("Roles updated"); show(); }
}

async function registration(u) {
  try {
    const v = await api.get(`/roles/users/${u.id}/verification`);
    await infoDialog(u.full_name, el("p", {}, v.email_confirmed ? "Email address confirmed." : "Email address not yet confirmed."),
      el("p", {}, v.last_sign_in_at ? `Last signed in ${fmtDate(v.last_sign_in_at)}.` : "Has not signed in yet."));
  } catch (e) { fail(e); }
}

const show = (page = 1) => load(results, async () => {
  const data = await api.get("/roles/users", { ...formData(form), page });
  return [table(["Person", "Roles", "Account", "Membership", ""], data.items.map((u) => [
    el("div", {}, el("strong", {}, u.full_name), el("div", { class: "muted small" }, u.email)),
    u.roles.map(pretty).join(", "), badge(u.account_status),
    u.membership_status ? el("div", {}, badge(u.membership_status), el("div", { class: "muted small" }, u.member_code)) : el("span", { class: "muted" }, "None"),
    el("div", { class: "actions" },
      button("Registration", () => registration(u), { kind: "secondary", small: true }),
      u.id !== me.id && button(u.account_status === "active" ? "Disable" : "Reactivate", () => setStatus(u), { kind: u.account_status === "active" ? "danger" : "secondary", small: true }),
      canRoles && u.id !== me.id && button("Add role", () => changeRole(u, "grant"), { kind: "secondary", small: true }),
      canRoles && u.id !== me.id && button("Remove role", () => changeRole(u, "revoke"), { kind: "secondary", small: true })),
  ]), "No accounts match."), pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); show(); });
main.append(title("Accounts"), form, results);
show();
