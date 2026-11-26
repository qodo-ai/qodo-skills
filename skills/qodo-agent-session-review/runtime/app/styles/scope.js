/* ---------- Pre-PR: a local branch in prs[] (kind "branch"), and the requests the page queues for the coding agent ---------- */
// inlined into package.js at its SCOPE marker (keeps package.js under the 512 KiB limit)
function isBr(p) { return !!p && (typeof p === "string" ? p.includes("@") && !p.includes("#") : p.kind === "branch"); }
function stag(p) { return isBr(p) ? p.head || shortPr(p.key) : "#" + p.number; }   // "#12", or the branch's name
function scopeCount(ps) {   // "2 PRs · 1 local branch"
  const b = ps.filter(isBr).length, n = ps.length - b;
  return [(n || !b) && pl(n, "PR"), b && `${b} local branch${b === 1 ? "" : "es"}`].filter(Boolean).join(" · ");
}
const BRNA = "Not a PR yet";
let ACTS = [];   // this package's requests for the coding agent, read from the server (served pages only)
const actFor = (type, key) => ACTS.filter((r) => r.type === type && (r.target || {}).key === key).at(-1);
function brLocal(p) {   // the branch's local Qodo review: [state, words]; state is ok (at the branch tip), stale or none
  const lr = p.local_review, sha = (s) => String(s || "").slice(0, 7);
  return !lr ? ["none", "No local Qodo review of this branch yet"] : lr.at_head ? ["ok", `Local Qodo review of ${sha(lr.commit)}, the branch tip`]
    : ["stale", `The local Qodo review ran on ${sha(lr.commit) || "an older commit"}; the branch has new commits since`];
}
const actTime = (t) => { const d = new Date(t || ""); return isNaN(d) ? "" : d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }); };
function actHtml(p) {   // the button that queues a local review for the agent, or the request's state
  const r = actFor("local-review", p.key), st = r && r.status, none = brLocal(p)[0] === "none";
  const ask = `run a local Qodo review of ${p.repo}@${p.head} and refresh this review`;
  if (!KIT.served) return `<p class="act-n">Ask your coding agent to ${esc(ask)}.</p>`;   // an exported page can't queue anything
  const copy = r ? `<button type="button" class="btn sm" data-actcopy="${esc(r.id)}">Copy prompt</button>` : "";
  if (st === "open") return `<div class="act q"><span class="act-c">Queued for the agent</span><p>Your coding agent will run the local review at the end of its next turn. If it's idle, send it any message, or paste this prompt into it.</p><div class="act-b">${copy}<button type="button" class="btn sm" data-actx="${esc(r.id)}">Cancel request</button></div></div>`;
  if (st === "claimed") return `<div class="act q"><span class="act-c run">Agent is running the local review…</span><p class="muted">Claimed at ${esc(actTime(r.claimed_at))}. The findings appear here when it finishes.</p></div>`;
  const failed = st === "failed" ? `<p class="act-f">The agent couldn't run it: ${esc(r.result || "no reason given")}</p>` : "";
  const label = st === "failed" ? "Queue again" : none ? "Ask the agent to run a local review" : "Ask the agent to rerun the local review";
  return `<div class="act">${failed}<div class="act-b"><button type="button" class="btn pri" data-actq="local-review" data-actk="${esc(p.key)}">${label}</button>${failed ? copy : ""}</div>
    <p class="muted">Queues a request for your coding agent. It runs at the end of the agent's next turn. Nothing runs in this page.</p></div>`;
}
function brTriage() {   // Finding review, for each local branch: where its findings come from, and how to get them
  return prs().filter(isBr).map((p) => {
    const [s, words] = brLocal(p), n = (p.findings || []).filter(isOpen).length;
    const what = s === "none" ? "Run a local review to see findings." : s === "stale" ? `${words}. Rerun it to see findings for the latest commit.` : `${words}: ${pl(n, "open finding")}.`;
    return `<div class="dcard tblock br-lr"><div class="dbody"><p class="br-h"><b>${esc(p.repo)}</b><span class="br-b">${esc(p.head)}</span><span class="act-c">${BRNA}</span></p>
      <p>${esc(what)} There is no Qodo PR review before a PR exists, so this branch's findings come from the local Qodo review.</p>${s === "ok" ? "" : actHtml(p)}</div></div>`;
  }).join("");
}
function brVerdict(B) {   // Merge status for local branches: is each ready to become a PR
  if (!B.length) return "";
  const fs = KIT.openFindings({ ...C, prs: B }), bf = fs.filter(vrBlocks), lrs = B.map(brLocal), todo = B.filter((p, i) => lrs[i][0] !== "ok");
  const loc = (p) => p.local || {}, dirty = B.reduce((a, p) => a + (loc(p).uncommitted || 0), 0), unp = B.filter((p) => !loc(p).pushed).length;
  const st = todo.length ? ["no", "Run a local review first", `${todo.length} of ${B.length} without a local Qodo review of the branch tip`]
    : bf.length ? ["no", "Fix before opening a PR", `${pl(bf.length, "open finding")} to resolve`] : ["ok", "Ready to open a PR", "The local Qodo review found nothing that blocks."];
  const s = (t, cls = "") => `<span class="vd-s${cls ? " " + cls : ""}">${esc(t)}</span>`;
  const card = (k, n, sub, tone) => `<div class="vd-t"><span class="vd-k">${k}</span><b class="vd-n ${tone}">${n}</b><span class="vd-sev">${sub}</span></div>`;
  return `<div class="vd ${st[0]} vd-br"><div class="vd-st"><svg viewBox="0 0 24 24" aria-hidden="true">${VDICON[st[0]]}</svg><div><b>${st[1]}</b><span>${esc(st[2])}</span></div></div>
    ${card("Open findings", fs.length, todo.length ? s("local review not current") : fs.length ? s("from the local review") : s("none open", "none"), bf.length ? "block" : "none")}
    ${card("Local reviews current", `${B.length - todo.length}<small class="vd-of">of ${B.length}</small>`, todo.length ? s(`${todo.length} to run`) : s("at the branch tip", "none"), todo.length ? "block" : "none")}
    ${card("Uncommitted changes", dirty, dirty ? s("left out of this review") : s("none", "none"), "none")}
    ${card("Branches not pushed", unp, unp ? s("local only") : s("all pushed", "none"), "none")}
    <p class="vd-na">${BRNA}: merge state, CI, conflicts and human reviews apply once a PR is open for ${B.length === 1 ? "this branch" : "these branches"}.</p>${todo.map(actHtml).join("")}</div>`;
}
function actRender() { if (typeof render === "function") render(); }
function actLoad() {   // read the requests; while one is waiting, check again; when one finishes, reload for its results
  if (!KIT.served || C.demo || !prs().some(isBr)) return;
  fetch("/api/actions", { cache: "no-store" }).then((r) => r.json()).then((j) => {
    const was = ACTS, now = j.requests || [], done = now.some((r) => r.status === "done" && was.some((w) => w.id === r.id && w.status !== "done"));
    ACTS = now;
    if (done) return location.reload();
    if (JSON.stringify(was) !== JSON.stringify(now)) actRender();
    if (now.some((r) => r.status === "open" || r.status === "claimed")) setTimeout(actLoad, 4000);
  }).catch(() => {});
}
function actPost(path, body) {
  return fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).then((r) => r.json());
}
document.addEventListener("click", (e) => {
  const q = e.target.closest && e.target.closest("[data-actq],[data-actx],[data-actcopy]"); if (!q) return;
  if (q.dataset.actcopy) { const r = ACTS.find((x) => x.id === q.dataset.actcopy); if (r && navigator.clipboard) navigator.clipboard.writeText(r.prompt).then(() => { q.textContent = "Copied"; }); return; }
  q.disabled = true;
  actPost(q.dataset.actx ? "/api/action-cancel" : "/api/action", q.dataset.actx ? { id: q.dataset.actx } : { type: q.dataset.actq, key: q.dataset.actk })
    .then((j) => { if (j.error) { q.disabled = false; q.title = j.error; return; }
      ACTS = ACTS.filter((r) => r.id !== j.request.id).concat([{ ...j.request, prompt: j.prompt }]); actRender(); setTimeout(actLoad, 4000); })
    .catch(() => { q.disabled = false; });
});
document.head.insertAdjacentHTML("beforeend", `<style>
.act{margin:10px 0 0;display:flex;flex-direction:column;gap:6px}.act p{margin:0}.act-b{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.act-c{display:inline-block;font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px;background:var(--surface-2,rgba(127,127,127,.12));color:var(--ink)}
.act-c.run{background:rgba(80,140,255,.16)}.act.q{padding:10px 12px;border:1px dashed var(--line);border-radius:10px}.act-f{color:var(--bad,#c0392b)}
.br-h{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 6px}.br-b{font-family:var(--mono,monospace);font-size:12.5px}
.vd-br .vd-na,.vd-br>.act{grid-column:1/-1;margin:4px 0 0;font-size:13px;color:var(--muted,inherit)}
</style>`);
Object.assign(globalThis, { isBr, scopeCount });   // package.js reaches these through globalThis, so its functions also run without this part
setTimeout(actLoad, 0);
