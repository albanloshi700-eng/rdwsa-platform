import { api } from "../api.js";
import { badge, button, el, fail, field, fmtDateTime, load, pager, portal, table, title, toast } from "../common.js";
import { onSubmit } from "../validation.js";
import { inviteMembers } from "./invite.js";

const { me, main } = await portal({ admin: true, permission: "imports.manage" });
const review = el("div");
const past = el("div");
const get = (path, name) => () => api.download(path, name).catch(fail);

const form = el("form", { class: "panel" },
  el("h2", {}, "1. Choose a file"),
  el("p", {}, "Fill in the template, one member per row. Nothing is saved until you confirm."),
  el("p", { class: "actions" },
    button("CSV template", get("/imports/template.csv", "rdwsa-members-template.csv"), { kind: "secondary", small: true, iconName: "download" }),
    button("Excel template", get("/imports/template.xlsx", "rdwsa-members-template.xlsx"), { kind: "secondary", small: true, iconName: "download" })),
  field(["file", "CSV or XLSX file, up to 5 MB and 5,000 rows", "file", { required: true, accept: ".csv,.xlsx" }]),
  button("Check file", null, { type: "submit", iconName: "upload" }));
onSubmit(form, async () => {
  const batch = await api.upload("/imports", form.elements.file.files[0]);
  show(batch);
  form.reset();
  history();
});

function show(batch) {
  const s = batch.summary;
  const done = batch.status === "completed";
  const rows = el("div");
  let status = "";
  const list = (page = 1) => load(rows, async () => {
    const data = await api.get(`/imports/${batch.id}/rows`, { status, page });
    return [table(["Row", "Name", "Email", "Result", "Notes"], data.items.map((r) => [r.row_number, r.data.full_name, r.data.email, badge(r.status), r.errors.join("; ")]), "No rows with this result."), pager(data, list)];
  });
  const figures = [["Total rows", s.total], done ? ["Imported", s.imported] : ["Ready to import", s.valid],
    ["Duplicates", s.duplicate], ["Invalid", s.invalid], ["Skipped", s.skipped], ["Failed", s.failed]];
  const problems = s.duplicate + s.invalid + s.failed;
  review.replaceChildren(el("section", { class: "panel" },
    el("h2", {}, done ? `Import finished: ${batch.filename}` : `2. Review ${batch.filename}`),
    el("dl", { class: "figures" }, figures.map(([t, n]) => el("div", {}, el("dt", {}, t), el("dd", {}, n)))),
    !done && problems ? el("div", { class: "alert warn" }, "Rows with problems will not be imported. To include them, correct the file and upload it again.") : null,
    el("div", { class: "toolbar" },
      !done && s.valid ? button(`Import ${s.valid} members`, async (e) => {
        const b = e.currentTarget;
        b.disabled = true;
        try { show(await api.post(`/imports/${batch.id}/confirm`)); toast("Import finished"); history(); } catch (error) { fail(error); b.disabled = false; }
      }, { iconName: "check" }) : null,
      problems ? button("Download error report", get(`/imports/${batch.id}/errors.csv`, "rdwsa-import-errors.csv"), { kind: "secondary", iconName: "download" }) : null,
      done && batch.member_ids.length && me.permissions.includes("invitations.manage")
        ? button("Invite imported members", () => inviteMembers(batch.member_ids).catch(fail), { iconName: "send" }) : null),
    field(["rowstatus", "Show rows", "select", { options: [["", "All"], "valid", "imported", "duplicate", "invalid", "failed"] }]),
    rows));
  review.querySelector("select").addEventListener("change", (e) => { status = e.target.value; list(); });
  list();
}

function history() {
  load(past, async () => {
    const items = await api.get("/imports");
    return items.length ? el("section", { class: "panel" }, el("h2", {}, "Recent imports"), table(["File", "When", "Result", ""], items.map((b) => [
      b.filename, fmtDateTime(b.created_at),
      b.status === "completed" ? `${b.summary.imported} of ${b.summary.total} imported` : "Waiting for confirmation",
      button("Open", () => { show(b); review.scrollIntoView(); }, { kind: "secondary", small: true })]))) : null;
  });
}
main.append(title("Import members"), form, review, past);
history();
