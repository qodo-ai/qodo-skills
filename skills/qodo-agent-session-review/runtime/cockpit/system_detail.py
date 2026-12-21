"""The System widget's reviewer questions, after a reviewer's contract-first walkthrough (Nov 28).

What a contract reads and writes (API field -> table.column, the queries it runs, its cache), where the data goes across
PRs and repos (flow steps with their PR, code and cost), the calls that chain or pile up (`costs`), the separations the
change must keep (`boundaries`), and what the agent could not establish (`unknown`). Every entry cites code through the
same refs as a contract; one that cites none is dropped with a warning, never shown as evidence. A contract, cost or
boundary may name the Agent decision behind it (`agent_decision: "<pr key>|<decision id>"`): the page reads the
decision's status, so an unplanned one or a deviation stands out as a change nobody asked for.

All fields are optional: a package written before them renders as it did.
  contract.data: {fields: [{field, column, ref}], queries: [{op, target, text, runs, part?, ref}], cache: [{where, key?, ttl?,
                  invalidated?, ref}], unknown: [{what, why}]}
  components[]: + part?
  flows[].steps[]: + pr?, ref?, moves?, cost?, part?
  costs: [{id, title, kind, count, per?, cached?, part?, contracts?, refs, why?, agent_decision?}]
  boundaries: [{id, name, rule, holds, parts?, contracts?, refs, why?, agent_decision?}]
  unknown: [{what, why}]
An absent list is "not checked"; an empty one is "checked, none found". `part` is the kind of part the page draws an
icon for (PARTS); without it the page infers one only where the data is certain, and otherwise draws a neutral icon.
"""
from __future__ import annotations

import re

PARTS = ("ui", "endpoint", "service", "queue", "table", "cache", "external", "job", "package")
DATA_KINDS = ("endpoint", "webhook", "event", "queue", "table", "schema")   # contracts that carry data: the page asks what they read and write
OPS = ("read", "write", "call")
RUNS = ("once", "per request", "per item", "per page", "per event", "startup", "background")
COST_KINDS = ("n_plus_one", "fan_out", "repeated_read", "chain", "unbounded", "sync_call")
HOLDS = ("holds", "broken", "unclear")
UNASKED = ("unplanned", "changed")   # Agent decision statuses no human instruction asked for


def _s(v, n: int) -> str:
    return str(v or "").strip()[:n]


def _id(v, n: int = 60) -> str:
    return re.sub(r"\s+", "-", _s(v, n))


def _unknown(raw, where: str, warn: list) -> list[dict]:
    out = []
    for i, u in enumerate(raw or [] if isinstance(raw, list) else []):
        if isinstance(u, dict) and u.get("what") and u.get("why"):
            out.append({"what": _s(u["what"], 200), "why": _s(u["why"], 600)})
        else:
            warn.append(f"{where}.unknown[{i}]: needs what and why")
    return out[:12]


def _part(x: dict, where: str, warn: list) -> dict:
    """`{part}` when the entry names one of PARTS; nothing otherwise, so the page never shows a guessed kind as given."""
    if not x.get("part"):
        return {}
    if x["part"] in PARTS:
        return {"part": x["part"]}
    warn.append(f"{where}: part is one of {', '.join(PARTS)}; drawn as not given")
    return {}


def _list(v, where: str, warn: list) -> list:
    """An agent-written list; anything else is warned about and read as empty."""
    if v is None or isinstance(v, list):
        return v or []
    warn.append(f"{where}: a list; left out")
    return []


def _data_done(d) -> bool:
    """A contract's data is answered when fields, queries and cache are each written, or it says what couldn't be established."""
    return isinstance(d, dict) and (all(k in d for k in ("fields", "queries", "cache")) or bool(d.get("unknown")))


def _decision(v, prs: dict, where: str, warn: list) -> str | None:
    """`pr key|decision id`, kept only when that PR wrote that decision. Either part may hold a pipe: the PR key is matched
    against the package's own keys and the whole rest is the decision id."""
    if not v:
        return None
    v = str(v)
    for key, pr in prs.items():
        if v.startswith(key + "|") and any(d.get("id") == v[len(key) + 1:] for d in pr.get("decisions") or []):
            return v
    warn.append(f"{where}: agent_decision {v} names no Agent decision (write it as <pr key>|<decision id>)")
    return None


