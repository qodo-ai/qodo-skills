"""Validate a session against the stored widget data schema (runtime/schema/widget-data.json).

Deterministic: the result is a function of the session's files and the schema version only, so it is computed
on every `gaps` run and page load and never saved. Each field resolves to one state:

- valid: its rule holds; `source` names what supplied it (codebase, github, qodo or agent).
- gap: an agent-written value is missing or invalid; the agent fills it (blocking unless optional).
- unavailable: a Qodo-read value failed every step of its read chain; `attempts` gives each step's reason.
- unrecorded: the session predates the record (or isn't a product collection); a refresh records it.
- none: nothing exists to collect, by the field's `none_when` (written empty on purpose, a read that doesn't apply,
  a complete read with no items); `none_why` says which. Never a failed read, never a gap the agent must fill.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .util import ROOT

SCHEMA = ROOT / 'schema' / 'widget-data.json'
RULES = ('nonempty', 'any_nonempty', 'file_exists', 'triage_ready', 'builder_files_matched', 'flows_with_steps', 'section_complete', 'files_complete', 'patches_confirmed',
         'qodo_review_current', 'qodo_risk_current', 'impact_covers_pr')
_STEP = re.compile(r'^([\w.-]+)(?:\[(\w+)=([\w-]+)\])?$')


@lru_cache(maxsize=1)
def load() -> dict:
    schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
    check(schema)
    return schema


def check(schema: dict) -> None:
    """The schema's own rules: known sources, rules and steps, every widget's fields declared."""
    fields = schema['fields']
    for fid, f in fields.items():
        assert f['source'] in schema['sources'], f'{fid}: unknown source'
        assert f['per'] in ('package', 'pr'), f'{fid}: per must be package or pr'
        assert f['rule']['type'] in RULES, f'{fid}: unknown rule'
        assert f['fill'] and all(s['via'] in ('agent', 'qodo', 'codebase', 'github') for s in f['fill']), f'{fid}: bad fill chain'
        assert f.get('required', True) in (True, 'if_sources_have_it'), f'{fid}: bad required'
        for ref in [f.get('fallback')] + list(f.get('needs') or []):
            assert ref is None or ref in fields, f'{fid}: unknown field {ref}'
        assert set(f.get('none_when') or {}) <= {'written_empty', 'status', 'complete_empty', 'pr_kind', 'until_set'}, f'{fid}: unknown none_when'
        assert set((f.get('none_when') or {}).get('status', ())) <= {'not_applicable'}, f'{fid}: only a read that does not apply is none, never a failed one'
        for key in ('description', 'purpose', 'label', 'file'):
            assert isinstance(f.get(key), str) and f[key], f'{fid}: {key} missing'
    for wid, w in schema['widgets'].items():
        assert w['fields'] and all(x in fields for x in w['fields']), f'{wid}: unknown field'


def resolve(obj, path: str):
    """A dotted path; `list[key=value]` picks the first matching item. Missing parts resolve to None."""
    for part in [p for p in path.split('.') if p]:
        m = _STEP.match(part)
        if not m or obj is None:
            return None
        name, key, value = m.groups()
        obj = obj.get(name) if isinstance(obj, dict) else None
        if key:
            obj = next((x for x in obj or [] if isinstance(x, dict) and str(x.get(key)) == value), None) if isinstance(obj, list) else None
    return obj


def _filled(v) -> bool:
    return v not in (None, '', [], {})


def _attempts(section: dict, fill: list) -> list:
    """Each step tried for a Qodo read, with its reason; one synthesized from the read when no chain was recorded."""
    if isinstance(section.get('attempts'), list):
        return section['attempts']
    why = section.get('note') or section.get('error') or (f"read {section.get('status')}" if section.get('status') else 'not read')
    return [{'via': fill[0]['via'], 'read': fill[0].get('read'), 'ok': section.get('complete') is True, 'error': None if section.get('complete') is True else why}]


def _qodo(field: dict, pr: dict) -> dict:
    """(state, source, attempts) for a Qodo-read field of one PR."""
    rule, fill = field['rule'], field['fill']
    if rule['type'] in ('section_complete', 'files_complete'):
        name = rule.get('section', 'files')
        section = ((pr.get('read_evidence') or {}).get('sections') or {}).get(name)
        if not isinstance(section, dict):
            return {'state': 'unrecorded', 'attempts': []}
        ok = section.get('complete') is True and (rule['type'] != 'files_complete' or
                                                  (pr.get('files_complete', True) is True and not pr.get('files_missing')))
        return {'state': 'valid' if ok else 'unavailable', 'source': section.get('source') or fill[0]['via'] if ok else None,
                'attempts': _attempts(section, fill)}
    if rule['type'] == 'patches_confirmed':
        from .product import patch_confirmed
        files = pr.get('files') or []
        if not any(f.get('patch_evidence') for f in files):
            return {'state': 'unrecorded' if files else 'valid', 'attempts': []}
        open_ = [f for f in files if not patch_confirmed(f)]
        sources = sorted({(f.get('patch_evidence') or {}).get('source') or 'codebase' for f in files if f not in open_})
        attempts = [{**a, 'path': f.get('path')} for f in open_ for a in _attempts(f.get('patch_evidence') or {}, fill)]
        return {'state': 'unavailable' if open_ else 'valid', 'source': '+'.join(sources) or None, 'attempts': attempts,
                'detail': f"{len(files) - len(open_)} of {len(files)} patches confirmed"}
    if rule['type'] == 'qodo_review_current':
        from .product import qodo_current
        if qodo_current(pr):
            return {'state': 'valid', 'source': 'qodo', 'attempts': [{'via': 'qodo', 'read': fill[0]['read'], 'ok': True}]}
        if not pr.get('qodo_review') and not pr.get('qodo_read_error'):
            return {'state': 'unrecorded', 'attempts': []}
        why = pr.get('qodo_read_error') or "Qodo's review isn't complete at the PR's head"
        return {'state': 'unavailable', 'attempts': [{'via': 'qodo', 'read': fill[0]['read'], 'ok': False, 'error': why}]}
    if rule['type'] == 'qodo_risk_current':
        from .qodo_risk import summary
        saved = pr.get('qodo_risk')
        if not isinstance(saved, dict):
            return {'state': 'unrecorded', 'attempts': []}
        s = summary(pr)
        ok = bool(s and s['used'])
        why = 'The Qodo CLI here has no saved-risk read' if saved.get('state') == 'absent' else (s or {}).get('why_not')
        return {'state': 'valid' if ok else 'unavailable', 'source': 'qodo' if ok else None,
                'attempts': [{'via': 'qodo', 'read': fill[0]['read'], 'ok': ok, 'error': None if ok else why}]}
    raise ValueError(rule['type'])


def pages(sdir: Path | None, data: dict) -> dict:
    """What the Execution paths, Code changes and Findings review pages draw (walkthrough.check_files), not the raw
    files: a builder entry matching no changed file, or a triage file for another repository, is still a gap."""
    if not sdir:
        return {'builder': {}, 'triaged': set()}
    from .walkthrough import check_files
    try:
        built, triaged, _ = check_files(sdir, data)
    except (ValueError, KeyError, TypeError, AttributeError, OSError):   # a malformed file the page can't draw
        built, triaged = None, []
    return {'builder': built or {}, 'triaged': {t.get('pr') for t in triaged if isinstance(t, dict) and ('html' in t or t.get('targets'))}}   # a built page counts only with findings on it


def _agent(field: dict, data: dict, pr: dict | None, sdir: Path | None, builder: dict) -> bool:
    rule = field['rule']
    if rule['type'] == 'triage_ready':   # the Findings review page loaded a triage for this PR (walkthrough.load_triage)
        return (pr or {}).get('key') in builder['triaged']
    if rule['type'] == 'flows_with_steps':   # Execution paths draws a flow only through its steps
        return any(isinstance(f, dict) and f.get('steps') for f in builder['builder'].get('flows') or [])
    if rule['type'] == 'builder_files_matched':   # Code changes shows only files that match the session's diff (they get a uid)
        return any(isinstance(f, dict) and 'uid' in f for f in builder['builder'].get('files') or [])
    if rule['type'] == 'file_exists':
        from .walkthrough import file_id   # a PR's number, or a local branch's id
        name = field['file'].format(number=file_id(pr) if pr else None)
        return bool(sdir and (sdir / name).is_file())
    if rule['type'] == 'impact_covers_pr':
        return any(isinstance(r, dict) and any((r.get('factors') or {}).values()) and (not r.get('prs') or pr['key'] in r['prs'])
                   for r in data.get('impact') or [])
    root = builder['builder'] if field['file'] == 'builder.json' else (pr if field['per'] == 'pr' else data)
    value = resolve(root, field['path'])
    if rule['type'] == 'any_nonempty':
        return isinstance(value, dict) and any(_filled(value.get(k)) for k in rule['keys'])
    return _filled(value)


def _none(field: dict, data: dict, pr: dict | None, builder: dict) -> str | None:
    """Why nothing exists to collect for this field, by its declared `none_when`; None when that isn't so."""
    rule = field.get('none_when') or {}
    if rule.get('until_set') and not _filled(resolve(data, rule['until_set'])):   # a question the package hasn't taken up (an older package)
        return "Not asked of this package: it answers none of these questions"
    if (pr or {}).get('kind') in rule.get('pr_kind', ()):
        return 'Not a PR yet, so there is nothing of this kind to read'
    if field['source'] == 'qodo' and field['rule'].get('section') and (rule.get('status') or rule.get('complete_empty')):
        section = (((pr or {}).get('read_evidence') or {}).get('sections') or {}).get(field['rule']['section'])
        if isinstance(section, dict) and section.get('status') in rule.get('status', ()):
            return str(section.get('why') or 'This read does not apply here')
        if rule.get('complete_empty') and isinstance(section, dict) and section.get('complete') is True and section.get('items') == []:
            return f"None exist: the read was complete and returned no {field['label'].lower()}"
    if rule.get('written_empty') and field['source'] != 'qodo':
        root = builder['builder'] if field['file'] == 'builder.json' else (pr if field['per'] == 'pr' else data)
        value = resolve(root, field['path'])
        keys = field['rule'].get('keys') if field['rule']['type'] == 'any_nonempty' else None
        if value in ([], {}, '') or (keys and isinstance(value, dict) and not any(_filled(value.get(k)) for k in keys)):   # written empty on purpose; absent stays a gap
            return 'The review recorded that none exist'
    return None


