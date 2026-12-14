import { api } from "../api.js";
import { el, linkButton, load, portal, sentence, table, title } from "../common.js";

const { main } = await portal({ admin: true, permission: "users.manage" });
const box = el("div");
main.append(title("Roles", "Only a super admin can give or remove roles, and nobody can change their own.",
  linkButton("Manage accounts", "/admin/users.html", "", "users")), box);
load(box, async () => {
  const roles = await api.get("/roles");
  return table(["Role", "What it covers", "People"], roles.map((r) => [sentence(r.name), r.description, r.users]));
});
