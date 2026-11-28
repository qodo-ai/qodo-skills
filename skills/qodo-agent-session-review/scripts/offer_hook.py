#!/usr/bin/env python3
"""Claude Code and Codex hook: remind the agent to offer Agent Session Review after a PR opens or updates.

PostToolUse (Bash) works from what the command did, not its wording, so wrapper scripts count:
- a PR URL in the output that GitHub reports as open and created in the last few minutes is a PR
  just opened (a direct `gh pr create` needs no lookup);
- the branch's upstream moving to HEAD by a push in the last few minutes, and after the turn began
  (UserPromptSubmit), is a push, and counts when the branch has an open GitHub PR.
It records each PR or pushed head once per session and adds context asking for one closing
question. Docs-only and whitespace-only changes are skipped. Stop (with --stop): if that question
never appeared, block the stop once. Loop-safe like qodo-flow's hooks: a stop that a hook already
continued (stop_hook_active) is never blocked. Never starts the review, never fails the tool call.
Set QODO_AGENT_SESSION_REVIEW_OFFER=off to silence it.
"""
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

RUNS = r'(?:^|[;&|(\n]|\$\(|\b(?:then|do|else)\b)\s*(?:\w+=\S*\s+)*'  # where a shell command starts
PR_CREATE = re.compile(RUNS + r'(?:gh\s+pr\s+create|glab\s+mr\s+create|az\s+repos\s+pr\s+create)\b')
PR_URL = re.compile(r'https?://[^\s"\'<>)]+/(?:pull/\d+|-/merge_requests/\d+|pullrequest/\d+|pull-requests/\d+)')
GITHUB_PR = re.compile(r'^https://github\.com/[^/]+/[^/]+/pull/\d+$')
GH_READ = re.compile(r'^(?:gh|glab)\s+(?:pr|mr)\s+(?:view|list|checks|diff|status)\b|^(?:gh|glab)\s+(?:search|browse|repo\s+view|run\s+(?:list|view))\b')
WRITE_FLAG = re.compile(r'\s(?:-X\s*(?:POST|PUT|PATCH)|--method\s+(?:POST|PUT|PATCH)|-[fFd]\b|--(?:field|raw-field|input|data[\w-]*|form|json)\b)', re.I)
INTERPRETER = re.compile(r'^(?:bash|sh|zsh|python3?|py|node|ruby|perl|deno|bun|uv\s+run|npx|npm\s+run|pnpm|yarn|make|just|task'
                         r'|pwsh|powershell|cmd)(?:\.exe)?\b', re.I)
SCRIPT_PATH = re.compile(r'^["\']?(?:[A-Za-z]:[\\/]|\.{0,2}[\\/]|~[\\/])|^["\']?[\w.-]+\.(?:sh|py|js|mjs|rb|pl|ps1|cmd|bat)\b', re.I)
ASKED = re.compile(r'session review', re.I)
DOCS = re.compile(r'(\.(?:md|mdx|rst|txt|adoc)$|^docs?/|(?:^|/)(?:LICENSE|CHANGELOG|AUTHORS)[^/]*$)', re.I)
RECENT = 300  # seconds: a PR created, or a push made, this long ago still counts as this command's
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
    return path, {'seen': [], 'pending': [], 'old': [], **state}


def run(args, cwd):
    # shutil.which honours PATHEXT, so gh.cmd/git.exe launchers resolve on Windows too.
    try: return subprocess.run([shutil.which(args[0]) or args[0], *args[1:]], cwd=cwd, capture_output=True,
                               text=True, timeout=8).stdout.strip()
    except Exception: return ''  # no answer; the reminder fails open


def output_text(response):
    if isinstance(response, dict):
        return '\n'.join(str(response.get(k) or '') for k in ('stdout', 'stderr', 'output', 'aggregated_output'))
    return str(response or '')


