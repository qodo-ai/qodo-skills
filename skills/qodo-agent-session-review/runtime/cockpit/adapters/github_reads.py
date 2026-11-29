"""The last step of a field's read chain: GitHub directly, with the user's own `gh` credentials.

Used only after Qodo's managed `codebase` reads failed for that field, and only for GitHub repositories. Every
failure is a reason string the page shows; nothing here raises to the caller.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time

TOKEN_ENV = ('GH_TOKEN', 'GITHUB_TOKEN', 'GH_ENTERPRISE_TOKEN', 'GITHUB_ENTERPRISE_TOKEN')
MIN_REMAINING = 100   # GitHub core calls to keep in reserve; below this the step reports the limit instead of reading
TIMEOUT = 60


class GitHubReadError(RuntimeError):
    pass


class PartialRead(GitHubReadError):
    """A read that failed part-way: `items` holds what the earlier requests returned."""
    def __init__(self, message: str, items: list):
        super().__init__(message)
        self.items = items


def _host_args(identity: dict) -> list[str]:
    return ['--hostname', identity.get('provider_host') or 'github.com']   # always: without it gh follows GH_HOST to another server


def _run(identity: dict, args: list[str]) -> str:
    if not shutil.which('gh'):
        raise GitHubReadError('gh is not installed, so GitHub could not be read directly')
    try:
        env = None
        if identity.get('host_verified') is False and (identity.get('provider_host') or 'github.com') != 'github.com':
            # a host only the PR link named: gh may send only a login stored for that exact host, never a token from the environment
            env = {k: v for k, v in os.environ.items() if k not in TOKEN_ENV}
        p = subprocess.run(['gh', 'api', *_host_args(identity), *args], capture_output=True, text=True, timeout=TIMEOUT, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise GitHubReadError(f'gh api {args[0]}: {type(e).__name__}') from e
    if p.returncode:
        err = (p.stderr or p.stdout or '').strip().splitlines()
        text = err[-1] if err else f'exit {p.returncode}'
        if 'rate limit' in text.lower():
            text = 'GitHub API rate limit exceeded for your gh credentials'
        raise GitHubReadError(f'gh api {args[0]}: {text}')
    return p.stdout


def logged_in(host: str) -> bool:
    """gh holds a login stored for exactly this host (a GitHub Enterprise server the user signed in to). Tokens from
    the environment don't count: they would make any host look like GitHub."""
    if not shutil.which('gh'):
        return False
    try:
        env = {k: v for k, v in os.environ.items() if k not in TOKEN_ENV}
        return subprocess.run(['gh', 'auth', 'status', '--hostname', host], capture_output=True, text=True, timeout=TIMEOUT, env=env).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _json(identity: dict, args: list[str]):
    out, dec, pos, pages = _run(identity, args).strip(), json.JSONDecoder(), 0, []
    while pos < len(out):   # --paginate prints one JSON document per page
        val, pos = dec.raw_decode(out, pos)
        pages.append(val)
        while pos < len(out) and out[pos].isspace():
            pos += 1
    if len(pages) > 1 and all(isinstance(p, list) for p in pages):
        return [x for p in pages for x in p]
    return pages[0] if pages else None


def usable(identity: dict, state: dict) -> None:
    """Raise with the reason when the GitHub step can't run: another provider, or the rate limit nearly spent.
    `state` is per operation, so the limit is checked once (GitHub doesn't count the rate_limit call)."""
    if str(identity.get('provider') or '').lower() != 'github':
        raise GitHubReadError(f"No GitHub fallback for a {identity.get('provider') or 'non-GitHub'} repository")
    if 'core' not in state:
        try:
            state['core'] = (_json(identity, ['rate_limit']) or {}).get('resources', {}).get('core') or {}
        except GitHubReadError as e:
            state['core'] = {'error': str(e)}
    if state['core'].get('error'):
        raise GitHubReadError(state['core']['error'])
    _reserve(state)


def _reserve(state: dict) -> None:
    """Raise when the cached balance has dropped below the reserve (no new call: it counts what this operation spent)."""
    core = state.get('core') or {}
    if isinstance(core.get('remaining'), int) and core['remaining'] < MIN_REMAINING:
        reset = time.strftime('%H:%M', time.localtime(core.get('reset') or 0))
        raise GitHubReadError(f"GitHub API rate limit nearly spent: {core['remaining']} of {core.get('limit')} calls left until {reset}")


def _spend(state: dict, n: int = 1) -> None:
    core = state.get('core') or {}
    if isinstance(core.get('remaining'), int):
        core['remaining'] -= n


def statuses(identity: dict, pr: dict, state: dict) -> list[dict]:
    """The latest commit status per context at the PR's head (the combined status)."""
    sha = pr.get('head_sha')
    if not sha:
        raise GitHubReadError('No head commit to read commit statuses for')
    usable(identity, state)
    _spend(state)
    rows = _json(identity, [f"repos/{identity['repo']}/commits/{sha}/status?per_page=100", '--paginate', '--jq', '.statuses']) or []   # every page of contexts
    if not isinstance(rows, list):
        raise GitHubReadError('gh api commits/status: expected the statuses list')
    return [{'context': s.get('context'), 'state': s.get('state'), 'target_url': s.get('target_url'),
             'description': s.get('description'), 'updated_at': s.get('updated_at')} for s in rows]


