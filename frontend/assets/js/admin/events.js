import { api } from "../api.js";
import { button, fail, fmtDateTime, infoDialog, table } from "../common.js";
import { contentEditor } from "./content-editor.js";

const local = (v) => v ? new Date(new Date(v).getTime() - new Date(v).getTimezoneOffset() * 60000).toISOString().slice(0, 16) : "";
const iso = (v) => (v ? new Date(v).toISOString() : null);

async function registrations(e) {
  try {
    const rows = await api.get(`/events/${e.id}/registrations`);
    await infoDialog(`Registrations for ${e.title}`, table(["Name", "Member code", "Registered"], rows.map((r) => [r.full_name, r.member_code, fmtDateTime(r.registered_at)]), "No one has registered yet."));
  } catch (error) { fail(error); }
}

contentEditor({
  path: "/events", heading: "Events", noun: "event",
  fields: [["title", "Title", "text", { required: true, wide: true }], ["location", "Location", "text", { required: true, wide: true }],
    ["starts_at", "Starts", "datetime-local", { required: true }], ["ends_at", "Ends", "datetime-local"],
    ["capacity", "Capacity (empty for no limit)", "number", { min: 1 }], ["description", "Description", "textarea", { required: true, wide: true }]],
  columns: [["Starts", (e) => fmtDateTime(e.starts_at)], ["Location", (e) => e.location]],
  toForm: (e) => ({ ...e, starts_at: local(e.starts_at), ends_at: local(e.ends_at) }),
  fromForm: (d) => ({ title: d.title, location: d.location, description: d.description, published: d.published,
    starts_at: iso(d.starts_at), ends_at: iso(d.ends_at), capacity: d.capacity ? Number(d.capacity) : null }),
  extraActions: (e) => button(`Registrations (${e.registrations})`, () => registrations(e), { kind: "secondary", small: true }),
});
