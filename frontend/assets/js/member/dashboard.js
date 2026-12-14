import { api } from "../api.js";
import { badge, el, empty, facts, fmtDate, linkButton, load, portal, sentence, title } from "../common.js";

const { me, main } = await portal({ memberOnly: true });
const box = el("div");
main.append(title(`Welcome, ${me.full_name}`), box);
load(box, async () => {
  const [profile, notes, events, news] = await Promise.all([
    me.membership ? api.get("/profiles/me") : null, api.get("/notifications", { size: 4 }),
    api.get("/public/events", { size: 3 }), api.get("/public/news", { size: 3 })]);
  const panel = (heading, ...body) => el("section", { class: "panel" }, el("h2", {}, heading), body);
  const listOr = (items, text, row) => items.length ? el("ul", { class: "plain" }, items.map((i) => el("li", {}, row(i)))) : empty(text);
  return el("div", { class: "columns" },
    profile && panel("Your membership",
      facts([["Member code", profile.member_code], ["Category", sentence(profile.category)], ["Status", badge(profile.status)]]),
      el("p", {}, el("label", { for: "completion" }, `Profile ${profile.completion}% complete`),
        el("progress", { id: "completion", class: "meter", max: 100, value: profile.completion })),
      profile.missing.length ? el("p", { class: "muted small" }, `Still to add: ${profile.missing.join(", ")}.`) : null,
      el("div", { class: "actions" }, linkButton("Edit profile", "/member/edit-profile.html", "sm"),
        linkButton("Membership card", "/member/membership-card.html", "secondary sm"),
        profile.status === "active" && linkButton("Find members", "/member/directory.html", "secondary sm"),
        linkButton("Privacy settings", "/member/privacy-settings.html", "secondary sm"))),
    panel(notes.unread ? `Notifications (${notes.unread} unread)` : "Notifications",
      listOr(notes.items, "You have no notifications.", (n) => el("div", {}, el("strong", {}, n.title), el("div", { class: "small" }, n.body))),
      el("p", {}, el("a", { href: "/member/notifications.html" }, "All notifications"))),
    panel("Upcoming events", listOr(events.items, "No upcoming events.", (e) =>
      [el("a", { href: `/events.html?id=${e.id}` }, e.title), el("span", { class: "muted small" }, fmtDate(e.starts_at))])),
    panel("Recent announcements", listOr(news.items, "No announcements yet.", (n) =>
      [el("a", { href: `/news.html?id=${n.id}` }, n.title), el("span", { class: "muted small" }, fmtDate(n.published_at))])));
});
