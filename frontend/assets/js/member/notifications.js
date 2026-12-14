import { api } from "../api.js";
import { button, el, empty, fail, fmtDateTime, load, pager, portal, title } from "../common.js";

const { main } = await portal();
const box = el("div");
main.append(title("Notifications", null, button("Mark all as read", async () => {
  try { await api.post("/notifications/read-all"); show(); } catch (e) { fail(e); }
}, { kind: "secondary", iconName: "check" })), box);

const show = (page = 1) => load(box, async () => {
  const data = await api.get("/notifications", { page });
  if (!data.total) return empty("You have no notifications. Announcements from the association will appear here.");
  return [el("ul", { class: "plain panel" }, data.items.map((n) => el("li", { class: n.read ? "" : "unread" },
    el("div", {}, el("strong", {}, n.title), el("div", { class: "prose" }, n.body), el("div", { class: "muted small" }, fmtDateTime(n.created_at))),
    !n.read && button("Mark as read", async () => {
      try { await api.post(`/notifications/${n.id}/read`); show(page); } catch (e) { fail(e); }
    }, { kind: "secondary", small: true })))), pager(data, show)];
});
show();
