/* Widget data (joined inside package.js at its marker): each widget's fields from host.widget_data (cockpit/widget_schema.py).
   A widget whose data isn't complete gets a warning icon on its title and one line saying why, listed again in the
   notification center beside Refresh; a value a later step supplied (GitHub after Qodo) gets a quiet source tag. */
const WD = KIT.host.widget_data || null;
const WDVIA = { codebase: "Qodo", qodo: "Qodo", github: "GitHub", agent: "the coding agent", local_git: "your local Git" };
const wdF = (id) => (WD && WD.fields && WD.fields[id]) || { label: id, fill: [] };
const wdVia = (v) => WDVIA[v] || v;
const wdOn = (r) => !r.pr || prOn(r.pr);   // the PR filter narrows these too
const wdRows = (b) => { const w = WD && WD.widgets && WD.widgets[b]; if (!w) return [];
  const rs = (w.fields || []).filter(wdOn);
  return rs.concat(rs.flatMap((r) => (r.needs || []).map((n) => ({ ...n, pr: n.pr || r.pr, need: true }))).filter(wdOn)); };   // and the Qodo fields an agent field builds on
const WDQ = ["codebase", "qodo"];   // Qodo's own steps: the managed read and Qodo's saved results
const WDWHY = [   // a recorded error in words, keeping its code: [pattern, words, code from the match]
  [/repo_not_connected|MT-REPO-NO-CREDENTIAL|'[^']+' isn.?t con|isn.?t connected to (this )?Qodo/i, "repository not connected to Qodo", (m) => /^MT-/i.test(m[0]) ? "MT-REPO-NO-CREDENTIAL" : "repo_not_connected"],   // inside the wrapped remote message too, even cut short
  [/provider permission limited \((\d+)\)/i, "Qodo's app on the git provider doesn't have permission to read it", (m) => m[1]],
  [/MT-AUTH-(MISSING|EXPIRED|INVALID)/i, "Qodo couldn't sign in; log in to Qodo again", (m) => m[0]],
  [/MT-AUTH-FORBIDDEN/i, "your Qodo account doesn't have access to it", (m) => m[0]],   // signed in, but not allowed
  [/CLI authentication or permission unavailable/i, "the Qodo CLI isn't signed in or lacks permission", () => "auth"],
  [/rate.?limit/i, (a) => `${wdVia(a.via)}'s rate limit was reached`, (m, e) => (/\b(4\d\d)\b/.exec(e) || [, "rate limit"])[1]],
  [/budget exhausted|time ran out/i, "the review's read limit ran out before this", () => "read budget"],
  [/unreadable response \(exit (\d+)\)/i, "Qodo returned something the agent couldn't read", (m) => `exit ${m[1]}`],
  [/MT-VALIDATION[^(]*(?:\(exit (\d+)\))?/i, "Qodo rejected the request", (m) => `MT-VALIDATION${m[1] ? `, exit ${m[1]}` : ""}`],
  [/not.found|\b404\b/i, (a) => `${wdVia(a.via)} couldn't find it`, () => "404"],
  [/HTTP (401|403)|\b(401|403)\b/, (a) => a.via === "github" ? "your GitHub login (gh) can't read it" : "Qodo isn't allowed to read it", (m) => m[1] || m[2]],
  [/gh: command not found|gh not found|not logged in|gh auth/i, "the GitHub CLI (gh) isn't installed or signed in", () => "gh"],
  [/^read unavailable$/i, "Qodo doesn't offer this read for this repository", () => "unavailable"],
  [/^read bounded$/i, "reading stopped at its size limit", () => "bounded"],
  [/a2a_passthrough_failed/i, "Qodo's review service failed", () => "a2a_passthrough_failed"]];   // the generic wrapper last: any specific cause inside it wins
function wdPlain(a) {   // one failed step's reason: words first, the code after
  const e = String(a.error || "failed").replace(/^[\w.-]+\/[\w.-]+:\s*/, "").replace(/;\s*(no retry or fallback|not retried)[^]*$/i, "").trim();
  for (const [re, w, c] of WDWHY) { const m = re.exec(e); if (m) return `${typeof w === "function" ? w(a) : w} (${c(m, e)})`; }
  const said = e.replace(/\s+/g, " ").replace(/[.\s]+$/, "");   // a reason recorded in words ("Qodo's review isn't complete at the PR's head"): as written
  if (a.error && (a.via === "local" || said.length <= 140 && !/[{}\[\]"<>=\\]|Traceback|terminal_state|\bat \S+:\d+/.test(said))) return wdLow(said);   // a local review's failure is already one short line (widget_schema.py)
  const code = /\b([A-Z][A-Z0-9]+(?:-[A-Z0-9]+)+|[a-z0-9]+(?:_[a-z0-9]+)+)\b/.exec(e);   // never a raw dump: words, and its code when it has one
  return `an unexpected error${code ? ` (${code[1]})` : ""}`;
}
const wdFails = (as, q) => (as || []).filter((a) => !a.ok && (q === undefined || WDQ.includes(a.via) === q));
const wdTried = (as) => wdFails(as).map((a) => `${wdVia(a.via)}: ${wdPlain(a)}`).join("; ");
const wdQodo = (as) => [...new Set(wdFails(as, true).map(wdPlain))].join("; ");   // why Qodo's steps failed
const wdWrite = (s) => String((s && (s.write || s.step)) || "").replace(/`/g, "").replace(/\{number\}/g, "N").replace(/\{key\}/g, "the PR");
const wdUntried = (F, r) => (F.fill || []).filter((s) => s.read && !(r.attempts || []).some((a) => a.via === s.via)).map((s) => wdVia(s.via));
const wdBranch = (k) => /@/.test(String(k || "")) && !((C.prs || []).find((p) => p.key === k) || {}).number;   // a local branch with no PR yet
const wdKey = (k) => { const s = String(k), at = s.indexOf("@"); return at > 0 ? `${s.slice(0, at).split("/").pop()} · ${s.slice(at + 1)}` : s.split("/").pop(); };   // repo · the branch's full name (e2e/x, not x)
const wdLow = (l) => (/^[A-Z]{2}|^Qodo/.test(l) ? l : l.charAt(0).toLowerCase() + l.slice(1));   // a name mid-sentence: "merge readiness", "CI checks"
const wdLabels = (rs) => { const ls = [...new Set(rs.map((r) => wdLow(wdF(r.field).label)))]; return ls.length > 2 ? `${ls.slice(0, 2).join(", ")} and ${ls.length - 2} more` : ls.join(" and "); };
function wdReason(b) {   // the most important reason a widget's data isn't complete, in one phrase: {text, act?}; null when it is
  const w = WD && WD.widgets && WD.widgets[b]; if (!w || w.state === "valid") return null;
  const bad = wdRows(b).filter((r) => r.state !== "valid" && r.state !== "none" && r.state !== "awaiting_local" && (!r.optional || r.need)); if (!bad.length) return null;   // none: nothing exists to collect; awaiting_local: a branch's empty state (scope.js); neither is an error
  const errs = (r) => wdFails(r.attempts).concat(wdFails((r.fallback_of || {}).attempts)).map((a) => String(a.error || ""));
  const hit = (re) => bad.filter((r) => errs(r).some((e) => re.test(e)));
  const local = bad.filter((r) => wdBranch(r.pr) && /^pr\.(findings|triage)$/.test(r.field));
  const failed = local.filter((r) => (r.attempts || []).some((a) => a.via === "local" && !a.ok));   // ran and failed: the error, its reason and the action to run it again
  if (failed.length) {   // one line: which branches (or how many), and their reasons in words
    const ks = [...new Set(failed.map((r) => r.pr))], q = [...new Set(failed.flatMap((r) => wdFails(r.attempts).map(wdPlain)))].join("; ");
    const who = ks.length === 1 ? `the local Qodo review of ${wdKey(ks[0])}` : `${ks.length} local Qodo reviews`;
    return { text: `${who} failed${q ? `: ${q}` : ""}`, act: "local" }; }
  if (local.some((r) => !((C.prs || []).find((p) => p.key === r.pr) || {}).local_review)) return { text: "no local Qodo review has run on these branches yet", act: "local" };   // the one with an action
  let rs = hit(/MT-AUTH-(MISSING|EXPIRED|INVALID)|CLI authentication|not_logged_in|token_expired/i); if (rs.length) return { text: "Qodo isn't signed in on this machine" };
  rs = hit(/permission limited|\b40[13]\b|forbidden|denied/i); if (rs.length) return { text: `Qodo doesn't have permission to read the ${wdLabels(rs)}` };   // MT-AUTH-FORBIDDEN: signed in, without access
  rs = hit(/repo_not_connected|MT-REPO-NO-CREDENTIAL/i); if (rs.length) return { text: "the repository isn't connected to Qodo" };
  rs = hit(/rate.?limit|budget exhausted|time ran out/i); if (rs.length) return { text: `the read limit ran out before the ${wdLabels(rs)}` };
  rs = hit(/not_applicable/i); if (rs.length && rs.every((r) => wdBranch(r.pr))) return { text: `local branches have no pull request yet, so there are no ${wdLabels(rs)} to read` };
  rs = bad.filter((r) => r.state === "unavailable"); if (rs.length) { const q = (wdQodo(rs[0].attempts) || wdTried(rs[0].attempts)).split("; ")[0]; return { text: `the agent couldn't fetch the ${wdLabels(rs)} from Qodo${q ? ` (${q})` : ""}` }; }
  rs = bad.filter((r) => r.state === "unrecorded" || (r.fallback_of && r.fallback_of.state === "unrecorded")); if (rs.length) return { text: `this package was collected before the ${wdLabels(rs)} ${new Set(rs.map((r) => r.field)).size > 1 ? "were" : "was"} recorded` };   // the verb counts the names, not the PRs
  return { text: `the coding agent hasn't written the ${wdLabels(bad)} yet` };
}
/* the error's one action: a slot another part fills, e.g. WDACT.local = { label: "Copy remediation prompt", run: (button) => Promise, once: false } (once: false stays clickable) */
const WDACT = {}, WDDONE = {};
const wdActHtml = (k) => WDDONE[k] && WDACT[k] ? `<button type="button" class="btn sm" disabled title="Queued for the agent, will run on its next turn">${esc(WDACT[k].label)} <span class="chip act-st">Queued</span></button>`   // a state on the button, as Finding review's (scope.js), never a sentence
  : WDACT[k] && (!WDACT[k].when || WDACT[k].when()) ? `<button type="button" class="btn sm" data-wdact="${k}">${esc(WDACT[k].label)}</button>` : "";
const WDWARN = '<svg class="wd-warn" viewBox="0 0 24 24" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>';
function wdNote(b) {   // a hidden mark for wdDecorate: the reason shows on hover over the title's warning icon, never in the body; "" when complete
  return wdReason(b) ? `<i class="wd-mark" hidden data-wd="${esc(b)}"></i>` : "";
}
const wdTipHtml = (b, r) => `<span class="tipw wd-tipw" tabindex="0" aria-describedby="wdt-${esc(b)}">${WDWARN}<span class="htip wd-htip" role="tooltip" id="wdt-${esc(b)}">`
  + `${esc(r.text.charAt(0).toUpperCase() + r.text.slice(1))}.</span></span>`;   // the reason alone, short, wrapping in small text
function wdSrcChips(b) {   // a value a later step supplied: one chip per source ("GitHub", "Coding agent", "Local" for a branch), why on hover in one line
  const seen = new Map(); wdRows(b).forEach((r) => { const F = wdF(r.field), first = (F.fill || [])[0];
    if (r.state !== "valid" || !r.supplied_by || !first || !first.via || r.supplied_by === first.via || r.supplied_by === "local_git" || wdBranch(r.pr) && r.supplied_by === "local") return;   // local Git and its local review are a branch's own sources
    const via = wdVia(r.supplied_by), what = wdLow(F.label.replace(/^Qodo /, "")), q = wdQodo(r.attempts), ch = globalThis.brChip;
    if (wdBranch(r.pr) && (r.fallback_of || {}).state === "none")   // a local branch: Qodo has nothing saved, not a failed read
      return seen.set("local", ch ? ch("Local", `No PR yet, so Qodo has no ${what} for this branch; this is ${via}'s own assessment.`) : esc(`${F.label} via ${via}`));
    const tip = q ? `Couldn't fetch the ${what} from Qodo: ${q}; shown from ${via} instead.` : `Qodo's read fell short, so ${via} supplied the ${what}.`;
    if (!seen.has(via)) seen.set(via, ch ? ch(via.replace(/^the /, "").replace(/^./, (c) => c.toUpperCase()), tip, r.supplied_by === "agent" ? "bot" : "") : `<span title="${esc(tip)}">${esc(`${F.label} via ${via}`)}</span>`); });
  return [...seen.values()].join(globalThis.brChip ? " " : " · ");
}
const wdSrc = (b) => { const c = b === "rsum" ? "" : wdSrcChips(b); return c ? `<p class="wd-src">${c}</p>` : ""; };   // Merge risk carries its chip beside its level, in the header

/* the warning icon on every view's title (page, Reader, full screen) and the notification center beside Refresh */
const WDALERT = '<svg class="sico" viewBox="0 0 24 24" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/></svg>';   // Lucide triangle-alert, as on the widgets' titles: it only ever lists errors
const wdList = () => WD ? LAYOUT.pages.flatMap((p) => p.widgets.filter((b, i, a) => a.indexOf(b) === i).map((b) => [b, p, wdReason(b)])).filter((x, i, a) => x[2] && a.findIndex((y) => y[0] === x[0]) === i) : [];   // one per widget, on the first page that holds it
function wdBellHtml() {
  const L = wdList(), rows = L.map(([b, p, r]) => `<a class="hsrow wdn-r" role="menuitem" href="#blk-${esc(b)}" data-wdgo="${esc(b)}" data-wdpg="${esc(p.id)}">${WDWARN}<span><b>${esc(wname(b, p))}</b><em title="${esc(r.text)}">${esc(r.text.charAt(0).toUpperCase() + r.text.slice(1))}</em></span></a>`).join("");
  const acts = [...new Set(L.map((x) => x[2].act).concat(Object.keys(WDACT).filter((k) => WDACT[k].when && WDACT[k].when())).filter(Boolean))].map(wdActHtml).filter(Boolean).join("");   // and an action that applies without a warning (when)
  return `<button type="button" class="hbtn wdn-b" aria-haspopup="menu" aria-expanded="false" aria-label="Widgets with incomplete data: ${L.length}" title="Widgets with incomplete data">${WDALERT}${L.length ? `<i class="wdn-c">${L.length}</i>` : ""}</button>`
    + `<div class="sh-m wdn-m" role="menu" aria-label="Data warnings" hidden><p class="vw-h">Data warnings</p>${rows || `<p class="wdn-none">All widget data was collected.</p>`}${acts ? `<div class="wdn-a">${acts}</div>` : ""}</div>`;
}
let wdT = 0;
function wdDecorate() {   // after any redraw: the bell beside Refresh, and the icon on each incomplete widget's title
  wdT = 0; if (!WD) return;
  const rf = document.querySelector(".hact .rfw"); let bell = document.getElementById("wdn");
  if (rf && (!bell || bell.previousElementSibling !== rf)) { if (bell) bell.remove(); bell = document.createElement("div"); bell.id = "wdn"; bell.className = "vw wdn"; rf.after(bell); }   // the header's last item, after Refresh
  if (bell) { const m = bell.querySelector(".wdn-m"), open = !!m && !m.hidden, h = wdBellHtml();   // the list follows the PR filter; an open list stays open
    if (bell.dataset.h !== h) { bell.dataset.h = h; bell.innerHTML = h; if (open) { bell.querySelector(".wdn-m").hidden = false; bell.querySelector(".wdn-b").setAttribute("aria-expanded", "true"); } } }
  document.querySelectorAll(".wd-mark[data-wd]").forEach((n) => { const box = n.closest(".rpart, .rd-w, .wfm-c, .wtabs-w"), h = box && box.querySelector("h2"), r = wdReason(n.dataset.wd);
    if (h && r && !h.querySelector(".wd-tipw")) h.insertAdjacentHTML("beforeend", wdTipHtml(n.dataset.wd, r)); });   // the reason on hover or keyboard focus
  document.querySelectorAll(".wtab[data-wtab]").forEach((t) => { const b = t.dataset.wtab, r = wdReason(b), w = r ? `${r.text.charAt(0).toUpperCase() + r.text.slice(1)}.` : "";   // Tabs view has no h2: the icon on the tab, the reason as its description and tooltip
    if ((t.dataset.wdw || "") === w) return; t.dataset.wdw = w; t.querySelectorAll(".wd-tabw").forEach((x) => x.remove());
    if (w) { t.insertAdjacentHTML("beforeend", `<span class="wd-tabw">${WDWARN}<span hidden id="wdt-tab-${esc(b)}">${esc(w)}</span></span>`); t.setAttribute("aria-describedby", `wdt-tab-${b}`); t.title = w; }
    else { t.removeAttribute("aria-describedby"); t.removeAttribute("title"); } });
}
new MutationObserver(() => { if (!wdT) wdT = requestAnimationFrame(wdDecorate); }).observe(document.body, { childList: true, subtree: true });
document.addEventListener("click", (e) => { const t = e.target.closest ? e.target : null; if (!t || !WD) return;
  if (t.closest(".wd-tipw")) return e.preventDefault();   // the title's warning icon: hover or focus shows why; a click never folds the widget
  const bell = document.getElementById("wdn"), m = bell && bell.querySelector(".wdn-m"), bb = t.closest(".wdn-b");
  if (bb) return wdBell(true);   // a click opens it too (hover or focus usually has already)
  const a = t.closest("[data-wdact]"); if (a) { const k = a.dataset.wdact, A = WDACT[k]; if (!A) return; a.disabled = true;
    return Promise.resolve(A.run(a)).then(() => { if (A.once === false) { a.disabled = false; return; } WDDONE[k] = true; document.querySelectorAll(`[data-wdact="${k}"]`).forEach((x) => { x.outerHTML = wdActHtml(k); }); document.querySelectorAll(".wd-tipw").forEach((x) => x.remove()); wdDecorate(); },
      (err) => { a.disabled = false; toast(`Couldn't queue it: ${(err && err.message) || err}`); }); }
  const go = t.closest("[data-wdgo]");
  if (go) { e.preventDefault(); m.hidden = true; const b = go.dataset.wdgo, pg = go.dataset.wdpg;   // open its page, then go to the widget as the nav's sub-menu does: unfold, scroll
    if (S.tab !== pg) { S.tab = pg; save(); render(); }
    return requestAnimationFrame(() => { const x = document.createElement("a"); x.dataset.toc = b; x.hidden = true; $("#panel").appendChild(x); x.click(); x.remove(); }); }
  if (m && !m.hidden && !t.closest(".wdn")) wdBell(false);
});
document.addEventListener("keydown", (e) => { const m = document.querySelector(".wdn-m:not([hidden])"); if (m && e.key === "Escape") { wdBell(false); e.stopPropagation(); } }, true);
/* the bell opens on hover or keyboard focus and closes when the pointer leaves it and its list (after a short grace,
   so the pointer can cross into the list) or when focus leaves */
let wdBellT = 0;
function wdBell(open) { clearTimeout(wdBellT); const bell = document.getElementById("wdn"), m = bell && bell.querySelector(".wdn-m"); if (!m || m.hidden === !open) return;
  m.hidden = !open; bell.querySelector(".wdn-b").setAttribute("aria-expanded", String(open)); }
const wdOut = (x) => !(x && x.closest && x.closest("#wdn"));
document.addEventListener("mouseover", (e) => { if (!wdOut(e.target)) wdBell(true); });
document.addEventListener("mouseout", (e) => { if (!wdOut(e.target) && wdOut(e.relatedTarget)) { clearTimeout(wdBellT); wdBellT = setTimeout(() => wdBell(false), 300); } });
document.addEventListener("focusin", (e) => { if (!wdOut(e.target)) wdBell(true); });
document.addEventListener("focusout", (e) => { if (!wdOut(e.target) && wdOut(e.relatedTarget)) wdBell(false); });
/* Hide widgets with nothing to show: every field's state is "none" (none exist, e.g. no product assets, no CI for a
   branch without a PR), never a failed read. Off in Edit, so every page stays editable. */
const WDHKEY = "cockpit:hide-empty";
const wdIsDef = () => JSON.stringify(LAYOUT.pages.map((p) => [p.id, p.widgets])) === JSON.stringify(LDEF().pages.map((p) => [p.id, p.widgets]));
const wdHideOn = () => { const v = store.get(WDHKEY, null); return typeof v === "boolean" ? v : wdIsDef(); };   // no choice yet: on for the default layout, off for your own
const wdNoneByDef = (b) => { const w = (WD && WD.widgets && WD.widgets[b]) || {}, rs = w.fields || [];   // nothing to show and nothing wrong: every field none, or optional and unwritten
  return rs.length > 0 && w.state !== "gap" && w.state !== "unavailable" && rs.every((r) => r.state === "none" || (r.optional && r.state === "gap")); };
const wdAllNone = () => LAYOUT.pages.every((p) => p.widgets.every(wdNoneByDef));   // every widget empty: hide none, so the pages and the Reader agree
const wdHiding = () => !EDIT && !!WD && wdHideOn() && !wdAllNone();
const wdShown = (b) => !wdHiding() || !wdNoneByDef(b);   // the Reader, like the pages, leaves out what the preference hides
function wdHide(tabs) {   // the layout's pages without those widgets; a page left empty goes, its dividers move to the next page
  if (!wdHiding()) return tabs;
  let carry = []; const out = [];
  tabs.forEach((t) => { const blocks = t.blocks.filter((b) => !wdNoneByDef(b));
    if (!blocks.length) { carry = carry.concat(t.dividers || []); return; }
    out.push({ ...t, blocks, dividers: carry.concat(t.dividers || []) }); carry = []; });
  return out;
}
const wdPrefRow = () => `<button class="hsrow htg vw-r" role="menuitemcheckbox" aria-checked="${wdHideOn()}" data-wdhide><span><b>Hide empty widgets</b><em>Widgets with no data to show</em></span><i class="hsw" aria-hidden="true"></i></button>`;
document.addEventListener("click", (e) => { const t = e.target.closest && e.target.closest("[data-wdhide]"); if (!t) return;
  store.set(WDHKEY, !wdHideOn()); t.setAttribute("aria-checked", String(wdHideOn())); RECIPE = layoutRecipe(); render(); });
