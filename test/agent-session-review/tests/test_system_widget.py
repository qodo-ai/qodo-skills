"""The System widget's reviewer questions: fields, queries and cache per contract, where the data goes, hidden cost,
boundaries, what couldn't be established, and the changes no instruction asked for."""
import copy
import json
import shutil
import subprocess
import unittest

from cockpit import util, widget_schema
from cockpit.system import normalize, resolve

NODE = shutil.which("node")   # the page's own functions run in node; without it those tests say so and skip


def run_node(test, code: str):
    """Run page code in node and return its `result`; skips the test, naming the tool, when node isn't installed."""
    if not NODE:
        test.skipTest("node is not installed: the System widget's rendering tests run its page code in node")
    r = subprocess.run([NODE, '-e', SCRIPT], input=json.dumps({'code': code}), capture_output=True, text=True)
    test.assertEqual(r.returncode, 0, r.stderr)
    return json.loads(r.stdout)


SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
DEF = {"pr": "o/api#1", "path": "api/models.py", "from": 10, "to": 11}
USE = {"pr": "o/cli#2", "path": "client/use.py", "from": 5, "to": 5}


def data():
    f = {"path": "api/models.py", "role": "source", "additions": 2, "deletions": 0,
         "hunks": [{"lines": [[" ", 9, 9, "class A:"], ["+", None, 10, "    roots: list"], ["+", None, 11, "    pin: int"]]}]}
    g = {"path": "client/use.py", "role": "source", "additions": 1, "deletions": 0, "hunks": [{"lines": [["+", None, 5, "x = A().roots"]]}]}
    return {"session": "s", "prs": [
        {"key": "o/api#1", "repo": "o/api", "number": 1, "base": "main", "files": [f], "findings": [],
         "decisions": [{"id": "d1", "text": "Read roots per item", "status": "unplanned"}, {"id": "d2", "text": "Add roots", "status": "planned"}]},
        {"key": "o/cli#2", "repo": "o/cli", "number": 2, "base": "main", "files": [g], "findings": []}]}


def raw(**extra):
    con = {"id": "roots", "name": "A.roots", "kind": "table", "change": "added", "from": "api", "to": ["cli"], "prs": ["o/api#1"],
           "defined": [DEF], "used": [USE]}
    return {"summary": "x", "components": [{"id": "api", "name": "API", "repo": "o/api"}, {"id": "cli", "name": "Client", "repo": "o/cli"}],
            "contracts": [{**con, **extra.pop("contract", {})}], "flows": [{"title": "f", "steps": [{"text": "a", "contract": "roots"}]}], **extra}