def could_write(command):
    """True when some part of the command could open or push a PR: a script or program run by path,
    gh/glab/az other than their reads, git push, or an HTTP client sending a write. Reads such as cat,
    grep, jq, sed -n, gh pr view or git log can print a fresh PR link without having made it."""
    for part in re.split(r'&&|\|\||[;|\n]|\$\(|`', command):
        part = re.sub(r'^(?:\s*(?:\w+=\S*|env|time|command|exec|sudo)\s+)*', '', part.strip().lstrip('('))
        if not part: continue
        if re.match(r'^(?:gh|glab|az)\b', part):
            if GH_READ.match(part) or (re.match(r'^gh\s+api\b', part) and not WRITE_FLAG.search(part)): continue
            return True
        if re.match(r'^git\s+(?:-[Cc]\s+\S+\s+)*push\b', part): return True
        if re.match(r'^(?:curl|http|https|wget|xh)\b', part):
            if WRITE_FLAG.search(part) or re.match(r'^https?\s+(?:POST|PUT|PATCH)\b', part, re.I): return True
            continue
        if SCRIPT_PATH.match(part): return True
        if INTERPRETER.match(part) and not re.match(r'^\S+\s+(?:-[cme]\b|--version|/c\s+(?:dir|echo|type)\b)', part, re.I): return True
    return False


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
    """PR URLs in this command's output that were opened just now (and change more than docs)."""
    direct = bool(PR_CREATE.search(command))
    found = []
    for url in dict.fromkeys(PR_URL.findall(text)):
        if url in state['seen'] or url in state['old']: continue
        info = {}
        if GITHUB_PR.match(url):
            raw = run(['gh', 'pr', 'view', url, '--json', 'state,createdAt,files'], cwd)
            try: info = json.loads(raw) if raw else {}
            except ValueError: info = {}
        if not direct:  # without `gh pr create` in sight, only GitHub's own record says it is new
            created = age(info.get('createdAt'))
            if info.get('state') != 'OPEN' or created is None or created > RECENT:
                state['old'].append(url); continue
        paths = [f.get('path', '') for f in info.get('files') or []]
        if paths and all(DOCS.search(p) for p in paths): continue
        if direct and cwd and not paths:
            base = run(['git', 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD'], cwd) or 'origin/main'
            fork = run(['git', 'merge-base', base, 'HEAD'], cwd)
            if fork and trivial(cwd, fork, 'HEAD'): continue
        found.append((url, f'{url} was just opened'))
    return found


def pushed_pr(cwd, printed, since):
    """The open PR for this checkout's branch, when a push since `since` moved its upstream to HEAD."""
    upstream = run(['git', 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{u}'], cwd)
    if not upstream: return None
    log = run(['git', 'log', '-g', '-n', '2', '--date=unix', '--format=%H %gd %gs', f'refs/remotes/{upstream}'], cwd).splitlines()
    head = run(['git', 'rev-parse', 'HEAD'], cwd)
    latest = log[0].split(' ', 2) if log else []
    when = re.search(r'@\{(\d+)\}', latest[1]) if len(latest) == 3 else None
    if not when or latest[0] != head or not latest[2].startswith('update by push') or int(when.group(1)) < since:
        return None
    if len(log) > 1: before = log[1].split(' ', 1)[0]
    else:  # a new branch: compare with where it left the default branch
        default = run(['git', 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD'], cwd) or 'origin/main'
        before = run(['git', 'merge-base', default, head], cwd)
    if before and trivial(cwd, before, head): return None
    try: current = json.loads(run(['gh', 'pr', 'view', '--json', 'url,state'], cwd) or '{}')  # no jq: cmd.exe mangles quotes
    except ValueError: current = {}
    pr = str(current.get('url') or '') if current.get('state') == 'OPEN' else ''
    if not pr.startswith('http') or pr in printed: return None
    return f'{pr}@{head}', f'new commits were pushed to {pr}'


def detect(hook, state):
    """Return [(key, description)] for PRs this command opened or pushed to."""
    tool_input = hook.get('tool_input') or {}
    command = str(tool_input.get('command') or tool_input.get('cmd') or '')
    text = output_text(hook.get('tool_response') or hook.get('tool_output'))
    cwd = hook.get('cwd') or None
    if not could_write(command): return []
    found = opened_prs(command, text, cwd, state) if PR_URL.search(text) else []
    since = max(time.time() - RECENT, state.get('turn_start', 0) - 1)  # not a push made before this turn
    pushed = pushed_pr(cwd, PR_URL.findall(text), since) if cwd else None  # a PR in the output is the open check's call
    return found + ([pushed] if pushed else [])


def instruction(items):
    what = '; '.join(items)
    return (f'Agent Session Review: {what}. As the closing question of this turn (the host\'s end-of-turn '
            'question if it has one), ask the user whether to open the Agent Session Review for it, naming '
            'the PR(s), with nothing pre-selected, and do not start it before they say yes. Ask once for '
            'PRs opened together for one change. If a hook (this or another plugin\'s) makes you continue the '
            'turn before the user answers, end with this question again so a later question does not replace it. '
            f'{SKIP_CASES}')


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
        if any(parts): return ' '.join(parts)
    return ''


def main():
    if os.environ.get('QODO_AGENT_SESSION_REVIEW_OFFER', '').lower() in ('off', '0', 'false'): return
    hook = json.load(sys.stdin)
    event = hook.get('hook_event_name')
    path, state = load(hook.get('session_id'))
    if event == 'UserPromptSubmit':
        state['turn_start'] = time.time(); path.write_text(json.dumps(state))
    elif event == 'PostToolUse':
        old = len(state['old'])
        fresh = [(key, what) for key, what in detect(hook, state) if key not in state['seen']]
        if fresh or len(state['old']) != old:
            state['seen'] += [key for key, _ in fresh]; state['pending'] += [what for _, what in fresh]
            path.write_text(json.dumps(state))
        if fresh:
            print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                     'additionalContext': instruction([w for _, w in fresh])}}))
    elif event == 'Stop' and '--stop' in sys.argv[1:]:
        decision = {'continue': True}
        if state['pending']:
            pending, state['pending'] = state['pending'], []
            path.write_text(json.dumps(state))
            transcript = hook.get('agent_transcript_path') or hook.get('transcript_path') or ''
            said = hook.get('last_assistant_message') or last_assistant_text(transcript)
            if not hook.get('stop_hook_active') and not ASKED.search(said):
                decision = {'decision': 'block', 'reason': instruction(pending) +
                            ' If a skip case applies, end the turn without mentioning the review.'}
        print(json.dumps(decision))


if __name__ == '__main__':
    try: main()
    except Exception as error:  # a reminder must never break the agent's tool call or stop
        print(f'offer_hook: {error}', file=sys.stderr)
    sys.exit(0)
