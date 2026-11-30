"""Merge agent-written enrichment into a session's review-data.json.

Input JSON (all keys optional):
{
  "prs": {
    "owner/repo#12": {
      "summary": "markdown", "risk": "markdown",
      "diagrams": [{"id": "flow", "title": "Checkout flow", "mermaid": "sequenceDiagram ..."}],
      "findings": [{"category": "bug", "severity": "high", "path": "a.py", "line": 3, "title": "...", "body": "...",
                    "stance": "agree|partial|disagree", "why": "..."}],
      "story": [{"kind": "diagram", "title": "...", "lede": "...", "mermaid": "..."}]
    }
  },
  "story": [ ...beats for the whole session (how the PRs fit together)... ],
  "behavior": { ...the behavior diff for the `behavior` style (skill/references/behavior.md)... },
  "knowledge": [
    {"type": "Invariant", "title": "Prices are integers in cents", "body": "...",
     "paths": ["src/payments/**"], "pr": "owner/repo#12", "source": "https://github.com/..."}
  ]
}
Knowledge items become OKF concepts with status: draft, generated.by the agent, and are
listed as candidates in the app for the reviewer to confirm or reject.
"""
from __future__ import annotations

import json
from pathlib import Path

from .behavior import check as check_behavior
from .memory import OKF
from .attention import compute as attention
from .layers import normalize as normalize_layers
from .story import missing_flow, normalize
from .util import mem_path, memory_on, session_config, write_json


READ_TARGET = 0.3   # share of changed lines left on Read after the skill's triage, for PRs of 200+ lines
SKIM_TARGET = 0.3   # skim at most this share; the rest of what needs no reading is skip


def story_anchors(pr: dict, beats: list) -> list[dict]:
    """Changed spans of this PR that the story points at (code beats, refs with a line); they weigh toward deep read."""
    paths = {f["path"] for f in pr.get("files", [])}
    out: list[dict] = []

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            if x.get("pr") in (None, pr["key"]) and x.get("path") in paths:
                lo = x.get("from") if isinstance(x.get("from"), int) else x.get("line")
                if isinstance(lo, int):
                    hi = x.get("to") if isinstance(x.get("to"), int) else lo
                    out.append({"path": x["path"], "side": x.get("side", "new"), "from": lo, "to": hi})
            for v in x.values():
                if isinstance(v, (list, dict)):
                    walk(v)

    walk(beats)
    return out


from .product import session_operation


@session_operation
def enrich(sdir: Path, payload: dict, agent: str = "claude/review-prs", reapply: bool = False) -> dict:
    """reapply: a refresh putting the saved enrichment back on new evidence, where citations that
    moved are warnings to revise, not a reason to throw the refreshed evidence away."""
    from .product import enabled
    if not enabled():
        return _enrich(sdir, payload, agent, reapply)
    from copy import deepcopy
    from .session_writer import session_writer
    from .util import _merge
    with session_writer(sdir):
        authored_file = sdir / 'enrich.json'
        previous = json.loads(authored_file.read_text()) if authored_file.is_file() else {}
        authored = _merge(previous, deepcopy(payload))
        # agent findings are checked in _enrich (_shape), before anything is written, for the PRs still in the package
        # Normalizers can enrich their input; persist only the original authored values.
        result = _enrich(sdir, deepcopy(authored), agent, reapply)
        write_json(authored_file, authored)
        return result


SHAPE_ERRORS = (AttributeError, TypeError, KeyError, IndexError, ValueError)   # no normalizer raises these on purpose


def _guard(section: str, warnings: list, fn, *args, strict: bool = False, **kwargs):
    """A normalizer's (value, warnings), or None and one warning when it couldn't read the agent's section (usually
    the wrong shape: an object where a list goes): that section is left as it was, never a traceback. The warning
    names the code line that failed, so input that matches the reference reads as an enrich bug, not the agent's.
    strict: the section is all-or-nothing (product decisions and rollback), so the error rejects the whole save."""
    try:
        return fn(*args, **kwargs)
    except SHAPE_ERRORS as e:
        import traceback
        at = traceback.extract_tb(e.__traceback__)[-1]
        why = f"{type(e).__name__}: {e}, at {Path(at.filename).name}:{at.lineno}"
        if strict:
            raise ValueError(f"Invalid {section}; saved review unchanged: {why}") from e
        warnings.append(f"{section} not saved: enrich couldn't read it ({why}). Check it against the skill's reference and run "
                        "enrich again; if it already matches, this is a bug in enrich, not your input")
        return None


