import { api } from "../api.js";
import { mfaEnroll, mfaFactors, mfaVerify } from "../auth.js";
import { button, el, fail, field, load, portal, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";

const { me, main } = await portal();
const privacy = el("div");
const security = el("section", { class: "panel" });
main.append(title("Privacy and security"), privacy, security);

const CHOICES = [["public", "Anyone, including visitors"], ["members", "Active members only"], ["private", "Only me and authorised administrators"]];

if (me.membership) load(privacy, async () => {
  const p = await api.get("/profiles/me");
  const form = el("form", { class: "panel" }, el("h2", {}, "Who can see your details"), el("div", { class: "grid-form" },
    [["email_visibility", "Contact email"], ["phone_visibility", "Phone"], ["address_visibility", "Address"],
      ["organization_visibility", "Organisation"], ["photo_visibility", "Profile photo"]]
      .map(([n, l]) => field([n, l, "select", { options: CHOICES }], p.privacy[n])),
    field(["listed_publicly", "List me in the public alumni directory (applies to active alumni)", "checkbox", { wide: true }], p.privacy.listed_publicly)),
    button("Save privacy settings", null, { type: "submit" }));
  onSubmit(form, async (data) => { await api.put("/profiles/me/privacy", data); toast("Privacy settings saved"); });
  return form;
});

async function drawSecurity() {
  const heading = el("h2", {}, "Two-step verification");
  try {
    if ((await mfaFactors()).some((f) => f.status === "verified")) {
      security.replaceChildren(heading, el("p", {}, "Two-step verification is on for this account."));
      return;
    }
  } catch (error) {
    security.replaceChildren(heading, el("p", { class: "muted" }, error.message));
    return;
  }
  security.replaceChildren(heading, el("p", {}, "Require a code from an authenticator app when you sign in. Recommended for every administrator."),
    button("Set up two-step verification", async () => {
      try {
        const factor = await mfaEnroll();
        const qr = factor.totp.qr_code.startsWith("data:") ? factor.totp.qr_code : `data:image/svg+xml;utf8,${encodeURIComponent(factor.totp.qr_code)}`;
        const form = el("form", {}, field(["code", "6-digit code from the app", "text", { required: true, max: 6 }]), button("Turn on", null, { type: "submit" }));
        onSubmit(form, async (data) => { await mfaVerify(factor.id, data.code); toast("Two-step verification is on"); drawSecurity(); });
        security.replaceChildren(heading, el("p", {}, "Scan this with your authenticator app, or enter the key by hand."),
          el("img", { src: qr, alt: "Authenticator QR code", width: 180, height: 180 }), el("p", {}, el("code", {}, factor.totp.secret)), form);
      } catch (error) { fail(error); }
    }, { kind: "secondary", iconName: "shield" }));
}
drawSecurity();