LOCAL_REVIEW_FIELDS = ('pr.findings', 'pr.triage')   # a local branch's findings come from the local Qodo review
LOCAL_REVIEW_FILL = [{'via': 'agent', 'step': 'local review',
                      'write': 'the local Qodo review of {key}: `qodo review --base <merge-base> --json`, kept with `local add` (Run local reviews in the page queues it; Copy remediation prompt holds these steps)'}]


def _local_review(fid: str, pr: dict) -> dict | None:
    """A local branch before its local review: `awaiting_local`, an empty state rather than an error (the widget stays
    valid, gaps still asks for the review). A review that ran and failed is unavailable, with its reason. None: a
    review ran, so the field is checked as usual (pr.findings is then valid: the local review is its source)."""
    lr = pr.get('local_review')
    if not lr:
        return {'state': 'awaiting_local', 'supplied_by': None, 'attempts': [], 'fill': LOCAL_REVIEW_FILL}
    if lr.get('failed'):
        msg = ' '.join(str(lr['failed'].get('message') or '').split('\n', 1)[0].split())   # one line: the message's first
        msg = msg if len(msg) <= 120 else msg[:119].rstrip() + '…'
        why = ': '.join(x for x in (lr['failed'].get('code'), msg) if x) or 'the local review failed'
        return {'state': 'unavailable', 'supplied_by': None, 'fill': LOCAL_REVIEW_FILL,
                'attempts': [{'via': 'local', 'read': 'qodo review --json', 'ok': False, 'error': why}]}
    if not lr.get('at_head'):   # ran on an older commit: its findings may not match the branch tip, so a new review is due
        return {'state': 'awaiting_local', 'supplied_by': None, 'attempts': [], 'fill': LOCAL_REVIEW_FILL, 'stale_commit': lr.get('commit')}
    return {'state': 'valid', 'supplied_by': 'local', 'attempts': []} if fid == 'pr.findings' else None


