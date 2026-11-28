import json
import subprocess
import unittest

from cockpit import util

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
FLOW = {"decisions": [{"decision": "Send a separate user-left message", "instead": "Diff the member lists", "why": "The server knows who left."},
                      {"decision": "Fall back to a generic message", "why": "A socket ID means nothing to people."}]}


class HumanDecisionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (util.ROOT / "app/styles/package.js").read_text()

    def run_js(self, expr, open_=None, on=True):
        s = self.source
        part = s[s.index("function dRowHtml("):s.index("function decRow(")] + s[s.index("function bHumanDec()"):s.index("function bDecisions()")]
        code = (f"const FLOW={json.dumps(FLOW)},DOPEN={json.dumps(open_ or {})},behOn=()=>{json.dumps(on)},esc=String,md=String,svg=(p)=>'<svg>'+p+'</svg>',BARICON={{expand:'e',collapse:'c'}};"
                + part + f"result={expr};")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_human_decisions_use_the_agent_decisions_rows(self):
        html = self.run_js("bHumanDec()")
        self.assertIn('<table class="pkt-tab dtab"><thead><tr><th>Decision</th><th>Chosen over</th></tr></thead>', html)   # the same table
        self.assertIn('<tr class="pkt-r dtr" data-dtog="hd|0" aria-expanded="false" tabindex="0"><td><div class="pkt-n"><span class="pkt-cv" aria-hidden="true"></span><span class="dnum">1</span><b class="dtitle"', html)   # the same row, numbered, folding
        self.assertIn('<td><span class="pkd">—</span></td>', html)   # a decision with nothing it was chosen over
        self.assertIn('data-dall="open"', html); self.assertNotIn('class="dtx"', html)   # Expand all; every row starts folded
        opened = self.run_js("bHumanDec()", open_={"hd|0": True})
        self.assertIn('<tr class="dtx"><td colspan="2"><div class="dbody"><section class="dsec"><h4>Why</h4><p>The server knows who left.</p></section><section class="dsec"><h4>Chosen over</h4>', opened)
        self.assertEqual(self.run_js("bHumanDec()", on=False), "")   # no behavior story: the widget's empty state

    def test_both_widgets_share_one_row_and_table(self):
        s = self.source
        self.assertEqual(s.count("function dRowHtml("), 1)
        row = s[s.index("function decRow("):s.index("function bHumanDec()")]
        self.assertIn("return dRowHtml(uid, d.n, d.text, cells,", row)
        self.assertIn('dTab(["Decision", "Against the plan", "Type", "Repo", "PR", "Answer"]', s)
        self.assertIn("bdec: { label: \"Key decisions\", what: \"The design decisions behind the change, and what each was chosen over\", render: bHumanDec,", s)
        self.assertIn('(x.closest(".sbody, .wfm-b, .rd-w") || document).querySelectorAll("[data-dtog]")', s)   # Expand all acts on its own table


if __name__ == "__main__":
    unittest.main()
