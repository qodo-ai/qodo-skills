import re
import unittest

from cockpit import util


class CodeChangesFoldTests(unittest.TestCase):
    """Code changes opens at file level: every repo box and folder open, each file (and its parts and diffs) folded."""

    def test_code_changes_opens_at_file_level(self):
        wt = (util.ROOT / "app/styles/walkthrough.js").read_text()
        pkg = (util.ROOT / "app/styles/package.js").read_text()
        self.assertIn("const EXPAND = false;", pkg)   # folds inside a widget start closed
        self.assertRegex(wt, r"\{ q: \"\", open: \{\}, dirs: true \}\);")   # folders start open on every load
        self.assertIn('open = BW.open[key] ?? (BW.dirs || EXPAND);', wt)   # a folder: open unless folded by hand or by Collapse all
        self.assertIn("const ms = bwParts(f), open = (BW.open[f.uid] ?? EXPAND) || !!BW.q.trim();", wt)   # a file: folded until opened (or a search matches)
        self.assertIn('${BW.open[m.uid] ?? EXPAND ? " open" : ""}', wt)   # a part and its diff: folded
        box = wt[wt.index("else { const fs = bwFiles();"):wt.index("if (out.length === 1")]
        self.assertIn("box: true", box); self.assertNotIn("fold: true", box)   # a repo box never folds


if __name__ == "__main__":
    unittest.main()
