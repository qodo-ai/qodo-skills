"""enrich never fails with a traceback on a wrongly shaped field: it coerces one object to a one-item list where a
list goes, or warns and leaves that section as it was."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cockpit import collect as C
from cockpit.enrich import enrich
from cockpit.util import ROOT, load_config

P1 = "qodo-ai/shop-demo#101"
BAD = ("x", 7, {"a": 1}, ["x"], [7], [["x"]])


class EnrichShapeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self._sessions = C.SESSIONS
        C.SESSIONS = self.tmp / "sessions"
        cfg = load_config()
        shutil.copytree(ROOT / "fixtures" / "demo-memory", self.tmp / "mem")
        cfg["memory"] = {"amr": str(self.tmp / "mem/amr"), "okf": str(self.tmp / "mem/okf"), "auto_commit": False}
        fx = json.loads((ROOT / "fixtures" / "demo-prs.json").read_text())
        _, self.sdir = C.build(fx["prs"], cfg, demo=True, session="shape", reviewer_login="x")
        self.demo = json.loads((ROOT / "fixtures" / "demo-enrich.json").read_text())
        enrich(self.sdir, self.demo)

    def tearDown(self):
        C.SESSIONS = self._sessions
        shutil.rmtree(self.tmp)

    def data(self):
        return json.loads((self.sdir / "review-data.json").read_text())

    def test_behavior_links_written_as_one_object_is_read_as_a_list(self):
        behavior = copy.deepcopy(self.demo["behavior"])
        self.assertIsInstance(behavior.get("links"), list)
        used = {ln.get("link") for f in behavior["files"] for h in f["hunks"] for ln in h["lines"] if ln.get("link")}
        one = next(l for l in behavior["links"] if l["id"] in used) if used else behavior["links"][0]
        for f in behavior["files"]:   # keep only the lines that use this one link, so the sketch stays valid
            for h in f["hunks"]:
                for ln in h["lines"]:
                    if ln.get("link") and ln["link"] != one["id"]:
                        ln.pop("link")
        behavior["links"] = one   # the shape seen in three live runs: an object, not a list
        res = enrich(self.sdir, {"behavior": behavior})
        self.assertIn("behavior links: write a list of objects; one object was read as a one-item list", res["warnings"])
        self.assertEqual(self.data()["behavior"]["links"], [one])   # saved as the list the page reads

    def test_no_wrongly_shaped_section_raises(self):
        before = self.data()
        for key in ("behavior", "story", "impact", "deploy", "notices", "system", "routes", "criticality", "door",
                    "context", "knowledge", "prs"):
            for value in BAD:
                with self.subTest(key=key, value=value):
                    res = enrich(self.sdir, {key: value})
                    self.assertIsInstance(res["warnings"], list)
        self.assertEqual(self.data()["prs"][0]["key"], before["prs"][0]["key"])

    def test_no_wrongly_shaped_pr_field_raises(self):
        for field in ("layers", "decisions", "story", "stances", "attention", "quality", "diagrams", "summary"):   # findings: rejected (test_review_round_three)
            for value in BAD:
                with self.subTest(field=field, value=value):
                    res = enrich(self.sdir, {"prs": {P1: {field: value}}})
                    self.assertIsInstance(res["warnings"], list)

    def test_deeper_shapes_inside_a_section_are_warnings(self):
        story = [{"kind": "flow", "answers": "not a list", "decisions": ["not an object"], "contracts": {"contract": "c"}}]
        res = enrich(self.sdir, {"story": story, "behavior": {"files": [{"pr": P1, "path": "x", "hunks": {"lines": "y"}}]}})
        self.assertTrue(res["warnings"])

    def test_unknown_fields_are_warned_and_a_top_level_brief_points_to_its_story_beat(self):
        before = self.data()["story"]
        res = enrich(self.sdir, {"brief": {"assets": []}, "prs": {P1: {"notes": "x"}}})
        self.assertIn("brief: not an enrich field, so it was ignored; it is a story beat: send `story: [{kind: brief, ...}]` (path story[kind=brief])",
                      res["warnings"])
        self.assertTrue(any(w.startswith(f"prs.{P1}.notes: not an enrich field") for w in res["warnings"]))
        self.assertEqual(self.data()["story"], before)

    def test_gaps_names_the_story_path_for_beat_fields(self):
        from cockpit.widget_schema import load
        fields = load()["fields"]
        for fid, path in (("brief.assets", "story[kind=brief].assets"), ("flow.decisions", "story[kind=flow].decisions"), ("flow.contracts", "story[kind=flow].contracts")):
            write = next(s["write"] for s in fields[fid]["fill"] if s["via"] == "agent")
            self.assertIn(path, write, fid)
            self.assertEqual(fields[fid]["path"], path)

    def test_the_cli_prints_a_message_instead_of_a_traceback(self):
        bad = self.tmp / "bad.json"
        bad.write_text("{not json")
        run = subprocess.run([sys.executable, "-B", "-m", "cockpit", "enrich", str(bad), "--session", self.sdir.name],
                             cwd=ROOT, capture_output=True, text=True, env={**__import__("os").environ, "REVIEW_COCKPIT_HOME": str(self.tmp)})
        self.assertNotEqual(run.returncode, 0)
        self.assertNotIn("Traceback", run.stderr)
        self.assertIn("is not valid JSON", run.stderr)



class ProductEnrichShapeTests(unittest.TestCase):
    def test_product_enrich_and_refresh_survive_a_misshapen_section(self):
        from tests import test_product_enrich_refresh as helpers
        helper = helpers.ProductEnrichRefreshTests()
        with helper.session() as (root, sd, cfg, read):
            enrich(sd, helper.authored())
            res = enrich(sd, {"behavior": {"links": {"id": "l1", "text": "shared"}, "files": []},
                              "story": [{"kind": "flow", "answers": "x", "decisions": ["y"]}], "knowledge": 7})
            self.assertIn("behavior links: write a list of objects; one object was read as a one-item list", res["warnings"])
            self.assertIn("knowledge: write a list of objects, not int; left out", res["warnings"])
            helper.run_cli(["refresh", "--session", "s"])   # the saved enrich.json is re-applied without a traceback
            self.assertEqual(json.loads((sd / "review-data.json").read_text())["prs"][0]["key"], helpers.KEY)


if __name__ == "__main__":
    unittest.main()
