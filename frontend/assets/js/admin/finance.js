import { api } from "../api.js";
import { button, confirmDialog, el, fail, fmtDate, formDialog, load, pager, portal, sentence, table, title, toast } from "../common.js";

const { main } = await portal({ admin: true, permission: "finance.manage" });
const box = el("div");
const today = () => new Date().toLocaleDateString("en-CA");
const money = (v) => `৳ ${Number(v).toLocaleString("en-IN", { minimumFractionDigits: 2 })}`;
const common = () => [["amount", "Amount (BDT)", "number", { required: true, min: 0.01, step: "0.01" }], ["occurred_on", "Date", "date", { required: true, value: today() }], ["note", "Note", "textarea", { wide: true }]];

async function add(kind) {
  const fields = kind === "donations"
    ? [["donor_name", "Donor name", "text", { required: true }], ["member_code", "Member code (optional)"], ["method", "Method", "text", { placeholder: "Cash, bKash, bank" }], ...common()]
    : [["title", "What was paid for", "text", { required: true }], ["category", "Category"], ...common()];
  if (await formDialog(kind === "donations" ? "Record a donation" : "Record an expense", fields, {}, "Record", (d) => api.post(`/finance/${kind}`, d))) { toast("Recorded"); show(); }
}
async function reverse(t) {
  if (!(await confirmDialog("Reverse this entry?", `A matching negative entry will be added for “${t.description}”. The original stays on record.`, "Reverse", true))) return;
  try { await api.post(`/finance/transactions/${t.id}/reverse`); show(); } catch (e) { fail(e); }
}
const show = (page = 1) => load(box, async () => {
  const data = await api.get("/finance", { page });
  return [el("dl", { class: "figures" }, [["Income", data.totals.income], ["Expenses", data.totals.expense], ["Balance", data.totals.balance]].map(([t, v]) => el("div", {}, el("dt", {}, t), el("dd", {}, money(v))))),
    table(["Date", "Description", "Type", "Amount", ""], data.items.map((t) => [fmtDate(t.occurred_on), t.description, sentence(t.kind),
      el("span", { class: t.kind === "expense" ? "money-out" : "" }, money(t.amount)),
      t.reversible && button("Reverse", () => reverse(t), { kind: "secondary", small: true })]), "No transactions recorded yet."), pager(data, show)];
});
main.append(title("Finance", "An append-only ledger of donations and expenses.",
  button("Record donation", () => add("donations"), { iconName: "plus" }),
  button("Record expense", () => add("expenses"), { kind: "secondary", iconName: "plus" }),
  button("Export CSV", () => api.download("/finance/export.csv", "rdwsa-ledger.csv").catch(fail), { kind: "secondary", iconName: "download" })), box);
show();
