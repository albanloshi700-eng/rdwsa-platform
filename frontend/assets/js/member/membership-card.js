import { api } from "../api.js";
import { avatar, badge, button, el, load, portal, sentence, title } from "../common.js";

const { main } = await portal({ memberOnly: true });
const box = el("div");
main.append(title("Membership card", "Scanning the code shows only your name, member code, category and status.",
  button("Print card", () => window.print(), { kind: "secondary", iconName: "download" })), box);
load(box, async () => {
  const c = await api.get("/profiles/me/card");
  return el("article", { class: "id-card" },
    el("header", {}, el("img", { src: "/assets/images/logo.svg", alt: "" }),
      el("div", {}, el("strong", {}, "RDWSA"), el("div", { class: "small" }, "Rangpur Division Students’ Welfare Association"))),
    el("div", { class: "weave" }),
    el("div", { class: "body" }, avatar(c.full_name, c.photo_url, true),
      el("div", {}, el("h2", {}, c.full_name), el("div", {}, sentence(c.category), " member"), c.university && el("div", { class: "muted small" }, c.university))),
    el("div", { class: "foot" }, el("div", {}, el("div", { class: "muted small" }, "Member code"), el("strong", {}, c.member_code), el("div", {}, badge(c.status))),
      el("a", { href: c.verify_url }, el("img", { src: c.qr, alt: "QR code to verify this membership" }))));
});