class SystemDataTests(unittest.TestCase):
    def test_an_older_package_resolves_as_before(self):
        d = data()
        sysd, warn = normalize(raw(), d, fetch=False)
        self.assertEqual(warn, [])
        self.assertNotIn("costs", sysd); self.assertNotIn("boundaries", sysd); self.assertNotIn("data", sysd["contracts"][0])
        y = resolve({**d, "system": sysd})
        self.assertEqual(y["unasked"], []); self.assertNotIn("costs", y); self.assertNotIn("boundaries", y)

    def test_fields_queries_and_cache_cite_code_or_are_left_out(self):
        d = data()
        body = {"fields": [{"field": "roots", "column": "a.roots", "ref": DEF}, {"field": "pin", "column": "a.pin"}],
                "queries": [{"op": "read", "target": "a", "text": "SELECT roots FROM a", "runs": "per item", "ref": DEF}],
                "cache": [], "unknown": [{"what": "the ORM query", "why": "built at runtime"}]}
        sysd, warn = normalize(raw(contract={"data": body}), d, fetch=False)
        got = sysd["contracts"][0]["data"]
        self.assertEqual([x["field"] for x in got["fields"]], ["roots"])
        self.assertTrue(any("data.fields[1]: cites no code" in w for w in warn))
        self.assertEqual(got["cache"], [])   # written empty: checked, none
        self.assertEqual(got["unknown"], [{"what": "the ORM query", "why": "built at runtime"}])
        q = resolve({**d, "system": sysd})["contracts"][0]["data"]["queries"][0]
        self.assertEqual((q["runs"], q["ref"]["changed"]), ("per item", True))   # the ref is checked against the diff

    def test_costs_and_boundaries_need_code_and_a_known_decision(self):
        d = data()
        sysd, warn = normalize(raw(
            costs=[{"id": "n1", "title": "a read per item", "kind": "n_plus_one", "count": "1 + N", "refs": [DEF], "contracts": ["roots", "nope"]},
                   {"id": "x", "title": "no code", "refs": []}],
            boundaries=[{"id": "b", "name": "writer stays generic", "rule": "rows, not events", "holds": "sideways", "refs": [USE], "agent_decision": "o/api#1|zz"}],
            unknown=[{"what": "gateway cache", "why": "infrastructure outside these repos"}]), d, fetch=False)
        self.assertEqual([c["id"] for c in sysd["costs"]], ["n1"]); self.assertEqual(sysd["costs"][0]["contracts"], ["roots"])
        self.assertEqual(sysd["boundaries"][0]["holds"], "unclear"); self.assertNotIn("agent_decision", sysd["boundaries"][0])
        for w in ("system.costs.x: cites no code", "unknown contracts nope", "read as unclear", "agent_decision o/api#1|zz names no Agent decision"):
            self.assertTrue(any(w in x for x in warn), w)
        self.assertEqual(sysd["unknown"][0]["what"], "gateway cache")

    def test_unasked_comes_from_the_linked_decision_status(self):
        d = data()
        sysd, _ = normalize(raw(contract={"agent_decision": "o/api#1|d2"},
                                costs=[{"id": "n1", "title": "a read per item", "kind": "n_plus_one", "refs": [DEF], "agent_decision": "o/api#1|d1"}],
                                boundaries=[]), d, fetch=False)
        y = resolve({**d, "system": sysd})
        self.assertFalse(y["contracts"][0].get("unasked"))   # planned: asked for
        self.assertEqual(y["contracts"][0]["decision_status"], "planned")
        self.assertEqual([(u["kind"], u["id"], u["decision"], u["status"]) for u in y["unasked"]], [("cost", "n1", "o/api#1|d1", "unplanned")])
        self.assertEqual((y["counts"]["unasked"], y["counts"]["costs"], y["boundaries"]), (1, 1, []))

    def test_flow_steps_carry_their_pr_code_data_and_cost(self):
        d = data()
        flows = [{"title": "f", "steps": [{"text": "a", "contract": "roots", "ref": USE, "moves": "roots", "cost": "n1"}, {"text": "b", "pr": "o/x#9", "cost": "zz"}]}]
        sysd, warn = normalize(raw(flows=flows, costs=[{"id": "n1", "title": "t", "kind": "chain", "refs": [DEF]}]), d, fetch=False)
        s0, s1 = sysd["flows"][0]["steps"]
        self.assertEqual((s0["pr"], s0["moves"], s0["cost"]), ("o/cli#2", "roots", "n1"))
        self.assertNotIn("pr", s1); self.assertNotIn("cost", s1)
        self.assertTrue(any("unknown PR o/x#9" in w for w in warn) and any("moves and cost need a ref" in w for w in warn))
        saved = copy.deepcopy(sysd)
        y = resolve({**d, "system": sysd})
        self.assertTrue(y["flows"][0]["steps"][0]["ref"]["changed"])
        self.assertEqual(sysd, saved)   # resolving for the page never writes into the saved section


class SystemSchemaTests(unittest.TestCase):
    def rows(self, sysd):
        d = {**data(), "system": sysd}
        w = widget_schema.validate(d)["widgets"]["system"]
        return w["state"], {r["field"]: r for r in w["fields"]}

    def test_the_new_fields_are_optional_and_valid_once_written(self):
        old, _ = normalize(raw(), data(), fetch=False)
        state, rows = self.rows(old)
        self.assertEqual(state, "valid")   # an older package: the widget is not a gap
        for f in ("system.data", "system.costs", "system.boundaries", "system.flows"):   # not asked of it: none, never a gap row
            self.assertEqual((rows[f]["state"], rows[f]["optional"]), ("none", True))
        self.assertNotIn("answered", old)
        new, _ = normalize(raw(contract={"data": {"fields": [], "queries": [{"target": "a", "ref": DEF}], "cache": []}},
                               costs=[{"id": "n1", "title": "t", "kind": "chain", "refs": [DEF]}],
                               boundaries=[{"id": "b", "name": "n", "rule": "r", "holds": "holds", "refs": [DEF]}]), data(), fetch=False)
        _, rows = self.rows(new)
        self.assertEqual({f: rows[f]["state"] for f in ("system.data", "system.costs", "system.boundaries")},
                         {"system.data": "valid", "system.costs": "valid", "system.boundaries": "valid"})


