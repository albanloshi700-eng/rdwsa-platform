import { avatar, el, fmtDate, linkButton } from "../common.js";

export const storyCard = (n) => el("article", { class: "story" },
  n.image_url && el("img", { src: n.image_url, alt: "", loading: "lazy" }),
  el("h3", {}, el("a", { href: `/news.html?id=${n.id}` }, n.title)),
  el("p", { class: "muted small" }, fmtDate(n.published_at)),
  el("p", {}, n.body.length > 160 ? `${n.body.slice(0, 157).trimEnd()}…` : n.body));

export const eventRow = (e, action) => {
  const d = new Date(e.starts_at);
  return el("article", { class: "event-row" },
    el("div", { class: "event-date" }, el("b", {}, d.getDate()), d.toLocaleDateString("en-GB", { month: "short", year: "numeric" })),
    el("div", {}, el("h3", {}, el("a", { href: `/events.html?id=${e.id}` }, e.title)),
      el("p", { class: "muted" }, `${d.toLocaleTimeString("en-GB", { hour: "numeric", minute: "2-digit", hour12: true })}, ${e.location}`)),
    action || linkButton("Details", `/events.html?id=${e.id}`, "secondary sm"));
};

export const committeeCards = (members) => el("div", { class: "cards" }, members.map((m) =>
  el("article", { class: "person" }, avatar(m.name, m.photo_url), el("div", {}, el("h3", {}, m.name), el("p", {}, m.designation),
    m.note && el("p", { class: "muted small" }, m.note)))));

