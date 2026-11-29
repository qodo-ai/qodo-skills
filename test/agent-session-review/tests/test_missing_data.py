import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from cockpit import util
from cockpit.styles import collection_gap, gap_block, section_words

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
GAP = {"complete": False, "requested_refs": ["o/a#1", "o/b#2", "o/c#3"], "collected_refs": ["o/a#1", "o/b#2"], "omitted_refs": ["o/c#3"], "reason": "budget_exhausted"}


class MissingDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.package = (util.ROOT / "app/styles/package.js").read_text()
        cls.evidence = (util.ROOT / "app/styles/evidence.js").read_text()

    def run_js(self, code):
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def helpers(self, host, err="TypeError: x is None"):
        part = self.evidence[self.evidence.index("const WERR = "):] + (util.ROOT / "app/styles/widgetdata.js").read_text().split("/* the warning icon on every view's title")[0]   # no DOM observer in node
        stubs = (f"const KIT={{host:{json.dumps(host)}}},C={{system_error:{json.dumps(err)}}},WEMPTY={{system:'No system map.'}},WIDGETS={{system:['System']}},"
                 "esc=(s)=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;'),wname=(b)=>(WIDGETS[b]||[b])[0],shortPr=(k)=>k,has=(b)=>b==='full',widgetHtml=(b)=>b==='full'?'<p>data</p>':'',prOn=()=>true;")
        return stubs + part

    def test_a_read_gap_reads_as_what_why_and_what_to_do(self):
        words = section_words("statuses", "permission_limited")
        self.assertEqual(words["label"], "Commit statuses")
        self.assertIn("permission", words["why"]); self.assertIn("Refresh", words["fix"])   # a capability gap, as layer 1 records it
        self.assertEqual(section_words("odd_part", "new_code")["label"], "Odd part")   # an unknown section or status still reads as words
        source = self.evidence[self.evidence.index("function evPr("):self.evidence.index("function evCommits(")]
        self.assertNotIn("esc(s.status", source.split("const raw")[0])   # the status code only in Technical details

    def test_every_view_of_an_empty_widget_says_why(self):
        out = self.run_js(self.helpers({}, None) + "result=[wBody('full'),wBody('system'),wBody('other')];")
        self.assertEqual(out[0], "<p>data</p>")
        self.assertIn("No system map.", out[1]); self.assertIn("other has nothing to show", out[2])
        reader = (util.ROOT / "app/styles/reader.js").read_text()
        self.assertIn('<div class="sbody">${wBody(w)}</div>', reader)   # the Reader no longer shows a blank widget
        self.assertIn("rdTitle(WFULL, WFPAGE) + wBody(WFULL)", self.package)
        self.assertIn("blocks.map((b) => [b, wBody(b)])", self.package)

    def test_a_failed_widget_shows_words_and_folds_the_error(self):
        html = self.run_js(self.helpers({}) + "result=wBody('system');")
        self.assertIn("System couldn't be built from this review's data.", html)
        self.assertIn("<details class=\"wmiss-d\"><summary>Technical details</summary><pre>TypeError: x is None</pre>", html)
        risk = self.package[self.package.index("function bRisk()"):self.package.index("const range = RK.range")]
        self.assertIn("missHtml({ what: \"Merge Risk couldn't be worked out", risk)
        self.assertNotIn("esc(C.risk.error) :", risk)   # the raw error is only the folded detail

    def test_missing_prs_sit_in_the_page_flow_never_under_the_nav(self):
        gap = collection_gap({"collection": GAP})
        self.assertEqual((gap["collected"], gap["requested"], gap["omitted"]), (2, 3, ["o/c#3"]))
        self.assertIn("read limit", gap["why"])
        self.assertIsNone(collection_gap({"collection": {**GAP, "complete": True}}))
        html = self.run_js(self.helpers({"collection_gap": gap}) + "result=gapHtml();")
        self.assertIn("<b>2 of 3 requested PRs are in this review.</b>", html); self.assertIn("Missing: o/c#3.", html)
        self.assertIn('$("#panel").innerHTML = EDIT ? editHtml() : gapHtml() + (', self.package)   # inside main, above each page's widgets
        self.assertIn("2 of 3 requested PRs are in this review.", gap_block(gap))
        styles = (util.ROOT / "cockpit/styles.py").read_text()
        css = (util.ROOT / "app/styles/package.html").read_text()
        self.assertIn("body:has(#ck-notice:not([hidden])) main.wrap{padding-bottom:120px}", css)   # the page's end scrolls clear of the product notice

    def test_older_styles_show_the_missing_prs_notice_in_the_page(self):
        from cockpit import collect as C
        from cockpit.styles import as_document, render
        tmp, sessions = Path(tempfile.mkdtemp()), C.SESSIONS
        try:
            C.SESSIONS = tmp / "sessions"; cfg = util.load_config(); cfg["memory"]["enabled"] = False
            _, sdir = C.build(json.loads((util.ROOT / "fixtures/demo-prs.json").read_text())["prs"], cfg, demo=True, session="gap", reviewer_login="x")
            data = {**json.loads((sdir / "review-data.json").read_text()), "product": True, "collection": GAP}
            for style in ("focus", "decisions"):
                doc = as_document(render(style, sdir, data=data))
                body = doc[doc.index("<body>"):]
                self.assertIn("2 of 3 requested PRs are in this review.", body)   # a fragment has no <body> of its own: the notice is the body's first block
                self.assertLess(body.index('class="ck-gap"'), body.index("<main"))
        finally:
            C.SESSIONS = sessions; shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
