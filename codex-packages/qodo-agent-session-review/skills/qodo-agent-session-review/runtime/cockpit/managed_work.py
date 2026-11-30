"""Product collection and secondary reads, using only the managed adapter."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from .adapters.managed import human_review_decision, Client, ReadError, BudgetExceeded, bounded_operation, normalize_reviews, parse_ref
from .util import write_json


def canonical_identity(pr):
    identity = pr.get('identity') or {}
    return (identity.get('provider') or pr.get('provider'), identity.get('provider_host') or pr.get('provider_host'), pr['repo'])


def validate_identities(prs):
    grouped = defaultdict(set)
    for pr in prs:
        if pr.get('kind') == 'branch' and not pr.get('identity'):
            continue   # an unregistered local repo: nothing to confuse it with
        grouped[pr['repo']].add(canonical_identity(pr))
    if any(len(identities) > 1 for identities in grouped.values()):
        raise ReadError('The same repository path maps to different provider/hosts. Review these repositories in separate sessions; no associations were built.')
    return prs


OVERLAP_ROWS = 10


def cut_short(result, rows, limit):
    """A list read could be missing rows: it filled its cap, or says there is more."""
    more = any(result.get(k) for k in ('truncated', 'next_page_token', 'next_cursor', 'has_more', 'qar_operation_result_truncated'))
    total = result.get('total_count')
    return more or len(rows) >= limit or (isinstance(total, int) and total > len(rows))


def _rows(result):
    for key in ('pull_requests', 'prs', 'items', 'commits', 'results'):
        if isinstance(result.get(key), list):
            return result[key]
    return []


@bounded_operation
def collect(refs, default_repo, cfg, branches=()):
    from .collect import build
    from .branch_scope import collect as branch
    client = Client()
    requested = list(refs)
    prs, omitted = [], []
    for index, ref in enumerate(requested):
        try:
            repo, number, host = parse_ref(ref, default_repo)
            prs.append(client.change(repo, number, host))
            validate_identities(prs)
        except BudgetExceeded:
            if not prs:
                raise
            omitted = requested[index:]
            break
    kept = len(prs)   # PRs collected before the budget ran out; branches come after and aren't refs
    for spec in branches:   # local git only: never cut short by the read budget
        prs.append(branch(spec))
        validate_identities(prs)
    meta = {'complete': not omitted, 'requested_refs': requested, 'collected_refs': requested[:kept],
            'omitted_refs': omitted, 'default_repo': default_repo,
            'reason': 'budget_exhausted' if omitted else None,
            **({'requested_branches': [p['spec'] for p in prs if p.get('kind') == 'branch']} if branches else {})}
    return build(prs, cfg, collection_meta=meta)



@bounded_operation
def refresh(sdir, old, cfg, refs=None, default_repo=None, branches=None):
    from .product import scope
    from .session_writer import session_writer
    with scope({'product': True}), session_writer(sdir):
        # The caller may have read before a newer enrichment was accepted.
        current = json.loads((sdir / 'review-data.json').read_text())
        return _refresh(sdir, current, cfg, refs, default_repo, branches)


def _same_repo(saved, repo):
    """GitHub paths are case-insensitive; other providers' are compared exactly."""
    return saved['repo'] == repo or ((saved.get('identity') or {}).get('provider') == 'github' and saved['repo'].casefold() == repo.casefold())


def _same_change(a, b, default=None):
    """Two refs to one PR: owner/repo#7 and its URL are the same change."""
    try:
        (ra, na, ha), (rb, nb, hb) = parse_ref(a, default), parse_ref(b, default)
    except ValueError:
        return a == b
    return ra.lower() == rb.lower() and na == nb and (not ha or not hb or ha.lower() == hb.lower())


