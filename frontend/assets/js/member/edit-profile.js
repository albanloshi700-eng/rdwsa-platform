import { api } from "../api.js";
import { button, confirmDialog, el, fail, field, formDialog, icon, linkButton, load, portal, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";

const { main } = await portal({ memberOnly: true });
const box = el("div");
main.append(title("Edit profile", "Your name, sign-in email and membership status are managed by an administrator.",
  linkButton("View profile", "/member/profile.html", "secondary")), box);

const HISTORY = {
  education: { label: "Education", fields: [["degree", "Degree or certificate", "text", { required: true }], ["institution", "Institution", "text", { required: true }], ["field", "Field of study"], ["start_year", "Start year", "number", { min: 1950 }], ["end_year", "End year", "number", { min: 1950 }]], text: (e) => `${e.degree}, ${e.institution}` },
  career: { label: "Career", fields: [["title", "Job title", "text", { required: true }], ["organization", "Organisation", "text", { required: true }], ["start_year", "Start year", "number", { min: 1950 }], ["end_year", "End year", "number", { min: 1950, hint: "Leave empty if this is your current role." }]], text: (c) => `${c.title} at ${c.organization}` },
};

function historyPanel(kind, rows) {
  const h = HISTORY[kind];
  return el("section", { class: "panel" }, el("h2", {}, h.label),
    el("ul", { class: "plain" }, rows.map((row) => el("li", {}, el("span", {}, h.text(row)),
      button("Remove", async () => {
        if (!(await confirmDialog("Remove this entry?", h.text(row), "Remove", true))) return;
        try { await api.delete(`/profiles/me/${kind}/${row.id}`); draw(); } catch (e) { fail(e); }
      }, { kind: "danger", small: true })))),
    button(`Add ${h.label.toLowerCase()} entry`, async () => {
      if (await formDialog(`Add ${h.label.toLowerCase()} entry`, h.fields, {}, "Add entry", (data) => api.post(`/profiles/me/${kind}`, data))) draw();
    }, { kind: "secondary", iconName: "plus" }));
}

function draw() {
  load(box, async () => {
    const p = await api.get("/profiles/me");
    const form = el("form", { class: "panel" }, el("h2", {}, "Details"), el("div", { class: "grid-form" }, [
      ["university", "University"], ["department", "Department"], ["batch", "Batch"], ["graduation_year", "Graduation year", "number", { min: 1950 }],
      ["profession", "Profession"], ["organization", "Organisation"], ["contact_email", "Contact email", "email"], ["phone", "Phone", "tel"],
      ["district", "District"], ["address", "Address", "textarea", { wide: true }], ["bio", "About you", "textarea", { wide: true }],
    ].map((f) => field(f, p[f[0]]))), button("Save changes", null, { type: "submit" }));
    onSubmit(form, async (data) => { await api.patch("/profiles/me", data); toast("Changes saved"); });

    const file = el("input", { type: "file", id: "photo", accept: "image/jpeg,image/png,image/webp" });
    file.addEventListener("change", async () => {
      if (!file.files[0]) return;
      try { await api.upload("/profiles/me/photo", file.files[0]); toast("Photo updated"); file.value = ""; } catch (e) { fail(e); }
    });
    const photo = el("section", { class: "panel" }, el("h2", {}, "Profile photo"),
      el("label", { for: "photo" }, icon("upload"), " Choose a JPG, PNG or WebP image, up to 3 MB"), file);

    const graduate = p.category === "student" && el("section", { class: "panel" }, el("h2", {}, "Finished your studies?"),
      el("p", {}, "Move to the alumni category. You keep the same account."),
      button("I have graduated", async () => {
        if (await formDialog("Change to alumni", [["graduation_year", "Graduation year", "number", { required: true, min: 1950, value: new Date().getFullYear() }]], {}, "Change to alumni",
          (data) => api.post("/profiles/me/graduate", data))) { toast("You are now listed as alumni"); draw(); }
      }, { kind: "secondary", iconName: "graduation-cap" }));

    return [form, el("div", { class: "columns" }, photo, graduate, historyPanel("education", p.education), historyPanel("career", p.career))];
  });
}
draw();
