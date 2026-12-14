import { api } from "../api.js";
import { el, empty, fmtDate, load, pager, publicChrome } from "../common.js";
import { storyCard } from "./shared.js";

publicChrome();
const box = document.getElementById("content");
const id = new URLSearchParams(location.search).get("id");
const list = (page = 1) => load(box, async () => {
  const data = await api.get("/public/news", { page });
  if (!data.total) return empty("No news has been published yet.");
  return [el("div", { class: "cards" }, data.items.map(storyCard)), pager(data, list)];
});
if (id) {
  load(box, async () => {
    const n = await api.get(`/public/news/${encodeURIComponent(id)}`);
    document.title = `${n.title} | RDWSA`;
    return el("article", { class: "article" }, el("p", {}, el("a", { href: "/news.html" }, "All news")), el("h2", {}, n.title),
      el("p", { class: "muted" }, `Published ${fmtDate(n.published_at)}`), n.image_url && el("img", { src: n.image_url, alt: "" }),
      el("p", { class: "prose" }, n.body));
  });
} else list();
