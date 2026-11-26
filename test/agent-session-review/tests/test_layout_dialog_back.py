import unittest

from cockpit import util


class LayoutDialogBackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (util.ROOT / "app/styles/package.js").read_text()

    def test_the_templates_opened_from_the_questions_go_back_to_them(self):
        s = self.source
        self.assertIn('return lDialog({ kind: "lgal", back: LD && LD.kind === "tpl" ? LD : null }); }', s)   # the answers so far ride along
        gal = s[s.index("function lgalHtml()"):s.index("setTimeout(wcAuto")]
        self.assertIn('aria-label="Back to Build your own review" title="Back">←</button>', gal)   # a Back in the header
        self.assertIn('data-ly="close">← Back to the questions</button>', gal)   # and in the footer
        self.assertIn('${LD.back ? `<button', gal)   # only when it came from the questions; Templates in the More menu just closes

    def test_every_way_out_of_a_dialog_returns_to_the_one_it_came_from(self):
        s = self.source
        self.assertIn('if (a === "close") return lDialog(LD && LD.back || null);', s)   # ✕, Cancel and Back
        self.assertIn('if (LD && e.target.id === "ldlg") return lDialog(LD.back || null);', s)   # a click beside it
        self.assertIn('e.stopPropagation(); lDialog(LD.back || null); }', s)   # Escape
        self.assertIn('back: LD && LD.kind === "mine" ? { kind: "mine" } : null', s)   # Add to my layouts from My layouts, the same way
        self.assertNotIn('lDialog(null); }\n  else if (e.key === "Enter"', s)


if __name__ == "__main__":
    unittest.main()
