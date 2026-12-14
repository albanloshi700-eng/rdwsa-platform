import { api } from "../api.js";
import { button, el, empty, fmtDate, formDialog, linkButton, load, portal, title, toast } from "../common.js";

const { me, main } = await portal({ admin: true });
const can = (p) => me.permissions.includes(p);
const box = el("div");
main.append(title("Overview", "Live figures from the association’s records.",
  can("members.write") && linkButton("Add member", "/admin/add-member.html", "", "user-plus"),
  can("content.manage") && button("Send announcement", async () => {
    const result = await formDialog("Send an announcement to active members",
      [["title", "Title", "text", { required: true, wide: true }], ["body", "Message", "textarea", { required: true, wide: true, max: 3000 }], ["send_email", "Also send by email", "checkbox", { wide: true }]],
      {}, "Send announcement", (data) => api.post("/notifications/announce", data));
    if (result) toast(`Sent to ${result.recipients} members`);
  }, { kind: "secondary", iconName: "bell" })), box);

load(box, async () => {
  const s = await api.get("/admin/stats");
  const figures = [["Total members", s.total_members], ["Active members", s.active_members], ["Students", s.students], ["Alumni", s.alumni],
    ["Pending invitations", s.pending_invitations], ["Registered users", s.registered_users], ["Upcoming events", s.upcoming_events]];
  return [el("dl", { class: "figures" }, figures.map(([t, n]) => el("div", {}, el("dt", {}, t), el("dd", {}, n)))),
    can("members.read") && el("section", { class: "panel" }, el("h2", {}, "Recent registrations"),
      s.recent_registrations.length
        ? el("ul", { class: "plain" }, s.recent_registrations.map((r) => el("li", {}, el("span", {}, r.full_name), el("span", { class: "muted" }, fmtDate(r.created_at)))))
        : empty("No one has registered yet. Add members, then send them invitations."))];
});
