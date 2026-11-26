#!/usr/bin/env python3
"""Claude Code and Codex hook: remind the agent to offer Agent Session Review after a PR opens or updates.

PostToolUse (Bash): when a command opened a PR, or pushed commits to a branch with an open
GitHub PR, record it and add context asking for one closing question. Stop (with --stop):
if that question never appeared, block the stop once so the agent asks it. Loop-safe like
qodo-flow's hooks: each PR or pushed head is handled once per session, and a stop that a hook
already continued (stop_hook_active) is never blocked. Never starts the review, never fails the
tool call. Set QODO_AGENT_SESSION_REVIEW_OFFER=off to silence it.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

RUNS = r'(?:^|[;&|(\n]|\$\(|\b(?:then|do|else)\b)\s*(?:\w+=\S*\s+)*'  # where a shell command starts
PR_CREATE = re.compile(RUNS + r'(?:gh\s+pr\s+create|glab\s+mr\s+create|az\s+repos\s+pr\s+create)\b')
PR_URL = re.compile(r'https?://[^\s"\'<>)]+/(?:pull/\d+|-/merge_requests/\d+|pullrequest/\d+|pull-requests/\d+)')
PUSH = re.compile(RUNS + r'git\s+(?:-C\s+\S+\s+)?push\b')
PUSH_SKIP = re.compile(r'--dry-run|--delete|\s-d\s|--tags\b|--mirror')
PUSH_FAILED = re.compile(r'\[rejected\]|error: failed to push|Everything up-to-date|fatal:', re.I)
ASKED = re.compile(r'session review', re.I)
RANGE = re.compile(r'\b([0-9a-f]{7,40})\.\.\.?([0-9a-f]{7,40})\b')
DOCS = re.compile(r'(\.(?:md|mdx|rst|txt|adoc)$|^docs?/|(?:^|/)(?:LICENSE|CHANGELOG|AUTHORS)[^/]*$)', re.I)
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
    try: return path, json.loads(path.read_text())
    except (OSError, ValueError): return path, {'seen': [], 'pending': []}


def run(args, cwd):
    try: return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=8).stdout.strip()
    except (OSError, subprocess.SubprocessError): return ''


def output_text(response):
    if isinstance(response, dict):
        return '\n'.join(str(response.get(k) or '') for k in ('stdout', 'stderr', 'output', 'aggregated_output'))
    return str(response or '')


def trivial(cwd, base, head):
    """True when base..head only touches docs or only changes whitespace."""
    names = run(['git', 'diff', '--name-only', base, head], cwd).splitlines()
    if names and all(DOCS.search(name) for name in names): return True
    try: return subprocess.run(['git', 'diff', '-w', '--ignore-blank-lines', '--quiet', base, head], cwd=cwd,
                               capture_output=True, timeout=8).returncode == 0 and bool(names)
    except (OSError, subprocess.SubprocessError): return False


def detect(hook):
    """Return (key, description) for a PR this command opened or pushed to, else None."""
    tool_input = hook.get('tool_input') or {}
    command = str(tool_input.get('command') or tool_input.get('cmd') or '')
    text = output_text(hook.get('tool_response') or hook.get('tool_output'))
    cwd = hook.get('cwd') or None
    if PR_CREATE.search(command):
        urls = PR_URL.findall(text)
        if not cwd: return (urls[-1], f'{urls[-1]} was just opened') if urls else None
        base = run(['git', 'symbolic-ref', '--short', 'refs/remotes/origin/HEAD'], cwd) or 'origin/main'
        fork = run(['git', 'merge-base', base, 'HEAD'], cwd)
        if not urls or (fork and trivial(cwd, fork, 'HEAD')): return None
        return urls[-1], f'{urls[-1]} was just opened'
    if not cwd or not PUSH.search(command) or PUSH_SKIP.search(command) or PUSH_FAILED.search(text):
        return None
    pr = run(['gh', 'pr', 'view', '--json', 'url,state', '-q', 'select(.state == "OPEN") | .url'], cwd)
    head = run(['git', 'rev-parse', 'HEAD'], cwd)
    pushed = RANGE.search(text)
    if pushed and trivial(cwd, pushed.group(1), pushed.group(2)): return None
    return (f'{pr}@{head}', f'new commits were pushed to {pr}') if pr.startswith('http') else None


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
    if event == 'PostToolUse':
        found = detect(hook)
        if not found or found[0] in state['seen']: return
        state['seen'].append(found[0]); state['pending'].append(found[1])
        path.write_text(json.dumps(state))
        print(json.dumps({'hookSpecificOutput': {'hookEventName': 'PostToolUse',
                                                 'additionalContext': instruction([found[1]])}}))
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