def _branches(old, requested, branches, scoped, default=None):
    """Re-read the package's local branches. A branch that now has an open PR continues as that PR, under the same
    key and with its repository identity, so notes, marks and enrichment stay attached:
    (branch entries, PR refs it adds, {ref: kept key}, {ref: identity}). A PR already in scope just replaces the branch."""
    from .branch_scope import BranchError, PrLookupError, collect as branch, open_pr, same_spec
    saved = [p for p in old.get('prs') or [] if p.get('kind') == 'branch']
    specs = list(branches) if scoped else (old.get('collection') or {}).get('requested_branches') or [p['spec'] for p in saved if p.get('spec')]
    out, refs, keys, ids, origin = [], [], {}, {}, {}
    for spec in specs:
        before = next((p for p in saved if p.get('spec') and same_spec(p['spec'], spec)), None)
        try:
            entry = branch(spec, identity=(before or {}).get('identity'))
        except BranchError as e:   # its checkout or branch is gone, or it was merged: keep what was saved, refresh the rest
            if not before:
                raise
            out.append({**before, 'collection_warning': f"{before['key']}: {e}; kept as it was"})
            continue
        if before and entry['repo'] != before['repo']:   # the checkout now points at another repository: new work, not this branch's
            before = None
        try:
            found = open_pr(entry)
        except PrLookupError as e:   # couldn't check: stays the branch, and the refresh says why it may have a PR it didn't find
            found = None
            entry['collection_warning'] = f"{(before or entry)['key']}: couldn't check for an open PR ({e}); kept as the local branch"
        url = (found or {}).get('html_url') or ''
        if found and not url.startswith(('https://', 'http://')):
            url = f"{entry['repo']}#{found['number']}"   # a list row without a link: the repo and number name it as well
        if found:
            same = next((r for r in list(requested) + refs if _same_change(r, url, default)), None)
            had = any(p.get('number') is not None and _same_change(p.get('url') or f"{p['repo']}#{p['number']}", url, default)
                      for p in old.get('prs') or [])   # the PR was already in the package, with its own key and notes
            ref = same or url
            if same is None:
                refs.append(url)
            if not had and ref not in keys:   # the branch's key and identity carry over to the PR, however it was asked for
                keys[ref] = (before or entry)['key']
                if (before or entry).get('identity'):
                    ids[ref] = (before or entry)['identity']
            origin[ref] = ({**entry, 'key': (before or entry)['key']}, same is not None)   # kept if the PR isn't this branch's work; and was the PR asked for itself
            continue
        if before:
            entry['key'] = before['key']
        out.append(entry)
    return out, refs, keys, ids, origin


