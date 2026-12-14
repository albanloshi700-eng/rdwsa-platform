import { api } from "../api.js";
import { badge, button, confirmDialog, el, empty, fail, formDialog, load, portal, table, title, toast } from "../common.js";

const { main } = await portal({ admin: true, permission: "content.manage" });
const box = el("div");
const FIELDS = [["name", "Committee name", "text", { required: true, value: "Executive Committee" }], ["term", "Term", "text", { required: true, placeholder: "2026–2027" }],
  ["is_current", "This is the current committee", "checkbox", { wide: true }]];

async function edit(c) {
  if (await formDialog(c ? "Edit committee" : "New committee", FIELDS, c || {}, "Save", (d) => c ? api.put(`/committees/${c.id}`, d) : api.post("/committees", d))) show();
}
async function addPerson(c) {
  const done = await formDialog(`Add to ${c.name}, ${c.term}`, [
    ["member_code", "Member code", "text", { placeholder: "RDW-2026-00001", hint: "Links the person’s record. Their photo shows only if they made it public." }],
    ["name", "Name", "text", { hint: "Needed only without a member code." }], ["designation", "Designation", "text", { required: true }],
    ["note", "Short public note"], ["sort_order", "Order (lower comes first)", "number", { value: 100, min: 0 }],
  ], {}, "Add person", (d) => api.post(`/committees/${c.id}/members`, { ...d, sort_order: Number(d.sort_order ?? 100) }));
  if (done) { toast("Added to the committee"); show(); }
}
async function remove(path, what) {
  if (!(await confirmDialog("Remove?", what, "Remove", true))) return;
  try { await api.delete(path); show(); } catch (e) { fail(e); }
}
const show = () => load(box, async () => {
  const list = await api.get("/committees");
  if (!list.length) return empty("No committee yet. Create one, then add its members.");
  return list.map((c) => el("section", { class: "panel" },
    el("div", { class: "section-head" }, el("h2", {}, `${c.name}, ${c.term} `, c.is_current && badge("active")),
      el("div", { class: "actions" }, button("Add person", () => addPerson(c), { small: true, iconName: "plus" }),
        button("Edit", () => edit(c), { kind: "secondary", small: true }),
        button("Delete", () => remove(`/committees/${c.id}`, `${c.name}, ${c.term} and its member list`), { kind: "danger", small: true }))),
    table(["Name", "Designation", "Order", ""], c.members.map((m) => [m.name, m.designation, m.sort_order,
      button("Remove", () => remove(`/committees/members/${m.id}`, m.name), { kind: "danger", small: true })]), "No members added.")));
});
main.append(title("Committees", null, button("New committee", () => edit(null), { iconName: "plus" })), box);
show();
