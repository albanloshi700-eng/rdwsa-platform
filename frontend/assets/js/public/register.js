import { api } from "../api.js";
import { button, el, field, linkButton } from "../common.js";
import { onSubmit } from "../validation.js";

const box = document.getElementById("content");
const token = new URLSearchParams(location.hash.slice(1)).get("token");
// Remove the secret from the address bar and history.
if (token) history.replaceState(null, "", location.pathname);

const check = el("form", {},
  !token && field(["secret", "Invitation code", "text", { required: true, placeholder: "RDW-XXXX-XXXX-XXXX", autocomplete: "off" }]),
  field(["email", "Email address that was invited", "email", { required: true, autocomplete: "email" }]),
  button("Check invitation", null, { type: "submit" }));

onSubmit(check, async (data) => {
  const secret = token || data.secret;
  const invite = await api.post("/auth/invitations/check", { secret, email: data.email });
  const form = el("form", {},
    field(["password", "Password", "password", { required: true, minlength: 10, max: 72, autocomplete: "new-password", hint: "At least 10 characters." }]),
    field(["again", "Repeat password", "password", { required: true, autocomplete: "new-password" }]),
    button("Create account", null, { type: "submit" }));
  onSubmit(form, async (p) => {
    if (p.password !== p.again) throw new Error("The two passwords do not match.");
    const result = await api.post("/auth/register", { secret, email: invite.email, password: p.password });
    box.replaceChildren(el("h1", {}, "Check your email"), el("p", {}, result.message), linkButton("Go to sign in", "/login.html"));
  });
  box.replaceChildren(el("h1", {}, `Welcome, ${invite.full_name}`), el("p", { class: "muted" }, `Set a password for ${invite.email}.`), form);
});

box.append(el("h1", {}, "Create your account"),
  el("p", { class: "muted" }, token ? "Confirm the email address this invitation was sent to." : "Enter the code from your invitation."),
  check, el("p", { class: "small" }, "Already registered? ", el("a", { href: "/login.html" }, "Sign in")));
