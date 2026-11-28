import unittest

from cockpit import util
from cockpit.story import _human_decision
from cockpit.styles import SECTION_FAILED, SECTION_STATUS, section_words


def changed(*lines):
    return {"path": "a.ts", "hunks": [{"lines": [["+", None, n, "x"] for n in lines]}]}


class QodoReview189Tests(unittest.TestCase):
    """Regressions from Qodo's review of qodo-ai/qodo-skills#189."""

    def test_evidence_without_a_pr_goes_to_the_pr_whose_lines_it_cites(self):
        files = {"o/a#1": {"a.ts": changed(3, 4)}, "o/b#2": {"a.ts": changed(40, 41)}}
        warn = []
        x = _human_decision({"decision": "d", "why": "w", "ev": [{"path": "a.ts", "side": "new", "from": 40, "to": 41}]}, "d1", files, warn)
        self.assertEqual([(e["pr"], e["from"]) for e in x["ev"]], [("o/b#2", 40)])   # the later PR, not the first with the path
        self.assertEqual(warn, [])
        both = {"o/a#1": {"a.ts": changed(3)}, "o/b#2": {"a.ts": changed(3)}}
        warn = []
        self.assertEqual(_human_decision({"ev": [{"path": "a.ts", "from": 3}]}, "d2", both, warn)["ev"], [])
        self.assertEqual(warn, ["d2: ev a.ts 3-3 matches changed lines in o/a#1, o/b#2; name its pr"])   # never a guess
        warn = []
        self.assertEqual(_human_decision({"ev": [{"path": "a.ts", "from": 99}]}, "d3", files, warn)["ev"], [])
        self.assertEqual(len(warn), 1); self.assertIn("touches no changed line", warn[0])
        warn = []
        x = _human_decision({"ev": [{"pr": "o/a#1", "path": "a.ts", "from": 3}]}, "d4", files, warn)
        self.assertEqual([e["pr"] for e in x["ev"]], ["o/a#1"])   # a named pr is kept

    def test_a_failed_read_says_refresh_an_unsupported_one_doesnt(self):
        failed = section_words("checks", "unavailable", "codebase/read-review-data: gateway timeout (exit 1)")
        self.assertEqual((failed["why"], failed["fix"]), SECTION_FAILED)
        self.assertIn("Refresh", failed["fix"])
        self.assertEqual((section_words("checks", "unavailable")["why"], section_words("checks", "unavailable")["fix"]), SECTION_STATUS["unavailable"])
        styles = (util.ROOT / "cockpit/styles.py").read_text()
        self.assertIn("**section_words(k, str(v.get('status') or ''), str(v.get('error') or ''))", styles)

    def test_hash_links_route_whatever_the_saved_tab(self):
        s = (util.ROOT / "app/styles/package.js").read_text()
        self.assertIn('if (S.tab === "plan" && !hasPlan) S.tab = "walk";\nif (TABS.some(([id]) => id === h0) || Object.hasOwn(BLOCKS, h0)) S.tab = h0;', s)

    def test_the_reader_leaves_out_hidden_widgets(self):
        s = (util.ROOT / "app/styles/package.js").read_text()
        self.assertIn("p.widgets.filter((w) => BLOCKS[w] && wdShown(w))", s[s.index("const wseq = "):s.index("const wseq = ") + 200])
        self.assertIn("const wdShown = (b) => EDIT || !WD || !wdHideOn() || !wdNoneByDef(b);", (util.ROOT / "app/styles/widgetdata.js").read_text())


if __name__ == "__main__":
    unittest.main()
