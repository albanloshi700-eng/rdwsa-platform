import { api } from "../api.js";
import { avatar, badge, el, facts, linkButton, load, portal, sentence, title } from "../common.js";

const { main } = await portal({ memberOnly: true });
const box = el("div");
main.append(title("My profile", null, linkButton("Edit profile", "/member/edit-profile.html", "", "pencil")), box);
load(box, async () => {
  const p = await api.get("/profiles/me");
  const panel = (heading, ...body) => el("section", { class: "panel" }, el("h2", {}, heading), body);
  const years = (e) => (e.start_year || e.end_year ? `${e.start_year || ""} to ${e.end_year || "now"}` : "");
  const history = (items, text, main_, sub) => items.length
    ? el("ul", { class: "plain" }, items.map((i) => el("li", {}, el("div", {}, el("strong", {}, main_(i)), el("div", {}, sub(i))), el("span", { class: "muted small" }, years(i)))))
    : el("p", { class: "muted" }, text);
  return [
    el("div", { class: "actions panel" }, avatar(p.full_name, p.photo_url, true),
      el("div", {}, el("h2", {}, p.full_name), el("div", {}, p.member_code, " ", badge(p.status)), p.bio && el("p", { class: "prose" }, p.bio))),
    el("div", { class: "columns" },
      panel("Study and work", facts([["Category", sentence(p.category)], ["University", p.university], ["Department", p.department],
        ["Batch", p.batch], ["Graduation year", p.graduation_year], ["Profession", p.profession], ["Organisation", p.organization]])),
      panel("Contact", facts([["Sign-in email", p.email], ["Contact email", p.contact_email], ["Phone", p.phone], ["District", p.district], ["Address", p.address]])),
      panel("Education", history(p.education, "No education history added.", (e) => e.degree, (e) => [e.field, e.institution].filter(Boolean).join(", "))),
      panel("Career", history(p.career, "No career history added.", (c) => c.title, (c) => c.organization))),
  ];
});
