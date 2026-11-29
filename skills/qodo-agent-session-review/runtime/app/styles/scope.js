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
const BRNOREMOTE = "Needs an origin remote, a repository connected to Qodo, before a local Qodo review can run";
function brLocal(p) {   // the branch's local Qodo review: [state, words]; ok (at the branch tip), stale, failed or none
  const lr = p.local_review, sha = (s) => String(s || "").slice(0, 7);
  if (String(p.repo || "").startsWith("local/") && !(lr && lr.at_head)) return ["noremote", BRNOREMOTE];   // no origin remote: qodo review can't name the repository
  if (!lr) return ["none", "Not reviewed yet: no local Qodo review of this branch"];
  if (lr.failed) return ["failed", "Review failed"];
  if (lr.at_head && typeof LIVE === "object" && (LIVE[p.key] || {}).moved) return ["stale", "The branch has new commits since its local Qodo review; refresh, then review it again"];   // the live check saw the tip move   // why: on the widget title's warning icon (widgetdata.js), never in the body
  return lr.at_head ? ["ok", `Local Qodo review of ${sha(lr.commit)}, the branch tip`]
    : ["stale", `The local Qodo review ran on ${sha(lr.commit) || "an older commit"}; the branch has new commits since`];
}
const brReviewed = (p) => brLocal(p)[0] === "ok";   // a local review of the branch tip (Package contents' Open findings); an older one has none
const brOlder = (p) => { const n = ((p.local_review || {}).older_findings || []).length; return n ? `Out of date: ${pl(n, "finding")} on ${String(p.local_review.commit || "").slice(0, 7) || "an older commit"}` : "Local review out of date"; };
const brCell = (p) => { const s = brLocal(p)[0];   // Package contents' word for a branch without a current local review; null when it has one
  return s === "ok" ? null : s === "failed" ? ["bad", "Review failed"] : s === "stale" ? ["warn", brOlder(p)] : s === "noremote" ? ["bad", "Needs an origin remote"] : ["bad", "Not reviewed yet"]; };
const brChips = (p) => { const n = (p.findings || []).filter(isOpen).length;   // a branch card's review state, for Package contents
  const [t, x] = brCell(p) || [n ? "warn" : "ok", n ? pl(n, "open finding") : "No open findings"];
  return `<span class="pchip ${t}">${esc(x)}</span>`; };
const brTodo = () => prs().filter((p) => isBr(p) && !["ok", "noremote"].includes(brLocal(p)[0]));   // a branch with no remote: the prompt can't help
const sq = (s) => `'${String(s).replace(/'/g, "'\\''")}'`;   // one shell word, whatever the folder is called: quotes, $( ) and backticks stay text
function brPrompt() {   // what Copy remediation prompt copies: the local Qodo review of each branch that needs one, kept in this package
  const L = "<session-review>", rows = brTodo().map((p, i) => { const co = sq((p.local || {}).checkout || "<checkout>"), base = String(p.base_sha || p.base || "").replace(/[^\w./-]/g, "");
    const out = `"\${TMPDIR:-/tmp}/asr-local-review-${String(C.session).replace(/[^\w-]/g, "")}-${i + 1}.json"`, head = String(p.head).replace(/`/g, "");   // the result outside the checkout: an untracked file there would be reviewed
    return [`- Branch \`${head}\` in ${co} (base ${base}):`,
      `  1. Check that \`git -C ${co} rev-parse --abbrev-ref HEAD\` prints \`${head}\` and \`git -C ${co} status --porcelain\` prints nothing (no uncommitted or untracked files: the review would include them, and this package reviews the commits only). Never switch branches; if either check fails, stop and tell me why.`,
      `  2. Run the local Qodo review of the whole branch as the qodo-review skill does, with your session context: \`(cd ${co} && qodo review --base ${base} --json) > ${out}\`.`,
      `  3. Keep it in the package, even if the review failed, so the page says why: \`${L} local add ${out} --dir ${co} --commit "$(git -C ${co} rev-parse HEAD)"\`.`].join("\n"); });
  return [`Run a local Qodo review for Agent Session Review work package ${C.session}, one per branch below, with the qodo-agent-session-review skill (${L} is its launcher):`,
    ...rows, `Then run \`${L} refresh --session ${C.session}\` and tell me in one line what each review found.`].join("\n");
}
const brNotReady = (B) => B.filter((p) => brLocal(p)[0] !== "ok" || KIT.openFindings({ ...C, prs: [p] }).some(vrBlocks)).length;   // a mixed package's merge verdict counts these too
function brCopy(btn) {   // copy the prompt; "Copied" for a moment, or the text selected when the clipboard is refused
  const text = brPrompt(), box = btn && btn.closest(".act, .wdn-a") || document.body;
  const shown = () => { if (!btn) return; const was = btn.textContent; btn.textContent = "Copied"; setTimeout(() => { btn.textContent = was; }, 1600); };
  const select = () => { let t = box.querySelector("textarea.br-pt"); if (!t) { t = document.createElement("textarea"); t.className = "br-pt"; t.readOnly = true; box.appendChild(t); }
    t.value = text; t.focus(); t.select(); };
  const c = navigator.clipboard && navigator.clipboard.writeText ? navigator.clipboard.writeText(text) : Promise.reject();
  return c.then(shown, select);
}
let ACTS = [];   // this package's requests for the coding agent, read from the server (served pages only)
const brLive = () => ACTS.filter((r) => r.type === "local-review" && (r.status === "open" || r.status === "claimed"));
function brAction() {   // the package's one action: on a served page, queue the local reviews for the agent (Run), with Copy remediation prompt beside it; elsewhere Copy remediation prompt alone
  if (!brTodo().length && !brLive().length) return "";
  const copy = (cls) => `<button type="button" class="btn ${cls}" data-brcopy title="Copies a prompt for your coding agent: run the local Qodo review of each branch that needs one and keep it in this package">Copy remediation prompt</button>`;
  if (!KIT.served) return `<div class="act">${copy("pri")}</div>`;
  const live = brLive(), st = live.length && (live.some((r) => r.status === "claimed") ? "Running" : "Queued");   // a state on the button, not a sentence
  if (st) return `<div class="act"><button type="button" class="btn pri" disabled title="${st === "Queued" ? "Queued for the agent, will run on its next turn" : "The agent is running the local reviews"}">Run local reviews <span class="chip act-st">${st}</span></button>${copy("")}</div>`;   // the prompt stays, should the hook not reach an agent
  return `<div class="act"><button type="button" class="btn pri" data-actall title="Queues the local reviews for your coding agent's next turn">Run local reviews</button>${copy("")}</div>`;
}
const BRILL = `<svg class="br-ill" viewBox="0 0 120 84" aria-hidden="true"><rect x="22" y="10" width="58" height="66" rx="7" class="i-pg"/><path d="M33 26h30M33 37h36M33 48h24" class="i-ln"/>
  <circle cx="76" cy="50" r="15" class="i-gl"/><path d="m87 61 11 11" class="i-hd"/><path d="M70 50h12M76 44v12" class="i-pl"/></svg>`;   // a page under a lens: nothing reviewed yet (theme tokens, light and dark)
