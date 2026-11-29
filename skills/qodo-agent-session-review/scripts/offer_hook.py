#!/usr/bin/env python3
"""Claude Code and Codex hook: remind the agent to offer Agent Session Review after a PR opens or updates.

PostToolUse (Bash) works from what the command did, not its wording, so wrapper scripts count:
- a PR URL in the output that GitHub reports as open and created in the last few minutes is a PR
  just opened (after `gh pr create` on a host without that record, the URL alone counts);
- after a push or a script, the upstream of each checkout it ran in moving to HEAD by a push in
  the last few minutes, and after the turn began (UserPromptSubmit), counts when the branch has
  an open GitHub PR.
Each PR or pushed head is recorded once per session, and the hook adds context asking for one
closing question. Docs-only and whitespace-only changes are skipped. Stop (with --stop): if neither
the closing message nor a question tool this turn asks, block the stop, at most once per PR per
session, which keeps it loop-safe; once asked, the offer is checked again at each stop of the turn. It never starts the review and never fails the tool call.
Set QODO_AGENT_SESSION_REVIEW_OFFER=off to silence it.
"""
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

GIT_DIR = r'-[Cc]\s+(?:"([^"]*)"|\'([^\']*)\'|(\S+))'  # git -C <dir>, quoted when it has spaces
PR_URL = re.compile(r'https?://[^\s"\'<>)]+/(?:pull/\d+|-/merge_requests/\d+|pullrequest/\d+|pull-requests/\d+)')
GITHUB_PR = re.compile(r'^https://github\.com/[^/]+/[^/]+/pull/\d+$')
GH_READ = re.compile(r'^(?:gh|glab)\s+(?:pr|mr)\s+(?:view|list|checks|diff|status)\b|^(?:gh|glab)\s+(?:search|browse|repo\s+view|run\s+(?:list|view))\b')
WRITE_FLAG = re.compile(r'\s(?:-X\s*(?:POST|PUT|PATCH)|--method\s+(?:POST|PUT|PATCH)|-[fFd]\b|--(?:field|raw-field|input|data[\w-]*|form|json)\b)', re.I)
INTERPRETER = re.compile(r'^(?:python3?|py|node|ruby|perl|deno|bun|uv\s+run|npx|npm\s+run|pnpm|yarn|make|just|task)(?:\.exe)?\b', re.I)
SHELL = re.compile(r'^(?:bash|sh|zsh|cmd|pwsh|powershell)(?:\.exe)?\b(.*)$', re.I | re.S)
# An interpreter run that only reports: a version or help flag, or a module that formats, tests or installs.
INFO_RUN = re.compile(r'^\S+\s+(?:--version|-V|--help|-h)\s*$|^\S+\s+-m\s+(?:json\.tool|pytest|unittest|pip|venv|py_compile|compileall)\b')
SCRIPT_PATH = re.compile(r'^["\']?(?:[A-Za-z]:[\\/]|\.{0,2}[\\/]|~[\\/])|^["\']?[\w.-]+\.(?:sh|py|js|mjs|rb|pl|ps1|cmd|bat)\b', re.I)
OFFER = re.compile(r'\?|\b(?:do you want|would you like|if you(?:\'d like| want)|shall I|should I|let me know if|whether to open)\b', re.I)
API_CREATE = re.compile(r'\bgh\s+api\b.*(?:/pulls\b|createPullRequest)', re.S)
NEGATED = re.compile(r"\b(?:didn't|did not|won't|will not|haven't|have not|not offer\w*|no need|skip(?:ped|ping)?)\b", re.I)
DOCS = re.compile(r'(\.(?:md|mdx|rst|adoc)$|^docs?/|(?:^|/)(?:LICENSE|CHANGELOG|AUTHORS|NOTICE)[^/]*$)', re.I)
RECENT = 300  # seconds: a PR created, or a push made, this long ago still counts as this command's
LOOKUPS, BUDGET = 3, 10.0  # at most this many PR lookups per command, within this many seconds (hook timeout is 15)
SKIP_CASES = ('Skip the question if the change is only docs, comments, formatting or a version bump, '
              'if the user already declined it for this change or said not to ask again for this task, '
              'or if they already asked you to open it; then say nothing about the review.')


def state_dir():
    home = os.environ.get('QODO_AGENT_SESSION_REVIEW_HOME') or os.path.expanduser('~/.qodo/agent-session-review')
    path = Path(home, 'offer-hook')
    path.mkdir(parents=True, exist_ok=True)
    cutoff = time.time() - 7 * 86400
    for old in path.glob('*.json'):
        if old.stat().st_mtime < cutoff: old.unlink(missing_ok=True)
    return path


