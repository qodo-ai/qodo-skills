import re
import unittest

from cockpit import util


class ResearchPreviewBadgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (util.ROOT / "app/styles/package.html").read_text()

    def test_the_badge_sits_in_the_footer_centered_over_the_refresh_time(self):
        h = self.html
        self.assertIn('<div class="snav-fw"><div class="snav-rp"><span class="rp-chip">Research preview</span></div><div class="snav-foot" id="snavfoot"></div></div>', h)
        self.assertIn(".snav-fw{flex:none; border-top:1px solid var(--line)} .snav-fw .snav-foot{border-top:0}", h)   # one divider, above the badge
        self.assertIn(".snav-rp{display:flex; justify-content:center; padding:10px 94px 0 10px}", h)   # the time's box: 10px + More and Settings
        self.assertIn("width:38px; height:38px", h[h.index(".snav-fd{"):])   # the buttons that padding accounts for
        badge = h.index('<span class="rp-chip">Research preview</span>')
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
        self.assertIn("body:not(.nv-mini) .snav-rp + .snav-foot{padding-top:6px}", self.html)   # the rail keeps its own footer padding


if __name__ == "__main__":
    unittest.main()