def _refresh(sdir, old, cfg, refs=None, default_repo=None, branches=None):
    from .collect import build, _events
    client = Client()
    prs = []
    previous_collection = old.get('collection') or {}
    # refs: the package's new scope (PRs added or removed); otherwise what it was asked for before
    scoped = refs is not None or branches is not None
    requested = list(refs or []) if scoped else previous_collection.get('requested_refs') or [p.get('url') or f"{p['repo']}#{p['number']}" for p in old['prs'] if p.get('kind') != 'branch']
    default = default_repo if scoped else previous_collection.get('default_repo')
    local, promoted, kept_keys, promoted_ids, origin = _branches(old, requested, branches or [], scoped, default)
    gone = [p.pop('collection_warning') for p in local if p.get('collection_warning')]
    requested += promoted
    skipped = set()
    kept_keys = {**(previous_collection.get('scope_keys') or {}), **kept_keys}
    for ref in requested:
        repo, number, host = parse_ref(ref, default)
        collected = previous_collection.get('collected_refs') or []
        paired = list(zip(collected, old['prs'])) if len(collected) == len(old['prs']) else []
        # Exact saved inputs and returned native URLs bind to the identity observed at collection.
        saved = [p for p in old['prs'] if p.get('url') == ref or any(saved_ref == ref and candidate is p for saved_ref, candidate in paired)]
        saved = [p for p in saved if p['number'] == number and (p.get('identity') or {}).get('repo') == p['repo'] and
                 (not host or (p.get('identity') or {}).get('provider_host') == host)]
        if len(saved) > 1:
            raise ReadError('Saved input reference maps to multiple changes; no identity was selected')
        previous = saved[0] if saved else next((p for p in old['prs'] if _same_repo(p, repo) and p['number'] == number and
                         (not host or (p.get('identity') or {}).get('provider_host') == host)), {})
        pr = client.change(repo, number, host, identity=previous.get('identity') or promoted_ids.get(ref))
        if pr.get('collection_error'):   # neither Qodo nor GitHub could read it: keep the saved snapshot rather than replace it with nothing
            raise ReadError(pr['collection_error'])
        own = False   # a PR the package asked for itself keeps its own key when the branch stays beside it
        if ref in origin:
            from .branch_scope import pr_relation
            entry, asked = origin[ref]
            rel = pr_relation(entry, pr.get('head_sha'))
            if rel != 'covers':   # behind: unpushed local commits stay in the review; None: a fork's same-named branch, say
                local.append(entry)
                gone.append(f"{entry['key']}: " + (f"has local commits {ref} doesn't have yet; kept as the local branch until they're pushed"
                                                   if rel == 'behind' else f"{ref} isn't this branch's work; kept as the local branch")
                            + (f", and {ref} stays as asked" if asked else ""))
                if not asked:   # added only to promote the branch: dropped again
                    skipped.add(ref)
                    continue
                own = True
                kept_keys.pop(ref, None)   # nor later, once it covers the branch: its own key holds its notes and enrichment by then
            else:
                pr['promoted_from'] = entry['key']
        pr['key'] = (None if own else kept_keys.get(ref)) or previous.get('key') or pr['key']
        if previous.get('agent_finding_ids') or any(f.get('source') == 'agent' for f in previous.get('findings', [])):
            from .agent_findings import remembered
            pr['agent_finding_ids'] = remembered(previous)
        prs.append(pr)
        validate_identities(prs)
    requested = [r for r in requested if r not in skipped]
    prs += local
    validate_identities(prs)
    meta = {'complete': True, 'requested_refs': requested, 'collected_refs': requested,
            'omitted_refs': [], 'default_repo': default, 'reason': None,
            **({'requested_branches': [p['spec'] for p in local]} if local or previous_collection.get('requested_branches') else {}),
            **({'scope_keys': {r: k for r, k in kept_keys.items() if r in requested}} if kept_keys else {})}
    known = {e.get('github_id') for e in _events(sdir) if e.get('github_id')}
    snapshot_path = sdir / 'review-data.json'
    snapshot = snapshot_path.read_bytes()
    try:
        build(prs, cfg, session=sdir.name, reviewer_login=old.get('reviewer_login'), skip_github_ids=known, dest=sdir, collection_meta=meta, require_complete_budget=True, select_latest=False)
        data = json.loads((sdir / 'review-data.json').read_text())
        if old.get('reviewers'):
            from .reviewers import basis
            data['reviewers'] = {**old['reviewers'], 'stale': old['reviewers'].get('basis') != basis(data)}
        write_json(sdir / 'review-data.json', data)
        warnings = list(gone)
        if (sdir / 'enrich.json').is_file():
            from .enrich import enrich
            warnings += enrich(sdir, json.loads((sdir / 'enrich.json').read_text()), reapply=True)['warnings']
        return {'session': sdir.name, 'warnings': warnings}
    except BaseException:
        # Rebuild and re-enrichment are one saved-snapshot operation. Local events are
        # append-only and may include concurrent reader work: never roll their log back.
        import os
        import tempfile
        fd, temporary = tempfile.mkstemp(dir=sdir, prefix='.refresh-rollback-', suffix='.tmp')
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(snapshot)
            os.replace(temporary, snapshot_path)
        finally:
            Path(temporary).unlink(missing_ok=True)
        raise



