/* Fetch requests (joined inside package.js at its marker): what the managed reads couldn't confirm, as a line in the refresh details, in full in a dialog */
const EVL = KIT.host.limits || null;   // product mode only; see evidence_limits() in cockpit/styles.py
const evListGap = (p) => p.recorded && !p.files_list_complete && !p.sections.some((s) => s.name === "files" && !s.complete);   // an unconfirmed file list, unless the files section already reports it
const evCaps = (p) => p.recorded ? p.sections.filter((s) => !s.complete && s.capability) : [];   // sections Qodo's access can't read: a permission, not a read to retry
const evGaps = (p) => p.sections.filter((s) => !s.complete && !s.capability).length + (evListGap(p) ? 1 : 0) + (p.files_missing ? 1 : 0) + p.files_open.length + p.files_unrecorded + p.overlaps.length + (p.qodo_error ? 1 : 0);
const evFails = (p) => p.overlaps.length + (p.qodo_error ? 1 : 0);   // read failures, recorded or not
const evState = (p) => (!p.recorded ? (evFails(p) ? ["warn", `Not recorded · ${pl(evFails(p), "read warning")}`] : ["none", "Not recorded"]) : evGaps(p) ? ["warn", pl(evGaps(p), "gap")] : evCaps(p).length ? ["warn", `${evCaps(p).length} not readable`] : ["ok", "Complete"]);   // a PR: [tone, label]
function evSummary() {   // the package: [tone, headline, a line under it]
  const ps = EVL.prs, none = ps.filter((p) => !p.recorded && !evFails(p)).length, gaps = ps.filter((p) => (p.recorded ? evGaps(p) : evFails(p))).length;
  if (none === ps.length) return ["none", "Not recorded for this package", "It was collected before reads recorded whether they were complete, so none can be confirmed."];
  if (gaps || none) return ["warn", `Gaps on ${gaps + none} of ${pl(ps.length, "PR")}`, "Some parts of these PRs weren't read in full, so the review can't call them clean. Each PR below says what's missing, why, and what you can do."];
  if (ps.some((p) => evCaps(p).some((s) => (s.tried || []).some((a) => a.via === "github")))) return ["warn", "Complete except what Qodo's access can't read", "Qodo's app lacks a permission, and reading through your own gh failed too. Each PR below says why; fix that here and refresh to fill the gap."];
  if (ps.some((p) => evCaps(p).length)) return ["warn", "Complete except what Qodo's access can't read", "Some parts need a permission Qodo's app doesn't have, so reading again won't change them, and the review can't call them clean."];
  return ["ok", "Every read complete", "Each PR's sections and patches were read in full."];
}
function evTip() {   // the refresh details' section: the state, and a way to the full list
  if (!EVL || !EVL.prs.length) return ""; const [t, h] = evSummary();
  return `<button type="button" class="ev-tip" data-ev-open aria-haspopup="dialog"><span class="ev-k">Fetch requests</span><span class="ev-s"><i class="ev-dot ${t}"></i>${esc(h)}</span><span class="ev-more">See the details</span></button>`;
}
let EVLINK = null, EVOPENED = false;   // EVLINK: a one-time link to copy by hand, {url, until}, kept so a footer redraw still shows it; EVOPENED: the browser was opened
function authTip() {   // Session auth: this browser holds access until the server restarts; Open in external browser signs in your default browser with a one-time link
  if (!KIT.host.access_link) return "";
  if (EVLINK && EVLINK.until > Date.now()) return `<div class="ev-tip ft-auth"><span class="ev-k">Session auth</span><span class="ev-s">Copy this link: it works once, within 10 minutes</span><input class="ft-link" readonly value="${esc(EVLINK.url)}" aria-label="Access link"></div>`;
  if (EVOPENED) return `<div class="ev-tip ft-auth"><span class="ev-k">Session auth</span><span class="ev-s">Opened in your default browser</span><button type="button" class="ft-copy" data-access-fallback title="Shows a one-time link to paste into any browser on this machine">Didn't open? Get a link</button></div>`;
  return `<div class="ev-tip ft-auth"><span class="ev-k">Session auth</span><span class="ev-s">This browser is signed in until the server restarts</span><button type="button" class="ft-copy" data-open-external title="Opens this review in your default browser, signed in with a one-time link">Open in external browser</button></div>`;
}
function evLink(url) {   // the browser couldn't be opened: the one-time link itself, selected, to copy by hand, in whichever footer is on the page now
  EVLINK = { url, until: Date.now() + 600000 }; const els = [...document.querySelectorAll(".ft-auth")];
  if (!els.length) return toast("Couldn't open your browser; open the refresh details to copy the link");
  els.forEach((el) => { el.outerHTML = authTip(); });
  const i = document.querySelector(".ft-link"); if (i) { i.focus(); i.select(); }
}
function evTried(s) {   // the fallback steps that failed after Qodo's read: unlike Qodo's refusal, fixing gh here and refreshing can succeed
  return (s.tried || []).map((a) => `<p class="muted">Then ${a.via === "github" ? "GitHub (your gh)" : esc(a.via)}: ${esc(a.error || "failed")}${a.via === "github" ? "; fix it here and refresh" : ""}</p>`).join("");
}
function evPr(p) {   // one PR in the dialog: folded unless it has gaps
  const [tone, st] = evState(p), secs = p.sections.filter((s) => !s.complete && !s.capability), caps = evCaps(p), sure = p.files - p.files_open.length - p.files_unrecorded;
  const fails = [p.overlaps.length && `<p class="ev-l">Other work on the same code, not fully searched</p><ul>${p.overlaps.map((w) => `<li>${esc(w)}</li>`).join("")}</ul>`,
    p.qodo_error && `<p class="ev-l">Qodo findings</p><p>${esc(p.qodo_error)}</p>`].filter(Boolean).join("");   // read failures show with or without completeness records
  const why = (s, note) => `<li><b>${esc(s.label || s.name)}</b><span>${esc((note && s.note) || s.why || "It wasn't confirmed complete.")}</span>${s.fix ? `<span class="ev-fix">${esc(s.fix)}</span>` : ""}${evTried(s)}</li>`;   // the part in words, why, what to do, and any fallback that failed
  const body = !p.recorded ? `<p class="muted">No completeness was recorded for this PR, so none of its reads can be confirmed complete.</p>${fails}` : [
    secs.length && `<p class="ev-l">Not read in full</p><ul class="ev-why">${secs.map((s) => why(s)).join("")}</ul>`,
    caps.length && `<p class="ev-l">Not readable with Qodo's access</p><ul class="ev-why">${caps.map((s) => why(s, true)).join("")}</ul>`,
    evListGap(p) && `<p class="ev-l">Changed-file list</p><p>Not confirmed complete, so some changed files may be missing.</p>`,
    p.files_missing && `<p class="ev-l">Missing changed files</p><p>${pl(p.files_missing, "changed file")} the PR reports ${p.files_missing === 1 ? "isn't" : "aren't"} in the review.</p>`,
    (p.files_open.length || p.files_unrecorded) && `<p class="ev-l">Full patch confirmed for ${sure} of ${pl(p.files, "changed file")}</p><p class="muted">The review couldn't confirm it saw every changed line of ${p.files_open.length === 1 ? "this file" : "these files"}, so findings there may be missing. Use Refresh to read them again.</p>${p.files_open.length ? `<ul>${p.files_open.map((f) => `<li><code>${esc(f)}</code></li>`).join("")}</ul>` : ""}${p.files_unrecorded ? `<p class="muted">${pl(p.files_unrecorded, "file")} with no completeness recorded.</p>` : ""}`,
    fails].filter(Boolean).join("") || `<p class="muted">Every section and patch was read in full.</p>`;
  const gh = p.recorded ? p.sections.filter((s) => s.complete && s.source === "github").map((s) => s.name).concat(p.files_github ? [pl(p.files_github, "patch")] : []) : [];
  const viaGh = gh.length ? `<p class="muted">Read from GitHub with your own gh credentials, after Qodo's read fell short: ${gh.map(esc).join(", ")}.</p>` : "";
  const counted = p.recorded && p.files_counted ? `<p class="muted">${p.files_counted === 1 ? "1 patch was" : p.files_counted + " patches were"} proved complete here: every chunk was read and the added and removed lines match the PR's file list.</p>` : "";
  const raw = secs.concat(caps).map((s) => `${s.name}: ${s.status || "unknown"}`).concat(p.files_open.map((f) => `${f}: patch not confirmed complete`));   // the codes behind the words, for a bug report
  const tech = raw.length ? `<details class="wmiss-d"><summary>Technical details</summary><pre>${esc(raw.join("\n"))}</pre></details>` : "";
  return `<details class="ev-pr"${tone === "warn" ? " open" : ""}><summary><i class="ev-dot ${tone}"></i><b>${esc(p.key)}</b><span class="ev-t">${esc(strip(p.title))}</span><span class="ev-st ${tone}">${esc(st)}</span><span class="ev-cv" aria-hidden="true"></span></summary><div class="ev-b">${body}${counted}${viaGh}${tech}</div></details>`;
}
const evCommitsUrl = (p) => !p.url ? "#" : p.kind !== "branch" ? p.url + "/commits" : /^https:\/\/github\.com\//.test(p.url) ? p.url.replace(/\/tree\//, "/commits/") : p.url;   // a pushed branch: its commits on GitHub, else its own page
function evCommits() {   // the PRs' read commits, by repo, and any new commits since; a dialog like the evidence limits
  let m = document.getElementById("evm"); if (!m) { m = document.createElement("div"); m.id = "evm"; m.className = "lmod"; document.body.appendChild(m); }
  const row = (p) => { const v = LIVE[p.key] || {};
    return `<li><a href="${esc(evCommitsUrl(p))}" target="_blank" rel="noopener"><b>${esc(evTag(p.key))}</b><span class="ev-t">${esc(strip(p.title || ""))}</span></a><code>${esc(String(p.head_sha || "").slice(0, 7))}</code>${v.moved ? `<span class="ev-st warn">${v.new_commits > 0 ? pl(v.new_commits, "new commit") : "new commits"}</span>` : ""}</li>`; };
  const repos = [...new Set(C.prs.map((p) => p.repo))].map((r) => `<div class="ev-repo"><p class="ev-l">${GHICON}${esc(r)}</p><ul class="ev-cm">${C.prs.filter((p) => p.repo === r).map(row).join("")}</ul></div>`).join("");
  m.innerHTML = `<div class="lmod-c evm-c" role="dialog" aria-modal="true" aria-label="PR commits"><div class="lmod-h"><b>PR commits</b><button type="button" class="wz-ic" data-ev-close aria-label="Close" title="Close (Esc)">✕</button></div>
    <p class="lmod-p">The commit each PR was read at. A PR with new commits since then needs a refresh to show them.</p>${repos}</div>`;
  m.querySelector("[data-ev-close]").focus();
}
function evOpen() {   // the full list, in a dialog like the others
  if (!EVL) return; let m = document.getElementById("evm"); const [t, h, sub] = evSummary();
  if (!m) { m = document.createElement("div"); m.id = "evm"; m.className = "lmod"; document.body.appendChild(m); }
  m.innerHTML = `<div class="lmod-c evm-c" role="dialog" aria-modal="true" aria-label="Fetch requests"><div class="lmod-h"><b>Fetch requests</b><button type="button" class="wz-ic" data-ev-close aria-label="Close" title="Close (Esc)">✕</button></div>
    <div class="ev-sum"><i class="ev-dot ${t}"></i><div><b>${esc(h)}</b><p class="muted">${esc(sub)}</p></div></div>
    <p class="lmod-p">This review reads each PR through Qodo's managed tools, a page at a time, and records whether each part was read in full.</p>
    ${EVL.prs.map(evPr).join("")}<p class="muted ev-foot">Diagrams and fonts load from their public CDNs.</p></div>`;
  m.querySelector("[data-ev-close]").focus();
}
document.addEventListener("click", (e) => { const t = e.target.closest ? e.target : null; if (!t) return;
  if (t.closest("[data-ev-open]")) { e.preventDefault(); return evOpen(); }
  if (t.closest("[data-commits-open]")) { e.preventDefault(); return evCommits(); }
  if (t.closest("[data-open-external]")) { e.preventDefault();   // the local server opens your default browser on a one-time link; the page sees the link only if that fails
    return fetch("/api/open-external", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then((r) => (r.ok ? r.json() : Promise.reject())).then((j) => {
      if (!j.opened) return evLink(j.url);
      EVOPENED = true; document.querySelectorAll(".ft-auth").forEach((el) => { el.outerHTML = authTip(); }); toast("Opened in your default browser"); }, () => toast("Couldn't open your browser; reload the page")); }
  if (t.closest("[data-access-fallback]")) { e.preventDefault();   // a launcher can report success and still fail: a link to copy by hand, on request
    return fetch("/api/open-external", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ link: true }) }).then((r) => (r.ok ? r.json() : Promise.reject())).then((j) => evLink(j.url), () => toast("Couldn't make a link; reload the page")); }
  const m = document.getElementById("evm"); if (m && (t.id === "evm" || t.closest("[data-ev-close]"))) m.remove(); });
