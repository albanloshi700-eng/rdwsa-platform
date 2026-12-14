import { api } from "../api.js";
import { button, confirmDialog, el, field, linkButton, portal, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";
import { memberFields } from "./member-fields.js";

const { me, main } = await portal({ admin: true, permission: "members.write" });
const form = el("form", { class: "panel" },
  el("div", { class: "grid-form" }, memberFields(me.permissions.includes("members.status")).map((f) => field(f)),
    field(["photo", "Profile photo (optional)", "file", { accept: "image/jpeg,image/png,image/webp", wide: true }])),
  el("div", { class: "actions" }, button("Add member", null, { type: "submit" }), linkButton("Cancel", "/admin/members.html", "secondary")));
onSubmit(form, async (data) => {
  let member;
  try {
    member = await api.post("/members", data);
  } catch (error) {
    if (error.code !== "probable_duplicate") throw error;
    if (!(await confirmDialog("Possible duplicate", `${error.message}. Add this as a separate person anyway?`, "Add anyway"))) return;
    member = await api.post("/members", { ...data, allow_duplicate: true });
  }
  const file = form.elements.photo.files[0];
  let photoProblem = "";
  if (file) await api.upload(`/members/${member.id}/photo`, file).catch((e) => { photoProblem = e.message; });
  toast(photoProblem ? `Member added, but the photo failed: ${photoProblem}` : "Member added", photoProblem ? "warn" : "ok");
  setTimeout(() => { location.href = `/admin/edit-member.html?id=${member.id}`; }, photoProblem ? 3000 : 700);
});
main.append(title("Add member", "This creates a record only. The account is created when the member accepts an invitation."), form);
