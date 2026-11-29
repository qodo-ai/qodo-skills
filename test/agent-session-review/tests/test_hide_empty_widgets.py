import json
import subprocess
import unittest

from cockpit import util
from cockpit.appstate import APP_KEYS

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
NONE, FAIL = {"state": "none"}, {"state": "unavailable", "attempts": [{"via": "codebase", "ok": False, "error": "provider permission limited (403)"}]}
WD = {"widgets": {"assets": {"state": "valid", "fields": [{"field": "brief.assets", **NONE}]},
                  "system": {"state": "valid", "fields": [{"field": "system", **NONE}]},
                  "verdict": {"state": "unavailable", "fields": [{"field": "pr.checks", "pr": "o/a@x", **FAIL}, {"field": "pr.readiness", "pr": "o/a@x", **NONE}]},
                  "summary": {"state": "valid", "fields": [{"field": "brief", "state": "valid"}]}}, "fields": {"pr.checks": {"label": "CI checks", "fill": []}}}
PAGES = [{"id": "ov", "label": "Overview", "dividers": [], "blocks": ["summary", "verdict"]}, {"id": "sys", "label": "System", "dividers": ["Session review"], "blocks": ["system"]},
         {"id": "req", "label": "Requirements", "dividers": [], "blocks": ["assets", "summary"]}]
DEF = [{"id": "ov", "widgets": ["summary"]}]


class HideEmptyWidgetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.part = (util.ROOT / "app/styles/widgetdata.js").read_text()
        cls.package = (util.ROOT / "app/styles/package.js").read_text()

    def run_js(self, expr, saved=None, edit=False, layout=None, wd=None):
        part = self.part.split("/* the warning icon on every view's title")[0] + self.part[self.part.index("/* Hide widgets with nothing to show"):self.part.index("document.addEventListener", self.part.index("/* Hide widgets"))]
        code = (f"const KIT={{host:{{widget_data:{json.dumps(wd or WD)}}}}},C={{prs:[]}},S={{pr:'all'}},DB={json.dumps({} if saved is None else {'cockpit:hide-empty': saved})},"
                "store={get:(k,d)=>k in DB?DB[k]:d,set:(k,v)=>{DB[k]=v;}},prOn=()=>true,esc=String,shortPr=String,"
                f"EDIT={json.dumps(edit)},LAYOUT={{pages:{json.dumps(layout or DEF)}}},LDEF=()=>({{pages:{json.dumps(DEF)}}});" + part + f"result={expr};")
        out = subprocess.run(["node", "-e", SCRIPT], input=json.dumps({"code": code}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_only_widgets_whose_data_has_none_by_definition_hide(self):
        tabs = self.run_js(f"wdHide({json.dumps(PAGES)})")
        self.assertEqual([(t["id"], t["blocks"]) for t in tabs], [("ov", ["summary", "verdict"]), ("req", ["summary"])])   # verdict failed a read: it stays
        self.assertEqual(tabs[1]["dividers"], ["Session review"])   # the emptied System page's divider moves to the next page
        self.assertEqual(self.run_js("[wdNoneByDef('assets'), wdNoneByDef('verdict'), wdNoneByDef('nope')]"), [True, False, False])
        unwritten = {"widgets": {"assets": {"state": "valid", "fields": [{"field": "brief.assets", "state": "gap", "optional": True}]},
                                 "bhv": {"state": "gap", "fields": [{"field": "flow.behaviors", "state": "gap"}]}}, "fields": {}}
        self.assertEqual(self.run_js("[wdNoneByDef('assets'), wdNoneByDef('bhv')]", wd=unwritten), [True, False])   # an optional field never written hides; a required one keeps its warning

    def test_the_default_layout_hides_them_until_the_reader_says_otherwise(self):
        self.assertTrue(self.run_js("wdHideOn()"))   # the system default layout
        self.assertFalse(self.run_js("wdHideOn()", layout=[{"id": "mine", "widgets": ["summary"]}]))   # a layout of your own keeps showing them
        self.assertFalse(self.run_js("wdHideOn()", saved=False)); self.assertTrue(self.run_js("wdHideOn()", saved=True, layout=[{"id": "mine", "widgets": []}]))
        self.assertEqual(len(self.run_js(f"wdHide({json.dumps(PAGES)})", saved=False)), 3)
        self.assertEqual(len(self.run_js(f"wdHide({json.dumps(PAGES)})", edit=True)), 3)   # Edit shows every page
        self.assertIn("cockpit:hide-empty", APP_KEYS)   # kept with the other app settings
        self.assertEqual(self.run_js("[wdShown('assets'), wdShown('verdict'), wdShown('summary')]"), [False, True, True])   # the Reader's list follows the preference
        self.assertTrue(self.run_js("wdShown('assets')", saved=False)); self.assertTrue(self.run_js("wdShown('assets')", edit=True))
        empty = [{"id": "sys", "label": "System", "dividers": [], "blocks": ["system"]}, {"id": "req", "label": "Requirements", "dividers": [], "blocks": ["assets"]}]
        lay = [{"id": "sys", "widgets": ["system"]}, {"id": "req", "widgets": ["assets"]}]
        self.assertEqual(len(self.run_js(f"wdHide({json.dumps(empty)})", saved=True, layout=lay)), 2)   # every widget empty: none hidden
        self.assertEqual(self.run_js("[wdShown('system'), wdShown('assets')]", saved=True, layout=lay), [True, True])   # and the Reader agrees with the pages
        self.assertIn("cockpit:hdecision-filter", APP_KEYS)   # the Human decisions filter carries across reviews, as Agent decisions' does

    def test_nothing_to_collect_is_not_a_data_warning(self):
        self.assertEqual(self.run_js("wdReason('verdict').text"), "Qodo doesn't have permission to read the CI checks")   # the none field isn't the reason
        self.assertIsNone(self.run_js("wdReason('assets')"))

    def test_the_toggle_sits_in_preferences_and_filters_the_layout(self):
        self.assertIn('<i class="hsw" aria-hidden="true"></i></button>` + wdPrefRow();', self.package)
        self.assertIn("tabs: wdHide(LAYOUT.pages.map(", self.package)   # pages and the side nav both come from these tabs
        self.assertIn("<b>Hide empty widgets</b><em>Widgets with no data to show</em>", self.part)   # a short name and sub-text


if __name__ == "__main__":
    unittest.main()
