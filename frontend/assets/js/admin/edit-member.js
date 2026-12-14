import { api } from "../api.js";
import { avatar, badge, button, el, fail, field, facts, linkButton, load, portal, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";
import { inviteMembers } from "./invite.js";
import { memberFields } from "./member-fields.js";

const { me, main } = await portal({ admin: true, permission: "members.read" });
const can = (p) => me.permissions.includes(p);
const id = new URLSearchParams(location.search).get("id");
const box = el("div");
main.append(title("Member record", null, linkButton("All members", "/admin/members.html", "secondary")), box);

function draw() {
  load(box, async () => {
    if (!id) throw new Error("Choose a member from the members list.");
    const m = await api.get(`/members/${encodeURIComponent(id)}`);
    const summary = el("div", { class: "panel" }, el("div", { class: "actions" }, avatar(m.full_name, m.photo_url, true),
      el("div", {}, el("h2", {}, m.full_name), el("div", {}, m.member_code, " ", badge(m.status), " ", m.registered ? "Has an account" : "No account yet"))),
      can("invitations.manage") && !m.registered && !m.archived_at ? el("p", {}, button("Generate invitation", async () => {
        try { await inviteMembers([m.id]); } catch (e) { fail(e); }
      }, { iconName: "send" })) : null);

    let body;
    if (can("members.write")) {
      body = el("form", { class: "panel" }, el("h2", {}, "Details"),
        el("div", { class: "grid-form" }, memberFields(can("members.status")).map((f) => field(f, m[f[0]]))),
        button("Save changes", null, { type: "submit" }));
      if (!can("members.contact.read")) ["phone", "address"].forEach((n) => body.elements[n].closest(".field").remove());
      onSubmit(body, async (data) => {
        if (m.registered) delete data.email;
        await api.patch(`/members/${m.id}`, data);
        toast("Changes saved");
        draw();
      });
      if (m.registered) { body.elements.email.disabled = true; body.elements.email.after(el("span", { class: "hint" }, "The sign-in email is fixed once the account exists.")); }
    } else {
      body = el("div", { class: "panel" }, facts([["Email", m.email], ["University", m.university], ["Department", m.department], ["Batch", m.batch]]));
    }
    const file = el("input", { type: "file", id: "photo", accept: "image/jpeg,image/png,image/webp" });
    file.addEventListener("change", async () => {
      try { await api.upload(`/members/${m.id}/photo`, file.files[0]); toast("Photo updated"); draw(); } catch (e) { fail(e); }
    });
    const history = (heading, rows, text) => rows.length ? el("section", { class: "panel" }, el("h2", {}, heading), el("ul", { class: "plain" }, rows.map((r) => el("li", {}, text(r))))) : null;
    return [summary, body, can("members.write") && el("section", { class: "panel" }, el("label", { for: "photo" }, "Replace profile photo"), file),
      history("Education", m.education, (e) => `${e.degree}, ${e.institution}`), history("Career", m.career, (c) => `${c.title} at ${c.organization}`)];
  });
}
draw();