class SystemNoneTests(unittest.TestCase):
    """An empty list written on purpose is none ("checked, none found"); an absent one stays a gap ("not checked")."""
    def gaps(self, **extra):
        sysd, _ = normalize(raw(**extra), data(), fetch=False)
        result = widget_schema.validate({**data(), "system": sysd})
        rows = {r["field"]: r["state"] for r in result["widgets"]["system"]["fields"]}
        return rows, {r["field"] for r in widget_schema.gap_rows(result)}

    def test_costs_and_boundaries_written_empty_leave_gaps(self):
        rows, asked = self.gaps(costs=[], boundaries=[])
        self.assertEqual((rows["system.costs"], rows["system.boundaries"]), ("none", "none"))
        self.assertFalse({"system.costs", "system.boundaries"} & asked)   # gaps stops asking for them

    def test_costs_and_boundaries_never_written_stay_gaps(self):
        rows, asked = self.gaps(unknown=[{"what": "x", "why": "y"}])   # the package took up the questions, but not these two
        self.assertEqual((rows["system.costs"], rows["system.boundaries"]), ("gap", "gap"))
        self.assertLessEqual({"system.costs", "system.boundaries"}, asked)

    def test_an_older_package_gets_no_new_gap_rows(self):   # Qodo 4729024975
        rows, asked = self.gaps()
        self.assertFalse({f for f in asked if f.startswith("system.")})
        self.assertEqual({rows[f] for f in ("system.data", "system.flows", "system.costs", "system.boundaries")}, {"none"})

    def test_answers_that_were_all_left_out_read_as_not_checked(self):   # Qodo 4729024980 and 7246635373
        for bad in (None, "x", [{"id": "c", "title": "t", "refs": []}]):
            with self.subTest(bad=bad):
                sysd, warn = normalize(raw(costs=bad, boundaries=bad, contract={"data": {"fields": bad, "queries": [], "cache": bad}}), data(), fetch=False)
                self.assertNotIn("costs", sysd); self.assertNotIn("boundaries", sysd)
                self.assertEqual(set(sysd["contracts"][0]["data"]), {"queries"})   # only the list written empty on purpose stays
                self.assertTrue(any("read as not checked" in w for w in warn))
                rows, asked = self.gaps(costs=bad, boundaries=bad)
                self.assertEqual((rows["system.costs"], rows["system.boundaries"]), ("gap", "gap"))   # attempted, so asked again


