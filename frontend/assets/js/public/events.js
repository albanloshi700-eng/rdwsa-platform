import { api } from "../api.js";
import { hasSession } from "../auth.js";
import { button, el, empty, facts, fail, fmtDateTime, linkButton, load, pager, publicChrome, toast } from "../common.js";
import { eventRow } from "./shared.js";

publicChrome();
const box = document.getElementById("content");
const id = new URLSearchParams(location.search).get("id");
let past = false;

const list = (page = 1) => load(box, async () => {
  const data = await api.get("/public/events", { upcoming: !past, page });
  const tabs = el("div", { class: "actions" }, [["Upcoming", false], ["Past", true]].map(([t, v]) =>
    button(t, () => { past = v; list(); }, { kind: past === v ? "" : "secondary", small: true })));
  return [tabs, data.total ? el("div", {}, data.items.map((e) => eventRow(e))) : empty(past ? "No past events yet." : "No upcoming events at the moment."), pager(data, list)];
});

async function registrationArea(event) {
  if (new Date(event.starts_at) <= new Date()) return el("p", { class: "muted" }, "Registration is closed.");
  if (!hasSession()) return linkButton("Sign in to register", `/login.html?next=${encodeURIComponent(location.pathname + location.search)}`);
  try {
    const mine = await api.get("/events/mine/registrations");
    const joined = mine.includes(event.id);
    const b = button(joined ? "Cancel my registration" : "Register for this event", async () => {
      b.disabled = true;
      try {
        if (joined) await api.delete(`/events/${event.id}/register`);
        else await api.post(`/events/${event.id}/register`);
        toast(joined ? "Registration cancelled" : "You are registered");
        detail();
      } catch (error) { fail(error); b.disabled = false; }
    }, { kind: joined ? "secondary" : "" });
    return b;
  } catch (error) {
    return el("p", { class: "muted" }, error.message);
  }
}

function detail() {
  load(box, async () => {
    const e = await api.get(`/public/events/${encodeURIComponent(id)}`);
    document.title = `${e.title} | RDWSA`;
    return el("article", { class: "article" }, el("p", {}, el("a", { href: "/events.html" }, "All events")), el("h2", {}, e.title),
      e.image_url && el("img", { src: e.image_url, alt: "" }),
      el("div", { class: "panel" }, facts([["Starts", fmtDateTime(e.starts_at)], ["Ends", fmtDateTime(e.ends_at)], ["Location", e.location], ["Places", e.capacity || "No limit"]])),
      el("p", { class: "prose" }, e.description), await registrationArea(e));
  });
}
if (id) detail(); else list();