def _evaluate(fid: str, schema: dict, data: dict, pr: dict | None, sdir: Path | None, builder: dict) -> dict:
    field = schema['fields'][fid]
    from .walkthrough import file_id
    base = {'field': fid, 'label': field['label'], 'source': field['source'], 'pr': (pr or {}).get('key'), 'file_id': file_id(pr) if pr else None,
            'optional': field.get('required', True) != True, 'description': field['description'], 'purpose': field['purpose'],
            'fill': field['fill']}
    if field.get('unless') and resolve(data, field['unless']):
        return {**base, 'state': 'none', 'supplied_by': None, 'skipped': True, 'attempts': [],
                'none_why': f"The review marked this as not needed: {resolve(data, field['unless'])}"}
    if (pr or {}).get('kind') == 'branch' and fid in LOCAL_REVIEW_FIELDS:   # before none: a branch's findings come from its local review
        got = _local_review(fid, pr)
        if got:
            return {**base, **got}
    why = _none(field, data, pr, builder)
    if field['source'] == 'qodo':
        got = _qodo(field, pr or {})
        if why:   # the read's attempts stay on record
            got = {'state': 'none', 'none_why': why, 'attempts': got.get('attempts', [])}
        if got['state'] != 'valid' and field.get('fallback'):   # the chain ends at another field, e.g. Qodo's risk → the agent's impact
            alt = _evaluate(field['fallback'], schema, data, pr, sdir, builder)
            return {**alt, 'field': fid, 'fallback_of': got, 'attempts': got.get('attempts', []) + alt.get('attempts', [])}
        return {**base, **{k: v for k, v in got.items() if k != 'source'}, 'supplied_by': got.get('source')}
    if why:
        return {**base, 'state': 'none', 'none_why': why, 'supplied_by': None, 'attempts': []}
    ok = _agent(field, data, pr, sdir, builder)
    needs = [_evaluate(n, schema, data, pr, sdir, builder) for n in field.get('needs') or []]
    return {**base, 'state': 'valid' if ok else 'gap', 'supplied_by': 'agent' if ok else None, 'attempts': [],
            'needs': [n for n in needs if n['state'] not in ('valid', 'none')]}