class SystemFindingFixTests(unittest.TestCase):
    """The Qodo review of qodo-ai/qodo-skills#193 at cdc7357, one test per finding."""
    def test_a_decision_id_with_a_pipe_keeps_its_link(self):   # 4729024972
        d = data(); d["prs"][0]["decisions"].append({"id": "choice|fallback", "text": "Fall back", "status": "unplanned"})
        sysd, warn = normalize(raw(contract={"agent_decision": "o/api#1|choice|fallback"}), d, fetch=False)
        self.assertEqual(sysd["contracts"][0]["agent_decision"], "o/api#1|choice|fallback"); self.assertEqual(warn, [])
        y = resolve({**d, "system": sysd})
        self.assertEqual((y["contracts"][0]["decision_status"], y["unasked"][0]["decision"]), ("unplanned", "o/api#1|choice|fallback"))

    def test_notes_and_files_without_lines_are_not_evidence(self):   # 4729024964
        note, file_only = {"outside": True, "note": "the gateway caches it"}, {"pr": "o/api#1", "path": "api/models.py"}
        sysd, warn = normalize(raw(costs=[{"id": "a", "title": "t", "refs": [note]}, {"id": "b", "title": "t", "refs": [file_only]}],
                                   contract={"data": {"fields": [{"field": "f", "column": "c", "ref": note}], "cache": [{"where": "w", "ref": file_only}]}}),
                               data(), fetch=False)
        self.assertNotIn("costs", sysd); self.assertNotIn("data", sysd["contracts"][0])
        self.assertEqual(sum("cites no code lines" in w for w in warn), 4)

    def test_a_steps_pr_follows_its_cited_code(self):   # 4729024971
        sysd, warn = normalize(raw(flows=[{"title": "f", "steps": [{"text": "a", "pr": "o/api#1", "ref": USE}]}]), data(), fetch=False)
        self.assertEqual(sysd["flows"][0]["steps"][0]["pr"], "o/cli#2")   # the lane of the code it cites
        self.assertTrue(any("differs from its ref's PR o/cli#2" in w for w in warn))

    def test_an_empty_data_object_answers_nothing(self):   # 4729024967
        sysd, warn = normalize(raw(contract={"data": {}}), data(), fetch=False)
        self.assertNotIn("data", sysd["contracts"][0]); self.assertNotIn("contracts_with_data", sysd)
        self.assertTrue(any("answers nothing" in w for w in warn))
        kept, _ = normalize(raw(contract={"data": {"fields": [], "queries": [], "cache": []}}), data(), fetch=False)
        self.assertEqual(kept["contracts_with_data"], ["roots"])   # empty lists on purpose are still an answer

    def test_malformed_lists_warn_instead_of_raising(self):   # 7246635373
        sysd, warn = normalize(raw(costs=[{"id": "c", "title": "t", "refs": [DEF], "contracts": 1}],
                                   boundaries=[{"id": "b", "name": "n", "rule": "r", "holds": "holds", "refs": [DEF], "parts": 1, "contracts": 2}]),
                               data(), fetch=False)
        self.assertEqual((sysd["costs"][0]["contracts"], sysd["boundaries"][0]["parts"]), ([], []))
        self.assertTrue(any("contracts: a list" in w for w in warn) and any("parts: a list" in w for w in warn))

    def test_stepping_keeps_focus_and_one_live_region(self):   # 4729024983, 4731452650
        src = (util.ROOT / 'app/styles/contract-map.js').read_text()
        fn = src[src.index("  const renderStep = "):src.index("  function startWalk(")]
        code = ("let focused=null;const btn=(w)=>({dataset:{cmw:w},disabled:false,focus(){focused=this}});const back=btn('-1'),next=btn('1');"
                "const title={textContent:''},text={innerHTML:''},wt={querySelector:(q)=>q==='b'?title:text};let rebuilt=0;"
                "const b={querySelector:(q)=>q==='.wt'?wt:q.includes('\"-1\"')?back:next,set innerHTML(h){rebuilt++}};const $=()=>b,md=String;"
                "const f={title:'Join',steps:[{text:'a'},{text:'b'}]};const st={walk:0,steps:[{f,si:0,s:f.steps[0]},{f,si:1,s:f.steps[1]}]};"
                "const document={activeElement:next};" + fn +
                "renderStep();const first=[title.textContent,back.disabled,next.disabled];st.walk=1;renderStep();"
                "result=[first,title.textContent,text.innerHTML,next.disabled,focused&&focused.dataset.cmw,rebuilt];")
        got = run_node(self, code)
        self.assertEqual(got[0], ["Join · step 1 of 2", True, False])
        self.assertEqual(got[1:], ["Join · step 2 of 2", "b", True, "-1", 0])   # same live region, updated in place; focus moves to Back at the end


class RenderBase:
    """Runs the System widget's own rendering functions in node, against a resolved package."""
    STUBS =("const esc=(s)=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;'),"
             "md=esc,plain=(s)=>String(s||'').replace(/`/g,''),short=(k)=>'#'+String(k).split('#').pop(),"
             "ghBlob=(r)=>r.diff?'https://github.com/x/blob/h/'+r.path:null,compBtn=(id)=>'<b>'+id+'</b>';")

    def run_js(self, y, expr):
        src = (util.ROOT / 'app/styles/contract-map.js').read_text()
        block = src[src.index("  /* ---------- the reviewer's questions"):src.index("  function overviewHtml() {")]
        setup = (f"const Y={json.dumps(y)};const CON=Object.fromEntries(Y.contracts.map((x)=>[x.id,x])),"
                 "COMP=Object.fromEntries(Y.components.map((x)=>[x.id,x])),ORDER=Y.contracts,"
                 "PRS={'o/api#1':{repo:'o/api'},'o/cli#2':{repo:'o/cli'}};")
        return run_node(self, self.STUBS + setup + block + f"result={expr};")

    def resolved(self, **extra):
        d = data()
        sysd, _ = normalize(raw(**extra), d, fetch=False)
        return resolve({**d, "system": sysd})


