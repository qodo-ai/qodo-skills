/* ---------- Pre-PR: a local branch in prs[] (kind "branch"), and the request the page queues for the coding agent ---------- */
// inlined into package.js at its SCOPE marker (keeps package.js under the 512 KiB limit)
function isBr(p) { return !!p && (typeof p === "string" ? p.includes("@") && !p.includes("#") : p.kind === "branch"); }
function scopeCount(ps) {   // "2 PRs · 1 local branch"
  const b = ps.filter(isBr).length, n = ps.length - b;
  return [(n || !b) && pl(n, "PR"), b && `${b} local branch${b === 1 ? "" : "es"}`].filter(Boolean).join(" · ");
}
const BRNA = "Not a PR yet";
const brIcon = (cls = "") => `<svg${cls ? ` class="${cls}"` : ""} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="Local branch"><line x1="6" x2="6" y1="3" y2="15"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/></svg>`;   // Lucide git-branch
let ACTS = [];   // this package's requests for the coding agent, read from the server (served pages only)
function brLocal(p) {   // the branch's local Qodo review: [state, words]; ok (at the branch tip), stale, failed or none
  const lr = p.local_review, sha = (s) => String(s || "").slice(0, 7);
  if (!lr) return ["none", "Not reviewed yet: no local Qodo review of this branch"];
  if (lr.failed) return ["failed", `The local Qodo review failed: ${[lr.failed.code, lr.failed.message].filter(Boolean).join(": ")}`];
  return lr.at_head ? ["ok", `Local Qodo review of ${sha(lr.commit)}, the branch tip`]
    : ["stale", `The local Qodo review ran on ${sha(lr.commit) || "an older commit"}; the branch has new commits since`];
}
const brReviewed = (p) => !!p.local_review && !p.local_review.failed;   // a local review ran (Package contents' Open findings)
const brTodo = () => prs().filter((p) => isBr(p) && brLocal(p)[0] !== "ok");
const brLive = () => ACTS.filter((r) => r.type === "local-review" && (r.status === "open" || r.status === "claimed"));
function brAction() {   // the one action for the package: queue a local review of every branch; then only that it's queued
  if (!brTodo().length && !brLive().length) return "";
  if (!KIT.served) return `<p class="act-n">Ask your coding agent to run the local Qodo reviews of these branches and refresh this review.</p>`;
  const live = brLive();
  if (live.length) return `<p class="act-q">${live.some((r) => r.status === "claimed") ? "The agent is running the local reviews" : "Queued for the agent, will run on its next turn"}</p>`;
  return `<div class="act"><button type="button" class="btn pri" data-actall>Run local reviews</button></div>`;
}
function brTriage() {   // Finding review, for the local branches: where their findings come from, and the one action
  const B = prs().filter(isBr);
  if (!B.length) return "";
  const row = (p) => { const [s, words] = brLocal(p), n = (p.findings || []).filter(isOpen).length;
    return `<li class="br-r"><span class="br-ic">${brIcon("sico")}</span><b>${esc(p.repo)}</b><span class="br-b">${esc(p.head)}</span><span class="br-w${s === "ok" ? "" : " todo"}">${esc(s === "ok" ? `${words}: ${pl(n, "open finding")}` : words)}</span></li>`; };
  return `<div class="dcard tblock br-lr"><div class="dbody"><p>${B.length === 1 ? "This branch is" : "These branches are"} not a PR yet, so there is no Qodo PR review: findings come from the local Qodo review.${brTodo().length ? " Run a local review to see findings." : ""}</p>
    <ul class="br-l">${B.map(row).join("")}</ul>${brAction()}</div></div>`;
}
function brVerdict(B) {   // Merge status for local branches: is each ready to become a PR
  if (!B.length) return "";
  const fs = KIT.openFindings({ ...C, prs: B }), bf = fs.filter(vrBlocks), todo = B.filter((p) => brLocal(p)[0] !== "ok");
  const loc = (p) => p.local || {}, dirty = B.reduce((a, p) => a + (loc(p).uncommitted || 0), 0), unp = B.filter((p) => !loc(p).pushed).length;
  const st = todo.length ? ["no", "Run a local review first", `${todo.length} of ${B.length} without a local Qodo review of the branch tip`]
    : bf.length ? ["no", "Fix before opening a PR", `${pl(bf.length, "open finding")} to resolve`] : ["ok", "Ready to open a PR", "The local Qodo review found nothing that blocks."];
  const s = (t, cls = "") => `<span class="vd-s${cls ? " " + cls : ""}">${esc(t)}</span>`;
  const card = (k, n, sub, tone) => `<div class="vd-t"><span class="vd-k">${k}</span><b class="vd-n ${tone}">${n}</b><span class="vd-sev">${sub}</span></div>`;
  return `<div class="vd ${st[0]} vd-br"><div class="vd-st"><svg viewBox="0 0 24 24" aria-hidden="true">${VDICON[st[0]]}</svg><div><b>${st[1]}</b><span>${esc(st[2])}</span></div></div>
    ${card("Open findings", todo.length ? "—" : fs.length, todo.length ? s("not reviewed yet") : fs.length ? s("from the local review") : s("none open", "none"), bf.length ? "block" : "none")}
    ${card("Local reviews current", `${B.length - todo.length}<small class="vd-of">of ${B.length}</small>`, todo.length ? s(`${todo.length} to run`) : s("at the branch tip", "none"), todo.length ? "block" : "none")}
    ${card("Uncommitted changes", dirty, dirty ? s("left out of this review") : s("none", "none"), "none")}
    ${card("Branches not pushed", unp, unp ? s("local only") : s("all pushed", "none"), "none")}
    <p class="vd-na"><i class="br-dot" aria-hidden="true"></i>${BRNA}: merge state, CI, conflicts and human reviews apply once a PR is open for ${B.length === 1 ? "this branch" : "these branches"}.</p>${brAction()}</div>`;
}
function actRender() { if (typeof render === "function") render(); }
function actLoad() {   // read the requests; while one is waiting, check again; when one finishes, reload for its results
  if (!KIT.served || C.demo || !prs().some(isBr)) return;
  fetch("/api/actions", { cache: "no-store" }).then((r) => r.json()).then((j) => {
    const was = ACTS, now = j.requests || [], done = now.some((r) => r.status !== "open" && r.status !== "claimed" && was.some((w) => w.id === r.id && (w.status === "open" || w.status === "claimed")));
    ACTS = now;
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
  brRunAll().catch((err) => { q.disabled = false; q.title = String(err.message || err); });
});
document.head.insertAdjacentHTML("beforeend", `<style>
.act{margin:10px 0 0}.act-q{margin:10px 0 0;font-weight:600}.act-n{margin:10px 0 0}
.br-l{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:6px}.br-r{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.br-ic{display:inline-flex}.br-b{font-family:var(--mono,monospace);font-size:12.5px}.br-w{color:var(--muted,inherit)}.br-w.todo::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--bad,#e5484d);margin-right:6px}
.br-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--bad,#e5484d);margin-right:6px;vertical-align:middle}
.vd-br .vd-na,.vd-br>.act,.vd-br>.act-q,.vd-br>.act-n{grid-column:1/-1;margin:4px 0 0;font-size:13px}
.pkst svg[aria-label="Local branch"]{width:16px;height:16px}
</style>`);
Object.assign(globalThis, { isBr, scopeCount, brIcon, brReviewed, brRunAll, brAction });   // package.js reaches these through globalThis, so its functions also run without this part; brRunAll/brAction for the notification center
setTimeout(actLoad, 0);
