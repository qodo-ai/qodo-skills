/* ---------- Pre-PR: a local branch in prs[] (kind "branch"), and the request the page queues for the coding agent ---------- */
// inlined into package.js at its SCOPE marker (keeps package.js under the 512 KiB limit)
function isBr(p) { return !!p && (typeof p === "string" ? p.includes("@") && !p.includes("#") : p.kind === "branch"); }
function scopeCount(ps) {   // "2 PRs · 1 local branch"
  const b = ps.filter(isBr).length, n = ps.length - b;
  return [(n || !b) && pl(n, "PR"), b && `${b} local branch${b === 1 ? "" : "es"}`].filter(Boolean).join(" · ");
}
const BRCHIP = `<span class="chip br-chip" title="A local branch: no pull request yet"><svg class="sico" viewBox="0 0 24 24" aria-hidden="true"><rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/></svg>Local</span>`;   // Lucide monitor
const BRPC = BRCHIP.match(/<svg[^]*?<\/svg>/)[0];
const brHost = (ps) => ps.length && ps.every((p) => isBr(p) && !p.url) ? BRPC.replace('class="sico" viewBox="0 0 24 24" aria-hidden="true"', 'class="sico br-pc" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" role="img" aria-label="Local: not on the remote"') : "";   // Package contents' repo icon for branches never pushed: the computer, not a GitHub link
const BRBOT = '<svg class="sico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/></svg>';   // Lucide bot
const brHead = () => prs().some(isBr) ? BRCHIP : "";   // the widget header's chip when the package has a local branch (Merge status, Package contents, Finding review)
const brChip = (t, tip, ic = "pc") => t ? `<span class="chip br-chip" title="${esc(tip || t)}">${ic === "pc" ? BRPC : ic === "bot" ? BRBOT : ""}${esc(t)}</span>` : BRCHIP;   // the neutral source chip: no args, "Local" (a local branch, no PR); else a label with its one-line why on hover
const brIcon = (cls = "") => `<svg${cls ? ` class="${cls}"` : ""} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="Local branch"><line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>`;   // Lucide git-branch
let ACTS = [];   // this package's requests for the coding agent, read from the server (served pages only)
function brLocal(p) {   // the branch's local Qodo review: [state, words]; ok (at the branch tip), stale, failed or none
  const lr = p.local_review, sha = (s) => String(s || "").slice(0, 7);
  if (!lr) return ["none", "Not reviewed yet: no local Qodo review of this branch"];
  if (lr.failed) return ["failed", "Review failed"];   // why: on the widget title's warning icon (widgetdata.js), never in the body
  return lr.at_head ? ["ok", `Local Qodo review of ${sha(lr.commit)}, the branch tip`]
    : ["stale", `The local Qodo review ran on ${sha(lr.commit) || "an older commit"}; the branch has new commits since`];
}
const brReviewed = (p) => !!p.local_review && !p.local_review.failed;   // a local review ran (Package contents' Open findings)
const brTodo = () => prs().filter((p) => isBr(p) && brLocal(p)[0] !== "ok");
const brLive = () => ACTS.filter((r) => r.type === "local-review" && (r.status === "open" || r.status === "claimed"));
function brAction(label = "Run local reviews") {   // the one action for the package: queue a local review of every branch; then only that it's queued
  if (!brTodo().length && !brLive().length) return "";
  if (!KIT.served) return "";   // an exported page can't queue it
  const live = brLive(), st = live.length && (live.some((r) => r.status === "claimed") ? "Running" : "Queued");   // a state on the button, not a sentence
  return `<div class="act"><button type="button" class="btn pri" ${st ? `disabled title="${st === "Queued" ? "Queued for the agent, will run on its next turn" : "The agent is running the local reviews"}"` : "data-actall"}>${label}${st ? ` <span class="chip act-st">${st}</span>` : ""}</button></div>`;
}
const BRILL = `<svg class="br-ill" viewBox="0 0 120 84" aria-hidden="true"><rect x="22" y="10" width="58" height="66" rx="7" class="i-pg"/><path d="M33 26h30M33 37h36M33 48h24" class="i-ln"/>
  <circle cx="76" cy="50" r="15" class="i-gl"/><path d="m87 61 11 11" class="i-hd"/><path d="M70 50h12M76 44v12" class="i-pl"/></svg>`;   // a page under a lens: nothing reviewed yet (theme tokens, light and dark)
