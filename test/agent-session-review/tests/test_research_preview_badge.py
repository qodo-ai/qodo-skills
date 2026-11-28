import re
import unittest

from cockpit import util


class ResearchPreviewBadgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (util.ROOT / "app/styles/package.html").read_text()

    def test_the_badge_sits_between_the_pages_and_the_refresh_row(self):
        h = self.html
        menu, badge, foot = h.index('<nav class="snav-menu"'), h.index('<span class="rp-chip">Research preview</span>'), h.index('<div class="snav-foot"')
        self.assertTrue(menu < badge < foot)
        self.assertNotIn("<a ", h[badge - 40:badge + 60])   # a static label, not a link

    def test_it_is_the_portal_badge_with_colors_from_theme_tokens(self):
        rule = re.search(r"\.rp-chip\{([^}]*)\}", self.html).group(1)
        for part in ("height:18px", "padding:2px 6px", "border:1px solid var(--chip-rp-border)", "border-radius:6px",
                     "background:transparent", "color:var(--chip-rp-text)", "font-size:10px", "line-height:1.5", "letter-spacing:.2px"):
            self.assertIn(part, rule)
        self.assertIn("--chip-rp-border:#9084FC; --chip-rp-text:#39277F;", self.html)                    # light
        self.assertEqual(self.html.count("--chip-rp-border:#39277F; --chip-rp-text:#A8A1FD;"), 2)        # dark: system and chosen

    def test_the_collapsed_menu_hides_it(self):
        self.assertIn(".nv-mini .snav-rp{display:none}", self.html)


if __name__ == "__main__":
    unittest.main()