@bounded_operation
def live_state(prs, since_default=''):
    out, client = {}, Client()
    for pr in prs:
        if pr.get('kind') == 'branch':
            from .branch_scope import live
            out[pr['key']] = live(pr)
            continue
        try:
            identity = pr.get('identity') or client.identity(pr['repo'], pr.get('provider_host'))
            ctx = client.read('codebase', 'get-change-context', **identity, change_number=pr['number'])
            if not ctx.get('revision'):
                raise ReadError('Change context omitted its revision')
            ready = client.pages(identity, 'readiness', pr['number'], ctx['revision'])
            comments = client.pages(identity, 'comments', pr['number'], ctx['revision'])
            reviews = client.pages(identity, 'reviews', pr['number'], ctx['revision'])
            observed_ready = next(iter(ready['items']), {})
            known_readiness = ready.get('complete') is True
            r = observed_ready if known_readiness else {}
            known_comments = comments.get('complete') is True and all(isinstance(c.get('created_at'), str) and c['created_at'] for c in comments['items'])
            head, old = ctx.get('head_sha'), pr.get('head_sha')
            since = pr.get('collected_at') or since_default
            observed_comments = sum(isinstance(c.get('created_at'), str) and bool(c['created_at']) and c['created_at'] > since for c in comments['items'])
            normalized = normalize_reviews(reviews['items'])
            qualified, ordered = human_review_decision(normalized, head)
            known_reviews = reviews.get('complete') is True and ordered
            human = qualified if known_reviews else None
            baseline = pr.get('approvals') if pr.get('head_sha') == head and isinstance(pr.get('approvals'), list) else []
            newly_observed = [name for name in human['approvals'] if name not in baseline] if human else None
            decision = ('CHANGES_REQUESTED' if human['changes_requested'] else 'APPROVED' if human['approvals'] else None) if human else None
            out[pr['key']] = {'head': head, 'snapshot_head': old, 'moved': bool(head and old and head != old),
                             'new_commits': -1 if head != old else 0, 'state': str(r.get('state') or '').upper() or None, 'merge_state': r.get('native_state'),
                             'draft': r.get('draft'), 'review_decision': decision, 'approved_by': newly_observed, 'current_approved_by': human['approvals'] if human else None,
                             'reviews_complete': known_reviews, 'review_decision_source': 'observed_human_reviews' if human else 'unknown',
                             'new_comments': observed_comments if known_comments else None,
                             'new_comments_observed': observed_comments, 'comments_complete': known_comments,
                             'readiness_complete': known_readiness, 'observed_readiness': observed_ready,
                             'read_evidence': {'context': ctx, 'readiness': ready, 'comments': comments, 'reviews': reviews}}
        except ReadError as e:
            out[pr['key']] = {'error': str(e), 'complete': False}
    return out


@bounded_operation
def related(prs, ctx):
    client, out = Client(), []
    for r in ctx.get('related', [])[:20]:
        try:
            repo, number, host = parse_ref(r['key'])
            identity = client.identity(repo, host)
            change = client.read('codebase', 'get-change-context', **identity, change_number=number)
            out.append({**r, 'title': (change.get('change') or {}).get('title'), 'url': (change.get('change') or {}).get('url'),
                        'read_evidence': change})
        except (ReadError, ValueError) as e:
            out.append({**r, 'unavailable': str(e)})
    return out


