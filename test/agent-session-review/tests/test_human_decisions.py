import json
import subprocess
import unittest

from cockpit import util
from cockpit.story import _human_decision

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
FLOW = {"decisions": [
    {"decision": "Send a separate user-left message", "instead": "Diff the member lists", "why": "The server knows who left.",
     "source": {"kind": "context", "title": "GIT-2140", "url": "https://linear.app/x/GIT-2140"}, "implemented": True, "ev": [{"pr": "o/a#1", "path": "a.ts", "from": 3, "to": 5}]},
    {"decision": "Send it before the list update", "why": "Keeps the name.", "source": {"kind": "prompt"}, "implemented": False, "implemented_why": "It's sent after."},
    {"decision": "Fall back to a generic message", "why": "A socket ID means nothing to people."}]}


class HumanDecisionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (util.ROOT / "app/styles/package.js").read_text()
        cls.part = (util.ROOT / "app/styles/humandec.js").read_text()

    def run_js(self, expr, open_=None, on=True, hf=None):
        s = self.source
        helpers = s[s.index("function dRowHtml("):s.index("function decRow(")]
        code = (f"const FLOW={json.dumps(FLOW)},DOPEN={json.dumps(open_ or {})},behOn=()=>{json.dumps(on)},esc=String,md=String,shortPr=String,svg=(p)=>'<svg>'+p+'</svg>',BARICON={{expand:'e',collapse:'c'}},"
                f"DB={json.dumps({'cockpit:hdecision-filter': hf} if hf else {})},store={{get:(k,d)=>k in DB?DB[k]:d,set(){{}}}},pkDot=([t,l])=>'<dot '+t+'>'+l+'</dot>',document={{addEventListener(){{}}}};"
                + helpers + self.part + f"result={expr};")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_human_decisions_use_the_agent_decisions_rows_with_source_and_implemented(self):
        html = self.run_js("bHumanDec()")
        self.assertIn('<table class="pkt-tab dtab hdtab"><thead><tr><th>Decision</th><th>Source</th><th>Implemented</th><th>Chosen over</th></tr></thead>', html)
        self.assertIn('<tr class="pkt-r dtr" data-dtog="hd|0" aria-expanded="false" tabindex="0"><td><div class="pkt-n"><span class="pkt-cv" aria-hidden="true"></span><span class="dnum">1</span>', html)
        self.assertIn('<a class="dkind hsrc ctx" href="https://linear.app/x/GIT-2140" target="_blank" rel="noopener"', html)   # the linked source, named and linked
        self.assertIn('<span class="dkind hsrc">Prompt</span>', html)
        self.assertIn("<dot ok>Implemented</dot>", html); self.assertIn("<dot bad>Not as decided</dot>", html); self.assertIn('<span class="pkd">Not checked</span>', html)
        self.assertNotIn('class="dtx"', html)   # every row starts closed
        opened = self.run_js("bHumanDec()", open_={"hd|0": True, "hd|1": True})
        self.assertIn('<section class="dsec"><h4>Implemented</h4><p class="dfrom"><code class="hev" title="o/a#1">a.ts:3–5</code></p></section>', opened)   # backed by changed lines
        self.assertIn("<h4>Implemented</h4><p>It's sent after.</p>", opened)   # and why, when red
        self.assertEqual(self.run_js("bHumanDec()", on=False), "")

    def test_filters_match_the_agent_decisions_chips(self):
        html = self.run_js("bHumanDec()")
        self.assertIn('<button class="pv" data-hfilt="src:prompt" aria-pressed="false">Prompt<span class="dfn">1</span></button>', html)
        self.assertIn('data-hfilt="impl:no" aria-pressed="false">Not as decided<span class="dfn">1</span>', html)
        self.assertIn('data-hfilt="src:none" aria-pressed="false">No source<span class="dfn">1</span>', html)   # every row has a chip to filter by
        self.assertEqual(self.run_js("bHumanDec()", hf={"src": "none", "impl": "all"}).count('class="pkt-r dtr'), 1)
        self.assertIn('<table class="pkt-tab dtab hdtab">', html)   # titles wrap instead of being cut
        css = (util.ROOT / "app/styles/package.html").read_text()
        self.assertIn(".dtab.hdtab .dtitle{white-space:normal; overflow:visible; text-overflow:clip}", css)
        only = self.run_js("bHumanDec()", hf={"src": "all", "impl": "no"})
        self.assertEqual(only.count('class="pkt-r dtr'), 1); self.assertIn('data-dtog="hd|1"', only)   # numbers kept through a filter
        self.assertIn("No decision matches these filters.", self.run_js("bHumanDec()", hf={"src": "prompt", "impl": "yes"}))

    def test_story_validates_the_new_fields(self):
        files = {"o/a#1": {"a.ts": {"path": "a.ts", "hunks": [{"lines": [["+", None, 3, "x"], ["+", None, 4, "y"]]}]}}}
        warn = []
        x = _human_decision({"decision": "d", "why": "w", "source": {"kind": "context", "title": "Spec", "url": "ftp://x"}, "implemented": False,
                             "ev": [{"path": "a.ts", "side": "new", "from": 3, "to": 4}, {"path": "b.ts", "from": 1}]}, "flow: decision 1", files, warn)
        self.assertEqual(x["source"], {"kind": "context", "title": "Spec"})
        self.assertEqual([(e["pr"], e["path"], e["from"], e["to"]) for e in x["ev"]], [("o/a#1", "a.ts", 3, 4)])
        self.assertEqual(warn, ["flow: decision 1: source url must be http(s)", "flow: decision 1: implemented false needs implemented_why: what the code does instead",
                                "flow: decision 1: ev path b.ts is not in the changed files"])
        warn = []
        self.assertNotIn("source", _human_decision({"source": {"kind": "ticket"}, "implemented": "yes"}, "d", files, warn))
        self.assertEqual(len(warn), 2)
        self.assertEqual(_human_decision({"decision": "d", "why": "w"}, "d", files, []), {"decision": "d", "why": "w"})   # the fields stay optional

    def test_both_widgets_share_one_row_and_table(self):
        s = self.source
        self.assertEqual(s.count("function dRowHtml("), 1)
        self.assertIn("return dRowHtml(uid, d.n, d.text, cells,", s[s.index("function decRow("):s.index("function bDecisions()")])
        self.assertIn('render: bHumanDec,', s)
        self.assertIn("/*@HUMANDEC@*/", s)
        self.assertIn("('/*@HUMANDEC@*/', 'humandec.js')", (util.ROOT / "cockpit/styles.py").read_text())
        self.assertIn('(x.closest(".sbody, .wfm-b, .rd-w") || document).querySelectorAll("[data-dtog]")', s)   # Expand all acts on its own table


if __name__ == "__main__":
    unittest.main()
