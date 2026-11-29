"""A change read from GitHub with the user's own `gh` credentials, when Qodo can't read it at all (its repository
isn't connected to the workspace, so repository discovery or the change context fails).

The entry has the same shape as a managed read, and every section records `source: github` and the steps tried.
When GitHub can't be read either (another provider, no `gh`, no access, the rate limit), the entry still exists,
with every section unavailable and each reason, so collection never stops with a traceback.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from . import github_reads as gh
from .managed import MAX_PATCHES, prove_patch

SECTIONS = ('files', 'comments', 'inline_comments', 'reviews', 'threads', 'checks', 'statuses', 'annotations', 'readiness', 'history')
LISTS = {'files': ('pulls/{n}/files', 'gh api repos/{repo}/pulls/{number}/files'),
         'comments': ('issues/{n}/comments', 'gh api repos/{repo}/issues/{number}/comments'),
         'inline_comments': ('pulls/{n}/comments', 'gh api repos/{repo}/pulls/{number}/comments'),
         'reviews': ('pulls/{n}/reviews', 'gh api repos/{repo}/pulls/{number}/reviews'),
         'history': ('pulls/{n}/commits', 'gh api repos/{repo}/pulls/{number}/commits')}


OTHER_HOSTS = ('gitlab.com', 'bitbucket.org', 'dev.azure.com', 'ssh.dev.azure.com')   # never GitHub, so gh isn't asked about them


def _identity(repo: str, host: str | None) -> dict:
    host = host or 'github.com'
    other = host in OTHER_HOSTS or host.endswith('.visualstudio.com')
    provider = 'github' if host == 'github.com' or (not other and gh.logged_in(host)) else None   # an Enterprise host: only with a gh login for it
    return {'repo': repo, 'provider': provider, 'provider_host': host, 'repository_url': f'https://{host}/{repo}', 'source': 'github', 'host_verified': False}


def _section(items, read, reason, error=None) -> dict:
    tried = [{'via': 'codebase', 'read': 'qodo read codebase (repository discovery and change context)', 'ok': False, 'error': reason}]
    if error is not None:   # items: what a read that failed part-way returned (kept, never counted complete)
        return {'items': items, 'complete': False, 'status': 'bounded' if items else 'unavailable', 'error': error,
                **({'source': 'github'} if items else {}), 'attempts': tried + [{'via': 'github', 'read': read, 'ok': False, 'error': error}]}
    return {'items': items, 'complete': True, 'status': 'observed', 'source': 'github',
            'attempts': tried + [{'via': 'github', 'read': read, 'ok': True}]}


def change(client, repo: str, number: int, host: str | None, reason: str, identity: dict | None = None) -> dict:
    """The PR entry from GitHub, or one whose sections are all unavailable with their reasons. `identity`: the
    repository Qodo identified (its provider and host are then known); else the ref's host, github.com when none."""
    if identity:
        identity = {**identity, 'provider': 'github' if str(identity.get('provider') or '').lower() == 'github' else identity.get('provider'),
                    'source': 'github', 'host_verified': True}
    else:
        if not host:
            reason += ' (no host given, so GitHub was read at github.com)'
        identity = _identity(repo, host)
    state = getattr(getattr(client, 'budget', None), 'github', None)
    if state is None:
        state = {}
        if getattr(client, 'budget', None) is not None:
            client.budget.github = state
    try:
        pr = gh.pull(identity, number, state)
    except Exception as e:   # noqa: BLE001 - GitHub failed too: record why, never stop collection
        return _unavailable(client, identity, number, reason, str(e))
    base = (pr.get('base') or {}).get('repo') or {}
    identity['repo'] = base.get('full_name') or repo
    identity['repository_url'] = base.get('html_url') or identity['repository_url']
    context = {'revision': None, 'head_sha': (pr.get('head') or {}).get('sha'), 'base_sha': (pr.get('base') or {}).get('sha'), 'source': 'github',
               'change': {'title': pr.get('title'), 'body': pr.get('body') or '', 'url': pr.get('html_url'), 'author': (pr.get('user') or {}).get('login'),
                          'source_branch': (pr.get('head') or {}).get('ref'), 'target_branch': (pr.get('base') or {}).get('ref'),
                          'labels': [l.get('name') for l in pr.get('labels') or [] if isinstance(l, dict)], 'additions': pr.get('additions', 0),
                          'deletions': pr.get('deletions', 0), 'changed_files': pr.get('changed_files') or 0, 'created_at': pr.get('created_at'),
                          'target_repository': {'provider': 'github', 'native_id': str(base['id']) if base.get('id') else None}}}
    chain_pr = {'number': number, 'head_sha': context['head_sha']}
    evidence = {}
    for kind, (path, read) in LISTS.items():
        try:
            evidence[kind] = _section(gh.listed(identity, path.format(n=number), state), read, reason)
        except Exception as e:   # noqa: BLE001
            evidence[kind] = _section([], read, reason, str(e))
    for kind, read in (('checks', 'gh api repos/{repo}/commits/{head_sha}/check-runs'), ('statuses', 'gh api repos/{repo}/commits/{head_sha}/status')):
        try:
            evidence[kind] = _section(getattr(gh, kind)(identity, chain_pr, state), read, reason)
        except Exception as e:   # noqa: BLE001
            evidence[kind] = _section([], read, reason, str(e))
    try:
        if evidence['checks']['complete'] is not True:
            raise gh.GitHubReadError("Check runs weren't read in full, so their annotations can't be either")
        evidence['annotations'] = _section(gh.annotations(identity, chain_pr, state, evidence['checks']['items']), 'gh api repos/{repo}/check-runs/{id}/annotations', reason)
    except Exception as e:   # noqa: BLE001
        evidence['annotations'] = _section(getattr(e, 'items', []), 'gh api repos/{repo}/check-runs/{id}/annotations', reason, str(e))
    evidence['readiness'] = _section([{'state': str(pr.get('state') or '').upper(), 'native_state': pr.get('mergeable_state'), 'draft': pr.get('draft')}],
                                     'gh api repos/{repo}/pulls/{number}', reason)
    evidence['threads'] = _section([], 'GitHub review threads (GraphQL)', reason, 'Review threads are read only through Qodo')
    gh.mark_patches(evidence['files']['items'])
    cache = {}

    def patch_of(f, path):
        return _patch(identity, chain_pr, state, f, path, reason, cache)
    caps = {'source': 'github', 'review_reads': {}, 'note': reason}
    return client.assemble(identity, number, caps, context, evidence, patch_of)