@bounded_operation
def overlaps(prs, cfg, session=None):
    """Bounded open/merged history. Gaps are explicit; no clean/non-overlapping inference."""
    from .overlaps import _hit, spans
    client, out, warnings = Client(), [], []
    own = {(canonical_identity(p), p['number']) for p in prs}
    grouped = defaultdict(list)
    for p in prs:
        if p.get('kind') == 'branch' and not p.get('identity'):
            continue   # not registered with Qodo: other work in its repo can't be listed
        grouped[canonical_identity(p)].append(p)
    if (cfg.get('overlaps') or {}).get('enabled') is False:
        return [], []
    for canonical, ours in grouped.items():
        repo = canonical[2]
        identity = ours[0]['identity']
        for state in ('open', 'merged'):
            try:
                result = client.read('codebase', 'list-prs', repo=identity.get('repository_url') or repo, state=state, max_results=OVERLAP_ROWS)
                rows = _rows(result)
                if cut_short(result, rows, OVERLAP_ROWS):
                    warnings.append(f'overlaps: {repo} {state} discovery bounded to {OVERLAP_ROWS} changes; not exhaustive')
                for row in rows[:OVERLAP_ROWS]:
                    number = row.get('number') or row.get('pr_number')
                    if not number or (canonical, number) in own:
                        continue
                    context = client.read('codebase', 'get-change-context', **identity, change_number=number)
                    if not context.get('revision'):
                        raise ReadError('Change context omitted its revision')
                    files = client.pages(identity, 'files', number, context['revision'])
                    if files['complete'] is not True:
                        warnings.append(f'overlaps: {repo}#{number} files incomplete/unknown')
                    changed = {f.get('filename') or f.get('path') for f in files['items']}
                    other = {'repo': repo, 'number': number, 'key': f'{canonical[0]}@{canonical[1]}/{repo}#{number}', 'title': row.get('title'),
                             'url': row.get('url') or row.get('html_url'), 'state': state, 'read_evidence': {'context': context, 'files': files}}
                    for pr in ours:
                        for f in pr['files']:
                            if f['path'] in changed:
                                # No shared base/line proof here: a path overlap only.
                                out.append(_hit(pr, 'open_pr' if state == 'open' else 'merged', other, f['path'], spans(f['hunks']), [], 0))
            except ReadError as e:
                warnings.append(f'overlaps: {repo} {state} unavailable: {e}')
    for pr in prs:
        pr['overlap_spans'] = []
        pr['overlap_read_warnings'] = [w for w in warnings if w.startswith(f"overlaps: {pr['repo']} ") or w.startswith(f"overlaps: {pr['repo']}#")]
    return out, warnings


@bounded_operation
def reviewers(data, cfg, max_calls):
    """Historical human reviewers through managed history; reports the bounded basis."""
    from .reviewers import basis
    client, calls, failed, evidence = Client(), 0, 0, defaultdict(list)
    excluded = {p.get('author') for p in data['prs']} | {data.get('reviewer_login')}
    owned, gaps = {}, {}
    for pr in data['prs']:
        identity = pr.get('identity')
        if not identity:   # a local branch Qodo doesn't know: no history to suggest reviewers from
            continue
        try:
            if calls >= max_calls:
                break
            calls += 1
            result = client.read('codebase', 'list-prs', repo=identity.get('repository_url') or pr['repo'], state='merged', max_results=5)
            gaps[pr['repo']] = 'Bounded recent merged changes; CODEOWNERS, per-path authorship and similar-PR scoring not qualified'
            for r in _rows(result)[:5]:
                if calls + 2 > max_calls:
                    break
                number = r.get('number') or r.get('pr_number')
                if not number:
                    continue
                calls += 2
                ctx = client.read('codebase', 'get-change-context', **identity, change_number=number)
                if not ctx.get('revision'):
                    raise ReadError('Change context omitted its revision')
                reviews = client.pages(identity, 'reviews', number, ctx['revision'])
                for rv in normalize_reviews(reviews['items']):
                    actor = rv['user']
                    login = actor.get('login')
                    excluded_login = login in excluded
                    if login and identity.get('provider') == 'github':
                        excluded_login = login.casefold() in {x.casefold() for x in excluded if x}
                    if login and not excluded_login and actor.get('type') != 'Bot' and not login.endswith('[bot]'):
                        evidence[login].append({'pr': pr['key'], 'why': f'Reviewed {pr["repo"]}#{number}; recent history, path ownership unverified', 'source': reviews})
        except ReadError as e:
            failed += 1
            gaps[pr['repo']] = str(e)
    return {'suggested': [{'login': u, 'score': len(es), 'weak': True, 'prs': sorted({e['pr'] for e in es}),
                           'evidence': list(dict.fromkeys(e['why'] for e in es)), 'read_evidence': es} for u, es in evidence.items()],
            'ownership_complete': False, 'basis': basis(data), 'similar_unavailable': gaps, 'failed_calls': failed, 'calls': calls,
            'excluded': sorted(x for x in excluded if x), 'complete': False}
