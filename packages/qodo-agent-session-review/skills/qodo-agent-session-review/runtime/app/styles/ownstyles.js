/* ---------- your own styles: the "Create your style" wizard, and the Layout Marketplace's picks (ck:create, ck:recipe) ---------- */
// inlined into package.js at its OWNSTYLES marker (keeps package.js under the 512 KiB limit)
/* the style wizard: describe it (Claude arranges) or arrange it yourself; the page behind is the preview ---------- */
const W = { open: false, step: "start", base: "focus", draft: null, text: "", msg: "", busy: false, ask: "", req: null, ctl: null, poll: 0 };
const EXAMPLES = ["Only what could block the merge", "For a PM: why and what, no code", "Everything on one page, compact", "Code first: the walkthrough and changes up front"];
let SAMPLE_P = null;   // the page's "ask Claude", when it is a Claude artifact; null everywhere else
const sampler = () => SAMPLE_P || (SAMPLE_P = window.claude && typeof window.claude.use === "function"
  ? window.claude.use("sample").catch(() => null) : Promise.resolve(null));
const clone = (r) => JSON.parse(JSON.stringify(r));
function openWizard() {
  if (ASK.open) askHide();   // both live on the right: one at a time
  W.open = true; W.step = "start"; W.base = RECIPE.id; W.draft = null; W.msg = ""; W.ask = ""; W.busy = false;
  sampler().then((s) => { W.canSample = !!s; if (W.open) drawWz(); });
  drawWz();
}
function closeWizard() {
  if (W.ctl) W.ctl.abort(); clearInterval(W.poll); W.open = false; DRAFT = null;
  const el = $("#wz"); if (el) el.remove(); document.body.classList.remove("wz-open");
  render(); drawHead();
}
function preview() { const r = cleanRecipe(W.draft); if (r) DRAFT = r; keepScroll(() => {}); }
const seg = (key, opts, cur) => `<div class="bviews wz-seg" role="group">${opts.map(([v, t]) => `<button class="bv" data-wz="set:${key}:${v}" aria-selected="${cur === v}">${t}</button>`).join("")}</div>`;
function wzHtml() {
  const head = (back) => `<div class="wz-h">${back ? `<button class="wz-ic" data-wz="${back}" aria-label="Back">←</button>` : ""}<b>Create your style</b><button class="wz-ic" data-wz="close" aria-label="Close">✕</button></div>`;
  const msg = W.msg ? `<p class="wz-msg">${md(W.msg)}</p>` : "";
  const ask = W.ask ? `<div class="wz-ask"><code>${esc(W.ask)}</code><button class="btn sm" data-wz="copy">Copy</button></div>` : "";
  if (W.step === "start") {
    const bases = [FOCUS].concat(KIT.recipes().map(cleanRecipe).filter(Boolean));
    return head() + `<p class="wz-p">A style picks which parts of a review you see, in what order, in tabs or on one page. It works on every review.</p>
      <label class="wz-l">Start from <select data-wz-base>${bases.map((r) => `<option value="${esc(r.id)}"${r.id === W.base ? " selected" : ""}>${esc(r.name)}</option>`).join("")}</select></label>
      <button class="wz-card" data-wz="describe"><b>Describe it</b><span>Say how you like to review, and Claude arranges the parts.</span></button>
      <button class="wz-card" data-wz="remix"><b>Arrange it</b><span>Pick the parts, put them in order, group them into tabs.</span></button>`;
  }
  if (W.step === "describe") {
    const how = W.canSample ? "Claude answers right here, on your own Claude account." : KIT.served ? "Claude Code makes it: you get one line to paste, and this page picks up the result." : "You get one line to paste into Claude Code, where this review was made.";
    return head("start") + `<label class="wz-l" for="wz-text">How do you like to review?</label>
      <textarea id="wz-text" data-wz-text rows="5" placeholder="e.g. Risk first: what blocks the merge, then the findings, then the code. No stories.">${esc(W.text)}</textarea>
      <div class="wz-chips">${EXAMPLES.map((x, i) => `<button class="wz-chip" data-wz="ex:${i}">${esc(x)}</button>`).join("")}</div>
      <div class="wz-row"><button class="btn pri" data-wz="make"${W.busy ? " disabled" : ""}>${W.busy ? "Thinking…" : "Make it"}</button>${W.busy && W.ctl ? `<button class="btn" data-wz="stop">Stop</button>` : ""}</div>
      ${msg}${ask}<p class="wz-fine">${how}</p>`;
  }
  if (W.step === "saved") return head() + msg + ask + `<div class="wz-row"><button class="btn pri" data-wz="close">Done</button></div>`;
  const d = W.draft, page = d.layout === "page", used = new Set(d.tabs.flatMap((t) => t.blocks)), unused = Object.keys(BLOCKS).filter((b) => !used.has(b));
  const tabHtml = (t, i) => `<div class="wz-tab">${page ? "" : `<div class="wz-th"><input data-wz-tlabel="${i}" value="${esc(t.label)}" aria-label="Tab name"><button class="wz-ic" data-wz="tdel:${i}" aria-label="Remove tab" title="Remove tab">✕</button></div>`}
    <ol>${t.blocks.map((b, j) => `<li><span title="${esc(BLOCKS[b].what)}">${esc(BLOCKS[b].label)}</span>
      <button class="wz-ic" data-wz="mv:${i}:${j}:-1" aria-label="Up"${j ? "" : " disabled"}>↑</button><button class="wz-ic" data-wz="mv:${i}:${j}:1" aria-label="Down"${j < t.blocks.length - 1 ? "" : " disabled"}>↓</button>
      ${!page && d.tabs.length > 1 ? `<select data-wz-move="${i}:${j}" aria-label="Move to tab"><option value="">Move…</option>${d.tabs.map((x, k) => k === i ? "" : `<option value="${k}">${esc(x.label)}</option>`).join("")}</select>` : ""}
      <button class="wz-ic" data-wz="rm:${i}:${j}" aria-label="Hide ${esc(BLOCKS[b].label)}">✕</button></li>`).join("")}</ol>
    ${unused.length ? `<select class="wz-add" data-wz-add="${i}"><option value="">＋ Add a part</option>${unused.map((b) => `<option value="${b}">${esc(BLOCKS[b].label)}</option>`).join("")}</select>` : ""}</div>`;
  return head("start") + msg + `<label class="wz-l">Name <input data-wz-name value="${esc(d.name)}"></label>
    <div class="wz-k">Layout</div>${seg("layout", [["tabs", "Tabs"], ["page", "One page"]], d.layout)}
    ${d.tabs.map(tabHtml).join("")}${!page && d.tabs.length < 6 ? `<button class="wz-more" data-wz="tadd">＋ Add a tab</button>` : ""}
    <div class="wz-k">Density</div>${seg("density", [["calm", "Calm"], ["compact", "Compact"]], d.density)}
    <div class="wz-k">Accent</div><div class="wz-sw">${Object.entries(ACCENTS).map(([k, c]) => `<button data-wz="set:accent:${k}" aria-label="${k}" aria-pressed="${d.accent === k}" style="--c:${c}"></button>`).join("")}</div>
    <div class="wz-k">The brief opens on</div>${seg("brief", [["line", "One line"], ["why", "Why"], ["what", "What"], ["how", "How"]], d.brief)}
    <div class="wz-row wz-foot"><button class="btn pri" data-wz="save">Save style</button><button class="btn" data-wz="close">Cancel</button></div>`;
}
function drawWz() {
  let el = $("#wz");
  if (!el) { el = document.createElement("aside"); el.id = "wz"; el.setAttribute("role", "dialog"); el.setAttribute("aria-label", "Create your style"); document.body.appendChild(el); }
  const f = document.activeElement && document.activeElement.closest && document.activeElement.closest("#wz") ? (document.activeElement.dataset.wz || null) : null;
  el.innerHTML = wzHtml(); document.body.classList.add("wz-open");
  const back = f && el.querySelector(`[data-wz="${CSS.escape(f)}"]`); if (back) back.focus();
}
function describePrompt(text) {
  const base = cleanRecipe(W.draft) || findRecipe(W.base) || FOCUS;
  return `You arrange a code-review page from parts. Reply with only one JSON object, no other text:
{"name": "2-4 word name", "about": "one sentence: who it is for and what it puts first", "layout": "tabs" or "page",
 "tabs": [{"label": "short tab label", "blocks": ["block ids"]}], "density": "calm" or "compact",
 "accent": "purple" | "blue" | "green" | "amber" | "rose", "brief": "line" | "why" | "what" | "how"}
The parts (use each at most once, in reading order; leave out what the reader doesn't want):
${Object.entries(BLOCKS).map(([k, b]) => `- ${k}: ${b.what}`).join("\n")}
Rules: 1-6 tabs; with "page", put every part in one tab. Keep "review" unless the reader asks to drop it. "brief" is the
opening sentence the page leads with. Name it after how it reads, not after this review.
The arrangement to start from: ${JSON.stringify({ layout: base.layout, tabs: base.tabs, density: base.density, accent: base.accent, brief: base.brief })}
What the reader wants: ${text.slice(0, 1500)}`;
}
const SAMPLE_MSG = { not_granted: "Claude wasn't allowed for this page. Arrange it yourself instead.", sampling_disabled: "Claude isn't available on this account. Arrange it yourself instead.",
  rate_limited: "Too many asks for now. Try again in a little while.", refused: "Claude declined that one. Try saying it differently.", invalid_json: "Claude's answer wasn't a style. Try again, or say it more simply.",
  session_expired: "Sign in to Claude again, then try.", cancelled: "" };
