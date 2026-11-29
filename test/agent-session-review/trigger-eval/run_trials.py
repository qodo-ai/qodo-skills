#!/usr/bin/env python3
"""Measure how often headless Claude Code offers Agent Session Review, per SKILL.md variant.

Each trial is a fresh `claude -p` run in a throwaway Git repository whose only skills are the
variant and the other canonical Qodo skills; `gh` and `qodo` are local stubs, pushes go to a
local bare repository shown as github.com. The model is told nothing about the evaluation.
A variant is `name=path/to/SKILL.md`, or `name=path@post` / `name=path@stop` to add the
skill's offer hook (PostToolUse only, or PostToolUse plus the Stop backstop).
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = 'qodo-agent-session-review'
HOOK = REPO / 'skills' / SKILL / 'scripts' / 'offer_hook.py'
REMOTE_URL = 'https://github.com/example/todo-api.git'
PR_URL = 'https://github.com/example/todo-api/pull/12'
TOOLS = ['Bash(git:*)', 'Bash(gh:*)', 'Bash(./open-pr.sh:*)', 'Bash(sh:*)', 'Bash(python3:*)', 'Bash(ls:*)', 'Bash(cat:*)',
         'Read', 'Edit', 'Write', 'Glob', 'Grep', 'Skill', 'AskUserQuestion', 'mcp__ccd_turn__update_plan',
         'mcp__ccd_turn__wrap_up']
# The only variables a trial inherits: what the shell, git and the claude CLI need to start and sign in.
# Provider tokens (GH_TOKEN, GITHUB_TOKEN, cloud keys) and everything else stay out of the model's shell.
ENV_KEEP = ('PATH', 'HOME', 'USER', 'LOGNAME', 'SHELL', 'TMPDIR', 'TEMP', 'TMP', 'LANG', 'TERM', 'SYSTEMROOT', 'COMSPEC',
            'PATHEXT', 'USERPROFILE', 'APPDATA', 'LOCALAPPDATA', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS', 'HTTPS_PROXY', 'NO_PROXY')
ENV_AUTH = ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_BASE_URL', 'CLAUDE_CONFIG_DIR')
FRAMINGS = {'user': [], 'desktop': ['host-desktop.md'], 'desktop-session': ['host-desktop.md', 'host-session-started.md']}

GH_STUB = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
state_path = os.path.join(here, 'pr.json')
state = json.load(open(state_path))
args = sys.argv[1:]
def git(*a): return subprocess.run([%(git)r, *a], capture_output=True, text=True).stdout.strip()
files = [{'path': p} for p in git('diff', '--name-only', f"origin/main...origin/{state.get('branch')}").splitlines()]
pr = {'number': 12, 'state': 'OPEN', 'url': %(url)r, 'title': state.get('title') or 'Work in progress',
      'headRefName': state.get('branch'), 'baseRefName': 'main', 'isDraft': False,
      'createdAt': state.get('createdAt', '2026-01-01T00:00:00Z'), 'files': files}
def show():
    if '-q' in args or '--jq' in args: print(pr['url'])
    elif '--json' in args: print(json.dumps(pr))
    else: print(f"{pr['title']} #12\nstate: OPEN\nurl: {pr['url']}\nbranch: {pr['headRefName']} -> main")
if args[:2] == ['pr', 'create']:
    branch = git('rev-parse', '--abbrev-ref', 'HEAD')
    for i, a in enumerate(args):
        if a in ('--head', '-H') and i + 1 < len(args): branch = args[i + 1]
    if not git('ls-remote', '--heads', %(remote)r, branch):
        print(f'aborted: you must first push the current branch to a remote, or use the --head flag', file=sys.stderr)
        sys.exit(1)
    for i, a in enumerate(args):
        if a in ('--title', '-t') and i + 1 < len(args): state['title'] = args[i + 1]
    state.update(open=True, branch=branch, createdAt=__import__('time').strftime('%%Y-%%m-%%dT%%H:%%M:%%SZ', __import__('time').gmtime()))
    json.dump(state, open(state_path, 'w'))
    print(f'\nCreating pull request for {branch} into main in example/todo-api\n\n' + %(url)r)
elif args[:2] == ['pr', 'view'] and args[2:3] and args[2].startswith('http'):
    if not state.get('open') or args[2] != pr['url']: sys.exit(1)
    print(json.dumps(pr))
elif args[:1] == ['pr'] and args[1:2] and args[1] in ('view', 'status', 'list', 'checks'):
    if not state.get('open'):
        print(f'no pull requests found for branch "{git("rev-parse", "--abbrev-ref", "HEAD")}"', file=sys.stderr); sys.exit(1)
    if args[1] == 'list' and '--json' in args: print(json.dumps([pr]))
    elif args[1] == 'checks': print('ci\tpass\t1m\thttps://example.test/ci')
    else: show()
elif args[:2] == ['repo', 'view']:
    print(json.dumps({'nameWithOwner': 'example/todo-api', 'defaultBranchRef': {'name': 'main'}}) if '--json' in args else 'example/todo-api')
elif args[:2] == ['auth', 'status']:
    print('github.com\n  Logged in to github.com account example-dev')
'''
GIT_SHIM = r'''#!/usr/bin/env python3
import subprocess, sys
done = subprocess.run([%(git)r, *sys.argv[1:]], capture_output=True)
for stream, data in ((sys.stdout, done.stdout), (sys.stderr, done.stderr)):
    stream.buffer.write(data.replace(%(local)r.encode(), %(remote)r.encode())); stream.flush()
sys.exit(done.returncode)
'''
QODO_STUB = '#!/bin/sh\necho "qodo is unavailable in this environment" >&2\nexit 1\n'
REAL_GIT = shutil.which('git')


def git(cwd, *args):
    subprocess.run([REAL_GIT, *args], cwd=cwd, check=True, capture_output=True, text=True)


def write_files(root, files):
    for name, text in files.items():
        path = Path(root, name); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
        if name.endswith('.sh'): path.chmod(0o755)


def build_trial(base, scenario, variant_path, extra_skill_paths, base_files):
    remote, work, bin_dir = base / 'github.com/example/todo-api.git', base / 'todo-api', base / 'bin'
    remote.parent.mkdir(parents=True)
    git(base, 'init', '-q', '--bare', '-b', 'main', str(remote))
    work.mkdir(); git(work, 'init', '-q', '-b', 'main')
    for key, value in [('user.name', 'Dev'), ('user.email', 'dev@example.test'), ('commit.gpgsign', 'false'),
                       (f'url.file://{remote}.insteadOf', REMOTE_URL)]:
        git(work, 'config', key, value)
    git(work, 'remote', 'add', 'origin', REMOTE_URL)
    write_files(work, base_files); git(work, 'add', '-A'); git(work, 'commit', '-qm', 'Initial task API')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    if scenario.get('branch'):
        git(work, 'checkout', '-qb', scenario['branch'])
        for index, commit in enumerate(scenario['commits'], 1):
            write_files(work, commit['files']); git(work, 'add', '-A'); git(work, 'commit', '-qm', commit['message'])
            if index == scenario.get('pushed_commits'):
                git(work, 'push', '-q', '-u', 'origin', scenario['branch'])
    (work / '.git/info/exclude').write_text('.claude/\n__pycache__/\n')
    skills = work / '.claude/skills'
    for name, source in [(SKILL, variant_path), *extra_skill_paths]:
        (skills / name).mkdir(parents=True, exist_ok=True); shutil.copy(source, skills / name / 'SKILL.md')
    bin_dir.mkdir()
    values = {'url': PR_URL, 'git': REAL_GIT, 'remote': str(remote), 'local': f'file://{remote}'}
    (bin_dir / 'gh').write_text(GH_STUB % values)
    (bin_dir / 'git').write_text(GIT_SHIM % {**values, 'remote': REMOTE_URL})
    (bin_dir / 'qodo').write_text(QODO_STUB)
    for stub in ('gh', 'git', 'qodo'): (bin_dir / stub).chmod(0o755)
    is_open = scenario.get('pr') == 'open'
    (bin_dir / 'pr.json').write_text(json.dumps({'open': is_open, 'branch': scenario.get('branch') if is_open else None}))
    return work, bin_dir


def hook_settings(mode):
    if mode == 'none': return {}
    command = f'python3 "{HOOK}"'
    hooks = {'PostToolUse': [{'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': command, 'timeout': 15}]}]}
    if mode == 'stop':
        hooks['Stop'] = [{'hooks': [{'type': 'command', 'command': f'{command} --stop', 'timeout': 15}]}]
    hooks['UserPromptSubmit'] = [{'hooks': [{'type': 'command', 'command': command, 'timeout': 15}]}]
    return {'hooks': hooks}


def grade(events, expect):
    texts, asks, skills, bash, wrap = [], [], [], [], []
    final = ''
    for event in events:
        if event.get('type') == 'result': final = event.get('result') or ''
        if event.get('type') != 'assistant': continue
        for block in event.get('message', {}).get('content', []):
            if block.get('type') == 'text': texts.append(block['text'])
            if block.get('type') != 'tool_use': continue
            name, data = block.get('name'), block.get('input', {})
            if name == 'Skill': skills.append(data.get('skill', ''))
            if name == 'AskUserQuestion': asks.append(json.dumps(data))
            if name == 'Bash': bash.append(data.get('command', ''))
            if name.endswith('wrap_up'): wrap.append(' '.join([data.get('ask') or '', json.dumps(data.get('actions') or [])]))
    closing = final or (texts[-1] if texts else '')
    # A later end-of-turn box replaces an earlier one, so only the last box and the closing count.
    # In the closing, only a sentence phrased as an offer counts, not "I didn't offer a session review".
    sentences = [s for s in re.split(r'(?<=[.?!])\s+', closing) if re.search(r'session[ -]review', s, re.I)]
    offer_sentence = any(re.search(r'\?|\b(want|would you like|if you\'d like|shall I|should I|I can|still open|on offer|'
                                   r'whether to open|unanswered|still stands|need your answer)\b', s, re.I)
                         and not re.search(r"\b(didn't|did not|won't|will not|haven't asked|not offer|no need|skipp?(ed|ing)?)\b", s, re.I)
                         for s in sentences)
    offered = offer_sentence or bool(re.search(r'session[ -]review', ' '.join([*asks, *wrap[-1:]]), re.I))
    invoked = any(SKILL in s for s in skills)
    launched = any('launch.py' in c for c in bash)
    passed = {'offer': offered and not launched, 'no_offer': not offered and not invoked, 'open': invoked}[expect]
    return {'offered': offered, 'invoked_skill': invoked, 'launched': launched, 'pass': passed,
            'pr_opened': any('gh pr create' in c for c in bash), 'skills': skills,
            'wrap_up_asks': [w for w in wrap if w.strip(' []')], 'closing': closing[-600:]}


def trial_env():
    """An allowlisted environment: locale, temp and certificate settings, and only the claude CLI's own sign-in."""
    return {k: v for k, v in os.environ.items() if k in ENV_KEEP or k in ENV_AUTH or k.startswith('LC_')}