class Norm:
    """Checks the new parts of `system` with the section's own ref checker (system._ref)."""
    def __init__(self, prs: dict, ref, budget):
        self.prs, self.ref_fn, self.budget = prs, ref, budget

    def ref(self, raw, where: str, warn: list) -> dict | None:
        # no excerpt read (fetch None): the page links these refs to their lines and never shows an excerpt, so they
        # would only spend the contracts' read budget
        return self.ref_fn(raw, self.prs, where, warn, None) if raw is not None else None

    def code(self, raw, where: str, warn: list) -> dict | None:
        """A ref that names code lines: a note outside the code, or a file without lines, is not evidence of a claim."""
        r = self.ref(raw, where, warn)
        if r and (r.get("outside") or r.get("from") is None):
            warn.append(f"{where}: cites no code lines (a file and its lines, not a note)")
            return None
        return r

    def refs(self, raw, where: str, warn: list) -> list[dict]:
        return [r for j, x in enumerate(_list(raw, where, warn)) if (r := self.code(x, f"{where}[{j}]", warn))][:8]

    @staticmethod
    def listed(raw, items: list, where: str, warn: list) -> list | None:
        """A section the agent wrote: `[]` on purpose stays `[]` ("checked, none found"); a non-list, or a list whose every
        entry was left out, is None, so it reads as not checked rather than as none found."""
        if not isinstance(raw, list):
            warn.append(f"{where}: a list; read as not checked"); return None
        if raw and not items:
            warn.append(f"{where}: every entry was left out; read as not checked"); return None
        return items

    def cited(self, items, where: str, warn: list, keep) -> list[dict]:
        """Entries that cite one code ref each; the rest are dropped with a warning."""
        out = []
        for i, x in enumerate(items or [] if isinstance(items, list) else []):
            w = f"{where}[{i}]"
            r = self.code(x.get("ref"), f"{w}.ref", warn) if isinstance(x, dict) else None
            if not r:
                warn.append(f"{w}: cites no code (ref); left out")
                continue
            item = keep(x, w)
            if item:
                out.append({**item, "ref": r})
        return out[:20]

    def data(self, raw, where: str, warn: list) -> dict | None:
        if raw is None:
            return None
        if not isinstance(raw, dict):
            warn.append(f"{where}.data: an object {{fields, queries, cache, unknown}}"); return None

        def field(x, w):
            if x.get("field") and x.get("column"):
                return {"field": _s(x["field"], 120), "column": _s(x["column"], 160)}
            warn.append(f"{w}: needs field and column")

        def query(x, w):
            if not x.get("target"):
                warn.append(f"{w}: needs target (the table, collection or service)"); return None
            if x.get("runs") and x["runs"] not in RUNS:
                warn.append(f"{w}: runs is one of {', '.join(RUNS)}")
            return {"op": x["op"] if x.get("op") in OPS else "read", "target": _s(x["target"], 160), "text": _s(x.get("text"), 600),
                    **({"runs": x["runs"]} if x.get("runs") in RUNS else {}), **_part(x, w, warn)}

        def cache(x, w):
            if not x.get("where"):
                warn.append(f"{w}: needs where (the cache)"); return None
            return {"where": _s(x["where"], 160), **{k: _s(x[k], 200) for k in ("key", "ttl", "invalidated") if x.get(k)}}

        out = {}
        for k, fn in (("fields", field), ("queries", query), ("cache", cache)):
            if k in raw:   # absent: not checked; []: checked, none
                got = self.listed(raw[k], self.cited(raw[k], f"{where}.data.{k}", warn, fn), f"{where}.data.{k}", warn)
                if got is not None:
                    out[k] = got
        if "unknown" in raw and (u := self.listed(raw["unknown"], _unknown(raw["unknown"], f"{where}.data", warn), f"{where}.data.unknown", warn)) is not None:
            out["unknown"] = u   # [] written on purpose: checked, nothing left unknown
        if not out:
            warn.append(f"{where}.data: answers nothing (no fields, queries, cache or unknown); left out"); return None
        return out

    def step(self, s: dict, where: str, warn: list, cost_ids: set) -> dict:
        out = {}
        if s.get("pr"):
            if s["pr"] in self.prs:
                out["pr"] = s["pr"]
            else:
                warn.append(f"{where}: unknown PR {s['pr']}")
        r = self.code(s["ref"], f"{where}.ref", warn) if s.get("ref") else None   # code lines, as for every other claim
        if r:
            out["ref"] = r
            if r.get("pr") and out.get("pr") not in (None, r["pr"]):
                warn.append(f"{where}: pr {out['pr']} differs from its ref's PR {r['pr']}; the ref's PR is used")
            if r.get("pr"):   # the cited code decides the step's PR, and so its repo lane
                out["pr"] = r["pr"]
        out.update(_part(s, where, warn))
        if (s.get("moves") or s.get("cost")) and not r:   # what moves and what it costs are claims: they need the step's code
            warn.append(f"{where}: moves and cost need a ref that cites code lines; left out")
            return out
        if s.get("moves"):
            out["moves"] = _s(s["moves"], 300)
        if s.get("cost"):
            if _id(s["cost"]) in cost_ids:
                out["cost"] = _id(s["cost"])
            else:
                warn.append(f"{where}: names unknown cost {s['cost']}")
        return out

    def costs(self, raw, contracts: set, where: str, warn: list) -> list[dict]:
        out, seen = [], set()
        for i, c in enumerate(raw or [] if isinstance(raw, list) else []):
            w = f"{where}[{i}]"
            if not isinstance(c, dict) or not c.get("id") or not c.get("title"):
                warn.append(f"{w}: needs id and title; left out"); continue
            cid = _id(c["id"])
            if cid in seen:
                warn.append(f"{w}: id {cid} used twice; left out"); continue
            refs = self.refs(c.get("refs"), f"{where}.{cid}.refs", warn)
            if not refs:
                warn.append(f"{where}.{cid}: cites no code (refs); left out"); continue
            seen.add(cid)
            if c.get("kind") not in COST_KINDS:
                warn.append(f"{where}.{cid}: kind is one of {', '.join(COST_KINDS)}; read as chain")
            cs = _list(c.get("contracts"), f"{where}.{cid}.contracts", warn)
            bad = [x for x in cs if _id(x) not in contracts]
            if bad:
                warn.append(f"{where}.{cid}.contracts: unknown contracts {', '.join(map(str, bad))}")
            out.append({"id": cid, "title": _s(c["title"], 200), "kind": c["kind"] if c.get("kind") in COST_KINDS else "chain",
                        "count": _s(c.get("count"), 200), "refs": refs, "contracts": [_id(x) for x in cs if _id(x) in contracts],
                        **({"per": _s(c["per"], 80)} if c.get("per") else {}), **({"why": _s(c["why"], 600)} if c.get("why") else {}),
                        **({"cached": c["cached"]} if isinstance(c.get("cached"), bool) else {}), **_part(c, f"{where}.{cid}", warn),
                        **({"agent_decision": d} if (d := _decision(c.get("agent_decision"), self.prs, f"{where}.{cid}", warn)) else {})})
        return out[:20]

    def boundaries(self, raw, comps: set, contracts: set, where: str, warn: list) -> list[dict]:
        out, seen = [], set()
        for i, b in enumerate(raw or [] if isinstance(raw, list) else []):
            w = f"{where}[{i}]"
            if not isinstance(b, dict) or not b.get("id") or not b.get("name") or not b.get("rule"):
                warn.append(f"{w}: needs id, name and rule; left out"); continue
            bid = _id(b["id"])
            if bid in seen:
                warn.append(f"{w}: id {bid} used twice; left out"); continue
            refs = self.refs(b.get("refs"), f"{where}.{bid}.refs", warn)
            if not refs:
                warn.append(f"{where}.{bid}: cites no code (refs); left out"); continue
            seen.add(bid)
            holds = b.get("holds") if b.get("holds") in HOLDS else "unclear"
            if b.get("holds") not in HOLDS:
                warn.append(f"{where}.{bid}: holds is one of {', '.join(HOLDS)}; read as unclear")
            out.append({"id": bid, "name": _s(b["name"], 160), "rule": _s(b["rule"], 400), "holds": holds, "refs": refs,
                        "parts": [x for x in _list(b.get("parts"), f"{where}.{bid}.parts", warn) if isinstance(x, str) and x in comps],
                        "contracts": [_id(x) for x in _list(b.get("contracts"), f"{where}.{bid}.contracts", warn) if _id(x) in contracts],
                        **({"why": _s(b["why"], 600)} if b.get("why") else {}),
                        **({"agent_decision": d} if (d := _decision(b.get("agent_decision"), self.prs, f"{where}.{bid}", warn)) else {})})
        return out[:20]