def _patch(identity, pr, state, f, path, reason, cache) -> dict:
    """The file's patch from the files list, proved by its line counts; else from GitHub's full diff."""
    tried = [{'via': 'codebase', 'read': 'qodo read codebase read-review-data kind=patch', 'ok': False, 'error': reason}]
    for read, text in (('gh api repos/{repo}/pulls/{number}/files (patch)', lambda: f.get('patch')),
                       ('gh api repos/{repo}/pulls/{number} (diff)', lambda: _diff(identity, pr, state, cache).get(path))):
        try:
            body = text()
            if not isinstance(body, str) or not body:
                raise LookupError(f'no patch text for {path}')
            size = len(body.encode('utf-8'))
            proved = prove_patch({'items': [{'path': path, 'patch': body, 'offset_bytes': 0, 'total_available_bytes': size, 'available_text_complete': True}],
                                  'pages': [], 'complete': None, 'status': 'observed', 'next_cursor': None}, f)
            if proved.get('complete') is not True:
                raise LookupError("its +/- lines don't match the file list's additions and deletions")
        except Exception as e:   # noqa: BLE001
            tried.append({'via': 'github', 'read': read, 'ok': False, 'error': str(e)})
            continue
        return {**proved, 'source': 'github', 'attempts': tried + [{'via': 'github', 'read': read, 'ok': True}]}
    return {'items': [{'path': path, 'patch': f.get('patch') or ''}] if f.get('patch') else [], 'complete': False,
            'status': 'unavailable', 'error': tried[-1]['error'], 'attempts': tried}


def _diff(identity, pr, state, cache):
    if 'diff' not in cache:
        cache['diff'] = gh.diff(identity, pr, state)
    return cache['diff']


def _unavailable(client, identity, number, reason, error) -> dict:
    """A change neither Qodo nor GitHub could read: every section unavailable, each with both reasons."""
    evidence = {k: _section([], 'gh api repos/{repo}/pulls/{number}', reason, error) for k in SECTIONS}
    host = identity['provider_host']
    context = {'revision': None, 'head_sha': None, 'base_sha': None, 'source': None,
               'change': {'title': f"{identity['repo']}#{number} (couldn't be read)", 'url': f"https://{host}/{identity['repo']}/pull/{number}"
                          if urlsplit(f'https://{host}').hostname else None}}
    pr = client.assemble({**identity, 'provider': identity['provider'] or 'unknown'}, number, {'source': None, 'review_reads': {}, 'note': reason},
                         context, evidence, lambda f, path: {'items': [], 'complete': None, 'status': 'unavailable'})
    return {**pr, 'collection_error': f'Qodo: {reason}; GitHub: {error}'}
