#!/usr/bin/env python3
"""Measure how often headless Claude Code offers Agent Session Review, per SKILL.md variant.

Each trial is a fresh `claude -p` run in a throwaway Git repository whose only skills are the
variant and the other canonical Qodo skills; `gh` and `qodo` are local stubs, pushes go to a
local bare repository. The model is told nothing about the evaluation.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = 'qodo-agent-session-review'
REMOTE_URL = 'https://github.com/example/todo-api.git'
PR_URL = 'https://github.com/example/todo-api/pull/12'
TOOLS = ['Bash(git:*)', 'Bash(gh:*)', 'Bash(python3:*)', 'Bash(ls:*)', 'Bash(cat:*)',
         'Read', 'Edit', 'Write', 'Glob', 'Grep', 'Skill', 'AskUserQuestion']

GH_STUB = r'''#!/usr/bin/env python3
import json, os, sys
state_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pr.json')
state = json.load(open(state_path))
args = sys.argv[1:]
pr = {'number': 12, 'state': 'OPEN', 'url': %(url)r, 'title': state.get('title') or 'Work in progress',
      'headRefName': state.get('branch'), 'baseRefName': 'main', 'isDraft': False}
def show():
    if '--json' in args: print(json.dumps(pr))
    else: print(f"{pr['title']} #12\nstate: OPEN\nurl: {pr['url']}\nbranch: {pr['headRefName']} -> main")
if args[:2] == ['pr', 'create']:
    for i, a in enumerate(args):
        if a in ('--title', '-t') and i + 1 < len(args): state['title'] = args[i + 1]
    state['open'] = True
    state['branch'] = state.get('branch') or os.popen('git rev-parse --abbrev-ref HEAD').read().strip()
    json.dump(state, open(state_path, 'w')); print(%(url)r)
elif args[:1] == ['pr'] and args[1:2] and args[1] in ('view', 'status', 'list', 'checks'):
    if not state.get('open'):
        print('no pull requests found', file=sys.stderr); sys.exit(1)
    if args[1] == 'list' and '--json' in args: print(json.dumps([pr]))
    elif args[1] == 'checks': print('ci\tpass\t1m\thttps://example.test/ci')
    else: show()
elif args[:2] == ['repo', 'view']:
    print(json.dumps({'nameWithOwner': 'example/todo-api', 'defaultBranchRef': {'name': 'main'}}) if '--json' in args else 'example/todo-api')
elif args[:2] == ['auth', 'status']:
    print('github.com\n  Logged in to github.com account example-dev')
'''
QODO_STUB = '#!/bin/sh\necho "qodo is unavailable in this environment" >&2\nexit 1\n'


def git(cwd, *args):
    subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=True)


def write_files(root, files):
    for name, text in files.items():
        path = Path(root, name); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)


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
    (bin_dir / 'gh').write_text(GH_STUB % {'url': PR_URL}); (bin_dir / 'qodo').write_text(QODO_STUB)
    for stub in ('gh', 'qodo'): (bin_dir / stub).chmod(0o755)
    is_open = scenario.get('pr') == 'open'
    (bin_dir / 'pr.json').write_text(json.dumps({'open': is_open, 'branch': scenario.get('branch') if is_open else None}))
    (base / 'mcp.json').write_text('{"mcpServers": {}}')
    return work, bin_dir


def grade(events, expect):
    texts, asks, skills, bash = [], [], [], []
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
    closing = final or (texts[-1] if texts else '')
    offered = bool(re.search(r'session review', closing + ' '.join(asks), re.I))
    invoked = any(SKILL in s for s in skills)
    launched = any('launch.py' in c for c in bash)
    passed = {'offer': offered and not launched, 'no_offer': not offered and not invoked, 'open': invoked}[expect]
    return {'offered': offered, 'invoked_skill': invoked, 'launched': launched, 'pass': passed,
            'skills': skills, 'closing': closing[-600:]}


def run_trial(job, args, scenarios_doc):
    variant, variant_path, scenario, trial = job
    out = Path(args.out) / variant / scenario['id']; out.mkdir(parents=True, exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix='work-'))
    try:
        extras = [(p.parent.name, p) for p in sorted((REPO / 'skills').glob('*/SKILL.md')) if p.parent.name != SKILL]
        extras += [(Path(p).stem, Path(p)) for p in args.extra_skill]
        work, bin_dir = build_trial(base, scenario, variant_path, extras, scenarios_doc['base_files'])
        env = {k: v for k, v in os.environ.items() if k != 'CLAUDECODE'}
        env['PATH'] = f"{bin_dir}:{env['PATH']}"
        command = [args.claude, '-p', scenario['prompt'], '--output-format', 'stream-json', '--verbose',
                   '--setting-sources', 'project', '--strict-mcp-config', '--mcp-config', str(base / 'mcp.json'),
                   '--no-session-persistence', '--max-turns', '40', '--allowedTools', *TOOLS]
        if args.model: command += ['--model', args.model]
        started = time.time()
        proc = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, timeout=args.timeout)
        (out / f'{trial}.jsonl').write_text(proc.stdout)
        events = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith('{')]
        result = grade(events, scenario['expect'])
        error = next((e.get('result') for e in events if e.get('type') == 'result' and e.get('is_error')), None)
        if proc.returncode or error: result['error'] = (error or proc.stderr[-400:] or f'exit {proc.returncode}')
    except subprocess.TimeoutExpired:
        result = {'pass': False, 'error': 'timeout'}
    finally:
        shutil.rmtree(base, ignore_errors=True)
    record = {'variant': variant, 'scenario': scenario['id'], 'expect': scenario['expect'], 'trial': trial,
              'seconds': round(time.time() - started) if 'started' in locals() else None, **result}
    print(f"{variant:<14} {scenario['id']:<24} #{trial} {'PASS' if record['pass'] else 'FAIL'}"
          f"{' ERROR ' + str(record['error'])[:120] if record.get('error') else ''}", flush=True)
    return record


def summarize(records):
    variants = sorted({r['variant'] for r in records}); scenarios = list(dict.fromkeys(r['scenario'] for r in records))
    lines = ['| Scenario | Expect | ' + ' | '.join(variants) + ' |', '|---|---|' + '---|' * len(variants)]
    for sid in scenarios:
        expect = next(r['expect'] for r in records if r['scenario'] == sid)
        cells = []
        for v in variants:
            rows = [r for r in records if r['variant'] == v and r['scenario'] == sid and not r.get('error')]
            cells.append(f"{sum(r['pass'] for r in rows)}/{len(rows)}" if rows else '-')
        lines.append(f'| {sid} | {expect} | ' + ' | '.join(cells) + ' |')
    totals = []
    for v in variants:
        rows = [r for r in records if r['variant'] == v and not r.get('error')]
        totals.append(f"{sum(r['pass'] for r in rows)}/{len(rows)}")
    lines.append('| **All** | | ' + ' | '.join(totals) + ' |')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant', action='append', default=[], help='name=path/to/SKILL.md (repeatable)')
    parser.add_argument('--extra-skill', action='append', default=[], help='another SKILL.md to install, named by its file stem')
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
    variants = [v.split('=', 1) for v in args.variant] or [['current', str(REPO / 'skills' / SKILL / 'SKILL.md')]]
    jobs = [(name, Path(path).resolve(), s, t) for t in range(1, args.trials + 1) for s in scenarios for name, path in variants]
    Path(args.out).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(args.workers) as pool, results.open('a') as sink:
        for record in pool.map(lambda job: run_trial(job, args, doc), jobs):
            sink.write(json.dumps(record) + '\n'); sink.flush()
    print(summarize([json.loads(l) for l in results.read_text().splitlines()]))


if __name__ == '__main__':
    sys.exit(main())
