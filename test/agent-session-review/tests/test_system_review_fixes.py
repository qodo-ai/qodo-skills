"""The System widget after the Qodo review of qodo-ai/qodo-skills#198: one test per thread or summary finding."""
import json
import unittest

from cockpit import util, widget_schema
from cockpit.system import normalize, resolve

from .test_system_widget import DEF, USE, RenderBase, data, raw, run_node


class PR198FixTests(RenderBase, unittest.TestCase):
    """The Qodo review of qodo-ai/qodo-skills#198 at d72fa68: the threads and the summary-only findings."""
    def rows(self, r):
        sysd, warn = normalize(r, data(), fetch=False)
        rows = {x["field"]: x["state"] for x in widget_schema.validate({**data(), "system": sysd})["widgets"]["system"]["fields"]}
        return sysd, rows, warn

    def test_an_empty_unknown_list_is_checked_and_starts_the_questions(self):   # 4731452643
        sysd, rows, _ = self.rows(raw(unknown=[]))
        self.assertEqual((sysd["unknown"], "unknown" in sysd["answered"]), ([], True))
        self.assertEqual(rows["system.costs"], "gap")   # the other questions are now asked
        y = resolve({**data(), "system": sysd})
        self.assertEqual(y["unknown"], []); self.assertIn("Checked, none found", self.run_js(y, "unknownHtml()"))

    def test_one_checked_contract_does_not_settle_the_others(self):   # summary: unchecked contract data passes
        other = {"id": "evt", "name": "evt", "kind": "event", "change": "added", "from": "api", "to": ["cli"], "prs": ["o/api#1"], "defined": [DEF]}
        r = raw(contract={"data": {"fields": [], "queries": [], "cache": []}}); r["contracts"].append(other)
        sysd, rows, _ = self.rows(r)
        self.assertEqual(("contracts_with_data" in sysd, rows["system.data"]), (False, "gap"))
        r["contracts"][1] = {**other, "data": {"unknown": [{"what": "the payload", "why": "built at runtime"}]}}   # an unknown is an answer
        sysd, rows, _ = self.rows(r)
        self.assertEqual((sysd["contracts_with_data"], rows["system.data"]), (["roots", "evt"], "valid"))
        cfg, rows, _ = self.rows(raw(contract={"kind": "config", "data": {"cache": []}}))   # no contract carries data: nothing to ask
        self.assertEqual((cfg["contracts_with_data"], rows["system.data"]), ([], "none"))

    def test_flows_of_text_alone_leave_the_data_path_open(self):   # summary: old flows hide an unanswered data-path gap
        text_only = raw(unknown=[], flows=[{"title": "f", "steps": [{"text": "a", "contract": "roots"}]}])
        sysd, rows, _ = self.rows(text_only)
        self.assertEqual(("flows_written" in sysd, rows["system.flows"]), (False, "gap"))
        traced = raw(unknown=[], flows=[{"title": "f", "steps": [{"text": "a", "contract": "roots", "pr": "o/api#1"}]}])
        self.assertEqual(self.rows(traced)[1]["system.flows"], "valid")

    def test_a_query_along_its_own_contract_draws_no_extra_line(self):   # summary: map claims no contract where one exists
        y = self.resolved(contract={"data": {"queries": [{"op": "read", "target": "Client", "ref": DEF}, {"op": "write", "target": "cli", "ref": DEF}]}})
        self.assertEqual(self.run_js(y, "dataLinks()"), [])   # roots runs api → cli: its arrow already joins them

    def test_long_camel_case_names_wrap_between_words(self):   # 4731452645
        src = (util.ROOT / 'app/styles/contract-map.js').read_text()
        line = next(l for l in src.splitlines() if l.lstrip().startswith("const brk = "))
        got = run_node(self, "const esc=String,plain=String;" + line + "\nresult=brk('RoomPermissionsSerializer.v2_x');")
        self.assertEqual(got, "Room<wbr>Permissions<wbr>Serializer.<wbr>v2_<wbr>x")
        rule = next(l for l in src.splitlines() if l.startswith(".cm .cm-pill .n{"))
        self.assertIn("overflow-wrap:break-word", rule)   # a single word too long for the pill wraps rather than being cut off

    def test_a_lane_step_jumps_the_stepper_and_shows_its_contract_and_code(self):   # 4731452640, 4731452642
        y = self.resolved(flows=[{"title": "f", "steps": [{"text": "a", "contract": "roots", "ref": USE}, {"text": "b", "pr": "o/api#1"}]}])
        html = self.run_js(y, "lanesIn(Y.flows[0], 0, 0)")
        self.assertIn('data-cmflowat="0:1"', html); self.assertIn('data-cmc="roots"', html); self.assertIn("use.py:5", html)

    def test_a_step_cites_code_lines_or_carries_no_claim(self):   # summary: flow steps accept notes / refs without lines
        steps = [{"text": "a", "ref": {"outside": True, "note": "the gateway"}, "moves": "rows"}, {"text": "b", "ref": {"pr": "o/api#1", "path": "api/models.py"}, "moves": "x"}]
        sysd, warn = normalize(raw(flows=[{"title": "f", "steps": steps}]), data(), fetch=False)
        self.assertEqual([("ref" in s, "moves" in s) for s in sysd["flows"][0]["steps"]], [(False, False), (False, False)])
        self.assertEqual(sum("cites no code lines" in w for w in warn), 2); self.assertTrue(any("moves and cost need a ref" in w for w in warn))

    def test_a_dropped_duplicate_lends_nothing(self):   # summary: a dropped duplicate's details reach the kept entry
        r = raw(); r["components"] = [{"id": "api", "name": "API", "kind": "ui"}, {"id": "api", "name": "dup", "part": "table"}, r["components"][1]]
        r["contracts"].append({**r["contracts"][0], "data": {"cache": []}, "agent_decision": "o/api#1|d1"})
        sysd, _ = normalize(r, data(), fetch=False)
        self.assertNotIn("part", sysd["components"][0]); self.assertNotIn("data", sysd["contracts"][0]); self.assertNotIn("agent_decision", sysd["contracts"][0])

    def test_new_refs_read_no_excerpts(self):   # summary: new refs fetch code excerpts nobody sees
        from unittest import mock
        unchanged = {"repo": "o/api", "path": "api/other.py", "from": 1, "to": 2}
        with mock.patch("cockpit.system._excerpt", return_value=("x", 0)) as read:
            normalize(raw(costs=[{"id": "c", "title": "t", "refs": [unchanged]}], contract={"data": {"cache": [{"where": "w", "ref": unchanged}]}}), data())
        self.assertEqual(read.call_count, 0)   # the page links these lines and never shows an excerpt

    def test_a_part_with_an_invalid_kind_and_a_part_is_not_labelled_service(self):   # summary: database icon labelled service
        sysd, _ = normalize({**raw(), "components": [{"id": "api", "name": "API", "kind": "gizmo", "part": "table"}, {"id": "cli", "name": "C", "kind": "ui"}]}, data(), fetch=False)
        api = sysd["components"][0]
        self.assertEqual((api["kind"], api["part"], api["kind_given"]), ("service", "table", False))
        self.assertEqual(self.run_js(self.resolved(), f"kindLabel({json.dumps(api)})"), "Database / table")