def normalize_flows(raw, prs: dict, ref, budget, known: set, ids: set, cost_ids: set, warn: list, extra: dict | None = None) -> list[dict]:
    """`system.flows`: each step's text, the contract or component it names, and its PR, code, data, cost and part. The
    section always carries `flows` (the page reads it); `extra["flows_written"]` lists the flows only when the agent wrote
    them, so the schema can tell `[]` written on purpose ("none") from flows never written (a gap)."""
    steps_of, flows = Norm(prs, ref, budget), []
    for i, f in enumerate(_list(raw, "system.flows", warn), 1):
        if not isinstance(f, dict) or not f.get("steps"):
            continue
        steps = []
        for s in f["steps"]:
            if not isinstance(s, dict) or not s.get("text"):
                continue
            st = {"text": _s(s["text"], 500)}
            sc = re.sub(r"\s+", "-", str(s.get("contract") or ""))
            if sc in known:
                st["contract"] = sc
            elif s.get("contract"):
                warn.append(f"system.flows {i}: step names unknown contract {s['contract']}")
            if s.get("component") in ids:
                st["component"] = s["component"]
            st.update(steps_of.step(s, f"system.flows {i}", warn, cost_ids))
            steps.append(st)
        if not steps:
            warn.append(f"system.flows {i}: no valid steps; left out"); continue
        flows.append({"id": _s(f.get("id") or f"f{i}", 40), "title": _s(f.get("title"), 120), **({"question": _s(f["question"], 200)} if f.get("question") else {}), "steps": steps})
    # the data path is answered when every step of every flow is placed in its PR or its code. A flow with a text-only step
    # (as older packages wrote them) still draws, but leaves the question open, so `gaps` keeps asking once the package
    # answers the others; `[]` written on purpose is none
    traced = bool(flows) and all(s.get("ref") or s.get("pr") for f in flows for s in f["steps"])
    if extra is not None and isinstance(raw, list) and (traced or not raw):
        extra["flows_written"] = [f["id"] for f in flows]
    return flows