def _objects(value, where: str, warnings: list):
    """A list of objects: one object becomes a one-item list, items that aren't objects are left out, and anything
    else drops the field (None), each with a warning."""
    if isinstance(value, dict):
        warnings.append(f"{where}: write a list; one object was read as a one-item list")
        return [value]
    if not isinstance(value, list):
        warnings.append(f"{where}: write a list of objects, not {type(value).__name__}; left out")
        return None
    keep = [x for x in value if isinstance(x, dict)]
    if len(keep) < len(value):
        warnings.append(f"{where}: {len(value) - len(keep)} item(s) not an object; left out")
    return keep


KNOWN = {"behavior", "context", "criticality", "deploy", "door", "impact", "knowledge", "notices", "prs", "rollback", "routes", "story", "system"}
KNOWN_PR = {"summary", "risk", "diagrams", "stances", "findings", "layers", "decisions", "quality", "story", "attention"}
BEATS = {"brief", "flow"}   # story beats an agent may send at the top level by mistake


def _unknown(keys, known, where: str, warnings: list) -> None:
    for k in sorted(set(keys) - known):
        hint = (f"; it is a story beat: send `story: [{{kind: {k}, ...}}]` (path story[kind={k}])" if k in BEATS
                else f"; enrich reads {', '.join(sorted(known))}")
        warnings.append(f"{where}{k}: not an enrich field, so it was ignored{hint}")


def _shape(payload: dict, warnings: list, reapply: bool = False, scope=None) -> dict:
    """The payload's containers in the shapes `_enrich` walks: `prs` an object of objects, list sections lists of
    objects (one object reads as a one-item list), objects objects. Anything else is dropped with a warning."""
    payload = dict(payload) if isinstance(payload, dict) else {}
    _unknown(payload, KNOWN, "", warnings)

    def fix(obj: dict, lists, dicts, where):
        for k in lists:
            if obj.get(k) is not None:
                v = _objects(obj[k], f"{where}{k}", warnings)
                obj.pop(k) if v is None else obj.__setitem__(k, v)
        for k in dicts:
            if obj.get(k) is not None and not isinstance(obj[k], dict):
                warnings.append(f"{where}{k}: write an object, not {type(obj[k]).__name__}; left out")
                obj.pop(k)
    if payload.get("system") == []:   # "none exist", as SKILL.md allows: an empty system object, which reads as none
        payload["system"] = {}
    fix(payload, ("story", "impact", "notices", "deploy", "knowledge", "criticality"), ("prs", "context", "behavior"), "")
    prs = {}
    for key, extra in (payload.get("prs") or {}).items():
        if not isinstance(extra, dict):
            warnings.append(f"prs.{key}: write an object; left out")
            continue
        extra = dict(extra)
        if scope is not None and key not in scope:   # not in the package: _enrich leaves it out (stale on a refresh), nothing to check
            prs[key] = extra
            continue
        _unknown(extra, KNOWN_PR, f"prs.{key}.", warnings)
        _findings(extra, key, warnings, reapply)
        fix(extra, ("layers", "story", "diagrams"), ("stances", "attention"), f"prs.{key}.")   # decisions, findings: their own checks reject a bad shape
        if isinstance(extra.get("stances"), dict):
            extra["stances"] = {f: st for f, st in extra["stances"].items() if isinstance(st, dict)}
        prs[key] = extra
    if payload.get("prs") is not None:
        payload["prs"] = prs
    return payload


def _findings(extra: dict, key: str, warnings: list, reapply: bool) -> None:
    """Agent findings are never coerced on a fresh enrich: a malformed list rejects the whole save with agent_findings'
    own message. A refresh re-applying saved findings normalizes older coordinates ("12"), keeps what it can and warns
    (the review is already rebuilt, so raising would lose them)."""
    from .agent_findings import salvage, validate
    found = extra.get("findings")
    if found is None:
        return
    if reapply:
        found, w = salvage(found, f"stale after refresh: prs.{key}.findings")
        warnings += w
        extra.pop("findings") if found is None else extra.__setitem__("findings", found)
        return
    validate(found)


