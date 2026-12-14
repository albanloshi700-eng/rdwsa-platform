import { api } from "../api.js";
import { el, empty, load, publicChrome } from "../common.js";
import { committeeCards } from "./shared.js";

publicChrome();
load(document.getElementById("content"), async () => {
  const list = await api.get("/public/committees");
  if (!list.length) return empty("The committee has not been published yet.");
  return list.map((c) => el("section", { class: "block" },
    el("div", { class: "section-head" }, el("h2", {}, `${c.name}, ${c.term}`), el("span", { class: "muted" }, c.is_current ? "Current committee" : "Previous committee")),
    c.members.length ? committeeCards(c.members) : empty("Members will be added soon.")));
});
