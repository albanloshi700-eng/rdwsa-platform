import { fmtDate } from "../common.js";
import { contentEditor } from "./content-editor.js";

contentEditor({
  path: "/news", heading: "News", noun: "news item",
  fields: [["title", "Title", "text", { required: true, wide: true }], ["body", "Text", "textarea", { required: true, wide: true, rows: 10 }]],
  columns: [["Published on", (n) => fmtDate(n.published_at)]],
  toForm: (n) => n,
  fromForm: (d) => ({ title: d.title, body: d.body, published: d.published }),
});