function brTriage() {   // Finding review, for the local branches: an empty state until a local review ran; a failed one says why
  const B = prs().filter(isBr);
  if (!B.length) return "";
  const st = B.map((p) => [p, ...brLocal(p)]), none = st.filter(([, s]) => s === "none"), rest = st.filter(([, s]) => s !== "none");
  const row = ([p, s, words]) => { const n = (p.findings || []).filter(isOpen).length;
    return `<li class="br-r"><span class="br-ic">${brIcon("sico")}</span><b>${esc(p.repo)}</b><span class="br-b">${esc(p.head)}</span><span class="br-w${s === "failed" ? " bad" : s === "ok" ? "" : " todo"}">${esc(s === "ok" ? `${words}: ${pl(n, "open finding")}` : words)}</span></li>`; };
  const empty = none.length ? `<div class="br-empty">${BRILL}<p class="br-em">No local review yet</p>${none.length < B.length || B.length > 1 ? `<p class="muted br-es">${esc(none.map(([p]) => `${p.repo.split("/").pop()} · ${p.head}`).join(", "))}</p>` : ""}${brAction("Run local review")}</div>` : "";
  return empty + (rest.length ? `<div class="dcard tblock br-lr"><div class="dbody"><ul class="br-l">${rest.map(row).join("")}</ul>${!none.length && rest.some(([, s]) => s === "failed" || s === "stale") ? brAction("Run local review") : ""}</div></div>` : "");   // a failed review: run them again here (the empty state has its own button)
}
function brVerdict(B) {   // Merge status for local branches: is each ready to become a PR
  if (!B.length) return "";
  const fs = KIT.openFindings({ ...C, prs: B }), bf = fs.filter(vrBlocks), todo = B.filter((p) => brLocal(p)[0] !== "ok");
  const loc = (p) => p.local || {}, dirty = B.reduce((a, p) => a + (loc(p).uncommitted || 0), 0), untr = B.reduce((a, p) => a + (loc(p).untracked || 0), 0), unp = B.filter((p) => !loc(p).pushed).length;
  const failed = B.filter((p) => brLocal(p)[0] === "failed").length;
  const st = failed ? ["no", "Local review failed", [`${failed} of ${B.length} failed`, todo.length > failed && `${todo.length - failed} not run yet`].filter(Boolean).join(" · ")]
    : todo.length ? ["no", "Run a local review first", `${todo.length} of ${B.length} without a local Qodo review of the branch tip`]
    : bf.length ? ["no", "Fix before opening a PR", `${pl(bf.length, "open finding")} to resolve`] : ["ok", "Ready to open a PR", "The local Qodo review found nothing that blocks."];
  const s = (t, cls = "") => `<span class="vd-s${cls ? " " + cls : ""}">${esc(t)}</span>`;
  const card = (k, n, sub, tone) => `<div class="vd-t"><span class="vd-k">${k}</span><b class="vd-n ${tone}">${n}</b><span class="vd-sev">${sub}</span></div>`;
  return `<div class="vd ${st[0]} vd-br"><div class="vd-st"><svg viewBox="0 0 24 24" aria-hidden="true">${VDICON[st[0]]}</svg><div><b>${st[1]}</b><span>${esc(st[2])}</span></div></div>
    ${card("Open findings", todo.length ? "—" : fs.length, todo.length ? s("not reviewed yet") : fs.length ? s("from the local review") : s("none open", "none"), bf.length ? "block" : "none")}
    ${card("Local reviews current", `${B.length - todo.length}<small class="vd-of">of ${B.length}</small>`, todo.length ? s([failed && `${failed} failed`, todo.length > failed && `${todo.length - failed} to run`].filter(Boolean).join(" · ")) : s("at the branch tip", "none"), todo.length ? "block" : "none")}
    ${card("Uncommitted changes", dirty, [dirty ? s("left out of this review") : s("none", "none"), untr ? s(`${pl(untr, "untracked file")} too`) : ""].join(""), "none")}
    ${card("Branches not pushed", unp, unp ? s("not on the remote") : s("all pushed", "none"), "none")}
${todo.some((p) => brLocal(p)[0] !== "none") ? brAction("Run local review") : ""}</div>`;   // "Local" is in the header (brHead); after a failed review, the one way to run it again
}
function actRender() { if (typeof render === "function") render(); }
function actLoad() {   // read the requests; while one is waiting, check again; when one finishes, reload for its results
  if (!KIT.served || C.demo || !prs().some(isBr)) return;
  fetch("/api/actions", { cache: "no-store" }).then((r) => r.json()).then((j) => {
    const was = ACTS, now = j.requests || [], done = now.some((r) => r.status !== "open" && r.status !== "claimed" && was.some((w) => w.id === r.id && (w.status === "open" || w.status === "claimed")));
    ACTS = now;
    if (typeof WDDONE === "object") WDDONE.local = brLive().length > 0;   // after a reload too: the bell's action says Queued while a request waits
    if (done) return location.reload();
    if (JSON.stringify(was) !== JSON.stringify(now)) actRender();
    if (brLive().length) setTimeout(actLoad, 4000);
  }).catch(() => {});
}
function brRunAll() {   // queue a local review of every branch in the package (the notification center's action slot calls this too)
  return fetch("/api/action", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ type: "local-review", all: true }) })
    .then((r) => r.json()).then((j) => { if (j.error) throw new Error(j.error);
      const ids = new Set((j.requests || []).map((r) => r.id)); ACTS = ACTS.filter((r) => !ids.has(r.id)).concat(j.requests || []); actRender(); setTimeout(actLoad, 4000); return j; });
}
document.addEventListener("click", (e) => {
  const q = e.target.closest && e.target.closest("[data-actall]"); if (!q) return;
  q.disabled = true;
  brRunAll().then(() => { if (typeof WDDONE !== "object") return; WDDONE.local = true;   // the notification center's copy says queued too
    document.querySelectorAll('[data-wdact="local"]').forEach((x) => { x.outerHTML = wdActHtml("local"); }); })
    .catch((err) => { q.disabled = false; q.title = String(err.message || err); });
});
document.head.insertAdjacentHTML("beforeend", `<style>
.act{margin:10px 0 0}.act-st{margin-left:6px;font-size:11px}.br-chip{display:inline-flex;align-items:center;gap:4px;font-weight:500}.br-chip svg{width:13px;height:13px}
.br-l{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:6px}.br-r{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.br-ic{display:inline-flex}.br-b{font-family:var(--mono,monospace);font-size:12.5px}.br-w{color:var(--muted,inherit)}.br-w.todo::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--bad,#e5484d);margin-right:6px}
.br-empty{display:flex;flex-direction:column;align-items:center;gap:6px;padding:26px 16px;border:1px dashed var(--line-strong);border-radius:10px;text-align:center}
.br-empty .act{margin:6px 0 0}.br-em{margin:4px 0 0;font-weight:600;color:var(--ink)}.br-es{margin:0;font-size:12.5px}
.br-ill{width:120px;height:84px}.br-ill .i-pg{fill:var(--accent-soft);stroke:var(--line-strong);stroke-width:1.5}.br-ill .i-ln{stroke:var(--faint,var(--muted));stroke-width:3;stroke-linecap:round}
.br-ill .i-gl{fill:var(--bg);stroke:var(--accent);stroke-width:3}.br-ill .i-hd{stroke:var(--accent);stroke-width:4;stroke-linecap:round}.br-ill .i-pl{stroke:var(--accent);stroke-width:2.5;stroke-linecap:round;opacity:.7}
.br-w.bad{color:var(--bad,#e5484d)}

.pkst svg[aria-label="Local branch"]{width:16px;height:16px}
svg.br-pc{fill:none!important;stroke:currentColor!important}
.vd-br>.act{grid-column:1/-1;margin:4px 0 0}
</style>`);
if (typeof WDACT === "object" && KIT.served) WDACT.local = { label: "Run local reviews", run: brRunAll };   // the notification center's action slot: the same queued request
Object.assign(globalThis, { isBr, scopeCount, brIcon, brChip, brHead, brHost, brReviewed, brRunAll, brAction });   // package.js reaches these through globalThis, so its functions also run without this part; brRunAll/brAction for the notification center
setTimeout(actLoad, 0);
