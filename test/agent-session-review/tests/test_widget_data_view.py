import json
import subprocess
import unittest

from cockpit import util

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
PR1, PR2 = "o/api#1", "o/web#2"
FIELDS = {
    "pr.statuses": {"label": "Commit statuses", "fill": [{"via": "codebase", "read": "codebase read-review-data kind=statuses"}, {"via": "github", "read": "gh api .../status"}]},
    "pr.checks": {"label": "CI checks", "fill": [{"via": "codebase", "read": "codebase read-review-data kind=checks"}, {"via": "github", "read": "gh api .../check-runs"}]},
    "system": {"label": "System", "fill": [{"via": "agent", "step": "enrich", "write": "`system`: the contracts the package changes"}]},
    "pr.risk": {"label": "Qodo risk assessment", "fill": [{"via": "qodo", "read": "qodo read pr-review-session risk"}], "fallback": "pr.impact"},
    "pr.impact": {"label": "Qodo risk assessment", "fill": [{"via": "agent", "step": "enrich", "write": "`impact`: failure scenarios covering {key}"}]},
    "pr.readiness": {"label": "Merge readiness", "fill": [{"via": "codebase", "read": "codebase read-review-data kind=readiness"}]},
    "pr.findings": {"label": "Qodo findings", "fill": [{"via": "qodo", "read": "qodo review"}]},
    "pr.triage": {"label": "Findings review", "fill": [{"via": "agent", "step": "walkthrough --triage-dir", "write": "triage-{number}.json"}]},
}
BR1, BR2 = "o/api@feat/x", "o/web@feat/x"
NA = {"via": "codebase", "read": "codebase read-review-data", "ok": False, "error": "read not_applicable"}
BRANCH = {"verdict": {"state": "unavailable", "fields": [{"field": "pr.findings", "pr": BR1, "state": "unrecorded"}, {"field": "pr.checks", "pr": BR1, "state": "unavailable", "attempts": [NA]}]},
          "prstable": {"state": "unavailable", "fields": [{"field": "pr.readiness", "pr": BR1, "state": "unavailable", "attempts": [NA]}, {"field": "pr.checks", "pr": BR2, "state": "unavailable", "attempts": [NA]}]},
          "triage": {"state": "gap", "fields": [{"field": "pr.triage", "pr": BR1, "state": "gap"}]}}
DENIED = {"via": "codebase", "read": "codebase read-review-data kind=statuses", "ok": False, "error": "codebase/read-review-data: provider permission limited (403); no retry or fallback"}
WIDGETS = {
    "verdict": {"state": "unavailable", "fields": [
        {"field": "pr.statuses", "pr": PR1, "state": "unavailable", "attempts": [DENIED, {"via": "github", "read": "gh api", "ok": False, "error": "HTTP 403: API rate limit exceeded"}]},
        {"field": "pr.statuses", "pr": PR2, "state": "unavailable", "attempts": [DENIED, {"via": "github", "read": "gh api", "ok": False, "error": "HTTP 403: API rate limit exceeded"}]},
        {"field": "pr.checks", "pr": PR1, "state": "valid", "supplied_by": "github", "attempts": [DENIED, {"via": "github", "read": "gh api", "ok": True}]}]},
    "prstable": {"state": "valid", "fields": [{"field": "pr.checks", "pr": PR1, "state": "valid", "supplied_by": "github"}, {"field": "pr.checks", "pr": PR2, "state": "valid", "supplied_by": "codebase"}]},
    "system": {"state": "gap", "fields": [{"field": "system", "state": "gap"}]},
    "rsum": {"state": "gap", "fields": [{"field": "pr.risk", "pr": PR1, "state": "gap", "fallback_of": {"state": "unrecorded", "attempts": []}}]},
    "old": {"state": "unavailable", "fields": [{"field": "pr.statuses", "pr": PR1, "state": "unavailable", "attempts": [DENIED]}]},
}


class WidgetDataViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = (util.ROOT / "app/styles/evidence.js").read_text()
        cls.part = (util.ROOT / "app/styles/widgetdata.js").read_text()

    def run_js(self, expr, wd=None, pr="all", act=False, pages=None):
        wd = {"schema_version": 1, "widgets": WIDGETS, "fields": FIELDS} if wd is None else wd
        part = self.part.split("/* the warning icon on every view's title")[0] + self.part[self.part.index("const WDALERT"):self.part.index("let wdT = 0;")]   # no DOM observer in node
        if act:
            part = part.replace("const WDACT = {}", 'const WDACT = {local: {label: "Run local reviews", run: () => 1}}')
        layout = {"pages": pages or [{"id": "ov", "label": "Overview", "widgets": list((wd.get("widgets") or {}).keys())}]}
        code = (f"const KIT={{host:{{widget_data:{json.dumps(wd)}}}}},C={{prs:[{{key:'o/api#1',number:1}},{{key:'o/web#2',number:2}}]}},WEMPTY={{}},WIDGETS={{}},S={{pr:{json.dumps(pr)}}},"
                f"LAYOUT={json.dumps(layout)},esc=(s)=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'),wname=(b,p)=>b+'@'+(p?p.id:''),shortPr=(k)=>'#'+k.split('#')[1],"
                "prOn=(k)=>S.pr==='all'||S.pr.includes(k),has=()=>true,widgetHtml=(b)=>'<p>'+b+' content</p>';"
                + self.evidence[self.evidence.index("const WERR = "):] + part + f"result={expr};")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_the_reason_is_on_the_title_icon_never_in_the_body(self):
        html = self.run_js("wBody('verdict')")
        self.assertTrue(html.startswith('<i class="wd-mark" hidden data-wd="verdict"></i>'))   # only a hidden mark for the title's icon
        self.assertNotIn("Not all data", html); self.assertNotIn("wmiss", html); self.assertIn("verdict content", html)
        self.assertIn("CI checks via GitHub", html)   # a value GitHub supplied keeps its quiet tag
        tip = self.run_js("wdTipHtml('verdict', wdReason('verdict'))")
        self.assertIn('<span class="tipw wd-tipw" tabindex="0" aria-describedby="wdt-verdict">', tip)   # hover, or keyboard focus
        self.assertIn('<span class="htip wd-htip" role="tooltip" id="wdt-verdict">Qodo doesn\'t have permission to read the commit statuses.</span>', tip)
        self.assertNotIn("<button", tip); self.assertNotIn("Refresh", tip)

    def test_the_most_important_reason_wins(self):
        wd = {"widgets": {"x": {"state": "unavailable", "fields": [
            {"field": "pr.checks", "pr": PR1, "state": "unavailable", "attempts": [{"via": "codebase", "ok": False, "error": "MT-VALIDATION (exit 1)"}]},
            {"field": "pr.statuses", "pr": PR1, "state": "unavailable", "attempts": [{"via": "codebase", "ok": False, "error": "codebase/x: MT-AUTH-EXPIRED; owner action required"}]}]}}, "fields": FIELDS}
        self.assertEqual(self.run_js("wdReason('x').text", wd=wd), "Qodo isn't signed in on this machine")
        wd["widgets"]["x"]["fields"].pop()
        self.assertEqual(self.run_js("wdReason('x').text", wd=wd), "the agent couldn't fetch the CI checks from Qodo (Qodo rejected the request (MT-VALIDATION, exit 1))")
        self.assertEqual(self.run_js("wdReason('system').text"), "the coding agent hasn't written the system yet")
        self.assertEqual(self.run_js("wdReason('rsum').text"), "this package was collected before the Qodo risk assessment was recorded")
        self.assertIsNone(self.run_js("wdReason('prstable')"))   # complete: no line, no icon
        wd["widgets"]["x"]["fields"][0]["attempts"][0]["error"] = "codebase/x: MT-AUTH-FORBIDDEN"
        self.assertEqual(self.run_js("wdReason('x').text", wd=wd), "Qodo doesn't have permission to read the CI checks")   # forbidden is access, not sign-in
        wd["widgets"]["x"]["fields"][0]["attempts"][0]["error"] = "codebase/x: MT-REPO-NO-CREDENTIAL"
        self.assertEqual(self.run_js("wdReason('x').text", wd=wd), "the repository isn't connected to Qodo")

    def test_a_branch_package_names_the_local_review_with_one_action(self):
        wd = {"widgets": BRANCH, "fields": FIELDS}
        self.assertEqual(self.run_js("wdReason('verdict')", wd=wd), {"text": "no local Qodo review has run on these branches yet", "act": "local"})
        self.assertEqual(self.run_js("wdReason('prstable').text", wd=wd), "local branches have no pull request yet, so there are no merge readiness and CI checks to read")
        self.assertNotIn("<button", self.run_js("wdTipHtml('verdict', wdReason('verdict'))", wd=wd))
        tip = self.run_js("wdTipHtml('verdict', wdReason('verdict'))", wd=wd, act=True)
        self.assertIn(">No local Qodo review has run on these branches yet.</span>", tip); self.assertNotIn("<button", tip); self.assertNotIn("wd-hint", tip)   # one line, no button: that's in the bell
        queued = self.run_js("(WDDONE.local = true, wdActHtml('local'))", act=True)
        css = (util.ROOT / "app/styles/package.html").read_text()
        self.assertIn(".btn .chip.act-st{background:var(--sunk); color:var(--ink); border-color:var(--line-strong)}", css)   # legible in light theme too, on a plain or primary button
        self.assertEqual(self.run_js("wdPlain({via:'codebase'})"), "an unexpected error")   # nothing recorded at all
        self.assertEqual(queued, '<button type="button" class="btn sm" disabled title="Queued for the agent, will run on its next turn">Run local reviews <span class="chip act-st">Queued</span></button>')   # a chip on the button, as scope.js's; no sentence
        self.assertIn('<button type="button" class="btn sm" data-wdact="local">Run local reviews</button>', self.run_js("wdActHtml('local')", act=True))

    def test_the_notification_center_lists_one_short_error_per_widget(self):
        wd = {"widgets": BRANCH, "fields": FIELDS}
        pages = [{"id": "ov", "label": "Overview", "widgets": ["verdict", "prstable"]}, {"id": "fr", "label": "Findings", "widgets": ["triage", "verdict"]}]
        html = self.run_js("wdBellHtml()", wd=wd, act=True, pages=pages)
        self.assertIn('<i class="wdn-c">3</i>', html)
        self.assertIn('aria-label="Widgets with incomplete data: 3" title="Widgets with incomplete data"><svg class="sico" viewBox="0 0 24 24" aria-hidden="true"><path d="m21.73 18-8-14', html)   # the warning triangle, as on the widgets' titles, never a bell
        self.assertNotIn("M10.268 21a2 2 0 0 0 3.464 0", self.part)   # verdict once, on its first page
        self.assertEqual(html.count('class="hsrow wdn-r"'), 3)
        self.assertIn('data-wdgo="triage" data-wdpg="fr"', html)   # opens the widget on its page
        self.assertIn("<b>verdict@ov</b><em title=\"no local Qodo review has run on these branches yet\">No local Qodo review has run on these branches yet</em>", html)
        self.assertEqual(html.count('data-wdact="local"'), 1)   # the package-wide action once
        self.assertIn("All widget data was collected.", self.run_js("wdBellHtml()", wd={"widgets": {}, "fields": FIELDS}))

    def test_the_pr_filter_narrows_the_reason(self):
        self.assertIsNone(self.run_js("wdReason('verdict')", pr=["o/web#9"]))

    def test_raw_read_errors_read_as_words_with_their_code(self):
        cases = {"codebase/read-review-data: MT-VALIDATION (exit 1)": "Qodo rejected the request (MT-VALIDATION, exit 1)",
                 "codebase/read-review-data: unreadable response (exit 2)": "Qodo returned something the agent couldn't read (exit 2)",
                 "read unavailable": "Qodo doesn't offer this read for this repository (unavailable)", "Qodo's review isn't complete at the PR's head": "Qodo's review isn't complete at the PR's head",   # a reason recorded in words, as written
                 "The Qodo CLI here has no saved-risk read.": "the Qodo CLI here has no saved-risk read",
                 "Traceback (most recent call last): boom": "an unexpected error", "remote terminal_state=failed: {\"error\":\"a long raw story\"}": "an unexpected error (terminal_state)",
                 "review failed: a2a_passthrough_failed: remote terminal_state=failed: {\"error\":\"'o/web' isn't connected to this Qodo workspace, so Qodo has no access": "repository not connected to Qodo (repo_not_connected)",
                 "review failed: repo_not_connected": "repository not connected to Qodo (repo_not_connected)",
                 "review failed: a2a_passthrough_failed: remote terminal_state=failed: {\"error\":\"'o/web-room' isn't con\u2026": "repository not connected to Qodo (repo_not_connected)",   # cut at 120 characters: the specific cause still wins
                 "codebase/x: MT-AUTH-EXPIRED; a2a_passthrough_failed": "Qodo couldn't sign in; log in to Qodo again (MT-AUTH-EXPIRED)",
                 "codebase/x: MT-AUTH-FORBIDDEN": "your Qodo account doesn't have access to it (MT-AUTH-FORBIDDEN)",   # signed in, without access: never "sign in"
                 "codebase/x: MT-REPO-NO-CREDENTIAL": "repository not connected to Qodo (MT-REPO-NO-CREDENTIAL)",
                 "review failed: a2a_passthrough_failed: remote terminal_state=failed": "Qodo's review service failed (a2a_passthrough_failed)"}
        out = self.run_js("[" + ",".join(f"wdPlain({{via:'codebase',error:{json.dumps(e)}}})" for e in cases) + "]")
        self.assertEqual(out, list(cases.values()))
        self.assertNotIn("litegit", self.part.lower())

    def test_no_widget_data_changes_nothing(self):
        self.assertEqual(self.run_js("[wdNote('verdict'), wdSrc('verdict'), wBody('verdict')]", wd={}), ["", "", "<p>verdict content</p>"])

    def test_the_page_decorates_titles_and_puts_the_bell_beside_refresh(self):
        css0 = (util.ROOT / "app/styles/package.html").read_text()
        self.assertIn(".wd-htip{left:0; right:auto; width:max-content; max-width:min(260px, calc(100vw - 48px)); padding:8px 10px; white-space:normal; font-size:12px;", css0)   # wraps, small
        self.assertNotIn("cursor:help", css0[css0.index(".wd-tipw{"):css0.index(".wd-tipw{") + 200])   # no question-mark pointer
        self.assertIn('rf.after(bell)', self.part)   # the header's last item, after Refresh
        self.assertIn('document.addEventListener("mouseover", (e) => { if (!wdOut(e.target)) wdBell(true); });', self.part)   # opens on hover
        self.assertIn("wdBellT = setTimeout(() => wdBell(false), 300);", self.part)   # closes after the pointer leaves, with a grace to reach the list
        self.assertIn('document.addEventListener("focusout", (e) => { if (!wdOut(e.target) && wdOut(e.relatedTarget)) wdBell(false); });', self.part)   # and when focus leaves
        css = (util.ROOT / "app/styles/package.html").read_text()
        self.assertIn(".wdn-c{position:absolute; top:-6px; right:-6px;", css)   # the count on the bell's top-right corner
        self.assertIn('box.querySelector("h2")', self.part)   # the warning icon on the title of the page, Reader or full-screen view
        self.assertIn('document.querySelectorAll(".wtab[data-wtab]")', self.part)   # Tabs view has no h2: the icon goes on the tab
        self.assertIn('t.setAttribute("aria-describedby", `wdt-tab-${b}`); t.title = w;', self.part)   # its reason for keyboard and pointer
        self.assertIn('if (t.closest(".wd-tipw")) return e.preventDefault();', self.part)   # a click on the icon never folds the widget
        self.assertIn("new MutationObserver(", self.part)   # after every redraw
        self.assertIn("x.dataset.toc = b;", self.part)   # a jump goes the way the nav's sub-menu does: unfold, scroll
        styles = (util.ROOT / "cockpit/styles.py").read_text()
        self.assertIn("('/*@WIDGETDATA@*/', 'widgetdata.js')", styles)
        self.assertIn('host["widget_data"] = for_page(data, sdir)', styles)


if __name__ == "__main__":
    unittest.main()