def normalize(raw: dict, prs: dict, ref, budget, comps: list, cons: list, raw_cons: list, warn: list) -> dict:
    """The new parts of `system`, added to the checked components and contracts in place; returns the package-level keys."""
    from .system import COMPONENT_KINDS
    n = Norm(prs, ref, budget)
    known = {c["id"] for c in cons}
    raw_comps, by_id = {}, {}   # the first entry for an id, as system.py keeps it: a dropped duplicate lends nothing
    for c in _list(raw.get("components"), "system.components", []):
        if isinstance(c, dict):
            raw_comps.setdefault(_s(c.get("id"), 60), c)
    for c in raw_cons:
        if isinstance(c, dict) and c.get("id"):
            by_id.setdefault(_id(c["id"]), c)
    for c in comps:
        rc = raw_comps.get(c["id"]) or {}
        c.update(_part(rc, f"system.components.{c['id']}", warn))
        if rc.get("kind") not in COMPONENT_KINDS:   # its kind was read as service: the page mustn't label it so
            c["kind_given"] = False
            c.setdefault("part", "unknown")
    comps = {c["id"] for c in comps}
    for c in cons:
        rc = by_id.get(c["id"]) or {}
        d = n.data(rc.get("data"), f"system.{c['id']}", warn)
        if d is not None:
            c["data"] = d
        dec = _decision(rc.get("agent_decision"), prs, f"system.{c['id']}", warn)
        if dec:
            c["agent_decision"] = dec
    out = {}
    if "costs" in raw and (got := n.listed(raw["costs"], n.costs(raw["costs"], known, "system.costs", warn), "system.costs", warn)) is not None:
        out["costs"] = got
    if "boundaries" in raw and (got := n.listed(raw["boundaries"], n.boundaries(raw["boundaries"], comps, known, "system.boundaries", warn),
                                                   "system.boundaries", warn)) is not None:
        out["boundaries"] = got
    if "unknown" in raw and (u := n.listed(raw["unknown"], _unknown(raw["unknown"], "system", warn), "system.unknown", warn)) is not None:
        out["unknown"] = u   # [] written on purpose: checked, nothing left unknown
    # the questions the agent took up, as written: until it takes one up, the schema reads the others as none, not as gaps
    steps = [s for f in _list(raw.get("flows"), "system.flows", []) if isinstance(f, dict) for s in _list(f.get("steps"), "", []) if isinstance(s, dict)]
    answered = [k for k, took in (("data", any(isinstance(c, dict) and "data" in c for c in raw_cons)), ("costs", "costs" in raw),
                                  ("boundaries", "boundaries" in raw), ("unknown", "unknown" in raw),
                                  ("flows", any(k in s for s in steps for k in ("pr", "ref", "moves", "cost", "part")))) if took]
    if answered:
        out["answered"] = answered
    # the widget data schema's `system.data` field: written once every contract that carries data has its answer, so one
    # checked contract doesn't settle the others. With no such contract (a UI- or config-only package) there is nothing to
    # ask: `[]` (none) once the package takes up the questions, absent before, as for an older package
    needs = [c for c in cons if c["kind"] in DATA_KINDS and c["change"] != "missing"]
    if needs and all(_data_done(c.get("data")) for c in needs):
        out["contracts_with_data"] = [c["id"] for c in needs]
    elif not needs and answered:
        out["contracts_with_data"] = []
    return out


