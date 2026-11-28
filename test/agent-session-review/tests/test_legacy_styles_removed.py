import contextlib
import io
import unittest
from unittest import mock

from cockpit import util
from cockpit.styles import DEFAULT, STYLES, cli_style, require, saved_style

GONE = ("focus", "risk", "verdict", "guided", "behavior", "console", "onepage", "decisions", "living", "briefing", "literate")


class LegacyStylesRemovedTests(unittest.TestCase):
    def test_only_work_package_and_the_notes_app_are_left(self):
        self.assertEqual(sorted(STYLES), ["cockpit", "package"])
        for name in GONE:
            self.assertFalse((util.ROOT / "app/styles" / f"{name}.html").exists(), name)
            self.assertRaises(ValueError, require, name)
        self.assertEqual(sorted(p.name for p in (util.ROOT / "app/styles").glob("*.html")), ["package.html"])

    def test_the_page_offers_no_old_review_styles(self):
        s = (util.ROOT / "app/styles/package.js").read_text()
        self.assertNotIn('["style", "Review style"', s)   # Settings has no Review style tab
        self.assertNotIn("Decision Review →", s)
        gal = s[s.index("function lgalHtml()"):s.index("setTimeout(wcAuto")]
        self.assertIn('sec("Layouts", "Ready-made ways to lay out a review", LGAL)', gal)   # the Marketplace's layouts replace them
        self.assertNotIn("Review styles", gal)

    def test_layouts_named_after_old_styles_are_work_package_layouts(self):
        import json, subprocess
        s = (util.ROOT / "app/styles/package.js").read_text()
        lgal = s[s.index("const LGAL = [") + 13:s.index("];", s.index("const LGAL = [")) + 1]
        wstart = s.index("{", s.index("const WIDGETS = {"))
        code = ("const VIEWDEF={},LDEF=()=>({pages:[],dividers:[]});const LGAL=" + lgal + ";const src=require('fs').readFileSync(0,'utf8');"
                "let d=0,j=0;for(;j<src.length;j++){if(src[j]=='{')d++;else if(src[j]=='}'&&!--d)break;}"
                "const known=new Set([...src.slice(1,j).matchAll(/^\\s{2}(\\w+):/gm)].map(m=>m[1]));"
                "process.stdout.write(JSON.stringify(LGAL.slice(1).map(g=>({id:g.id,text:JSON.stringify(g),miss:g.pages.flatMap(p=>p.widgets).filter(w=>!known.has(w))}))))")
        out = subprocess.run(["node", "-e", code], input=s[wstart:], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        layouts = {g["id"]: g for g in json.loads(out.stdout)}
        for name in GONE:
            if name in layouts:   # a layout of Work Package widgets: every widget exists, and nothing names or links to the old style
                self.assertEqual(layouts[name]["miss"], [], name)
                self.assertNotRegex(layouts[name]["text"], r"(?i)\bstyle\b|/s/|\.html", name)
        self.assertTrue({"focus", "verdict", "guided", "behavior", "console"} <= set(layouts))

    def test_a_saved_older_style_opens_work_package(self):
        self.assertEqual(DEFAULT, "package")
        for saved in ({"style": "focus"}, {"style": "cockpit"}, {"style": "Guided"}, {}):
            self.assertEqual(saved_style(saved), "package")
        for name in ("server.py", "export.py"):
            code = (util.ROOT / "cockpit" / name).read_text()
            self.assertIn("saved_style(", code, name)
            self.assertNotIn('.get("style"))', code, name)   # nothing reads the saved style directly

    def test_an_old_style_flag_says_so_in_one_line_and_opens_work_package(self):
        for given, want, said in ((None, "package", ""), ("package", "package", ""), ("Package", "package", ""), ("cockpit", "cockpit", ""), ("Cockpit", "cockpit", ""),
                                  ("focus", "package", "The 'focus' review style was removed; opening Work Package.\n")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(cli_style(given), want, given)
            self.assertEqual(err.getvalue(), said, given)

    def test_the_cli_still_reaches_the_notes_app(self):
        from cockpit import __main__ as cli
        err, out = io.StringIO(), util.HOME / "notes.html"
        with mock.patch.dict("os.environ"), mock.patch.object(cli, "_session_dir", return_value=util.HOME), mock.patch("cockpit.actions.remember_cwd"), \
                mock.patch("cockpit.server.serve") as serve, mock.patch("cockpit.export.export", return_value=mock.Mock(stat=lambda: mock.Mock(st_size=0))) as export, \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            cli.main(["serve", "--style", "cockpit", "--no-open"])
            cli.main(["export", "--style", "cockpit", "--out", str(out)])
        self.assertEqual(serve.call_args.args[3], "cockpit")
        self.assertEqual(export.call_args.kwargs["style"], "cockpit")
        self.assertEqual(err.getvalue(), "")   # no "removed" line for the notes app

    def test_the_cli_accepts_an_old_style_name_without_a_traceback(self):
        from cockpit import __main__ as cli
        err = io.StringIO()
        with mock.patch.dict("os.environ"), mock.patch.object(cli, "_session_dir", return_value=util.HOME), \
                mock.patch("cockpit.server.serve") as serve, mock.patch("cockpit.actions.remember_cwd"), contextlib.redirect_stderr(err):
            cli.main(["serve", "--style", "guided", "--no-open"])
        self.assertEqual(serve.call_args.args[3], "package")
        self.assertEqual(err.getvalue(), "The 'guided' review style was removed; opening Work Package.\n")

    def test_old_style_links_open_work_package(self):
        from cockpit import server as srv
        page = mock.Mock()
        srv.Handler._style(page, "focus")
        page.send_response.assert_called_once_with(302)
        page.send_header.assert_called_once_with("Location", "/")


if __name__ == "__main__":
    unittest.main()
