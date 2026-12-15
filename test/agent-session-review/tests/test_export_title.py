import html
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from cockpit import collect as C
from cockpit.util import ROOT, load_config

# Titles that re.sub would read as escapes if used as a replacement template.
TITLES = [r"Fix C:\dir\new", r"line\nbreak", r"group \1 ref", r"whole \g<0> match", "trailing backslash \\"]


def title_of(page):
    return html.unescape(re.search(r"<title>(.*?)</title>", page, re.S).group(1))


class ExportTitleTests(unittest.TestCase):
    """A title is text, never a re.sub template: backslashes survive every export path."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._sessions = C.SESSIONS
        C.SESSIONS = self.tmp / "sessions"
        cfg = load_config()
        shutil.copytree(ROOT / "fixtures" / "demo-memory", self.tmp / "mem")
        cfg["memory"] = {"amr": str(self.tmp / "mem/amr"), "okf": str(self.tmp / "mem/okf"), "auto_commit": False}
        fx = json.loads((ROOT / "fixtures" / "demo-prs.json").read_text())
        _, self.sdir = C.build(fx["prs"], cfg, demo=True, session="ttl", reviewer_login="x")

    def tearDown(self):
        C.SESSIONS = self._sessions
        shutil.rmtree(self.tmp)

    def test_as_fragment_keeps_backslashes(self):
        from cockpit.export import as_fragment
        page = "<html><head><title>old</title></head><body><p>x</p></body></html>"
        for t in TITLES:
            with self.subTest(title=t):
                self.assertEqual(title_of(as_fragment(page, t)), t)

    def test_export_title_keeps_backslashes(self):
        from cockpit.export import export
        for t in TITLES:
            for kw in ({"style": "cockpit"}, {"style": "cockpit", "fragment": True}):
                with self.subTest(title=t, **kw):
                    self.assertEqual(title_of(export(self.sdir, title=t, **kw).read_text()), t)

    def test_build_uses_story_title_verbatim(self):
        from cockpit.export import build
        p = self.sdir / "review-data.json"
        data = json.loads(p.read_text())
        for t in TITLES:
            with self.subTest(title=t):
                p.write_text(json.dumps({**data, "story": [{"kind": "text", "title": t}]}))
                self.assertEqual(title_of(build(self.sdir)), f"{t} · PR review")