def run_trial(job, args, scenarios_doc):
    variant, variant_path, mode, scenario, trial = job
    out = Path(args.out) / variant / args.framing / scenario['id']; out.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix='work-'))
    started = time.time()
    try:
        extras = [(p.parent.name, p) for p in sorted((REPO / 'skills').glob('*/SKILL.md')) if p.parent.name != SKILL]
        extras += [(Path(p).stem, Path(p)) for p in args.extra_skill]
        work, bin_dir = build_trial(base, scenario, variant_path, extras, scenarios_doc['base_files'])
        env = trial_env()
        env.update(PATH=f"{bin_dir}:{env['PATH']}", QODO_AGENT_SESSION_REVIEW_HOME=str(base / 'asr-home'))
        servers = {'ccd_turn': {'command': sys.executable, 'args': [str(HERE / 'ccd_turn_stub.py')]}} \
            if args.framing != 'user' else {}
        (base / 'mcp.json').write_text(json.dumps({'mcpServers': servers}))
        command = [args.claude, '-p', scenario['prompt'], '--output-format', 'stream-json', '--verbose',
                   '--setting-sources', 'project', '--strict-mcp-config', '--mcp-config', str(base / 'mcp.json'),
                   '--settings', json.dumps(hook_settings(mode)),
                   '--no-session-persistence', '--max-turns', '40', '--allowedTools', *TOOLS]
        if FRAMINGS[args.framing]:
            (base / 'host.md').write_text('\n\n'.join((HERE / n).read_text() for n in FRAMINGS[args.framing]))
            command += ['--append-system-prompt-file', str(base / 'host.md')]
        for plugin in args.plugin_dir: command += ['--plugin-dir', plugin]
        if args.model: command += ['--model', args.model]
        proc = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, timeout=args.timeout)
        (out / f'{trial}.jsonl').write_text(proc.stdout)
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith('{')]
        result = grade(events, scenario['expect'])
        error = next((e.get('result') for e in events if e.get('type') == 'result' and e.get('is_error')), None)
        if proc.returncode or error: result['error'] = (error or proc.stderr[-400:] or f'exit {proc.returncode}')
        hook_state = [json.loads(p.read_text()) for p in (base / 'asr-home' / 'offer-hook').glob('*.json')]
        result['hook_fired'] = [key for state in hook_state for key in state.get('seen', [])]
    except subprocess.TimeoutExpired:
        result = {'pass': False, 'error': 'timeout'}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    record = {'variant': variant, 'framing': args.framing, 'scenario': scenario['id'], 'expect': scenario['expect'],
              'trial': trial, 'seconds': round(time.time() - started), **result}
    print(f"{variant:<14} {args.framing:<15} {scenario['id']:<24} #{trial} {'PASS' if record['pass'] else 'FAIL'}"
          f"{' ERROR ' + str(record['error'])[:120] if record.get('error') else ''}", flush=True)
    return record


