import { api } from "../api.js";
import { button, el, facts, field, publicChrome } from "../common.js";
import { onSubmit } from "../validation.js";

const box = document.getElementById("content");
const form = el("form", {},
  field(["name", "Your name", "text", { required: true, autocomplete: "name" }]),
  field(["email", "Email address", "email", { required: true, autocomplete: "email" }]),
  field(["subject", "Subject", "text", { required: true, max: 200 }]),
  field(["message", "Message", "textarea", { required: true, minlength: 10, max: 3000 }]),
  el("div", { class: "hp", "aria-hidden": "true" }, el("input", { name: "website", tabindex: "-1", autocomplete: "off" })),
  button("Send message", null, { type: "submit", iconName: "send" }));
const info = el("div");
box.append(el("div", { class: "split" }, el("div", {}, el("h2", {}, "Send a message"), form), info));
onSubmit(form, async (data) => {
  const result = await api.post("/public/contact", data);
  form.replaceChildren(el("div", { class: "alert ok", role: "status" }, result.message));
});

publicChrome().then((site) => {
  const socials = [["Facebook", site.facebook_url], ["LinkedIn", site.linkedin_url], ["YouTube", site.youtube_url]]
    .filter(([, u]) => u?.startsWith("https://"));
  info.append(el("h2", {}, "Find us"), facts([["Address", site.contact_address], ["Email", site.contact_email], ["Phone", site.contact_phone]]),
    socials.length ? el("p", { class: "actions" }, socials.map(([t, u]) => el("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, t))) : null,
    site.contact_address ? el("p", {}, el("a", { target: "_blank", rel: "noopener noreferrer",
      href: `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(site.contact_address)}` }, "Open the address in Google Maps")) : "");
});
