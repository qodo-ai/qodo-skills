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
}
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

    def run_js(self, expr, wd=None, pr="all"):
        wd = {"schema_version": 1, "widgets": WIDGETS, "fields": FIELDS} if wd is None else wd
        code = (f"const KIT={{host:{{widget_data:{json.dumps(wd)}}}}},C={{}},WEMPTY={{}},WIDGETS={{}},S={{pr:{json.dumps(pr)}}},"
                "esc=(s)=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'),wname=(b)=>b,shortPr=(k)=>'#'+k.split('#')[1],"
                "prOn=(k)=>S.pr==='all'||S.pr.includes(k),has=()=>true,widgetHtml=(b)=>'<p>'+b+' content</p>';"
                + self.evidence[self.evidence.index("const WERR = "):] + self.part + f"result={expr};")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_a_failed_read_leads_with_each_reason_in_order(self):
        html = self.run_js("wBody('verdict')")
        self.assertIn("<b>The agent couldn't fetch this data from Qodo.</b>", html)   # Qodo by name, never its gateway
        self.assertIn("The agent couldn't fetch <b>Commit statuses</b> for #1, #2 from Qodo: Qodo's app on the git provider doesn't have permission to read it (403). "
                      "GitHub didn't work either: GitHub's rate limit was reached (403).", html)   # one line for both PRs, each step in words with its code
        self.assertIn("Use Refresh to try again.", html)
        self.assertIn("codebase: codebase read-review-data kind=statuses → codebase/read-review-data: provider permission limited (403)", html)   # the raw chain under Technical details
        self.assertLess(html.index("wmiss"), html.index("verdict content"))   # the banner above the widget, which still shows
        self.assertIn("CI checks via GitHub", html)   # and the value GitHub supplied, with why Qodo couldn't
        self.assertIn("Couldn't fetch CI checks from Qodo: Qodo's app on the git provider doesn't have permission to read it (403). Shown from GitHub instead.", html)

    def test_a_chain_step_never_tried_asks_for_a_refresh(self):
        html = self.run_js("wdNote('old')")
        self.assertIn("The agent couldn't fetch <b>Commit statuses</b> for #1 from Qodo:", html)
        self.assertIn("This package was collected before the GitHub step existed: use Refresh to try it.", html)

    def test_a_value_from_the_first_step_has_no_tag(self):
        self.assertEqual(self.run_js("wdSrc('prstable')", pr=[PR2]), "")   # #2's checks came from Qodo itself
        self.assertIn("CI checks via GitHub", self.run_js("wdSrc('prstable')"))
        self.assertEqual(self.run_js("wdNote('prstable')"), "")   # a valid widget has no banner

    def test_an_unwritten_widget_shows_what_to_ask_for_instead_of_its_own_empty_line(self):
        html = self.run_js("wBody('system')")
        self.assertIn("<b>This widget's data hasn't been written yet.</b>", html)
        self.assertIn("Ask the coding agent to write system: the contracts the package changes.", html)
        self.assertNotIn("system content", html)
        risk = self.run_js("wdNote('rsum')")
        self.assertIn("Qodo's saved value wasn't recorded when this package was collected, and the coding agent hasn't written its own to use instead.", risk)   # the fallback explained
        self.assertIn("ask the coding agent to write impact: failure scenarios covering the PR.", risk)

    def test_the_pr_filter_narrows_the_banner(self):
        html = self.run_js("wdNote('verdict')", pr=[PR2])
        self.assertIn("<b>Commit statuses</b> for #2 from Qodo", html); self.assertNotIn("#1", html.split("Technical details")[0])

    def test_no_widget_data_changes_nothing(self):
        self.assertEqual(self.run_js("[wdNote('verdict'), wdSrc('verdict'), wBody('verdict')]", wd={}), ["", "", "<p>verdict content</p>"])

    def test_raw_read_errors_read_as_words_with_their_code(self):
        cases = {"codebase/read-review-data: MT-VALIDATION (exit 1)": "Qodo rejected the request (MT-VALIDATION, exit 1)",
                 "codebase/get-change-context: MT-AUTH-EXPIRED; owner action required": "Qodo couldn't sign in; log in to Qodo again (MT-AUTH-EXPIRED)",
                 "codebase/read-review-data: unreadable response (exit 2)": "Qodo returned something the agent couldn't read (exit 2)",
                 "Managed read operation budget exhausted; remaining evidence is unavailable": "the review's read limit ran out before this (read budget)",
                 "read unavailable": "Qodo doesn't offer this read for this repository (unavailable)",
                 "something new": "something new"}
        out = self.run_js("[" + ",".join(f"wdPlain({{via:'codebase',error:{json.dumps(e)}}})" for e in cases) + "]")
        self.assertEqual(out, list(cases.values()))
        self.assertEqual(self.run_js("wdPlain({via:'github',error:'HTTP 404: Not Found'})"), "GitHub couldn't find it (404)")
        self.assertNotIn("litegit", self.part.lower())

    def test_a_qodo_field_with_no_other_source_says_so(self):
        wd = {"widgets": {"x": {"state": "unavailable", "fields": [{"field": "pr.risk", "pr": PR1, "state": "unavailable", "attempts": [{"via": "qodo", "ok": False, "error": "MT-VALIDATION (exit 1)"}]}]}}, "fields": FIELDS}
        self.assertIn("The agent couldn't fetch <b>Qodo risk assessment</b> for #1 from Qodo: Qodo rejected the request (MT-VALIDATION, exit 1). There's no other source for it.", self.run_js("wdNote('x')", wd=wd))

    def test_the_part_is_joined_into_the_page(self):
        styles = (util.ROOT / "cockpit/styles.py").read_text()
        self.assertIn("('/*@WIDGETDATA@*/', 'widgetdata.js')", styles)
        self.assertIn("/*@WIDGETDATA@*/", (util.ROOT / "app/styles/package.js").read_text())
        self.assertIn('host["widget_data"] = for_page(data, sdir)', styles)


if __name__ == "__main__":
    unittest.main()
