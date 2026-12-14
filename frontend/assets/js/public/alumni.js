import { api } from "../api.js";
import { button, el, empty, field, load, pager, personCard, publicChrome } from "../common.js";
import { formData } from "../validation.js";

publicChrome();
const results = el("div", { "aria-live": "polite" });
const form = el("form", { class: "filters", role: "search" },
  [["q", "Name"], ["university", "University"], ["department", "Department"], ["batch", "Batch"],
    ["profession", "Profession"], ["organization", "Organisation"]].map((f) => field(f)),
  button("Search", null, { type: "submit", iconName: "search" }));
const show = (page = 1) => load(results, async () => {
  const data = await api.get("/public/alumni", { ...formData(form), page });
  if (!data.total) return empty("No alumni match this search. Try fewer words or clear a filter.");
  return [el("div", { class: "cards" }, data.items.map((p) => personCard(p))), pager(data, show)];
});
form.addEventListener("submit", (e) => { e.preventDefault(); show(); });
document.getElementById("content").append(form, results);
show();