class Round4FixTests(unittest.TestCase):
    """The Qodo round-4 threads on qodo-ai/qodo-skills#198."""
    def rows(self, r):
        sysd, _ = normalize(r, data(), fetch=False)
        rows = {x["field"]: x["state"] for x in widget_schema.validate({**data(), "system": sysd})["widgets"]["system"]["fields"]}
        return sysd, rows

    def test_a_package_with_no_data_contract_can_finish(self):   # 4731596343
        cfg = raw(contract={"kind": "config"}, costs=[])   # took up the questions, nothing carries data
        sysd, rows = self.rows(cfg)
        self.assertEqual((sysd["contracts_with_data"], rows["system.data"]), ([], "none"))
        old, rows = self.rows(raw(contract={"kind": "config"}))   # an older config-only package: untouched, not asked
        self.assertEqual(("contracts_with_data" in old, rows["system.data"]), (False, "none"))

    def test_every_step_of_every_flow_must_be_placed(self):   # 4731596346
        placed, text = {"text": "a", "pr": "o/api#1"}, {"text": "b"}
        for flows, want in (([{"title": "f", "steps": [placed, text]}], "gap"),   # one step placed, one text-only
                            ([{"title": "f", "steps": [placed]}, {"title": "g", "steps": [text]}], "gap"),   # a placed flow and a text-only one
                            ([{"title": "f", "steps": [placed, {"text": "c", "ref": USE}]}], "valid"),
                            ([], "none")):
            with self.subTest(flows=flows):
                sysd, rows = self.rows(raw(unknown=[], flows=flows))
                self.assertEqual(rows["system.flows"], want)
                self.assertEqual("flows_written" in sysd, want != "gap")

if __name__ == '__main__':
    unittest.main()
