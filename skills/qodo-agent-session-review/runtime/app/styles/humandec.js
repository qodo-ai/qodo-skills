/* Human decisions (joined inside package.js at its marker): the flow story's design decisions in Agent decisions' rows
   (dRowHtml, dTab, dAllBtn), with where each instruction came from, whether the code carries it out, and the same filter chips */
const HFKEY = "cockpit:hdecision-filter";
let HF = Object.assign({ src: "all", impl: "all" }, store.get(HFKEY, {}) || {});
const HIMPL = { yes: ["ok", "Implemented"], no: ["bad", "Not as decided"], open: ["", "Not checked"] };
const hImpl = (x) => (x.implemented === true ? "yes" : x.implemented === false ? "no" : "open");
const hSrc = (x) => (x.source && x.source.kind) || "none";
const hSrcCell = (x) => { const s = x.source; if (!s) return '<span class="pkd">—</span>';
  if (s.kind === "prompt") return '<span class="dkind hsrc">Prompt</span>';
  const t = esc(s.title || s.ref || "Linked source");
  return s.url ? `<a class="dkind hsrc ctx" href="${esc(s.url)}" target="_blank" rel="noopener" title="${esc(s.url)}">${t}</a>` : `<span class="dkind hsrc ctx">${t}</span>`; };
const hEv = (x) => (x.ev || []).map((e) => `<code class="hev" title="${esc(shortPr(e.pr))}">${esc(e.path)}:${e.from}${e.to !== e.from ? "–" + e.to : ""}</code>`).join(" ");   // the PR in its tooltip
function bHumanDec() {   // what was chosen, over what, and why; its source and whether it's implemented, each a column and a filter
  const all = behOn() ? FLOW.decisions || [] : []; if (!all.length) return "";
  const uid = (i) => "hd|" + i, cnt = (f) => all.filter(f).length, items = all.map((x, i) => [x, i]);
  const ds = items.filter(([x]) => (HF.src === "all" || hSrc(x) === HF.src) && (HF.impl === "all" || hImpl(x) === HF.impl));
  const seg = (key, label, opts) => `<div class="pviews" role="group" aria-label="${label}">${opts.filter((o) => o[0] === "all" || o[2]).map(([v, t, n]) => `<button class="pv" data-hfilt="${key}:${v}" aria-pressed="${HF[key] === v}">${esc(t)}<span class="dfn">${n}</span></button>`).join("")}</div>`;
  const srcF = seg("src", "Instruction source", [["all", "All", all.length], ["prompt", "Prompt", cnt((x) => hSrc(x) === "prompt")], ["context", "Linked source", cnt((x) => hSrc(x) === "context")], ["none", "No source", cnt((x) => hSrc(x) === "none")]]);
  const implF = seg("impl", "Implemented", [["all", "All", all.length], ["yes", "Implemented", cnt((x) => hImpl(x) === "yes")], ["no", "Not as decided", cnt((x) => hImpl(x) === "no")], ["open", "Not checked", cnt((x) => hImpl(x) === "open")]]);
  const rows = ds.map(([x, i]) => dRowHtml(uid(i), i + 1, x.decision, [hSrcCell(x), HIMPL[hImpl(x)][0] ? pkDot(HIMPL[hImpl(x)]) : `<span class="pkd">${HIMPL.open[1]}</span>`, x.instead ? `<span class="pkd">${md(x.instead)}</span>` : '<span class="pkd">—</span>'],
    () => `<section class="dsec"><h4>Why</h4><p>${md(x.why || "")}</p></section>${x.instead ? `<section class="dsec"><h4>Chosen over</h4><p>${md(x.instead)}</p></section>` : ""}`
      + (hImpl(x) !== "open" || (x.ev || []).length ? `<section class="dsec"><h4>Implemented</h4>${hImpl(x) === "no" ? `<p>${md(x.implemented_why || "")}</p>` : ""}${(x.ev || []).length ? `<p class="dfrom">${hEv(x)}</p>` : ""}</section>` : ""))).join("");
  return `<div class="dfilts">${srcF}${implF}${dAllBtn(ds.map(([, i]) => uid(i)))}</div>${ds.length ? dTab(["Decision", "Source", "Implemented", "Chosen over"], rows).replace('class="pkt-tab dtab"', 'class="pkt-tab dtab hdtab"') : `<p class="muted">No decision matches these filters.</p>`}`;
}
document.addEventListener("click", (e) => { const f = e.target.closest && e.target.closest("[data-hfilt]"); if (!f) return;
  const [k, v] = f.dataset.hfilt.split(":"); HF[k] = v; store.set(HFKEY, HF); keepScroll(() => {}); });