def load(session):
    path = state_dir() / f"{re.sub(r'[^A-Za-z0-9_-]', '_', session or 'unknown')}.json"
    try: state = json.loads(path.read_text())
    except (OSError, ValueError): state = {}
    state = {'seen': [], 'pending': [], 'old': [], 'blocked': [], **state}
    state['pending'] = [p if isinstance(p, dict) else {'pr': p, 'what': p} for p in state['pending']]
    return path, state


def run(args, cwd, timeout=8):
    # shutil.which honours PATHEXT, so gh.cmd/git.exe launchers resolve on Windows too.
    try: return subprocess.run([shutil.which(args[0]) or args[0], *args[1:]], cwd=cwd, capture_output=True,
                               text=True, timeout=max(timeout, 0.5)).stdout.strip()
    except Exception: return ''  # no answer; the reminder fails open


def output_text(response):
    if isinstance(response, dict):
        return '\n'.join(str(response.get(k) or '') for k in ('stdout', 'stderr', 'output', 'aggregated_output'))
    return str(response or '')


def parts_of(command):
    for part in re.split(r'&&|\|\||[;|\n]|\$\(|`', command):
        part = re.sub(r'^(?:\s*(?:\w+=\S*|env|time|command|exec|sudo)\s+)*', '', part.strip().lstrip('('))
        if part: yield part


def kinds(command):
    """What the command could do to a PR: 'create' (a PR create command), 'push' (git push), 'script' (a script or program that may push
    or open one), 'write' (gh/glab/az other than reads, or an HTTP write). Reads such as cat, grep, jq,
    sed -n, gh pr view, git log, cmd /c type or powershell Get-Content add nothing."""
    found = set()
    for part in parts_of(command):
        shell = SHELL.match(part)
        if shell:  # an inline command runs through the same rules; a script file is a script
            rest = shell.group(1).strip()
            if re.search(r'(?:^|\s)-File\b', rest, re.I): found.add('script'); continue
            inline = re.match(r'^(?:-\w+\s+)*(?:-c|/c|/k|-command)\s+(.*)$', rest, re.I | re.S)
            inner = inline.group(1) if inline else rest if re.match(r'^(?:pwsh|powershell)', part, re.I) else ''
            if inner: found |= kinds(inner.strip().strip('"\''))
            elif rest and not rest.startswith('-'): found.add('script')
            continue
        if re.match(r'^(?:gh|glab|az)\b', part):
            if re.match(r'^(?:gh\s+pr|glab\s+mr|az\s+repos\s+pr)\s+create\b', part) or API_CREATE.match(part): found.add('create')
            if not (GH_READ.match(part) or (re.match(r'^gh\s+api\b', part) and not WRITE_FLAG.search(part))): found.add('write')
        elif re.match(rf'^git\s+(?:{GIT_DIR}\s+)*push\b', part): found.add('push')
        elif re.match(r'^(?:curl|http|https|wget|xh)\b', part):
            if WRITE_FLAG.search(part) or re.match(r'^https?\s+(?:POST|PUT|PATCH)\b', part, re.I): found.add('write')
        elif SCRIPT_PATH.match(part) or (INTERPRETER.match(part) and not INFO_RUN.match(part)):
            found.add('script')
    return found


def could_write(command):
    return bool(kinds(command))


def push_dirs(command, cwd):
    """Checkouts this command may have pushed from: cwd, after any `cd`, and `git -C <dir>` targets."""
    here, dirs = cwd, []
    for part in parts_of(command):
        moved = re.match(r'^cd\s+(["\']?)(.+?)\1\s*$', part)
        if moved: here = os.path.join(here or '', os.path.expanduser(moved.group(2))); continue
        target = re.match(rf'^git\s+{GIT_DIR}\s', part)
        folder = next((g for g in target.groups() if g is not None), None) if target else None
        dirs.append(os.path.join(here or '', os.path.expanduser(folder)) if folder else here)
    return [d for d in dict.fromkeys(dirs or [cwd]) if d]


