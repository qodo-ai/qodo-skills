import re
import unittest

from cockpit import util


class ResearchPreviewBadgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (util.ROOT / "app/styles/package.html").read_text()

    def test_the_banner_sits_between_the_pages_and_the_footer(self):
        h = self.html
        menu, banner, foot = h.index('<nav class="snav-menu"'), h.index('<div class="rp-ban"'), h.index('<div class="snav-foot" id="snavfoot"></div>')
        self.assertTrue(menu < banner < foot)
        self.assertNotIn("snav-fw", h)   # the footer is its own block again, with its own divider
        self.assertIn("<b>Research preview</b><span>Features may change</span>", h)
        self.assertNotIn("<a ", h[banner:foot])   # a static label, not a link

    def test_it_is_a_full_width_banner_with_colors_from_theme_tokens(self):
        h = self.html
        self.assertIn(".snav-rp{flex:none; padding:0 10px 10px}", h)   # the page items' 10px inset, full width
        rule = re.search(r"\.rp-ban\{([^}]*)\}", h).group(1)
        for part in ("display:flex", "border:1px solid var(--rp-line)", "border-radius:8px", "linear-gradient(135deg, var(--rp-bg1), var(--rp-bg2))"):
            self.assertIn(part, rule)
        self.assertIn(".rp-t b{font-size:12px; font-weight:500}", h)
        self.assertIn("--rp-bg1:#F6F5FF; --rp-bg2:#EEECFF; --rp-line:#DDDCFF; --rp-icon:#634FD1;", h)            # light
        self.assertEqual(h.count("--rp-bg1:#16132A; --rp-bg2:#1D1838; --rp-line:#2E2659; --rp-icon:#A8A1FD;"), 2)   # dark: system and chosen
        self.assertNotIn("--chip-rp-", h)

    def test_the_collapsed_menu_shows_only_the_icon_and_keeps_the_label(self):
        h = self.html
        self.assertIn(".nv-mini .rp-t{position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0 0 0 0); white-space:nowrap}", h)   # out of sight, still read out
        self.assertNotIn(".nv-mini .rp-t{display:none}", h)
        self.assertIn('<div class="rp-ban" role="note"', h)   # a note, not a control: no tabindex, no button
        self.assertIn(".nv-mini .rp-ban{justify-content:center; padding:8px 0}", h)
        self.assertIn('title="Research preview: features may change"', h)   # the rail's icon still says what it is


if __name__ == "__main__":
    unittest.main()