class SystemRenderTests(RenderBase, unittest.TestCase):
    def test_an_older_package_draws_no_new_sections(self):
        y = self.resolved()   # only contracts and flows, as written before these questions; it gains only the part icons
        self.assertFalse(self.run_js(y, "asked()")); self.assertFalse(self.run_js(y, "hasLanes()"))   # the flow keeps its old cards
        for part in ("unaskedHtml()", "costHtml()", "boundHtml()", "unknownHtml()", "dataHtml(Y.contracts[0])", "askedHtml(Y.contracts[0])"):
            self.assertEqual(self.run_js(y, part), "", part)   # nothing new is drawn, not even "not checked"
        src = (util.ROOT / 'app/styles/contract-map.js').read_text()
        ov = src[src.index("  function overviewHtml() {"):src.index("  function componentHtml(n) {")]
        self.assertIn('${unaskedHtml()}${hasLanes() ? ', ov); self.assertIn('</div></div></div>${asked() ? `<div class="cm-cols"', ov)   # gated, inline: no new markup
        self.assertNotIn("unasked", y["contracts"][0])   # no flag on the map or in the list
        sysd, _ = normalize(raw(), data(), fetch=False)
        self.assertNotIn("contracts_with_data", sysd)

    def test_a_package_that_answers_one_question_says_what_it_left_unchecked(self):
        y = self.resolved(costs=[{"id": "n1", "title": "t", "kind": "chain", "refs": [DEF]}])
        self.assertIn("Not checked: the agent didn't write which package or module boundaries", self.run_js(y, "boundHtml()"))
        self.assertIn("Not checked", self.run_js(y, "dataHtml(Y.contracts[0])"))   # a table contract: its reads and writes

    def test_checked_and_none_found_differs_from_not_checked(self):
        y = self.resolved(costs=[], boundaries=[], contract={"data": {"fields": [], "cache": []}})
        self.assertIn("Checked, none found: no query or call chains", self.run_js(y, "costHtml()"))
        self.assertIn("Checked, none found: the change crosses no", self.run_js(y, "boundHtml()"))
        html = self.run_js(y, "dataHtml(Y.contracts[0])")
        self.assertIn("Fields: checked, none found.", html); self.assertIn("Queries: not checked.", html); self.assertIn("Cache: checked, none found.", html)

    def test_unasked_changes_stand_out_and_link_to_their_decision(self):
        y = self.resolved(contract={"agent_decision": "o/api#1|d1"},
                          costs=[{"id": "n1", "title": "a read <per> item", "kind": "n_plus_one", "count": "1 + N", "cached": False, "refs": [DEF],
                                  "contracts": ["roots"], "agent_decision": "o/api#1|d1"}],
                          boundaries=[{"id": "ok", "name": "kept", "rule": "r", "holds": "holds", "refs": [DEF]},
                                      {"id": "bad", "name": "writer bound to RoomEvent", "rule": "the writer takes rows", "holds": "broken", "refs": [USE]}])
        top = self.run_js(y, "unaskedHtml()")
        self.assertIn("Changed without being asked · 2", top); self.assertEqual(top.count('data-cmdec="o/api#1|d1"'), 2)
        cost = self.run_js(y, "costHtml()")
        self.assertIn("N+1", cost); self.assertIn("<code>1 + N</code>", cost); self.assertIn("not cached", cost)
        self.assertIn("a read &lt;per&gt; item", cost); self.assertIn('href="https://github.com/x/blob/h/api/models.py"', cost)
        bound = self.run_js(y, "boundHtml()")
        self.assertLess(bound.index("Broken"), bound.index("Holds"))   # the broken separation first
        self.assertIn("Not asked for", self.run_js(y, "askedHtml(Y.contracts[0])"))
        self.assertIn("Piles up", self.run_js(y, "askedHtml(Y.contracts[0])"))

    def test_the_data_path_has_a_lane_per_repo(self):
        steps = [{"text": "client reads roots", "ref": USE, "moves": "roots"}, {"text": "api loads rows", "contract": "roots", "pr": "o/api#1", "cost": "n1", "ref": DEF},
                 {"text": "client renders", "pr": "o/cli#2"}]
        y = self.resolved(flows=[{"title": "Load", "steps": steps}], costs=[{"id": "n1", "title": "t", "kind": "fan_out", "refs": [DEF]}])
        self.assertTrue(self.run_js(y, "hasLanes()"))
        html = self.run_js(y, "lanesHtml(Y.flows[0],0)")
        self.assertEqual(html.count('class="ln-h"'), 2)   # o/cli and o/api
        self.assertEqual(html.count('class="stp'), 3); self.assertEqual(html.count('lane-e cost'), 1)
        self.assertIn("carries roots", html); self.assertIn("Fan-out", html); self.assertNotIn('data-cmflow="', html)   # no "Follow" button: each step's number moves the stepper (data-cmflowat)


