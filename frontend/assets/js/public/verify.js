import { api } from "../api.js";
import { badge, brand, el, facts, load, sentence } from "../common.js";

const main = document.getElementById("main");
const box = el("div");
main.append(el("div", { class: "verify" }, brand(), el("h1", {}, "Membership check"), box));
const token = new URLSearchParams(location.hash.slice(1)).get("t");
load(box, async () => {
  if (!token) throw new Error("Scan the code on a membership card to check it.");
  const m = await api.get(`/public/verify/${encodeURIComponent(token)}`);
  return el("div", { class: "panel" }, facts([["Name", m.full_name], ["Member code", m.member_code],
    ["Category", sentence(m.category)], ["Status", badge(m.status)]]));
});
