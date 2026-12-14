import { api, query } from "../api.js";
import { badge, button, confirmDialog, el, fail, field, linkButton, load, pager, portal, sentence, table, title, toast } from "../common.js";
import { formData } from "../validation.js";
import { inviteMembers } from "./invite.js";

const { me, main } = await portal({ admin: true, permission: "members.read" });
const can = (p) => me.permissions.includes(p);
const selected = new Set();
const results = el("div");
const form = el("form", { class: "filters", role: "search" }, [
  ["q", "Name, email or code"], ["category", "Category", "select", { options: [["", "All"], "student", "alumni"] }],
  ["status", "Status", "select", { options: [["", "All"], "active", "pending_verification", "inactive", "suspended"] }],
  ["university", "University"], ["department", "Department"], ["batch", "Batch"],
  ["sort", "Sort by", "select", { options: ["name", "newest", "batch"] }],
  ["archived", "Records", "select", { options: [["", "Current"], ["true", "Archived"]] }],
].map((f) => field(f)), button("Search", null, { type: "submit", iconName: "search" }));

const inviteButton = button("Invite selected", async () => {
  try { if (await inviteMembers([...selected])) { selected.clear(); show(); } } catch (e) { fail(e); }
}, { iconName: "send" });
const count = () => { inviteButton.disabled = !selected.size; inviteButton.lastChild.textContent = selected.size ? `Invite selected (${selected.size})` : "Invite selected"; };

async function archive(m) {
  const restore = Boolean(m.archived_at);
  if (!(await confirmDialog(`${restore ? "Restore" : "Archive"} ${m.full_name}?`,
    restore ? "The record will appear in member lists again." : "The record is hidden from directories and open invitations are cancelled.",
    restore ? "Restore" : "Archive", !restore))) return;
  try { await api.post(`/members/${m.id}/archive?restore=${restore}`); toast(restore ? "Member restored" : "Member archived"); show(); } catch (e) { fail(e); }
}

const show = (page = 1) => load(results, async () => {
  const data = await api.get("/members", { ...formData(form), page });
  count();
  const tick = (m) => can("invitations.manage") && !m.registered && !m.archived_at && el("input", {
    type: "checkbox", checked: selected.has(m.id), "aria-label": `Select ${m.full_name}`,
    onchange: (e) => { e.target.checked ? selected.add(m.id) : selected.delete(m.id); count(); } });
  return [table(["", "Member", "Study", "Category", "Status", "Account", ""], data.items.map((m) => [
    tick(m),
    el("div", {}, el("strong", {}, m.full_name), el("div", { class: "muted small" }, m.member_code), el("div", { class: "muted small" }, m.email)),
    el("div", {}, m.department, el("div", { class: "muted small" }, [m.university, m.batch].filter(Boolean).join(", "))),
    sentence(m.category), badge(m.status), m.registered ? "Registered" : el("span", { class: "muted" }, "Not yet"),
    el("div", { class: "actions" },
      linkButton("Open", `/admin/edit-member.html?id=${m.id}`, "secondary sm"),
      can("members.write") && button(m.archived_at ? "Restore" : "Archive", () => archive(m), { kind: "secondary", small: true })),
  ]), "No members match. Add one, or import a spreadsheet."), pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); selected.clear(); show(); });

main.append(title("Members", null,
  can("members.write") && linkButton("Add member", "/admin/add-member.html", "", "user-plus"),
  can("imports.manage") && linkButton("Import", "/admin/import-members.html", "secondary", "upload"),
  can("members.contact.read") && button("Export CSV", async () => {
    try { await api.download(`/members/export.csv${query(formData(form))}`, "rdwsa-members.csv"); } catch (e) { fail(e); }
  }, { kind: "secondary", iconName: "download" })),
  form, can("invitations.manage") ? el("div", { class: "toolbar" }, inviteButton) : "", results);
show();