class DataPathTests(RenderBase, unittest.TestCase):
    """A part the data passes through gets its line on the map, and the legend names only kinds the map draws."""
    def live(self):   # the shape of the Pre-PR test package: a store no contract names, read and written along the flows
        y = self.resolved()
        y["components"] = [{"id": "room", "name": "Collaboration server", "kind": "service", "part": "service"},
                           {"id": "sessions", "name": "Room session map (in memory)", "kind": "store", "part": "cache"},
                           {"id": "app", "name": "Excalidraw app", "kind": "ui", "part": "ui"}]
        y["contracts"] = [{**y["contracts"][0], "id": "info", "kind": "event", "from": "room", "to": ["app"],
                           "data": {"fields": [{"field": "startedAt", "column": "sessions[roomID].startedAt (in-memory Map)", "ref": DEF}],
                                    "queries": [{"op": "write", "target": "room session map", "part": "cache", "ref": DEF},
                                                {"op": "read", "target": "room session map", "part": "cache", "ref": DEF}]}}]
        y["flows"] = [{"title": "Join", "steps": [{"text": "emit join", "component": "app"}, {"text": "handler", "component": "room"},
                                                   {"text": "read the session", "component": "sessions"}, {"text": "emit info", "contract": "info", "component": "room"},
                                                   {"text": "toast", "contract": "info", "component": "app"}]}]
        y["costs"] = []
        return y

    def test_the_data_path_joins_parts_no_contract_names(self):
        links = self.run_js(self.live(), "dataLinks().map((l) => l.a + '>' + l.b)")
        self.assertEqual(sorted(links), ["app>room", "room>sessions", "sessions>room"])   # room>app is the contract's own arrow

    def test_an_older_package_gains_no_line(self):
        self.assertEqual(self.run_js(self.resolved(), "dataLinks()"), [])

    def test_the_legend_names_only_kinds_the_map_draws(self):
        y = self.live()
        self.assertEqual(self.run_js(y, "partsPresent()"), ["ui", "service", "cache"])   # no "Kind not given": every part has one
        self.assertEqual(self.run_js(y, "fieldPart(Y.contracts[0].data.fields[0])"), "cache")   # stored in the sessions part


class ReReviewFixTests(unittest.TestCase):
    """The Qodo re-review of qodo-ai/qodo-skills#193 at fa18168, one test per thread."""
    def state(self, r, field):
        sysd, warn = normalize(r, data(), fetch=False)
        rows = {x["field"]: x["state"] for x in widget_schema.validate({**data(), "system": sysd})["widgets"]["system"]["fields"]}
        return sysd, rows[field], warn

    def test_omitted_flows_stay_a_gap_once_the_package_answers(self):   # 4729076053
        answered = {k: v for k, v in raw(unknown=[{"what": "x", "why": "y"}]).items() if k != "flows"}
        sysd, st, _ = self.state(answered, "system.flows")
        self.assertEqual((sysd["flows"], "flows_written" in sysd, st), ([], False, "gap"))   # the page still reads flows: []
        self.assertEqual(self.state({**answered, "flows": []}, "system.flows")[1:2], ("none",))   # written empty on purpose
        dropped, st, warn = self.state({**answered, "flows": [{"title": "f", "steps": [{"no": "text"}]}]}, "system.flows")
        self.assertEqual((st, "flows_written" in dropped), ("gap", False)); self.assertTrue(any("no valid steps" in w for w in warn))
        self.assertEqual(self.state(raw(), "system.flows")[1], "none")   # an older package is not asked

    def test_an_empty_unknown_list_is_a_checked_answer(self):   # 4729076057
        sysd, st, warn = self.state(raw(contract={"data": {"unknown": []}}), "system.data")
        self.assertEqual(sysd["contracts"][0]["data"], {"unknown": []}); self.assertFalse(any("answers nothing" in w for w in warn))   # kept
        self.assertEqual(("contracts_with_data" in sysd, st), (False, "gap"))   # fields, queries and cache are still open

    def test_stepping_never_scrolls_the_page_away_from_the_stepper(self):   # 4729076060
        src = (util.ROOT / 'app/styles/contract-map.js').read_text()
        walk = src[src.index("  function walkTo(i) {"):src.index("  function endWalk()")]
        self.assertNotIn("scrollIntoView", walk); self.assertIn('vp.scrollBy({ left:', walk)   # only the map's own scroller moves, sideways