async function make() {
  const text = W.text.trim(); if (!text) { W.msg = "Say how you like to review first."; return drawWz(); }
  W.msg = ""; W.ask = "";
  const sample = await sampler();
  if (sample) {
    const ctl = (W.ctl = new AbortController()); W.busy = true; drawWz();
    try {
      const r = cleanRecipe(await sample.json(describePrompt(text), { signal: ctl.signal }));
      if (!W.open || W.ctl !== ctl) return;   // closed or asked again while Claude answered
      if (!r) throw { code: "invalid_json" };
      W.draft = r; W.editing = null; W.step = "remix"; W.msg = `Claude's arrangement${r.about ? `: ${r.about.replace(/\.$/, "")}` : ""}. Change anything, then save.`; preview();
    } catch (e) { if (!W.open || W.ctl !== ctl) return; W.msg = SAMPLE_MSG[e && e.code] ?? "Something went wrong asking Claude. Try again."; }
    W.busy = false; W.ctl = null; return drawWz();
  }
  if (KIT.served) {
    try {
      const res = await (await fetch("/api/recipe-request", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, base: findRecipe(W.base) || FOCUS }) })).json();
      if (res.error) throw new Error(res.error);
      W.ask = res.ask; W.req = res.request.id; W.msg = "Paste this into Claude Code. This page picks up the style when it's ready.";
      clearInterval(W.poll); W.poll = setInterval(async () => {
        if (!W.open) return clearInterval(W.poll);
        try { const j = await (await fetch("/api/recipes")).json(); const hit = (j.recipes || []).find((r) => r.request === W.req);
          if (hit) { clearInterval(W.poll); W.draft = cleanRecipe(hit); W.editing = { id: hit.id, name: hit.name, draft: true }; W.step = "remix"; W.ask = ""; W.msg = `Claude Code's arrangement${hit.about ? `: ${hit.about.replace(/\.$/, "")}` : ""}. Change anything, then save.`; preview(); drawWz(); } } catch (_) {}
      }, 4000);
    } catch (e) { W.msg = `Couldn't send it: ${e.message}`; }
    return drawWz();
  }
  W.ask = `/review-prs make my review style for review session ${C.session || ""}: ${text}`; W.msg = "Paste this into Claude Code, where this review was made.";
  drawWz();
}
function styleId(r) {   // editing keeps the style's id (a Claude Code draft keeps it through a rename); anything else gets its own
  const ed = W.editing, taken = new Set(["focus", "merge-risk"].concat(KIT.recipes().map((x) => x.id)));
  if (ed && (ed.draft || ed.name === r.name)) return ed.id;
  let id = rslug(r.name), n = 2; while (taken.has(id)) id = `${rslug(r.name)}-${n++}`;
  return id;
}
async function saveStyle() {
  let r = cleanRecipe(W.draft); if (!r) { W.msg = "A style needs a name and at least one part."; return drawWz(); }
  r = { ...r, id: styleId(r) };
  let where = "in this browser", kept = false;
  if (KIT.served) {   // the server's copy is the one: a browser copy would hide later updates from Claude Code
    try { const j = await (await fetch("/api/recipes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ recipe: r }) })).json();
      if (j.error) throw new Error(j.error); r = cleanRecipe(j.recipe) || r; kept = true; where = "with your reviews, for every review";
      KIT.host.recipes = (KIT.host.recipes || []).filter((x) => x.id !== r.id).concat([r]); } catch (e) { where = `in this browser (the server said: ${e.message})`; }
  }
  if (!kept) { const local = store.get(KIT.RECIPES, []).filter((x) => x && x.id !== r.id); local.push(r); store.set(KIT.RECIPES, local); }
  S.bview = undefined; save();
  RECIPE = r; DRAFT = null; store.set(KIT.ACTIVE, r.id);
  W.step = "saved"; W.msg = `**${r.name}** is saved ${where}. It's under Your own styles in the Layout Marketplace.`;
  W.ask = kept ? "" : `/review-prs save my review style: ${JSON.stringify(r)}`;
  if (W.ask) W.msg += " To keep it for every review, paste this into Claude Code:";
  render(); drawHead(); drawWz();
}
function wzAct(a) {
  const d = W.draft, [k, x, y, z] = a.split(":");
  if (k === "close") return closeWizard();
  if (k === "start") { W.step = "start"; W.msg = ""; W.ask = ""; DRAFT = null; render(); return drawWz(); }
  if (k === "describe") { W.step = "describe"; W.editing = null; W.draft = clone(findRecipe(W.base) || FOCUS); drawWz(); const t = $("#wz-text"); if (t) t.focus(); return; }
  if (k === "remix") { const b = clone(findRecipe(W.base) || FOCUS); W.editing = b.id === "focus" ? null : { id: b.id, name: b.name }; W.draft = b.id === "focus" ? { ...b, id: undefined, name: "My style" } : b; W.step = "remix"; W.msg = ""; preview(); return drawWz(); }
  if (k === "ex") { W.text = EXAMPLES[+x]; drawWz(); const t = $("#wz-text"); if (t) { t.focus(); t.setSelectionRange(t.value.length, t.value.length); } return; }
  if (k === "make") return make();
  if (k === "stop") { if (W.ctl) W.ctl.abort(); return; }
  if (k === "copy") { try { navigator.clipboard.writeText(W.ask).then(() => { W.msg = "Copied. Paste it into Claude Code."; drawWz(); }); } catch (_) {} return; }
  if (k === "save") return saveStyle();
  if (!d) return;
  if (k === "set") {
    if (x === "layout" && y !== d.layout) {
      d.tabs = y === "page" ? [{ label: d.name, blocks: d.tabs.flatMap((t) => t.blocks) }]
        : (() => { const all = d.tabs.flatMap((t) => t.blocks), ov = all.filter((b) => OVERVIEWISH.includes(b));
            return (ov.length ? [{ label: "Overview", blocks: ov }] : []).concat(all.filter((b) => !OVERVIEWISH.includes(b)).map((b) => ({ label: BLOCKS[b].label, blocks: [b] }))); })();
    }
    d[x] = y;
    if (x === "brief") { S.bview = undefined; save(); }   // preview the style's opening reading, not the last one picked
  }
  if (k === "mv") { const t = d.tabs[+x], j = +y, n = j + +z; [t.blocks[j], t.blocks[n]] = [t.blocks[n], t.blocks[j]]; }
  if (k === "rm") { d.tabs[+x].blocks.splice(+y, 1); d.tabs = d.tabs.filter((t) => t.blocks.length); if (!d.tabs.length) d.tabs = [{ label: "Overview", blocks: ["brief"] }]; }
  if (k === "tdel") { const [gone] = d.tabs.splice(+x, 1); if (!d.tabs.length) d.tabs = [{ label: "Overview", blocks: [] }]; d.tabs[0].blocks.push(...gone.blocks); }
  if (k === "tadd") d.tabs.push({ label: "New tab", blocks: [] });
  preview(); drawWz();
}
document.addEventListener("click", (e) => { const b = e.target.closest("#wz [data-wz]"); if (b && !b.disabled) { e.preventDefault(); wzAct(b.dataset.wz); } });
document.addEventListener("change", (e) => {
  const t = e.target; if (!t.closest || !t.closest("#wz")) return; const d = W.draft;
  if (t.dataset.wzBase !== undefined) { W.base = t.value; return; }
  if (!d) return;
  if (t.dataset.wzMove && t.value !== "") { const [i, j] = t.dataset.wzMove.split(":").map(Number), [b] = d.tabs[i].blocks.splice(j, 1); d.tabs[+t.value].blocks.push(b); d.tabs = d.tabs.filter((x) => x.blocks.length); }
  else if (t.dataset.wzAdd !== undefined && t.value) d.tabs[+t.dataset.wzAdd].blocks.push(t.value);
  else return;
  preview(); drawWz();
});
document.addEventListener("input", (e) => {
  const t = e.target; if (!t.closest || !t.closest("#wz")) return;
  if (t.dataset.wzText !== undefined) { W.text = t.value; return; }
  if (!W.draft) return;
  if (t.dataset.wzName !== undefined) W.draft.name = t.value;
  else if (t.dataset.wzTlabel !== undefined) W.draft.tabs[+t.dataset.wzTlabel].label = t.value;
  else return;
  const r = cleanRecipe(W.draft); if (r) { DRAFT = r; keepScroll(() => {}); }   // the tabs above update; the field keeps focus
});
document.addEventListener("keydown", (e) => {
  if (!W.open) return;
  if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); return closeWizard(); }
  if (e.key === "Enter" && !e.shiftKey && e.target.dataset && e.target.dataset.wzText !== undefined) { e.preventDefault(); make(); }
}, true);
window.addEventListener("ck:create", () => { if (LD) lDialog(null); openWizard(); });
window.addEventListener("ck:recipe", (e) => { if (LD) lDialog(null); RECIPE = findRecipe(e.detail) || layoutRecipe(); store.set(KIT.ACTIVE, RECIPE.id === "package-layout" ? null : RECIPE.id); S.bview = undefined; save(); render(); drawHead(); window.scrollTo({ top: 0 }); });
