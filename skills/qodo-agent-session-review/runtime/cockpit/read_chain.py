"""Each Qodo-read field's fill chain from the widget data schema, run during collection.

The first step is the managed `codebase` read the collector already made. When it isn't complete, the chain tries
the field's next declared steps in order (another `codebase` read, then GitHub with the user's own `gh`
credentials). The step that supplies the value is recorded as `source`; every step tried is in `attempts`, with
its reason when it failed. A chain step never fails collection.
"""
from __future__ import annotations

SECTION_FIELDS = (('files', 'pr.files'), ('comments', None), ('inline_comments', None), ('reviews', 'pr.reviews'),
                  ('checks', 'pr.checks'), ('statuses', 'pr.statuses'), ('annotations', 'pr.annotations'))
LISTED = {'files': 'pulls/{n}/files', 'comments': 'issues/{n}/comments', 'inline_comments': 'pulls/{n}/comments', 'reviews': 'pulls/{n}/reviews'}


def steps(field: str | None, kind: str = '') -> list[dict]:
    """A field's declared chain; a section no widget field reads (comments) gets the same two steps."""
    from .widget_schema import load
    if field:
        return load()['fields'][field]['fill']
    return [{'via': 'codebase', 'read': f'codebase read-review-data kind={kind}'},
            {'via': 'github', 'read': f"gh api repos/{{repo}}/{LISTED[kind].replace('{n}', '{number}')}"}]


def _github(kind, identity, pr, state, evidence):
    from .adapters import github_reads
    if kind in LISTED:
        rows = github_reads.listed(identity, LISTED[kind].format(n=pr['number']), state)
        return github_reads.mark_patches(rows) if kind == 'files' else rows
    if kind == 'annotations':
        return github_reads.annotations(identity, pr, state, evidence['checks'].get('items') or [])
    return getattr(github_reads, kind)(identity, pr, state)


def _why(section: dict) -> str:
    return str(section.get('note') or section.get('error') or (f"read {section['status']}" if section.get('status') else 'not read'))


def _github_state(client) -> dict:
    """GitHub rate-limit state shared by every read in one operation, so the limit is looked up once."""
    budget = getattr(client, 'budget', None)
    if budget is None:
        return {}
    if not hasattr(budget, 'github'):
        budget.github = {}
    return budget.github


def _first(section: dict, step: dict) -> dict:
    ok = section.get('complete') is True
    return {'via': step['via'], 'read': step.get('read'), 'ok': ok, **({} if ok else {'error': _why(section)})}


def sections(client, identity: dict, pr: dict, evidence: dict) -> None:
    """Files, comments, reviews, checks, statuses and annotations: complete each through its chain, in place."""
    state = _github_state(client)
    for kind, field in SECTION_FIELDS:
        if kind not in evidence:
            continue
        chain, section = steps(field, kind), evidence[kind]
        if section.get('status') == 'not_applicable':   # nothing to read here (a branch without a PR), so no fallback either
            continue
        attempts = [_first(section, chain[0])]
        if attempts[0]['ok']:
            evidence[kind] = {**section, 'source': chain[0]['via'], 'attempts': attempts}
            continue
        for step in chain[1:]:
            if step['via'] != 'github':
                continue
            if kind == 'annotations' and evidence['checks'].get('complete') is not True:   # partial check runs can't prove "no annotations"
                attempts.append({'via': 'github', 'read': step.get('read'), 'ok': False, 'error': "Check runs weren't read in full, so their annotations can't be either"})
                continue
            try:
                rows = _github(kind, identity, pr, state, evidence)
            except Exception as e:   # noqa: BLE001 - a fallback's failure is a reason to show, never a failed collection
                attempts.append({'via': 'github', 'read': step.get('read'), 'ok': False, 'error': str(e)})
                if len(getattr(e, 'items', None) or []) > len(section.get('items') or []):   # failed part-way: keep what it read, still incomplete
                    section = {'items': e.items, 'complete': False, 'status': 'bounded', 'error': str(e), 'source': 'github'}
                continue
            attempts.append({'via': 'github', 'read': step.get('read'), 'ok': True})
            section = {'items': rows, 'complete': True, 'status': 'observed', 'source': 'github',
                       'replaced': {k: section.get(k) for k in ('status', 'error', 'note', 'gap') if section.get(k)}}
            break
        evidence[kind] = {**section, 'attempts': attempts}


def patch(client, identity: dict, pr: dict, provider_file: dict, path: str, evidence: dict, cache: dict) -> dict:
    """One file's patch: the per-file read, then the PR's `codebase get-pr` diff, then GitHub's full diff. A
    substitute counts only when it proves itself (managed.patch_proof); `cache` holds each PR-wide read once."""
    from .adapters import github_reads
    from .adapters.managed import ReadError, PermissionDenied, prove_patch
    from .product import patch_confirmed
    chain = steps('pr.patches')
    ok = patch_confirmed({'patch_evidence': evidence, 'provider_file': provider_file})
    attempts = [{'via': chain[0]['via'], 'read': chain[0].get('read'), 'ok': ok, **({} if ok else {'error': _why(evidence) if evidence.get('status') != 'observed'
                 else "read in full, but its completeness couldn't be proved (+/- lines differ from the file list, or chunks are missing)"})}]
    if ok:
        return {**evidence, 'source': chain[0]['via'], 'attempts': attempts}
    for step in chain[1:]:
        try:
            if step['via'] == 'codebase':
                if 'get-pr' not in cache:
                    try:
                        out = client.read('codebase', 'get-pr', repo=identity['repo'], number=pr['number'], include_diff=True)
                        cache['get-pr'] = {d.get('path') or d.get('filename'): d.get('patch') for d in out.get('diff') or out.get('files') or [] if isinstance(d, dict)}
                    except (ReadError, PermissionDenied) as e:
                        cache['get-pr'] = e
                found = cache['get-pr']
            else:
                if 'github' not in cache:
                    try:
                        cache['github'] = github_reads.diff(identity, pr, _github_state(client))
                    except Exception as e:   # noqa: BLE001
                        cache['github'] = e
                found = cache['github']
            if isinstance(found, Exception):
                raise found
            text = found.get(path)
            if not isinstance(text, str) or not text:
                raise LookupError(f'no patch text for {path}')
            size = len(text.encode('utf-8'))
            candidate = {'items': [{'path': path, 'patch': text, 'offset_bytes': 0, 'total_available_bytes': size, 'available_text_complete': True}],
                         'pages': [], 'complete': None, 'status': 'observed', 'next_cursor': None}
            proved = prove_patch(candidate, provider_file)
            if proved.get('complete') is not True:
                raise LookupError("its +/- lines don't match the file list's additions and deletions")
        except Exception as e:   # noqa: BLE001
            attempts.append({'via': step['via'], 'read': step.get('read'), 'ok': False, 'error': str(e)})
            continue
        attempts.append({'via': step['via'], 'read': step.get('read'), 'ok': True})
        return {**proved, 'source': step['via'], 'attempts': attempts, 'replaced': {'status': evidence.get('status'), 'error': evidence.get('error')}}
    return {**evidence, 'attempts': attempts}
