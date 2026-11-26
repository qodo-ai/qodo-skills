import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import appstate, util

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
KEY = "cockpit:my-layouts"
SEEDED = {"id": "dana", "name": "Dana's layout", "from": "Dana's own layout", "what": "Two pages", "pages": [{"id": "verdict", "label": "Scope", "widgets": ["summary"]}]}
MINE = {"id": "my-abc", "name": "My review", "saved": "2026-11-20T10:00:00Z", "pages": [{"id": "p", "label": "Page", "widgets": ["summary"]}]}


class MyLayoutsStartEmptyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (util.ROOT / "app/styles/package.js").read_text()

    def page_store(self, db):
        """package.js's My layouts start-up against a browser store holding `db`; returns the store after it ran."""
        code = (f"const DB={json.dumps(db)},store={{get:(k,d)=>k in DB?DB[k]:d,set:(k,v)=>{{DB[k]=v;}}}};"
                + self.source[self.source.index("const MYKEY = "):self.source.index("const myLayouts = ")] + "result=DB;")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_a_fresh_browser_store_gets_no_saved_layouts(self):
        self.assertEqual(self.page_store({}), {})   # nothing seeded: My layouts reads as an empty list
        self.assertNotIn("Dana's layout", self.source)   # only the cleanup still names it, by its `from`
        self.assertIn("No saved layouts yet.", self.source)   # the empty state My layouts shows

    def test_the_seeded_layout_leaves_a_browser_store_and_your_own_stays(self):
        renamed = {**SEEDED, "name": "Renamed"}
        self.assertEqual(self.page_store({KEY: [SEEDED, MINE, renamed]})[KEY], [MINE])
        own_dana = {**MINE, "id": "my-dana", "name": "Dana's layout"}   # a layout you saved under that name is yours
        self.assertEqual(self.page_store({KEY: [own_dana]})[KEY], [own_dana])

    def test_the_server_never_serves_or_keeps_the_seeded_layout(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(appstate, "path", lambda: Path(d) / "app-state.json"):
            self.assertEqual(appstate.load(), {})   # a fresh data home: no saved layouts
            (Path(d) / "app-state.json").write_text(json.dumps({KEY: [SEEDED, MINE], "cockpit:theme": "dark"}))
            self.assertEqual(appstate.load(), {KEY: [MINE], "cockpit:theme": "dark"})
            appstate.update({"cockpit:theme": "light"})   # the next save cleans the file too
            self.assertEqual(json.loads((Path(d) / "app-state.json").read_text())[KEY], [MINE])
            self.assertEqual(appstate.update({KEY: [SEEDED]})[KEY], [])   # an older page pushing it back doesn't restore it


if __name__ == "__main__":
    unittest.main()