def checks(identity: dict, pr: dict, state: dict) -> list[dict]:
    sha = pr.get('head_sha')
    if not sha:
        raise GitHubReadError('No head commit to read check runs for')
    usable(identity, state)
    _spend(state, 2)
    runs = _json(identity, [f"repos/{identity['repo']}/commits/{sha}/check-runs?per_page=100", '--paginate', '--jq', '[.check_runs[]]']) or []
    return [{'id': str(r.get('id')), 'name': r.get('name'), 'state': r.get('status'), 'conclusion': r.get('conclusion'),
             'html_url': r.get('html_url'), 'app': (r.get('app') or {}).get('slug'),
             'output': {'annotations_count': (r.get('output') or {}).get('annotations_count')}} for r in runs]


def annotations(identity: dict, pr: dict, state: dict, check_rows: list[dict]) -> list[dict]:
    """Every annotated check run's annotations; a request that fails part-way raises PartialRead with the rows read so far."""
    usable(identity, state)
    out, todo = [], [c for c in check_rows if (c.get('output') or {}).get('annotations_count') != 0 and c.get('id')]
    for n, c in enumerate(todo):
        try:
            _reserve(state)   # rechecked per run: a long list can cross the reserve part-way
            _spend(state)
            rows = _json(identity, [f"repos/{identity['repo']}/check-runs/{c['id']}/annotations", '--paginate']) or []
        except GitHubReadError as e:
            raise PartialRead(f"{e} (annotations read for {n} of {len(todo)} check runs)", out) from e
        out += [{'check': c.get('name'), 'app': c.get('app'), 'url': c.get('html_url'), 'path': a.get('path'),
                 'line': a.get('start_line'), 'end_line': a.get('end_line'), 'level': a.get('annotation_level'),
                 'title': a.get('title') or '', 'message': a.get('message') or ''} for a in rows]
    return out


def _diff_path(line: str) -> str | None:
    """The path on a `--- a/x` / `+++ b/x` line; git quotes a path with special characters ("b/x\\ty"). None for /dev/null."""
    v = line[4:].rstrip('\n').split('\t', 1)[0]   # git ends a path with a space with a TAB; a quoted path's tab is escaped
    if v.startswith('"') and v.endswith('"') and len(v) > 1:
        v = v[1:-1].encode('latin-1', 'backslashreplace').decode('unicode_escape').encode('latin-1').decode('utf-8', 'replace')
    if v == '/dev/null':
        return None
    return v[2:] if v[:2] in ('a/', 'b/') else v


def diff(identity: dict, pr: dict, state: dict) -> dict[str, str]:
    """The PR's full unified diff, split per new path: GitHub's diff media type isn't cut per file like `patch` is.
    Paths come from each file's ---/+++ lines (a deleted file keeps its old path), never from the `diff --git` header."""
    usable(identity, state)
    _spend(state)
    text = _run(identity, ['-H', 'Accept: application/vnd.github.v3.diff', f"repos/{identity['repo']}/pulls/{pr['number']}"])
    out, old, path, lines, hunk = {}, None, None, [], False

    def flush():
        while lines and lines[-1] == '':
            lines.pop()
        if path and lines:
            out[path] = '\n'.join(lines) + '\n'
    for line in text.split('\n'):
        if line.startswith('diff --git '):
            flush()
            old, path, lines, hunk = None, None, [], False
        elif not hunk and line.startswith('--- '):
            old = _diff_path(line)
        elif not hunk and line.startswith('+++ '):
            path = _diff_path(line) or old
        elif line.startswith('@@'):
            hunk = True
            lines.append(line)
        elif hunk:
            lines.append(line)
    flush()
    return out

def pull(identity: dict, number, state: dict) -> dict:
    usable(identity, state)
    _spend(state)
    out = _json(identity, [f"repos/{identity['repo']}/pulls/{number}"])
    if not isinstance(out, dict) or not out.get('number'):
        raise GitHubReadError(f"GitHub returned no pull request {identity['repo']}#{number}")
    return out


def listed(identity: dict, path: str, state: dict) -> list:
    """Every page of one GitHub list endpoint."""
    usable(identity, state)
    _spend(state)
    out = _json(identity, [f"repos/{identity['repo']}/{path}{'&' if '?' in path else '?'}per_page=100", '--paginate'])
    if not isinstance(out, list):
        raise GitHubReadError(f'gh api {path}: expected a list')
    return out


def mark_patches(files: list) -> list:
    """GitHub leaves `patch` out of a large file's entry, so only a file with no changed lines has no patch to read."""
    for f in files:
        if isinstance(f, dict):
            f['patch_available'] = bool(f.get('patch') or f.get('additions') or f.get('deletions'))
    return files


def repository_id(identity: dict, state: dict) -> str:
    """GitHub's immutable numeric id for the repository (what Qodo's saved risk is keyed by, never owner/repo)."""
    usable(identity, state)
    _spend(state)
    out = _json(identity, [f"repos/{identity['repo']}"])
    if not isinstance(out, dict) or not out.get('id'):
        raise GitHubReadError(f"GitHub returned no id for {identity['repo']}")
    return str(out['id'])