document.addEventListener("keydown", (e) => { const m = document.getElementById("evm"); if (m && e.key === "Escape") { e.stopPropagation(); m.remove(); } }, true);
/* Merge Risk's source per PR: Qodo's saved assessment (with its freshness and limitations) or why the review's own scenarios stand in */
const RKFRESH = { unverified: "the latest saved, not checked against the live PR", historical: "an older saved attempt" };
const evTag = (k) => { const PS = typeof C === "object" && C ? C.prs : null; const p = (PS || []).find((x) => x && x.key === k), m = /^[^/]+\/[^#@]+([#@])(.*)$/.exec(String(k)); return p ? (p.number != null ? "#" + p.number : String(p.head || "")) : m ? (m[1] === "#" ? "#" + m[2] : m[2]) : String(k); };   // #12, or a local branch's name (between RKFRESH and rkSrc: tests slice that block)
function rkSrc() {
  const qs = (C.risk && C.risk.qodo) || []; if (!qs.length) return "";
  const row = (q) => { const n = esc(evTag(q.key));
    if (!q.used) return `<li>${n}: ${esc(q.why_not || "no saved Qodo assessment")}; the review's own scenarios are shown.</li>`;
    const lim = q.limitations.slice(0, 3).map(esc).join(" · ") + (q.limitations.length > 3 ? ` · ${q.limitations.length - 3} more` : "");
    return `<li>${n}: Qodo's saved assessment${q.head_sha ? ` at <code>${esc(q.head_sha.slice(0, 7))}</code>` : ""}${q.assessed_at ? `, ${esc(String(q.assessed_at).slice(0, 10))}` : ""}; ${esc(RKFRESH[q.freshness] || `freshness ${q.freshness || "unknown"}`)}${q.status && q.status !== "complete" ? `; ${esc(q.status)}` : ""}${q.compatible === false ? "; made with an older rubric" : ""}.${lim ? `<br><span class="muted">Limitations: ${lim}</span>` : ""}</li>`; };
  return `<div class="rksrc muted" style="font-size:12.5px;margin:6px 0"><b>Source</b><ul style="margin:2px 0 0;padding-left:18px">${qs.map(row).join("")}</ul></div>`;
}
/* Merge status: why the open-findings count isn't Qodo's review of the PRs' current commits (product_evidence.qodo_note) */
function vdStale(ps) {
  const ns = [...new Set(ps.map((p) => (p.product_evidence || {}).qodo_note).filter(Boolean))];
  const t = !ns.length ? "coverage unknown" : ns.length === 1 ? ns[0] : "Not Qodo's review of these commits";
  return `<span class="vd-s stale" title="${esc(ns.join(" · ") || t)}">${esc(t)}</span>`;
}
/* missing or failed widget data, in words (package.js's WEMPTY says what each empty widget needs) */
const WERR = { system: C.system_error };   // a widget whose data failed to build: the error, shown as its detail
function missHtml(m) {   // missing or failed data, in words: what's missing, why, what you can do; the raw detail folded below. m: {what, why?, fix?, items?: [li html], detail?}
  return `<div class="wmiss" role="status"><p><b>${esc(m.what)}</b>${m.why ? ` ${esc(m.why)}` : ""}</p>${m.fix ? `<p class="wmiss-fix">${esc(m.fix)}</p>` : ""}${m.items ? `<ul class="wmiss-l">${m.items.join("")}</ul>` : ""}`
    + `${m.detail ? `<details class="wmiss-d"><summary>Technical details</summary><pre>${esc(String(m.detail))}</pre></details>` : ""}</div>`;
}
const wEmpty = (b) => WERR[b] ? missHtml({ what: `${wname(b)} couldn't be built from this review's data.`, fix: "Use Refresh to try again; if it happens again, report it with the details below.", detail: WERR[b] })
  : `<p class="wempty">${esc(WEMPTY[b] || `${wname(b)} has nothing to show for this review yet.`)}</p>`;   // a widget with no data keeps its place and says why
const wBody = (b) => { const h = has(b) && widgetHtml(b); return wdNote(b) + (h ? wdSrc(b) + h : wEmpty(b)); };   // every view of a widget (page, Reader, full screen): the widget, or why it's empty; its data warning is on the title icon (widgetdata.js)
function gapHtml() {   // PRs asked for that aren't in the review: above every page, in its flow, so the header and nav never cover it
  const g = KIT.host.collection_gap; if (!g) return "";
  return missHtml({ what: `${g.collected} of ${g.requested} requested PRs are in this review.`, why: g.why, fix: `${g.omitted.length ? `Missing: ${g.omitted.map(shortPr).join(", ")}. ` : ""}${g.fix}` });
}