def default_base(cwd):
    """The remote's default branch: origin/HEAD, else the first of origin/main, master, trunk, develop that exists."""
    found = run(['git', 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD'], cwd)
    for name in ([found] if found else []) + [f'origin/{b}' for b in ('main', 'master', 'trunk', 'develop')]:
        if run(['git', 'rev-parse', '--verify', '-q', f'{name}^{{commit}}'], cwd): return name
    return ''  # unknown: the change can't be judged docs-only, so the reminder stays


def trivial(cwd, base, head):
    """True when base..head only touches docs or only changes whitespace."""
    names = run(['git', 'diff', '--name-only', base, head], cwd).splitlines()
    if names and all(DOCS.search(name) for name in names): return True
    try: return subprocess.run([shutil.which('git') or 'git', 'diff', '-w', '--ignore-blank-lines', '--quiet', base, head], cwd=cwd,
                               capture_output=True, timeout=8).returncode == 0 and bool(names)
    except Exception: return False


def age(stamp):
    try: return time.time() - datetime.fromisoformat(stamp.replace('Z', '+00:00')).timestamp()
    except (AttributeError, ValueError): return None


def opened_prs(command, text, cwd, state):
    """PR URLs in this command's output that were opened just now, and the URLs judged new at all."""
    direct = 'create' in kinds(command)  # also inside cmd /c, bash -c and other inline shells
    urls = [u for u in dict.fromkeys(PR_URL.findall(text)) if u not in state['seen'] and u not in state['old']]
    state['old'] += urls[:-LOOKUPS]  # a long list is a listing, not a creation; look up only the last few
    deadline, found, new = time.time() + BUDGET, [], set()
    for url in urls[-LOOKUPS:]:
        info = {}
        if GITHUB_PR.match(url) and time.time() < deadline:
            raw = run(['gh', 'pr', 'view', url, '--json', 'state,createdAt,files'], cwd, min(4, deadline - time.time()))
            try: info = json.loads(raw) if raw else {}
            except ValueError: info = {}
        if info.get('state') or info.get('createdAt'):  # GitHub's record decides, even after `gh pr create`
            created = age(info.get('createdAt'))
            if info.get('state') != 'OPEN' or created is None or created > RECENT:
                state['old'].append(url); continue
        elif not direct:  # no record and no `gh pr create` in sight: nothing says it is new
            state['old'].append(url); continue
        new.add(url)
        paths = [f.get('path', '') for f in info.get('files') or []]
        if paths and all(DOCS.search(p) for p in paths): continue
        if direct and cwd and not paths:
            base = default_base(cwd)
            fork = run(['git', 'merge-base', base, 'HEAD'], cwd) if base else ''
            if fork and trivial(cwd, fork, 'HEAD'): continue
        found.append((url, url, f'{url} was just opened'))
    return found, new


def tracking_refs(cwd):
    """Remote-tracking refs a push of this branch moves: its upstream, then <remote>/<branch> (`git push origin HEAD`)."""
    refs = [run(['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'], cwd)]
    branch = run(['git', 'symbolic-ref', '--short', '-q', 'HEAD'], cwd)
    if branch: refs += [f'{remote}/{branch}' for remote in run(['git', 'remote'], cwd).splitlines()]
    return [ref for ref in dict.fromkeys(refs) if ref]


def pushed_pr(cwd, opened, since):
    """The open PR for this checkout's branch, when a push since `since` moved a remote-tracking ref to HEAD."""
    head = run(['git', 'rev-parse', 'HEAD'], cwd)
    for ref in tracking_refs(cwd) if head else []:
        log = run(['git', 'log', '-g', '-n', '2', '--date=unix', '--format=%H %gd %gs', f'refs/remotes/{ref}'], cwd).splitlines()
        latest = log[0].split(' ', 2) if log else []
        when = re.search(r'@\{(\d+)\}', latest[1]) if len(latest) == 3 else None
        if when and latest[0] == head and latest[2].startswith('update by push') and int(when.group(1)) >= since: break
    else:
        return None
    if len(log) > 1: before = log[1].split(' ', 1)[0]
    else:  # a new branch: compare with where it left the default branch
        default = default_base(cwd)
        before = run(['git', 'merge-base', default, head], cwd) if default else ''
    if before and trivial(cwd, before, head): return None
    try: current = json.loads(run(['gh', 'pr', 'view', '--json', 'url,state'], cwd) or '{}')  # no jq: cmd.exe mangles quotes
    except ValueError: current = {}
    pr = str(current.get('url') or '') if current.get('state') == 'OPEN' else ''
    if not pr.startswith('http') or pr in opened: return None
    return f'{pr}@{head}', pr, f'new commits were pushed to {pr}'


def detect(hook, state):
    """Return [(key, pr, description)] for PRs this command opened or pushed to."""
    tool_input = hook.get('tool_input') or {}
    command = str(tool_input.get('command') or tool_input.get('cmd') or '')
    text = output_text(hook.get('tool_response') or hook.get('tool_output'))
    cwd = hook.get('cwd') or None
    did = kinds(command)
    if not did: return []
    # A printed link is a new PR only after a create command or a script that may wrap one; a comment,
    # review or push that prints a fresh PR's link didn't open it.
    could_open = bool(did & {'create', 'script'})
    found, new = opened_prs(command, text, cwd, state) if could_open and PR_URL.search(text) else ([], set())
    if cwd and did & {'push', 'script'}:  # only a push, or a script that may push, can move a branch
        since = max(time.time() - RECENT, state.get('turn_start', 0) - 1)  # not a push made before this turn
        for folder in push_dirs(command, cwd):
            pushed = pushed_pr(folder, new, since) if os.path.isdir(folder) else None
            if pushed: found.append(pushed)
    return found


def instruction(items):
    what = '; '.join(items)
    return (f'Agent Session Review: {what}. As the closing question of this turn (the host\'s end-of-turn '
            'question if it has one), ask the user whether to open the Agent Session Review for it, naming '
            'the PR(s), with nothing pre-selected, and do not start it before they say yes. Ask once for '
            'PRs opened together for one change. If a hook (this or another plugin\'s) makes you continue the '
            'turn before the user answers, end with this question again so a later question does not replace it. '
            f'{SKIP_CASES}')


def asked(said):
    """True when the closing text asks or offers the review, not when it only mentions it."""
    return any(re.search(r'session review', s, re.I) and OFFER.search(s) and not NEGATED.search(s)
               for s in re.split(r'(?<=[.?!])\s+|\n', said))


def last_assistant_text(transcript):
    try: lines = Path(transcript).read_text(encoding='utf-8', errors='replace').splitlines()[-200:]
    except OSError: return ''
    for line in reversed(lines):
        try: entry = json.loads(line)
        except ValueError: continue
        message = entry.get('message') or {}
        if entry.get('type') != 'assistant' or not isinstance(message.get('content'), list): continue
        parts = [b.get('text', '') if b.get('type') == 'text' else json.dumps(b.get('input', {}))
                 for b in message['content'] if b.get('type') in ('text', 'tool_use')]
        if any(parts): return '\n'.join(parts)
    return ''


def asked_with_tool(transcript, since):
    """True when this turn asked about the session review through a question tool (AskUserQuestion or an
    end-of-turn question box), even when the user already answered and the closing text has no question."""
    try: lines = Path(transcript).read_text(encoding='utf-8', errors='replace').splitlines()[-400:]
    except OSError: return False
    for line in reversed(lines):
        try: entry = json.loads(line)
        except ValueError: continue
        ago = age(entry.get('timestamp'))
        if since and ago is not None and time.time() - ago < since - 1: return False  # before this turn
        content = (entry.get('message') or {}).get('content')
        if not since and entry.get('type') == 'user' and not entry.get('isMeta') and (
                isinstance(content, str) or any(isinstance(b, dict) and b.get('type') == 'text' for b in content or [])):
            return False  # without a recorded turn start, the user's prompt starts the turn
        for block in content if entry.get('type') == 'assistant' and isinstance(content, list) else []:
            name = str(block.get('name') or '') if isinstance(block, dict) else ''
            if block.get('type') == 'tool_use' and (name == 'AskUserQuestion' or name.endswith('wrap_up')) \
                    and re.search(r'session review', json.dumps((block.get('input') or {}).get('ask', block.get('input'))), re.I):
                return True
    return False


def main():
    if os.environ.get('QODO_AGENT_SESSION_REVIEW_OFFER', '').lower() in ('off', '0', 'false'): return
    hook = json.load(sys.stdin)
    event = hook.get('hook_event_name')
    path, state = load(hook.get('session_id'))
    if event == 'UserPromptSubmit':
        state.update(turn_start=time.time(), pending=[]); path.write_text(json.dumps(state))
    elif event == 'PostToolUse':
        old = len(state['old'])
        fresh = [(key, pr, what) for key, pr, what in detect(hook, state) if key not in state['seen']]
        if fresh or len(state['old']) != old:
            state['seen'] += [key for key, _, _ in fresh]
            state['pending'] += [{'pr': pr, 'what': what} for _, pr, what in fresh]
            path.write_text(json.dumps(state))
        if fresh:
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                     'additionalContext': instruction([w for _, _, w in fresh])}}))
    elif event == 'Stop' and '--stop' in sys.argv[1:]:
        # Loop-safe: each PR blocks at most one stop per session, even when another hook continued the
        # turn (stop_hook_active) and its question may have replaced this one; later pushes, for example
        # fix-ups after "not now", rely on the PostToolUse reminder alone.
        decision = {'continue': True}
        if state['pending']:
            transcript = hook.get('agent_transcript_path') or hook.get('transcript_path') or ''
            said = hook.get('last_assistant_message') or last_assistant_text(transcript)
            if asked(said) or asked_with_tool(transcript, state.get('turn_start')):
                due = []  # stays pending: if another hook continues the turn, its closing is checked again
            else:
                due = [p for p in state['pending'] if p['pr'] not in state['blocked']]
                state['pending'] = []
                state['blocked'] += list(dict.fromkeys(p['pr'] for p in due))
                path.write_text(json.dumps(state))
            if due:
                decision = {'decision': 'block', 'reason': instruction([p['what'] for p in due]) +
                            ' If a skip case applies, end the turn without mentioning the review.'}
        print(json.dumps(decision))


if __name__ == '__main__':
    try: main()
    except Exception as error:  # a reminder must never break the agent's tool call or stop
        print(f'offer_hook: {error}', file=sys.stderr)
    sys.exit(0)