class MapLabelTests(RenderBase, unittest.TestCase):
    """e2e run 2: map labels wrap only between the parts of a name, and a part without a valid kind isn't labelled service."""
    SRC = (util.ROOT / 'app/styles/contract-map.js').read_text()

    def js(self, names, expr):
        lines = [next(l for l in self.SRC.splitlines() if l.lstrip().startswith(f"const {n} = ")) for n in names]
        code = ("const esc=(s)=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'),plain=(s)=>String(s||'').replace(/`/g,'');"
                + "\n".join(lines) + f"\nresult={expr};")
        return run_node(self, code)

    def test_a_contract_label_breaks_only_at_separators(self):
        got = self.js(["brk"], "brk('toast.joinedSession / toast.joined_long-Session <b>')")
        self.assertEqual(got, "toast.<wbr>joined<wbr>Session /<wbr> toast.<wbr>joined_<wbr>long-<wbr>Session &lt;b&gt;")
        rule = next(l for l in self.SRC.splitlines() if l.startswith(".cm .cm-pill .n{"))
        self.assertNotIn("anywhere", rule); self.assertIn("word-break:normal", rule)   # the browser never splits inside a word

    def test_a_part_without_a_valid_kind_says_so(self):
        got = self.run_js(self.resolved(), "[kindLabel({kind:'service',part:'unknown'}), kindLabel({kind:'store',part:'cache'}), kindLabel({kind:'ui'}),"
                                           " kindLabel({kind:'service',kind_given:false,part:'table'})]")
        self.assertEqual(got, ["kind not given", "store", "ui", "Database / table"])   # an invalid kind is never shown as service
        sysd, _ = normalize({**raw(), "components": [{"id": "api", "name": "API", "kind": "gizmo"}, {"id": "cli", "name": "C", "kind": "ui"}]}, data(), fetch=False)
        self.assertEqual([(c["kind"], c.get("part")) for c in sysd["components"]], [("service", "unknown"), ("ui", None)])


class StepperTests(unittest.TestCase):
    """The data's path, one step at a time: flat Back and Next inside the widget, never a floating bar or a button to open it."""
    SRC = (util.ROOT / 'app/styles/contract-map.js').read_text()

    def step(self, walk):
        fn = self.SRC[self.SRC.index("  function stepHtml() {"):self.SRC.index("  const renderStep = ")]
        flows = [{"title": "Leave", "steps": [{"text": "a"}, {"text": "b <i>"}]}, {"title": "Join", "steps": [{"text": "c"}]}]
        code = ("const esc=(s)=>String(s??'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/\"/g,'&quot;'),md=esc;"
                f"const Y={{flows:{json.dumps(flows)}}};const st={{walk:{walk},steps:Y.flows.flatMap((f,a)=>f.steps.map((s,b)=>({{fi:a,si:b,f,s}})))}};" + fn + "result=stepHtml();")
        return run_node(self, code)

    def test_back_and_next_walk_every_flow_in_order(self):
        first, mid, last = self.step(0), self.step(1), self.step(2)
        self.assertIn('data-cmw="-1" disabled', first); self.assertIn("Leave · step 1 of 2", first)
        self.assertIn("Leave · step 2 of 2", mid); self.assertIn("b &lt;i&gt;", mid); self.assertNotIn("disabled", mid)
        self.assertIn("Join · step 1 of 1", last); self.assertIn('data-cmw="1" disabled', last)

    def test_it_sits_in_the_widget_and_nothing_opens_or_floats_it(self):
        self.assertNotIn("Follow the data ▸", self.SRC); self.assertNotIn("Follow on the map", self.SRC)
        sheet = self.SRC[self.SRC.index("const SHEET = `"):self.SRC.index("const CHANGE = ")]
        self.assertNotIn("cm-walk", self.SRC); self.assertNotIn("position:fixed", sheet)
        self.assertIn('<div class="cm-step" role="group"', self.SRC)   # mounted under the map, in the widget's own layout

    def test_nothing_sticks_in_reader_or_full_screen(self):
        self.assertIn(".rd-w .cm .cm-bar,#wfm .cm .cm-bar,.rd-w .cm .cm-list,#wfm .cm .cm-list{position:static;max-height:none}", self.SRC)


