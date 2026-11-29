import unittest

from cockpit import util
from cockpit.styles import DEFAULT, saved_style


class LegacyStylesHiddenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (util.ROOT / "app/styles/package.js").read_text()

    def test_the_work_package_page_offers_no_old_review_styles(self):
        s = self.source
        self.assertNotIn('["style", "Review style"', s)   # Settings has no Review style tab
        self.assertNotIn("function stylesTab()", s)
        self.assertNotIn("KIT.host.styles || []).find((x) => x.id === \"decisions\")", s)   # no Decision Review links
        self.assertNotIn("Decision Review →", s)
        self.assertNotIn('if (/^style-/.test(h0)) { const r = findRecipe', s)   # an old #style- link doesn't switch the page
        gal = s[s.index("function lgalHtml()"):s.index("setTimeout(wcAuto")]
        self.assertIn('sec("Layouts", "Ready-made ways to lay out a review", LGAL)', gal)   # the Marketplace's layouts replace them
        self.assertNotIn("Review styles", gal); self.assertNotIn("esc(g.from)", gal)

    def test_a_saved_older_style_opens_work_package(self):
        self.assertEqual(DEFAULT, "package")
        for saved in ({"style": "focus"}, {"style": "cockpit"}, {"style": "Guided"}, {}):
            self.assertEqual(saved_style(saved), "package")
        for name in ("server.py", "export.py", "__main__.py"):
            code = (util.ROOT / "cockpit" / name).read_text()
            self.assertIn("saved_style(", code, name)
            self.assertNotIn('.get("style"))', code, name)   # nothing reads the saved style directly


if __name__ == "__main__":
    unittest.main()