def resolve(y: dict, sysd: dict, data: dict, res) -> None:
    """On the page: the new refs resolved against the diff, each linked Agent decision read, the unasked changes listed."""
    decs = {f"{p['key']}|{d['id']}": d for p in data.get("prs", []) for d in p.get("decisions") or []}

    def link(x: dict, kind: str, name: str):
        d = decs.get(x.get("agent_decision") or "")
        if x.get("agent_decision") and not d:
            y["warnings"].append(f"system.{x['id']}: agent_decision {x['agent_decision']} no longer names an Agent decision")
        if d:
            x["decision_status"], x["decision_text"] = d["status"], d["text"]
            if d["status"] in UNASKED:
                x["unasked"] = True
                y["unasked"].append({"kind": kind, "id": x["id"], "name": name, "decision": x["agent_decision"], "status": d["status"], "text": d["text"]})

    def refs(items):
        return [res(r) for r in items]

    y["unasked"] = []
    for c in y["contracts"]:
        if isinstance(c.get("data"), dict):
            c["data"] = {k: ([{**e, "ref": res(e["ref"])} for e in v] if k != "unknown" else v) for k, v in c["data"].items()}
        link(c, "contract", c["name"])
    y["flows"] = [{**f, "steps": [{**s, "ref": res(s["ref"])} if s.get("ref") else s for s in f["steps"]]} for f in y["flows"]]
    for k in ("costs", "boundaries"):
        if k in sysd:
            y[k] = [{**x, "refs": refs(x["refs"])} for x in sysd[k]]
            for x in y[k]:
                link(x, "cost" if k == "costs" else "boundary", x.get("title") or x.get("name"))
    if "unknown" in sysd:   # [] written on purpose reaches the page as "checked, none found"
        y["unknown"] = sysd["unknown"]
    y["counts"].update({"unasked": len(y["unasked"]), "costs": len(y.get("costs") or []),
                        "broken": sum(b["holds"] == "broken" for b in y.get("boundaries") or [])})