def _enrich(sdir: Path, payload: dict, agent: str, reapply: bool = False) -> dict:
    cfg = session_config(sdir)
    p = sdir / "review-data.json"
    data = json.loads(p.read_text())
    by_key = {pr["key"]: pr for pr in data["prs"]}
    changed, dropped, shape_warnings = [], [], []
    payload = _shape(payload, shape_warnings, reapply, set(by_key))
    for key, extra in (payload.get("prs") or {}).items():
        pr = by_key.get(key)
        if not pr:
            if reapply:   # the package's scope dropped this PR
                dropped.append(f"stale after refresh: {key} is no longer in the package; its saved enrichment was left out")
            continue
        for k in ("summary", "risk"):
            if extra.get(k):
                pr[k] = extra[k]
        if extra.get("diagrams"):   # replaces earlier agent diagrams; Qodo's own diagram stays
            keep = [d for d in pr.get("diagrams", []) if d.get("source") == "qodo"]
            pr["diagrams"] = keep + extra["diagrams"]
        for fid, st in (extra.get("stances") or {}).items():   # agent's view on existing (Qodo) findings
            for f in pr.get("findings", []):
                if f["id"] == fid:
                    f["stance"], f["stance_why"] = st.get("stance"), st.get("why", "")
        if extra.get("findings") is not None:   # re-runs replace the agent's findings, never add twice
            from .agent_findings import assign
            from .distill import load_events
            reserved = [(e['target'].get('id') if isinstance(e.get('target'), dict) else e.get('target'))
                        for e in load_events(sdir) if isinstance(e, dict) and e.get('pr') in (None, key)]
            finding_ids = assign(pr, extra['findings'], (x for x in reserved if isinstance(x, str)))
            pr["findings"] = [f for f in pr.get("findings", []) if f.get("source") != "agent"]
        for i, f in enumerate(extra.get("findings") or []):
            pr.setdefault("findings", []).append({
                "id": finding_ids[i], "pr": key, "source": "agent",
                "category": f.get("category", "general"), "severity": f.get("severity", "medium"),
                "path": f.get("path"), "line": f.get("line"), "title": f.get("title", ""), "body": f.get("body", ""),
                "url": None, "stance": f.get("stance") if f.get("stance") in ("agree", "partial", "disagree") else None,
                "stance_why": str(f.get("why") or "")})
        changed.append(key)
    warnings = shape_warnings + dropped
    for key, extra in (payload.get("prs") or {}).items():   # the guided walk through each PR's code
        if key in by_key and extra.get("layers") is not None:
            r = _guard(f"{key} layers", warnings, normalize_layers, extra["layers"], by_key[key])
            if r:
                by_key[key]["layers"], by_key[key]["layer_coverage"], w = r
                warnings += w
    for key, extra in (payload.get("prs") or {}).items():   # decisions against the plan; after findings, so their ids resolve
        if key in by_key and extra.get("decisions") is not None:
            from .decisions import normalize as normalize_decisions
            from .product import enabled
            r = _guard(f"{key} decisions", warnings, normalize_decisions, extra["decisions"], by_key[key], strict=enabled() and not reapply)
            if r is None:
                continue
            decisions, w = r
            from .product import enabled
            if enabled() and w and not reapply:
                raise ValueError("Invalid decisions; saved review unchanged: " + "; ".join(w))
            by_key[key]["decisions"] = decisions
            warnings += [f"stale after refresh: {x}" for x in w] if reapply else w
    quality_for = {}   # read after attention below, which decides what counts as weakened or untested
    for key, extra in (payload.get("prs") or {}).items():
        if key in by_key and extra.get("quality") is not None:
            quality_for[key] = extra["quality"]
    for key, extra in (payload.get("prs") or {}).items():   # after findings exist, so refs resolve
        if key in by_key and extra.get("story") is not None:
            r = _guard(f"{key} story", warnings, normalize, extra["story"], where=key, prs=by_key, sdir=sdir)
            if r:
                by_key[key]["story"], w = r
                warnings += w
    if payload.get("story") is not None:
        r = _guard("story", warnings, normalize, payload["story"], where="session", prs=by_key, sdir=sdir)
        if r:
            data["story"], w = r
            w += missing_flow(data["story"])
            warnings += w
    # attention last: it uses the layer order, the findings (incl. the agent's), the story and the skill's overrides
    concept_dicts = [c.as_dict() for c in OKF(mem_path(cfg, "okf")).concepts()]
    rules = (data.get("prefs") or {}).get("rules") or []
    for pr in data["prs"]:
        extra = (payload.get("prs") or {}).get(pr["key"]) or {}
        kw = dict(concepts=concept_dicts, rules=rules, anchors=story_anchors(pr, (pr.get("story") or []) + (data.get("story") or [])),
                  additive_tests=(cfg.get("attention") or {}).get("additive_tests", "skip"))
        r = _guard(f"{pr['key']} attention overrides", warnings, attention, pr, overrides=extra.get("attention"), **kw)
        pr["attention"], w = r if r else attention(pr, overrides=None, **kw)   # a misshapen override falls back to the collector's own triage
        warnings += w
        from .impact import normalize_quality, unexplained
        if pr["key"] in quality_for:
            r = _guard(f"{pr['key']} quality", warnings, normalize_quality, quality_for[pr["key"]], pr)
            if r:
                pr["quality"], w = r
                warnings += w
        else:   # no quality this run: keep what an earlier run saved, and still say what's unexplained
            warnings += unexplained(pr, pr.get("quality"))
        if pr.get("files_missing"):
            warnings.append(f"{pr['key']} collect: {pr['files_missing']} changed file(s) are not in the review (GitHub's file list "
                            f"and diff gave out); say so in the story and review those files on GitHub")
        sm = pr["attention"]["summary"]
        target = (cfg.get("attention") or {}).get("read_target", READ_TARGET)
        if sm["total"] >= 200 and sm["review"] > target * sm["total"]:   # the collector is cautious; the skill triages
            warnings.append(f"{pr['key']} attention: read is {round(100 * sm['review'] / sm['total'])}% of {sm['total']} changed lines "
                            f"(aim for <= {round(100 * target)}%); triage mechanical lines into skim or skip (storytelling.md §3c)")
        skim_target = (cfg.get("attention") or {}).get("skim_target", SKIM_TARGET)
        if sm["total"] >= 200 and sm["skim"] > skim_target * sm["total"]:   # skim is a glance; what nobody learns from is skip
            warnings.append(f"{pr['key']} attention: skim is {round(100 * sm['skim'] / sm['total'])}% of {sm['total']} changed lines "
                            f"(aim for <= {round(100 * skim_target)}%); move what the story or a Read block already says to skip (storytelling.md §3c)")
    if payload.get("impact") is not None:   # blast radius: what the change reaches, with its evidence and gaps
        from .impact import normalize as normalize_impact
        r = _guard("impact", warnings, normalize_impact, payload["impact"], by_key)
        if r:
            data["impact"], w = r
            warnings += w
    if payload.get("deploy") is not None:   # merge danger for the whole set: each field on its own, so sending one keeps the other
        from .impact import normalize_deploy
        r = _guard("deploy", warnings, normalize_deploy, payload["deploy"], by_key)
        if r:
            data["deploy"], w = r; warnings += w
    if payload.get("notices") is not None:   # heads-ups from the coding session; after decisions, so links resolve
        from .decisions import normalize_notices
        r = _guard("notices", warnings, normalize_notices, payload["notices"], by_key)
        if r:
            data["notices"], w = r; warnings += w
    if payload.get("system") is not None:   # the contracts first (skill/references/contracts.md); refs checked against the diff
        from .system import normalize as normalize_system, resolve as resolve_system
        r = _guard("system", warnings, normalize_system, payload["system"], data)
        if r:
            data["system"], w = r; warnings += w
            if data["system"]:   # reads only the saved session, so a failure here is a real error, never the agent's shape
                warnings += (resolve_system(data) or {}).get("warnings", [])
    if payload.get("routes") is not None:   # other ways to build this, and why this one (storytelling.md)
        from .routes import normalize as normalize_routes
        r = _guard("routes", warnings, normalize_routes, payload["routes"], set(by_key))
        if r:
            data["routes"], w = r; warnings += w
    if payload.get("criticality") is not None:   # the review's suggested criticality: never declared, never protecting
        from .criticality import normalize_map
        r = _guard("criticality", warnings, normalize_map, payload["criticality"], "discovered")
        if r:
            data["criticality"], w = r; warnings += w
    if payload.get("rollback") is not None:   # how to undo the package; checked against the rollback-sensitive files below
        from .rollback import normalize as normalize_rollback
        from .product import enabled
        r = _guard("rollback", warnings, normalize_rollback, payload["rollback"], set(by_key), strict=enabled() and not reapply)
        if r:
            rollback, w = r
            if enabled() and w and not reapply:   # a refresh may drop a PR a saved step names
                raise ValueError("Invalid rollback; saved review unchanged: " + "; ".join(w))
            data["rollback"] = rollback; warnings += [f"stale after refresh: {x}" for x in w] if reapply else w
    if payload.get("door") is not None:
        from .impact import normalize_door
        r = _guard("door", warnings, normalize_door, payload["door"])
        if r:
            data["door"], w = r; warnings += w
    if payload.get("behavior") is not None:   # after agent findings exist, so `finding` ids resolve
        r = _guard("behavior", warnings, check_behavior, payload["behavior"], data)
        bh, errs, warns = r if r else ({"coverage": {"important_lines": 0, "cited": 0}}, ["behavior: wrong shape"], [])
        if r and any(w.endswith("left out") for w in warns):   # part of the sketch was dropped: saving it would erase the saved one
            errs = errs + ["behavior: part of the sketch had the wrong shape and was left out (warnings above), so the saved sketch is kept"]
        warnings += (errs if r else []) + warns
        if payload["behavior"] and r:
            cv = bh["coverage"]
            if cv["important_lines"] and cv["cited"] < 0.4 * cv["important_lines"]:
                warnings.append(f"behavior cites {cv['cited']} of {cv['important_lines']} read-tier changed lines; "
                                "describe the files it leaves out (skill/references/behavior.md)")
        if errs:   # a sketch with an unproven line is not shown; fix the ev and rerun enrich
            if r:
                warnings.append("behavior not saved: fix the errors above and run enrich again")
        else:   # the checked copy: a one-object list the check coerced is saved as the list the page reads
            from .behavior import shape
            data["behavior"] = shape(payload["behavior"], []) if payload["behavior"] else None
    if payload.get("context"):   # the skill's summaries of the sources it read
        ctx = data.setdefault("context", {})
        known = {x.get("url"): x for x in ctx.get("sources", [])}
        srcs = payload["context"].get("sources")
        for src in [x for x in (srcs if isinstance(srcs, list) else [srcs]) if isinstance(x, dict)]:   # one source object reads as a list of one
            known[src.get("url") or src.get("title")] = {**known.get(src.get("url"), {}), **src}
        ctx["sources"] = list(known.values())
    okf = OKF(mem_path(cfg, "okf"))
    cands = []
    if payload.get("knowledge") and not memory_on(cfg):
        warnings.append("memory is off (config memory.enabled), so knowledge was not saved")
        payload = {**payload, "knowledge": []}
    if memory_on(cfg):
        okf.ensure()
    by_title = {c.meta.get("title", "").strip().lower(): c for c in okf.concepts() if c.meta.get('status') != 'deprecated'}
    have = {(c["path"], c.get('pr')) for c in data["okf"].get("candidates", [])}
    def associate(path, key):
        for pr in data.get('prs', []):
            if pr.get('key') == key:
                refs = pr.setdefault('concepts', [])
                if path not in refs:
                    refs.append(path)
    knowledge = payload.get("knowledge") or []
    bad = [i for i, k in enumerate(knowledge) if not (isinstance(k, dict) and isinstance(k.get("title"), str) and k["title"].strip())]
    if bad:
        warnings.append(f"knowledge item{'s' if len(bad) > 1 else ''} {', '.join(map(str, bad))}: an object with a title; left out")
    for k in [k for i, k in enumerate(knowledge) if i not in bad]:
        same = by_title.get(k["title"].strip().lower())
        if same:   # re-running enrich must not duplicate drafts
            if (same.path, k.get('pr')) not in have:
                cands.append({**same.as_dict(), "pr": k.get("pr")})
                have.add((same.path, k.get('pr')))
            associate(same.path, k.get('pr'))
            continue
        c = okf.propose(type_=k.get("type", "Fact"), title=k["title"], body=k.get("body") or k["title"],
                        paths=k.get("paths") or [], by=agent,
                        sources=[{"resource": k.get("source") or f"session:{data['session']}"}],
                        description=k.get("description", ""), tags=k.get("tags"))
        cands.append({**c.as_dict(), "pr": k.get("pr")})
        by_title[k['title'].strip().lower()] = c
        have.add((c.path, k.get('pr')))
        associate(c.path, k.get('pr'))
    if memory_on(cfg):
        okf.write_index()
    data["okf"]["candidates"] = data["okf"].get("candidates", []) + cands
    data["okf"]["concepts"] = [c.as_dict() for c in okf.concepts()]
    write_json(p, data)
    try:   # the plan must cover what's hard to take back; and a High package needs one
        from .rollback import check, sensitive
        from .risk import assess
        files = sensitive(data.get("prs", []))
        warnings += check(data.get("rollback"), files, assess(data).get("level") if data.get("impact") else None)
    except Exception as e:   # noqa: BLE001  never fail enrich on this check
        warnings.append(f"rollback check skipped: {type(e).__name__}: {e}")
    return {"prs_updated": changed, "candidates": [c["path"] for c in cands], "warnings": warnings}
