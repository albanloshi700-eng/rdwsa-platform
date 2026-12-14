// List, create, edit, publish and delete for news and events.
import { api } from "../api.js";
import { badge, button, confirmDialog, el, fail, formDialog, load, pager, portal, table, title, toast } from "../common.js";

export async function contentEditor({ path, heading, noun, fields, columns, toForm, fromForm, extraActions }) {
  const { main } = await portal({ admin: true, permission: "content.manage" });
  const box = el("div");
  const allFields = [...fields, ["image", "Image (JPG, PNG or WebP, up to 3 MB)", "file", { wide: true, accept: "image/jpeg,image/png,image/webp" }],
    ["published", "Published on the public website", "checkbox", { wide: true }]];

  async function edit(item) {
    let id = item?.id;
    const done = await formDialog(`${item ? "Edit" : "New"} ${noun}`, allFields, item ? toForm(item) : {}, "Save", async (data, form) => {
      const body = fromForm(data);
      // Remember the new id so a failed image upload cannot create a second copy on retry.
      const saved = id ? await api.put(`${path}/${id}`, body) : await api.post(path, body);
      id = saved.id;
      const file = form.elements.image.files[0];
      if (file) await api.upload(`${path}/${id}/image`, file);
    });
    if (done) toast(`${noun[0].toUpperCase()}${noun.slice(1)} saved`);
    show();
  }
  async function remove(item) {
    if (!(await confirmDialog(`Delete this ${noun}?`, item.title, "Delete", true))) return;
    try { await api.delete(`${path}/${item.id}`); toast("Deleted"); show(); } catch (e) { fail(e); }
  }
  const show = (page = 1) => load(box, async () => {
    const data = await api.get(path, { page });
    return [table(["Title", ...columns.map((c) => c[0]), "State", ""], data.items.map((i) => [
      el("strong", {}, i.title), ...columns.map((c) => c[1](i)), badge(i.published ? "published" : "draft"),
      el("div", { class: "actions" }, button("Edit", () => edit(i), { kind: "secondary", small: true }),
        extraActions?.(i), button("Delete", () => remove(i), { kind: "danger", small: true }))]), `No ${noun} has been created yet.`), pager(data, show)];
  });
  main.append(title(heading, null, button(`New ${noun}`, () => edit(null), { iconName: "plus" })), box);
  show();
}