function brTriage() {   // Finding review, for the local branches: an empty state until a local review ran; a failed one says why
  const B = prs().filter(isBr);
  if (!B.length) return "";
  const st = B.map((p) => [p, ...brLocal(p)]), none = st.filter(([, s]) => s === "none"), rest = st.filter(([, s]) => s !== "none");
  const row = ([p, s, words]) => { const n = (p.findings || []).filter(isOpen).length;
    const old = s === "stale" ? (p.local_review.older_findings || []) : [];   // an older commit's findings: shown, marked, not counted as the tip's
    return `<li class="br-r"><span class="br-ic">${brIcon("sico")}</span><b>${esc(p.repo)}</b><span class="br-b">${esc(p.head)}</span><span class="br-w${s === "failed" || s === "noremote" ? " bad" : s === "ok" ? "" : " todo"}">${esc(s === "ok" ? `${words}: ${pl(n, "open finding")}` : words)}</span>${old.length
      ? `<ul class="br-old">${old.map((f) => `<li><span class="pchip warn">On ${esc(String(p.local_review.commit || "").slice(0, 7) || "an older commit")}</span> ${esc(f.title || "")}${f.path ? ` <code>${esc(f.path)}${f.line ? `:${esc(f.line)}` : ""}</code>` : ""}</li>`).join("")}</ul>` : ""}</li>`; };
  const empty = none.length ? `<div class="br-empty">${BRILL}<p class="br-em">No local review yet</p>${none.length < B.length || B.length > 1 ? `<p class="muted br-es">${esc(none.map(([p]) => `${p.repo.split("/").pop()} · ${p.head}`).join(", "))}</p>` : ""}${brAction()}</div>` : "";
  return empty + (rest.length ? `<div class="dcard tblock br-lr"><div class="dbody"><ul class="br-l">${rest.map(row).join("")}</ul>${!none.length && rest.some(([, s]) => s === "failed" || s === "stale") ? brAction() : ""}${rest.some(([, s]) => s === "noremote") ? `<p class="muted br-es">${esc(BRNOREMOTE)}: add one with git remote add origin, then refresh.</p>` : ""}</div></div>` : "");   // a failed review: run them again here (the empty state has its own button)
}
function brVerdict(B) {   // Merge status for local branches: is each ready to become a PR
  if (!B.length) return "";
  const fs = KIT.openFindings({ ...C, prs: B }), bf = fs.filter(vrBlocks), todo = B.filter((p) => brLocal(p)[0] !== "ok");
  const loc = (p) => p.local || {}, dirty = B.reduce((a, p) => a + (loc(p).uncommitted || 0), 0), untr = B.reduce((a, p) => a + (loc(p).untracked || 0), 0), unp = B.filter((p) => !loc(p).pushed).length;
  const failed = B.filter((p) => brLocal(p)[0] === "failed").length, stale = B.filter((p) => brLocal(p)[0] === "stale").length, nore = B.filter((p) => brLocal(p)[0] === "noremote").length;
  const left = [failed && `${failed} failed`, stale && `${stale} out of date`, nore && `${nore} without a remote`, todo.length - failed - stale - nore && `${todo.length - failed - stale - nore} not reviewed yet`].filter(Boolean).join(" · ");
  const st = failed ? ["no", "Local review failed", [`${failed} of ${B.length} failed`, todo.length > failed && `${todo.length - failed} not run yet`].filter(Boolean).join(" · ")]
    : nore === todo.length && nore ? ["no", "Needs an origin remote", BRNOREMOTE]
    : todo.length ? ["no", "Run a local review first", `${todo.length} of ${B.length} without a local Qodo review of the branch tip`]
    : bf.length ? ["no", "Fix before opening a PR", `${pl(bf.length, "open finding")} to resolve`] : ["ok", "Ready to open a PR", "The local Qodo review found nothing that blocks."];
  const s = (t, cls = "") => `<span class="vd-s${cls ? " " + cls : ""}">${esc(t)}</span>`;
  const card = (k, n, sub, tone) => `<div class="vd-t"><span class="vd-k">${k}</span><b class="vd-n ${tone}">${n}</b><span class="vd-sev">${sub}</span></div>`;
  return `<div class="vd ${st[0]} vd-br"><div class="vd-st"><svg viewBox="0 0 24 24" aria-hidden="true">${VDICON[st[0]]}</svg><div><b>${st[1]}</b><span>${esc(st[2])}</span></div></div>
    ${card("Open findings", todo.length === B.length ? "—" : fs.length, [todo.length < B.length && (fs.length ? s("from the local review") : s("none open", "none")), todo.length && s(left)].filter(Boolean).join(""), bf.length ? "block" : "none")}
    ${card("Local reviews current", `${B.length - todo.length}<small class="vd-of">of ${B.length}</small>`, todo.length ? s(left) : s("at the branch tip", "none"), todo.length ? "block" : "none")}
    ${card("Uncommitted changes", dirty, [dirty ? s("left out of this review") : s("none", "none"), untr ? s(`${pl(untr, "untracked file")} too`) : ""].join(""), "none")}
    ${card("Branches not pushed", unp, unp ? s("not on the remote") : s("all pushed", "none"), "none")}
${todo.length ? brAction() : ""}</div>`;   // "Local" is in the header (brHead); after a failed review, the one way to run it again
}
document.addEventListener("click", (e) => { const q = e.target.closest && e.target.closest("[data-brcopy]"); if (q) brCopy(q); });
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
.act{margin:10px 0 0;display:flex;gap:8px;flex-wrap:wrap}.act-st{margin-left:6px;font-size:11px}textarea.br-pt{display:block;width:100%;flex-basis:100%;min-height:120px;margin:8px 0 0;font:12px var(--mono,monospace)}.br-chip{display:inline-flex;align-items:center;gap:4px;font-weight:500}.br-chip svg{width:13px;height:13px}
.br-l{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-direction:column;gap:6px}.br-r{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.br-ic{display:inline-flex}.br-b{font-family:var(--mono,monospace);font-size:12.5px}.br-w{color:var(--muted,inherit)}.br-w.todo::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--bad,#e5484d);margin-right:6px}
.br-empty{display:flex;flex-direction:column;align-items:center;gap:6px;padding:26px 16px;border:1px dashed var(--line-strong);border-radius:10px;text-align:center}
.br-empty .act{margin:6px 0 0;justify-content:center}.br-em{margin:4px 0 0;font-weight:600;color:var(--ink)}.br-es{margin:0;font-size:12.5px}
.br-ill{width:120px;height:84px}.br-ill .i-pg{fill:var(--accent-soft);stroke:var(--line-strong);stroke-width:1.5}.br-ill .i-ln{stroke:var(--faint,var(--muted));stroke-width:3;stroke-linecap:round}
.br-ill .i-gl{fill:var(--bg);stroke:var(--accent);stroke-width:3}.br-ill .i-hd{stroke:var(--accent);stroke-width:4;stroke-linecap:round}.br-ill .i-pl{stroke:var(--accent);stroke-width:2.5;stroke-linecap:round;opacity:.7}
.br-w.bad{color:var(--bad,#e5484d)}.br-old{flex-basis:100%;list-style:none;margin:2px 0 0 26px;padding:0;display:flex;flex-direction:column;gap:4px;font-size:13px}

.pkst svg[aria-label="Local branch"]{width:16px;height:16px}
svg.br-pc{fill:none!important;stroke:currentColor!important}
.vd-br>.act{grid-column:1/-1;margin:4px 0 0}
</style>`);
if (typeof WDACT === "object") WDACT.local = KIT.served ? { label: "Run local reviews", run: brRunAll, when: () => brTodo().length > 0 } : { label: "Copy remediation prompt", run: brCopy, once: false, when: () => brTodo().length > 0 };   // the notification center's slot: queue them when served, else the prompt
Object.assign(globalThis, { isBr, scopeCount, brIcon, brChip, brHead, brHost, brReviewed, brChips, brCell, brOlder, brCopy, brPrompt, brAction, brNotReady, brRunAll });   // package.js reaches these through globalThis, so its functions also run without this part
setTimeout(actLoad, 0);