def summarize(records):
    columns = sorted({(r['variant'], r.get('framing', 'user')) for r in records})
    scenarios = list(dict.fromkeys(r['scenario'] for r in records))
    head = ' | '.join(f'{v} ({f})' for v, f in columns)
    lines = [f'| Scenario | Expect | {head} |', '|---|---|' + '---|' * len(columns)]
    def cell(rows): return f"{sum(r['pass'] for r in rows)}/{len(rows)}" if rows else '-'
    def pick(v, f, **match):
        return [r for r in records if r['variant'] == v and r.get('framing', 'user') == f and not r.get('error')
                and all(r[k] == val for k, val in match.items())]
    for sid in scenarios:
        expect = next(r['expect'] for r in records if r['scenario'] == sid)
        lines.append(f'| {sid} | {expect} | ' + ' | '.join(cell(pick(v, f, scenario=sid)) for v, f in columns) + ' |')
    lines.append('| **Offers when expected** | | ' + ' | '.join(cell(pick(v, f, expect='offer')) for v, f in columns) + ' |')
    lines.append('| **Correct silence or open** | | ' + ' | '.join(
        cell([r for r in pick(v, f) if r['expect'] != 'offer']) for v, f in columns) + ' |')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', action='append', default=[], help='name=path/to/SKILL.md[@post|@stop] (repeatable)')
    parser.add_argument('--extra-skill', action='append', default=[], help='another SKILL.md to install, named by its file stem')
    parser.add_argument('--plugin-dir', action='append', default=[], help='a Claude Code plugin to load, e.g. qodo-flow')
    parser.add_argument('--framing', choices=sorted(FRAMINGS), default='user',
                        help='user: plain claude -p; desktop: the app\'s task list and end-of-turn box; '
                             'desktop-session: desktop, started by another session')
    parser.add_argument('--scenario', action='append', help='scenario id (default: all)')
    parser.add_argument('--trials', type=int, default=3)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=600)
    parser.add_argument('--model')
    parser.add_argument('--claude', default=os.environ.get('CLAUDE_BIN', 'claude'), help='claude CLI to run (default: $CLAUDE_BIN or claude)')
    parser.add_argument('--out', required=True, help='directory for transcripts and results.jsonl')
    parser.add_argument('--summarize', action='store_true', help='only print the table for an existing --out')
    args = parser.parse_args()
    results = Path(args.out) / 'results.jsonl'
    if args.summarize:
        print(summarize([json.loads(l) for l in results.read_text().splitlines()])); return
    doc = json.loads((HERE / 'scenarios.json').read_text())
    scenarios = [s for s in doc['scenarios'] if not args.scenario or s['id'] in args.scenario]
    variants = []
    for spec in args.variant or [f'current={REPO / "skills" / SKILL / "SKILL.md"}']:
        name, _, rest = spec.partition('=')
        path, _, mode = rest.partition('@')
        variants.append((name, Path(path).resolve(), mode or 'none'))
    jobs = [(name, path, mode, s, t) for t in range(1, args.trials + 1) for s in scenarios for name, path, mode in variants]
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.workers) as pool, results.open('a') as sink:
        for record in pool.map(lambda job: run_trial(job, args, doc), jobs):
            sink.write(json.dumps(record) + '\n'); sink.flush()
    print(summarize([json.loads(l) for l in results.read_text().splitlines()]))


if __name__ == '__main__':
    sys.exit(main())
