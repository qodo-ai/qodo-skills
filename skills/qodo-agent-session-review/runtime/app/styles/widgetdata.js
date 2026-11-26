/* Widget data (joined inside package.js at its marker): each widget's fields from host.widget_data (cockpit/widget_schema.py).
   A widget whose data isn't valid says what's missing, why, what was tried and what to do, through missHtml (evidence.js);
   a value a later step supplied (GitHub after Qodo) gets a quiet source tag. */
const WD = KIT.host.widget_data || null;
const WDVIA = { codebase: "Qodo", qodo: "Qodo", github: "GitHub", agent: "the coding agent" };
const wdF = (id) => (WD && WD.fields && WD.fields[id]) || { label: id, fill: [] };
const wdVia = (v) => WDVIA[v] || v;
const wdOn = (r) => !r.pr || prOn(r.pr);   // the PR filter narrows these too
const wdRows = (b) => { const w = WD && WD.widgets && WD.widgets[b]; if (!w) return [];
  const rs = (w.fields || []).filter(wdOn);
  return rs.concat(rs.flatMap((r) => (r.needs || []).map((n) => ({ ...n, pr: n.pr || r.pr, need: true }))).filter(wdOn)); };   // and the Qodo fields an agent field builds on
const WDQ = ["codebase", "qodo"];   // Qodo's own steps: the managed read and Qodo's saved results
const WDWHY = [   // a recorded error in words, keeping its code: [pattern, words, code from the match]
  [/provider permission limited \((\d+)\)/i, "Qodo's app on the git provider doesn't have permission to read it", (m) => m[1]],
  [/MT-AUTH-(MISSING|EXPIRED|INVALID)/i, "Qodo couldn't sign in; log in to Qodo again", (m) => m[0]],
  [/CLI authentication or permission unavailable/i, "the Qodo CLI isn't signed in or lacks permission", () => "auth"],
  [/rate.?limit/i, (a) => `${wdVia(a.via)}'s rate limit was reached`, (m, e) => (/\b(4\d\d)\b/.exec(e) || [, "rate limit"])[1]],
  [/budget exhausted|time ran out/i, "the review's read limit ran out before this", () => "read budget"],
  [/unreadable response \(exit (\d+)\)/i, "Qodo returned something the agent couldn't read", (m) => `exit ${m[1]}`],
  [/MT-VALIDATION[^(]*(?:\(exit (\d+)\))?/i, "Qodo rejected the request", (m) => `MT-VALIDATION${m[1] ? `, exit ${m[1]}` : ""}`],
  [/not.found|\b404\b/i, (a) => `${wdVia(a.via)} couldn't find it`, () => "404"],
  [/HTTP (401|403)|\b(401|403)\b/, (a) => a.via === "github" ? "your GitHub login (gh) can't read it" : "Qodo isn't allowed to read it", (m) => m[1] || m[2]],
  [/gh: command not found|gh not found|not logged in|gh auth/i, "the GitHub CLI (gh) isn't installed or signed in", () => "gh"],
  [/^read unavailable$/i, "Qodo doesn't offer this read for this repository", () => "unavailable"],
  [/^read bounded$/i, "reading stopped at its size limit", () => "bounded"]];
function wdPlain(a) {   // one failed step's reason: words first, the code after
  const e = String(a.error || "failed").replace(/^[\w.-]+\/[\w.-]+:\s*/, "").replace(/;\s*(no retry or fallback|not retried)[^]*$/i, "").trim();
  for (const [re, w, c] of WDWHY) { const m = re.exec(e); if (m) return `${typeof w === "function" ? w(a) : w} (${c(m, e)})`; }
  return e;
}
const wdFails = (as, q) => (as || []).filter((a) => !a.ok && (q === undefined || WDQ.includes(a.via) === q));
const wdTried = (as) => wdFails(as).map((a) => `${wdVia(a.via)}: ${wdPlain(a)}`).join("; ");
const wdQodo = (as) => [...new Set(wdFails(as, true).map(wdPlain))].join("; ");   // why Qodo's steps failed
const wdWrite = (s) => String((s && (s.write || s.step)) || "").replace(/`/g, "").replace(/\{number\}/g, "N").replace(/\{key\}/g, "the PR");
const wdUntried = (F, r) => (F.fill || []).filter((s) => s.read && !(r.attempts || []).some((a) => a.via === s.via)).map((s) => wdVia(s.via));
function wdLine(id, rs) {   // one field that isn't valid, its PRs together: [html, what to do]
  const F = wdF(id), r = rs[0], prs = [...new Set(rs.map((x) => x.pr).filter(Boolean))].map(shortPr), on = prs.length ? ` for ${prs.join(", ")}` : "";
  const name = `<b>${esc(F.label)}</b>${esc(on)}`, later = wdUntried(F, r), retry = later.length ? `This package was collected before the ${later.join(" and ")} step existed: use Refresh to try it.` : "Use Refresh to try again.";
  if (r.state === "unavailable") { const q = wdQodo(r.attempts), gh = wdFails(r.attempts, false).map(wdPlain), alt = (F.fill || []).some((x) => !WDQ.includes(x.via));
    if (!q) return [`${name} couldn't be read. ${esc(wdTried(r.attempts) || "Every step failed")}.`, retry];   // the agent couldn't fetch it from Qodo, then what the other step said
    return [`The agent couldn't fetch ${name} from Qodo: ${esc(q)}.${gh.length ? ` GitHub didn't work either: ${esc(gh.join("; "))}.` : alt ? "" : " There's no other source for it."}`, retry]; }
  if (r.state === "unrecorded") return [`${name} wasn't recorded when this package was collected.`, "Use Refresh to record it."];
  const fb = r.fallback_of, B = F.fallback ? wdF(F.fallback) : null;
  if (fb) {   // the Qodo step failed, and the agent's value that stands in for it is missing too
    const why = fb.state === "unrecorded" ? "Qodo's saved value wasn't recorded when this package was collected" : `the agent couldn't fetch Qodo's saved value from Qodo: ${wdQodo(fb.attempts) || wdTried(fb.attempts) || "every step failed"}`;
    return [`${name}: ${esc(why)}, and ${esc(wdVia((wdF(F.fallback).fill[0] || {}).via || "agent"))} hasn't written its own to use instead.`,
      `${fb.state === "unrecorded" ? "Use Refresh to read Qodo's saved value, or ask" : "Ask"} the coding agent to write ${wdWrite(B && B.fill[0]) || "it"}.`];
  }
  return [`${name} hasn't been written for this review.`, `Ask the coding agent to write ${wdWrite(F.fill[0]) || "it"}.`];
}
function wdNote(b) {   // the banner on a widget whose data isn't valid; "" when it is
  const w = WD && WD.widgets && WD.widgets[b]; if (!w || w.state === "valid") return "";
  const bad = wdRows(b).filter((r) => r.state !== "valid" && (!r.optional || r.need)); if (!bad.length) return "";
  const by = {}; bad.forEach((r) => { const k = `${r.field}|${r.state}|${r.fallback_of ? 1 : 0}`; (by[k] = by[k] || []).push(r); });
  const items = Object.values(by).map((rs) => { const [h, fix] = wdLine(rs[0].field, rs); return `<li>${h}<span class="wmiss-fix">${esc(fix)}</span></li>`; });
  const raw = bad.flatMap((r) => [`${r.field}${r.pr ? " " + r.pr : ""}: ${r.state}`].concat((r.attempts || []).concat((r.fallback_of || {}).attempts || []).map((a) => `  ${a.via}: ${a.read || ""} → ${a.ok ? "ok" : a.error || "failed"}`)));
  const unread = bad.some((r) => r.state === "unavailable" || r.state === "unrecorded"), noQodo = bad.some((r) => r.state === "unavailable" && wdFails(r.attempts, true).length);
  return missHtml({ what: noQodo ? "The agent couldn't fetch this data from Qodo." : unread ? "Some of this widget's data couldn't be read." : wdNone(b) ? "This widget's data hasn't been written yet." : "Some of this widget's data hasn't been written yet.", items, detail: raw.join("\n") });
}
const wdNone = (b) => { const w = WD && WD.widgets && WD.widgets[b], rs = wdRows(b).filter((r) => !r.optional && !r.need);   // nothing of its own to show: the banner replaces the widget's own empty line
  return !!w && w.state === "gap" && rs.length > 0 && rs.every((r) => r.state === "gap"); };
function wdSrc(b) {   // a value a later step supplied: "Commit statuses via GitHub", and why Qodo couldn't supply it
  const seen = new Set(), why = new Set(); wdRows(b).forEach((r) => { const F = wdF(r.field), first = (F.fill || [])[0];
    if (r.state !== "valid" || !r.supplied_by || !first || !first.via || r.supplied_by === first.via) return;
    seen.add(`${F.label} via ${wdVia(r.supplied_by)}`); const q = wdQodo(r.attempts);
    if (q && !WDQ.includes(r.supplied_by)) why.add(`Couldn't fetch ${F.label} from Qodo: ${q}. Shown from ${wdVia(r.supplied_by)} instead.`); });
  return seen.size ? `<p class="wd-src" title="Qodo's read fell short, so a later step in the chain supplied these">${[...seen].map(esc).join(" · ")}${[...why].map((w) => `<span class="wd-why">${esc(w)}</span>`).join("")}</p>` : "";
}
