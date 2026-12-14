import { api } from "../api.js";
import { button, el, empty, field, load, pager, personCard, portal, sentence, title } from "../common.js";
import { formData } from "../validation.js";

const { main } = await portal({ memberOnly: true });
const results = el("div", { "aria-live": "polite" });
const form = el("form", { class: "filters", role: "search" },
  [["q", "Name"], ["category", "Category", "select", { options: [["", "Everyone"], "alumni", "student"] }],
    ["university", "University"], ["department", "Department"], ["batch", "Batch"], ["profession", "Profession"],
    ["organization", "Organisation"]].map((f) => field(f)),
  button("Search", null, { type: "submit", iconName: "search" }));
const show = (page = 1) => load(results, async () => {
  const data = await api.get("/members/directory", { ...formData(form), page });
  if (!data.total) return empty("No members match this search.");
  return [el("div", { class: "cards" }, data.items.map((p) => personCard(p, el("p", { class: "muted small" }, sentence(p.category))))), pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); show(); });
main.append(title("Member directory", "You see only the contact details each person shares with members."), form, results);
show();
