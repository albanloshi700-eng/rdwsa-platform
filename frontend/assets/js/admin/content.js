import { api } from "../api.js";
import { button, el, field, load, portal, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";

const { main } = await portal({ admin: true, permission: "content.manage" });
const box = el("div");
const long = { wide: true };
const FIELDS = [["about_history", "Association history", "textarea", long], ["mission", "Mission", "textarea", long], ["vision", "Vision", "textarea", long],
  ["objectives", "Objectives, one per line", "textarea", long], ["activities", "Activities", "textarea", long], ["organisation", "Organisational information", "textarea", long],
  ["contact_email", "Contact email", "email"], ["contact_phone", "Contact phone", "tel"], ["contact_address", "Address", "textarea", long],
  ["facebook_url", "Facebook link", "url"], ["linkedin_url", "LinkedIn link", "url"], ["youtube_url", "YouTube link", "url"]];
main.append(title("Website content", "Shown on the public website."), box);
load(box, async () => {
  const site = await api.get("/public/site");
  const form = el("form", { class: "panel" }, el("div", { class: "grid-form" }, FIELDS.map((f) => field(f, site[f[0]]))),
    button("Save content", null, { type: "submit" }));
  onSubmit(form, async (data) => {
    await api.put("/admin/site-content", { values: Object.fromEntries(Object.entries(data).map(([k, v]) => [k, v ?? ""])) });
    toast("Website content saved");
  });
  return form;
});
