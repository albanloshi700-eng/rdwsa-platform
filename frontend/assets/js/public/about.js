import { el, load, publicChrome } from "../common.js";

const chrome = publicChrome();
load(document.getElementById("content"), async () => {
  const site = await chrome;
  if (!("mission" in site)) throw new Error("This page could not be loaded. Check your connection.");
  const block = (heading, text, fallback) => el("section", { class: "block article" }, el("h2", {}, heading),
    el("p", { class: text ? "prose" : "muted" }, text || fallback));
  return [
    block("History", site.about_history, "The association’s history has not been published yet."),
    block("Mission", site.mission, "Not published yet."),
    block("Vision", site.vision, "Not published yet."),
    el("section", { class: "block article" }, el("h2", {}, "Objectives"),
      el("ul", {}, (site.objectives || "").split("\n").filter(Boolean).map((o) => el("li", {}, o)))),
    block("Activities", site.activities, "Activities will be listed here soon."),
    block("How we are organised", site.organisation, "Details of the organisation will be added here."),
  ];
});
