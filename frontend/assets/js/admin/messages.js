import { api } from "../api.js";
import { button, el, empty, fail, fmtDateTime, load, pager, portal, title } from "../common.js";

const { main } = await portal({ admin: true, permission: "messages.read" });
const box = el("div");
main.append(title("Messages", "Sent through the public contact form."), box);
const show = (page = 1) => load(box, async () => {
  const data = await api.get("/admin/messages", { page });
  if (!data.total) return empty("No messages yet.");
  return [el("ul", { class: "plain panel" }, data.items.map((m) => el("li", { class: m.handled ? "" : "unread" },
    el("div", {}, el("strong", {}, m.subject), el("div", { class: "muted small" }, `${m.name}, `, el("a", { href: `mailto:${m.email}` }, m.email), `, ${fmtDateTime(m.created_at)}`), el("p", { class: "prose" }, m.message)),
    !m.handled && button("Mark handled", async () => {
      try { await api.post(`/admin/messages/${m.id}/handled`); show(page); } catch (e) { fail(e); }
    }, { kind: "secondary", small: true })))), pager(data, show)];
});
show();