class PartIconTests(RenderBase, unittest.TestCase):
    """One fixed icon per kind of part, from the data; a neutral one when the data doesn't say."""
    def test_parts_are_given_or_left_unknown_never_guessed(self):
        d = data()
        r = raw(flows=[{"title": "f", "steps": [{"text": "a", "part": "job"}, {"text": "b", "part": "robot"}]}],
                costs=[{"id": "n1", "title": "t", "kind": "chain", "part": "cache", "refs": [DEF]}],
                contract={"data": {"queries": [{"target": "rooms", "part": "table", "ref": DEF}]}})
        r["components"] = [{"id": "api", "name": "API", "kind": "store"}, {"id": "cli", "name": "Client", "part": "ui"}, {"id": "x", "name": "X", "kind": "blob"}]
        sysd, warn = normalize(r, d, fetch=False)
        comps = {c["id"]: c for c in sysd["components"]}
        self.assertNotIn("part", comps["api"])   # a store: the page reads it as a data store
        self.assertEqual((comps["cli"]["part"], comps["x"]["part"]), ("ui", "unknown"))   # no valid kind: read as service, drawn as not given
        self.assertEqual([s.get("part") for s in sysd["flows"][0]["steps"]], ["job", None])
        self.assertTrue(any("part is one of" in w for w in warn))
        self.assertEqual((sysd["costs"][0]["part"], sysd["contracts"][0]["data"]["queries"][0]["part"]), ("cache", "table"))

    def test_the_same_kind_draws_the_same_icon_everywhere(self):
        steps = [{"text": "read", "contract": "roots", "ref": USE}, {"text": "client", "component": "cli"}, {"text": "?"}]
        y = self.resolved(flows=[{"title": "f", "steps": steps}], costs=[{"id": "n1", "title": "t", "kind": "chain", "refs": [DEF], "contracts": ["roots"]}],
                          contract={"data": {"fields": [{"field": "roots", "column": "a.roots", "ref": DEF}, {"field": "x", "column": "Collab.map (in memory)", "ref": DEF}]}})
        y["components"][1]["kind"] = "ui"; y["components"][1].pop("part")   # the fixture's components were written without a kind
        got = self.run_js(y, "({parts: Y.flows[0].steps.map(stepPart), fields: Y.contracts[0].data.fields.map(fieldPart), cost: costPart(Y.costs[0]),"
                             " present: partsPresent(), table: PICON('table'), lanes: lanesHtml(Y.flows[0], 0), costs: costHtml(), data: dataHtml(Y.contracts[0])})")
        self.assertEqual(got["parts"], ["table", "ui", "unknown"])   # a table contract, a ui component, nothing said
        self.assertEqual((got["fields"], got["cost"]), (["table", "unknown"], "table"))
        for html in (got["lanes"], got["costs"], got["data"]):
            self.assertIn(got["table"], html)   # one icon for a database table, in every place it is drawn
        self.assertIn('aria-label="Kind not given"', got["lanes"])
        self.assertEqual(got["present"], ["ui", "table", "unknown"])   # the legend: only the kinds this package draws, in a fixed order

    def test_an_older_package_legend_lists_only_its_component_kinds(self):
        y = self.resolved()
        y["components"][0]["kind"] = "service"; y["components"][0].pop("part")   # a saved package: no part, a kind it was written with
        self.assertEqual(self.run_js(y, "partsPresent()"), ["service", "unknown"])


if __name__ == '__main__':
    unittest.main()