def validate(data: dict, sdir: Path | None = None, schema: dict | None = None) -> dict:
    """Every default-layout widget's fields, per PR where the field is per PR."""
    schema = schema or load()
    builder = pages(sdir, data)   # the checked builder and triaged PRs, as the pages draw them
    prs = data.get('prs') or []
    cache, widgets = {}, {}
    for wid, w in schema['widgets'].items():
        rows = []
        for fid in w['fields']:
            for pr in (prs if schema['fields'][fid]['per'] == 'pr' else [None]):
                key = (fid, (pr or {}).get('key'))
                if key not in cache:
                    cache[key] = _evaluate(fid, schema, data, pr, sdir, builder)
                rows.append(cache[key])
        states = {r['state'] for r in rows} | {n['state'] for r in rows for n in r.get('needs') or []}
        state = ('gap' if 'gap' in {r['state'] for r in rows if not r['optional']} else 'unavailable' if states & {'unavailable', 'unrecorded'}
                 else 'none' if rows and all(r['state'] == 'none' for r in rows) else 'valid')   # none: nothing exists for this widget to show
        widgets[wid] = {'label': w['label'], 'pages': w['pages'], 'state': state, 'fields': rows}
    return {'schema_version': schema['schema_version'], 'widgets': widgets}


def gap_rows(result: dict, states=('gap', 'awaiting_local')) -> list[dict]:
    """One row per field and PR in `states`, merged across the widgets that use it. The default, gaps, is what the
    agent must write; ('unavailable', 'unrecorded') lists the Qodo reads that failed every step, with each reason."""
    out, seen = [], {}
    for wid, w in result['widgets'].items():
        for r in w['fields']:
            if r['state'] not in states:
                continue
            key = (r['field'], r['pr'])
            if key in seen:
                seen[key]['page'] = ', '.join(dict.fromkeys(seen[key]['page'].split(', ') + w['pages']))
                continue
            step = next((s for s in r['fill'] if s['via'] == 'agent'), r['fill'][0])
            write = (step.get('write') or step.get('read') or r['description']).replace('{key}', r['pr'] or '').replace('{number}', r.get('file_id') or (r['pr'] or '#').split('#')[-1])   # only these two: the text may hold other braces
            row = {'page': ', '.join(w['pages']), 'widget': r['label'] + (f" ({r['pr']})" if r['pr'] else ''), 'field': r['field'],
                   'pr': r['pr'], 'source': r['source'], 'state': r['state'], 'write': write,
                   'via': step.get('step') or step['via'], 'optional': r['optional'],
                   'blocking': r['state'] in ('gap', 'awaiting_local') and not r['optional'], 'attempts': r.get('attempts') or []}
            seen[key] = row
            out.append(row)
    return out


def for_page(data: dict, sdir: Path | None = None) -> dict:
    """The page's copy (host.widget_data): each displayed widget's state and its fields' states, sources and the
    steps tried; each field's description, purpose and fill chain once, under `fields`. Never fails the page."""
    try:
        schema, result = load(), validate(data, sdir)
    except Exception as e:   # noqa: BLE001 - a broken schema shows as such, and the page still renders
        return {'error': f'{type(e).__name__}: {e}', 'widgets': {}, 'fields': {}}
    keep = ('field', 'pr', 'state', 'supplied_by', 'attempts', 'optional', 'detail', 'skipped', 'none_why')
    slim = lambda r: {**{k: r[k] for k in keep if r.get(k) not in (None, [], False)},
                      **({'fallback_of': {k: r['fallback_of'].get(k) for k in ('state', 'attempts')}} if r.get('fallback_of') else {}),
                      **({'needs': [slim(n) for n in r['needs']]} if r.get('needs') else {})}
    used = {f for w in schema['widgets'].values() for f in w['fields']}
    used |= {x for f in list(used) for x in [schema['fields'][f].get('fallback')] + list(schema['fields'][f].get('needs') or []) if x}
    return {'schema_version': result['schema_version'],
            'widgets': {wid: {'state': w['state'], 'fields': [slim(r) for r in w['fields']]} for wid, w in result['widgets'].items()},
            'fields': {fid: {k: schema['fields'][fid].get(k) for k in ('label', 'source', 'description', 'purpose', 'fill', 'fallback')} for fid in sorted(used)}}
