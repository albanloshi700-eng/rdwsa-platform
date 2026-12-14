import { api } from "../api.js";
import { el, empty, linkButton, load, personCard, publicChrome } from "../common.js";
import { committeeCards, eventRow, storyCard } from "./shared.js";

const section = (title, more, href, body) => el("section", { class: "block" },
  el("div", { class: "section-head" }, el("h2", {}, title), more && el("a", { href }, more)), body);

const chrome = publicChrome();
load(document.getElementById("content"), async () => {
  const [site, stats, committee, news, events, alumni] = await Promise.all([
    chrome, api.get("/public/stats"), api.get("/public/committees/current"), api.get("/public/news", { size: 3 }),
    api.get("/public/events", { size: 3 }), api.get("/public/alumni", { size: 6 })]);
  const figures = [["Active members", stats.members], ["Alumni", stats.alumni], ["Current students", stats.students],
    ["Universities", stats.universities]].filter(([, n]) => n > 0);
  return [
    figures.length && el("dl", { class: "stats" }, figures.map(([t, n]) => el("div", {}, el("dt", {}, t), el("dd", {}, n.toLocaleString("en"))))),
    el("section", { class: "block split" },
      el("div", {}, el("h2", {}, "Our mission"), el("p", { class: "prose" }, site.mission || "")),
      el("div", {}, el("h2", {}, "Our vision"), el("p", { class: "prose" }, site.vision || ""))),
    committee?.members.length && section("Executive committee", "All committees", "/committee.html",
      committeeCards(committee.members.slice(0, 6))),
    section("Latest news", "All news", "/news.html",
      news.items.length ? el("div", { class: "cards" }, news.items.map(storyCard)) : empty("No news has been published yet.")),
    section("Upcoming events", "All events", "/events.html",
      events.items.length ? el("div", {}, events.items.map((e) => eventRow(e))) : empty("No upcoming events at the moment.")),
    alumni.items.length && section("Alumni", "Search the directory", "/alumni.html",
      el("div", { class: "cards" }, alumni.items.map((a) => personCard(a)))),
    el("section", { class: "cta" },
      el("div", {}, el("h2", {}, "Already a member?"), el("p", {}, "Accounts are by invitation. If you have one, create your account here.")),
      el("div", { class: "actions" }, linkButton("Use my invitation", "/register.html"), linkButton("Ask for an invitation", "/contact.html", "secondary"))),
  ];
});
