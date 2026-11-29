import json
import time
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import branch_scope as B
from cockpit import collect as c
from cockpit import managed_work as M
from cockpit.adapters import branch_findings, qodo_local


def _node(code, **kw):
    """Run a page script in node from a file: inline (node -e) it can pass Windows' command-line limit."""
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(code)
    try:
        return subprocess.run(['node', f.name], **kw)
    finally:
        os.unlink(f.name)


def git(cwd, *args):
    return subprocess.run(['git', '-C', str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def feature_repo(root):
    repo = Path(root) / 'repo'
    repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.email', 't@example.com'); git(repo, 'config', 'user.name', 'Tess')
    (repo / 'a.py').write_text('a\nb\nc\n'); (repo / 'gone.txt').write_text('old\n'); (repo / 'ren.txt').write_text('r\n')
    git(repo, 'add', '-A'); git(repo, 'commit', '-qm', 'base')
    git(repo, 'remote', 'add', 'origin', 'git@github.com:o/r.git')
    git(repo, 'update-ref', 'refs/remotes/origin/main', 'HEAD')
    git(repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
    git(repo, 'checkout', '-qb', 'feat/x')
    (repo / 'a.py').write_text('a\nB\nc\nd\n'); git(repo, 'rm', '-q', 'gone.txt'); git(repo, 'mv', 'ren.txt', 'renamed.txt')
    (repo / 'bin.dat').write_bytes(b'\x00\x01')
    git(repo, 'add', '-A'); git(repo, 'commit', '-qm', 'feat: change a (PLT-12)', '-m', 'Why it changed')
    (repo / 'a.py').write_text('a\nB\nc\nd\ndirty\n')
    return repo


class BranchScopeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = feature_repo(self.root)

    def test_when_a_feature_branch_is_collected_then_its_diff_commits_and_local_state_are_read(self):
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        self.assertEqual((e['key'], e['kind'], e['number'], e['base'], e['head']), ('o/r@feat/x', 'branch', None, 'main', 'feat/x'))
        files = {f['path']: f for f in e['files']}
        self.assertEqual(set(files), {'a.py', 'gone.txt', 'renamed.txt', 'bin.dat'})
        self.assertEqual((files['a.py']['additions'], files['a.py']['deletions']), (2, 1))
        self.assertEqual(files['renamed.txt']['previous'], 'ren.txt')
        self.assertTrue(files['bin.dat']['binary'])
        self.assertEqual(files['gone.txt']['hunks'][0]['lines'][0][0], '-')
        self.assertEqual({p: f['status'] for p, f in files.items()}, {'a.py': 'modified', 'gone.txt': 'removed', 'renamed.txt': 'modified', 'bin.dat': 'added'})
        self.assertEqual(e['commits'][0]['subject'], 'feat: change a (PLT-12)')
        self.assertIn('Why it changed', e['body'])
        self.assertEqual((e['local']['uncommitted'], e['local']['pushed'], e['url']), (1, False, None))   # never pushed: no web link
        (self.repo / 'node_modules').symlink_to(self.root)   # an agent's dependency link: untracked, not a change to the branch
        self.assertEqual({k: B.local_state(str(self.repo), 'feat/x', e['head_sha'], 'main')[k] for k in ('uncommitted', 'untracked')}, {'uncommitted': 1, 'untracked': 1})
        self.assertEqual(e['repository_url'], 'https://github.com/o/r')

    def test_when_the_branch_is_on_the_remote_then_it_links_there_and_an_upstream_of_main_does_not_count(self):
        git(self.repo, 'branch', '-q', '--set-upstream-to', 'origin/main', 'feat/x')
        self.assertEqual((B.collect({'checkout': str(self.repo)}, resolve=False)['url'], B.local_state(str(self.repo), 'feat/x', 'HEAD', 'main')['on_remote']), (None, False))
        git(self.repo, 'update-ref', 'refs/remotes/origin/feat/x', 'HEAD')
        git(self.repo, 'branch', '-q', '--set-upstream-to', 'origin/feat/x', 'feat/x')
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        self.assertEqual((e['url'], e['local']['on_remote'], e['local']['pushed']), ('https://github.com/o/r/tree/feat/x', True, True))
        self.assertEqual(e['read_evidence']['sections']['checks']['status'], 'not_applicable')
        from cockpit.product import patch_confirmed
        self.assertTrue(all(patch_confirmed(f) for f in e['files']))

    def test_when_a_filename_needs_quoting_then_its_hunks_are_kept(self):
        name = 'caf\u00e9 \u00e9.txt'   # git quotes non-ASCII names in diff headers; valid on Windows too
        (self.repo / name).write_text('one\ntwo\n')
        git(self.repo, 'add', '--', name); git(self.repo, 'commit', '-qm', 'add a quoted name')
        files = {f['path']: f for f in B.collect({'checkout': str(self.repo)}, resolve=False)['files']}
        self.assertEqual(files[name]['additions'], 2)
        self.assertTrue(files[name]['hunks'], 'the quoted file keeps its changed lines')
        self.assertTrue(files['a.py']['hunks'])

    def test_when_the_branch_has_no_work_of_its_own_then_it_is_refused(self):
        git(self.repo, 'checkout', '-q', '-f', 'main')
        with self.assertRaises(B.BranchError):
            B.collect({'checkout': str(self.repo)}, resolve=False)
        git(self.repo, 'checkout', '-q', '--detach', 'feat/x')
        with self.assertRaisesRegex(B.BranchError, 'detached'):
            B.collect({'checkout': str(self.repo)}, resolve=False)
        self.assertEqual(B.collect({'checkout': str(self.repo), 'branch': 'feat/x'}, resolve=False)['local']['checked_out'], False)

    def test_when_a_remote_url_is_read_then_any_provider_path_is_kept(self):
        self.assertEqual(B.remote_repo('git@github.com:o/r.git'), ('github.com', 'o/r'))
        self.assertEqual(B.remote_repo('https://gitlab.com/g/sub/r.git'), ('gitlab.com', 'g/sub/r'))
        self.assertEqual(B.remote_repo('git@ssh.dev.azure.com:v3/org/proj/r'), ('ssh.dev.azure.com', 'org/proj/r'))
        self.assertEqual(B.remote_repo('/srv/repo.git'), (None, None))

    def test_when_new_local_commits_land_then_live_state_says_how_many(self):
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        git(self.repo, 'commit', '-qam', 'more')
        now = B.live(e)
        self.assertEqual((now['moved'], now['new_commits'], now['local']['uncommitted']), (True, 1, 0))

    def test_when_a_local_review_ran_then_it_is_the_branch_findings(self):
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        with mock.patch.object(qodo_local, 'STORE', self.root / 'local-findings'):
            self.assertEqual((branch_findings(e, {}), e['qodo_source'], e['local_review']), ([], 'none', None))
            result = {'findings': [{'id': 'f1', 'title': 'Off by one', 'file_path': 'a.py', 'line': 2, 'side': 'right', 'action_level': 'high'}]}
            qodo_local.add(result, cwd=str(self.repo), commit=e['head_sha'])
            found = branch_findings(e, {})
        self.assertEqual((e['qodo_source'], e['local_review']['at_head']), ('local', True))
        self.assertEqual([(f['title'], f['source']) for f in found], [('Off by one', 'qodo-local')])

    def test_when_the_same_branch_is_asked_for_again_then_its_package_is_reused(self):
        sessions = self.root / 'sessions'
        d = sessions / '20261126-000000-abcd'
        d.mkdir(parents=True)
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        (d / 'review-data.json').write_text(json.dumps({'created': '2026-11-26T00:00:00Z', 'collection': {'requested_refs': [], 'requested_branches': [spec]},
                                                        'prs': [{'key': 'o/r@feat/x', 'kind': 'branch', 'repo': 'o/r', 'number': None, 'title': 'feat/x', 'spec': spec}]}))
        with mock.patch.object(c, 'SESSIONS', sessions), mock.patch.dict(os.environ, {'REVIEW_COCKPIT_PRODUCT': '1'}):
            self.assertEqual(c.existing_sessions([], None, [dict(spec)])[0], d)
            found, similar = c.existing_sessions(['o/r#9'], None, [dict(spec)])
        self.assertIsNone(found)
        self.assertEqual((similar[0]['held'], similar[0]['missing']), (['o/r@feat/x'], ['o/r#9']))
        with mock.patch.object(c, 'SESSIONS', sessions), mock.patch.dict(os.environ, {'REVIEW_COCKPIT_PRODUCT': '1'}):
            self.assertIsNone(c.existing_sessions([], None, [{**spec, 'base': 'develop'}])[0])   # another --base is another review, not a quiet refresh

    def test_when_a_pr_opens_for_the_branch_then_the_package_continues_as_that_pr_under_the_same_key(self):
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        old = {'collection': {'requested_branches': [spec]}, 'prs': [{**B.collect(spec, resolve=False), 'key': 'o/r@feat/x'}]}
        row = {'number': 7, 'head_branch': 'feat/x', 'html_url': 'https://github.com/o/r/pull/7'}
        with mock.patch.object(B, '_identity', return_value=None), mock.patch.object(B, 'open_pr', return_value=row):
            local, refs, keys, ids, _ = M._branches(old, [], [], False)
        self.assertEqual((local, refs, keys), ([], ['https://github.com/o/r/pull/7'], {'https://github.com/o/r/pull/7': 'o/r@feat/x'}))
        with mock.patch.object(B, '_identity', return_value=None), mock.patch.object(B, 'open_pr', return_value=None):
            local, refs, _, _, _ = M._branches(old, [], [], False)
        self.assertEqual(([p['key'] for p in local], refs), (['o/r@feat/x'], []))
        ident = {'repo': 'o/r', 'provider': 'github', 'provider_host': 'github.com'}
        old['prs'][0]['identity'] = ident
        with mock.patch.object(B, 'open_pr', return_value=row):
            self.assertEqual(M._branches(old, [], [], False)[3], {'https://github.com/o/r/pull/7': ident})   # the PR read keeps the saved identity
            self.assertEqual(M._branches(old, ['o/r#7'], [], False)[:2], ([], []))   # already in scope as o/r#7: not collected twice, the branch goes
            self.assertEqual(M._branches(old, ['https://github.com/o/r/pull/7'], [], False)[:2], ([], []))
            self.assertEqual(M._branches(old, ['o/r#7'], [], False)[2:4], ({'o/r#7': 'o/r@feat/x'}, {'o/r#7': ident}))   # asked for as o/r#7: it takes the branch's key and identity
            had = {**old, 'prs': old['prs'] + [{'key': 'o/r#7', 'repo': 'o/r', 'number': 7, 'url': 'https://github.com/o/r/pull/7'}]}
            self.assertEqual(M._branches(had, ['o/r#7'], [], False)[2], {})   # already in the package: it keeps its own key and notes

    def test_when_the_checkout_remote_moves_then_the_saved_identity_and_key_are_not_reused(self):
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        ident = {'repo': 'o/r', 'provider': 'github', 'provider_host': 'github.com'}
        old = {'collection': {'requested_branches': [spec]}, 'prs': [{**B.collect(spec, identity=ident, resolve=False), 'key': 'o/r@feat/x'}]}
        git(self.repo, 'remote', 'set-url', 'origin', 'git@github.com:o/other.git')
        with mock.patch.object(B, '_identity', return_value=None), mock.patch.object(B, 'open_pr', return_value=None):
            local, _, _, _, _ = M._branches(old, [], [], False)
        self.assertEqual((local[0]['key'], local[0]['repo'], local[0].get('identity')), ('o/other@feat/x', 'o/other', None))
        self.assertTrue(B._same_repo({'repo': 'org/proj/_git/r', 'provider_host': 'dev.azure.com'}, 'org/proj/r', 'dev.azure.com'))

    def test_when_a_saved_branch_is_gone_then_refresh_keeps_it_and_says_why(self):
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        old = {'collection': {'requested_branches': [spec]}, 'prs': [{**B.collect(spec, resolve=False), 'key': 'o/r@feat/x'}]}
        git(self.repo, 'checkout', '-qf', 'main'); git(self.repo, 'branch', '-qD', 'feat/x')
        with mock.patch.object(B, 'open_pr', return_value=None):
            local, refs, _, _, _ = M._branches(old, [], [], False)
        self.assertEqual((len(local), local[0]['key'], refs), (1, 'o/r@feat/x', []))
        self.assertIn("no local branch 'feat/x'", local[0]['collection_warning'])
        with self.assertRaises(B.BranchError):   # a branch asked for now, never collected: the user hears why
            M._branches({'prs': []}, [], [spec], True)


    def test_when_a_branch_is_shown_then_the_page_gets_its_branch_fields_and_parts(self):
        from cockpit import styles, view, walkthrough
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        self.assertRegex(walkthrough.file_id(e), r'^branch-o-r-feat-x-[0-9a-f]{8}$')   # repo and branch: two repos' feat/x never share a file
        self.assertNotEqual(walkthrough.file_id({'key': 'o/r@feature/a-b'}), walkthrough.file_id({'key': 'o/r@feature-a-b'}))   # the same once made safe
        self.assertEqual(walkthrough.file_id({'number': 12}), '12')
        shown = view._pr_view({**e, 'findings': [], 'attention': {}})
        self.assertEqual((shown['kind'], shown['local']['uncommitted'], shown['head']), ('branch', 1, 'feat/x'))
        js = (styles.STYLES_DIR / 'scope.js').read_text()
        for name in ('function brVerdict', 'function brTriage', 'function brPrompt', 'Copy remediation prompt'):
            self.assertIn(name, js)
        self.assertIn("('/*@SCOPE@*/', 'scope.js')", Path(styles.__file__).read_text())


    def test_when_branches_need_a_local_review_then_the_page_offers_a_prompt_to_copy(self):
        from cockpit import styles
        stub = """
const document = { addEventListener() {}, head: { insertAdjacentHTML() {} } }, location = {}, setTimeout = () => {}, fetch = () => { throw new Error('the page sends nothing'); };
const esc = (s) => String(s), pl = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`, isOpen = (f) => !f.status, shortPr = (k) => k, vrBlocks = () => true;
const VDICON = { ok: '', no: '' }, KIT = { served: false, openFindings: () => [] }, WDACT = {};
const P = { key: 'o/r@feat/x', kind: 'branch', repo: 'o/r', head: 'feat/x', base_sha: 'b'.repeat(40), findings: [], local: { uncommitted: 2, checkout: '/work/r' } };
const Q = { ...P, key: 'o/s@feat/x', repo: 'o/s', local: { checkout: '/work/s' }, local_review: { commit: 'c', failed: { code: 'repo_not_connected', message: 'Repository is not connected' } } };
const C = { session: '20261129-000000-abcd', prs: [P, Q] }, prs = () => C.prs;
"""
        js = (styles.STYLES_DIR / 'scope.js').read_text()
        def run(setup, expr):
            done = _node(setup + js + f'console.log(JSON.stringify({expr}));', capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            return json.loads(done.stdout)
        *body, head, prompt, slot = run(stub, '[brTriage(), brVerdict(C.prs), brHost(C.prs), brHost([{ ...P, url: "u" }]) && "LINKED", brHead(), brPrompt(), WDACT.local]')
        html = ' '.join(body)
        self.assertIn('Local</span>', head)   # the header's chip (Merge status, Package contents, Finding review)
        self.assertIn('No local review yet', html)
        self.assertIn('class="br-ill"', html)   # the empty state's illustration
        self.assertEqual(html.count('data-brcopy'), 2)   # one per widget: Finding review's empty state, and Merge status after a failed review
        self.assertIn('>Copy remediation prompt</button>', html)   # on an exported page too: nothing is sent anywhere
        self.assertEqual((slot['label'], slot['once']), ('Copy remediation prompt', False))   # the notification center's slot: the same prompt, copied again at will
        out2 = '"${TMPDIR:-/tmp}/asr-local-review-20261129-000000-abcd-2.json"'   # outside the checkout: an untracked result would be reviewed
        for need in ('work package 20261129-000000-abcd', "Branch `feat/x` in '/work/r'", "Branch `feat/x` in '/work/s'",
                     "git -C '/work/r' rev-parse --abbrev-ref HEAD", "git -C '/work/r' status --porcelain` prints nothing (no uncommitted or untracked files",
                     "(cd '/work/r' && qodo review --base " + 'b' * 40 + ' --json) > "${TMPDIR:-/tmp}/asr-local-review-20261129-000000-abcd-1.json"',
                     f"<session-review> local add {out2} --dir '/work/s' --commit \"$(git -C '/work/s' rev-parse HEAD)\"",
                     '<session-review> refresh --session 20261129-000000-abcd', 'Never switch branches'):
            self.assertIn(need, prompt)
        self.assertNotIn('--untracked-files=no', prompt)
        import shlex
        odd = '/w/a\'b"$(touch x)`id`'   # a real folder name with quotes, $( ) and backticks
        bad = run(stub.replace("checkout: '/work/r'", "checkout: " + json.dumps(odd)), 'brPrompt()')
        line = next(l for l in bad.splitlines() if 'rev-parse --abbrev-ref' in l)
        cmd = 'git -C ' + line.split('git -C ', 1)[1].split(' rev-parse --abbrev-ref HEAD', 1)[0] + ' rev-parse --abbrev-ref HEAD'
        self.assertEqual(shlex.split(cmd), ['git', '-C', odd, 'rev-parse', '--abbrev-ref', 'HEAD'])   # one shell word, run as text, never as commands
        self.assertNotIn('repo_not_connected', prompt)
        self.assertNotIn('data-actall', html)   # an exported page can't queue anything: Copy remediation prompt alone
        served = stub.replace('KIT = { served: false', 'KIT = { served: true')
        *body, slot = run(served, '[brTriage(), brVerdict(C.prs), WDACT.local.label]')
        page = ' '.join(body)
        self.assertEqual((page.count('data-actall'), page.count('data-brcopy'), slot), (2, 2, 'Run local reviews'))   # served: Run queues them, Copy remediation prompt beside it
        self.assertLess(page.index('data-actall'), page.index('data-brcopy'))   # Run first, as the primary button
        for state, chip, tip in (('open', 'Queued', 'Queued for the agent, will run on its next turn'), ('claimed', 'Running', 'The agent is running the local reviews')):
            queued = run(served + f"ACTS = [{{ id: 'a1', type: 'local-review', status: '{state}', target: {{ key: 'o/r@feat/x' }} }}];".replace('ACTS = [', 'globalThis.__acts = ['),
                         '(ACTS = globalThis.__acts, [brTriage(), brVerdict(C.prs)])')
            text = ' '.join(queued)
            self.assertIn(f'>Run local reviews <span class="chip act-st">{chip}</span></button>', text)   # a state on the button, not a sentence
            self.assertIn(tip, text)
            self.assertNotIn('data-actall', text)   # queued: nothing to click twice
            self.assertEqual(text.count('data-brcopy'), 2)   # the manual prompt stays beside Queued or Running, should the hook not reach an agent
        failed = stub.replace("const C = { session: '20261129-000000-abcd', prs: [P, Q] }", "const C = { session: 's', prs: [{ ...Q, key: 'o/r@feat/x', repo: 'o/r' }, Q] }")
        tri, verdict = run(failed, '[brTriage(), brVerdict(C.prs)]')
        self.assertEqual((tri.count('data-brcopy'), verdict.count('data-brcopy')), (1, 1))   # every review failed: one button under the rows, one in Merge status
        self.assertIn('Local review failed', verdict)   # the headline says what happened, not "run a local review first"
        self.assertNotIn('Run a local review first', verdict)
        self.assertNotIn('repo_not_connected', tri + verdict)   # no error text in the body
        self.assertIn('Local review failed', html)
        self.assertIn('1 of 2 failed · 1 not run yet', html)
        self.assertIn('>Review failed<', html)   # a short status; the reason is on the title icon's hover
        self.assertIn('1 failed · 1 not reviewed yet', html)
        stale = stub.replace("prs: [P, Q] }", "prs: [{ ...P, local_review: { commit: 'old', at_head: false } }] }")
        self.assertEqual([h.count('data-brcopy') for h in run(stale, '[brTriage(), brVerdict(C.prs)]')], [1, 1])   # a review of an older commit: copy the prompt again
        ok = stub.replace("prs: [P, Q] }", "prs: [{ ...P, local_review: { commit: 'c', at_head: true } }] }")
        self.assertEqual(run(ok, '[brAction(), brPrompt().includes("- Branch"), WDACT.local.when()]'), ['', False, False])   # reviewed at the tip: nothing to copy
        never = stub.replace("prs: [P, Q] }", "prs: [P] }")
        tri, verdict, bell = run(never, '[brTriage(), brVerdict(C.prs), WDACT.local.when()]')
        self.assertEqual((tri.count('data-brcopy'), verdict.count('data-brcopy'), bell), (1, 1, True))   # never reviewed: Finding review, Merge status and the notification center all offer it
        wd = (styles.STYLES_DIR / 'widgetdata.js').read_text()
        self.assertIn('Object.keys(WDACT).filter((k) => WDACT[k].when && WDACT[k].when())', wd)   # the bell lists an action that applies without a warning
        refused = stub + "const T = { value: '', focus() {}, select() { this.selected = true; } }, box = { querySelector: () => null, appendChild() {} }; globalThis.navigator = { clipboard: { writeText: () => Promise.reject(new Error('denied')) } };"
        refused = refused.replace("const document = { addEventListener() {}, head: { insertAdjacentHTML() {} } }", "const document = { addEventListener() {}, head: { insertAdjacentHTML() {} }, body: null, createElement: () => T }")
        done = _node(refused + js + 'brCopy({ closest: () => box, textContent: "Copy remediation prompt" }).then(() => console.log(JSON.stringify([T.selected, T.value.includes("refresh --session")])));', capture_output=True, text=True)
        self.assertEqual((done.returncode, json.loads(done.stdout or 'null')), (0, [True, True]), done.stderr)   # the clipboard refused: the prompt is shown selected
        self.assertIn('globalThis.brHost?.(ps) || GHICON, pl(repos, "repo")', (styles.STYLES_DIR / 'package.js').read_text())
        self.assertIn('p.local_review.failed', (styles.STYLES_DIR / 'walkthrough.js').read_text())   # no "0 open findings" after a failed review
        self.assertNotIn('k.split("#")[1]', (styles.STYLES_DIR / 'package.js').read_text())   # the scope table names a branch, not "#undefined"
        self.assertNotIn('Local</span>', html)   # in the header, never the body
        self.assertNotIn('Not a PR yet', html)
        self.assertNotIn('<p class="act', html)
        self.assertIn('aria-label="Local: not on the remote"', html)   # Package contents' repo icon: the computer, no GitHub link
        self.assertNotIn('LINKED', html)   # a pushed branch keeps its GitHub icon
        self.assertNotIn('Ready to merge', html)

    def test_when_the_agent_supplies_the_risk_then_a_source_chip_says_why_on_hover(self):
        from cockpit import styles
        risk = {"label": "Qodo risk assessment", "fill": [{"via": "qodo", "read": "qodo read pr-review-session risk"}], "fallback": "pr.impact"}
        rows = [{"field": "pr.risk", "pr": "o/r@feat/x", "state": "valid", "supplied_by": "agent", "attempts": [], "fallback_of": {"state": "none", "attempts": []}},
                {"field": "pr.risk", "pr": "o/r#2", "state": "valid", "supplied_by": "agent", "fallback_of": {"state": "unavailable"},
                 "attempts": [{"via": "qodo", "ok": False, "error": "CLI authentication or permission unavailable"}]}]
        wd = {"widgets": {"rsum": {"state": "valid", "fields": rows}}, "fields": {"pr.risk": risk}}
        part = (styles.STYLES_DIR / 'widgetdata.js').read_text()
        part = part.split("/* the warning icon on every view's title")[0]
        stub = f"""
const document = {{ addEventListener() {{}}, head: {{ insertAdjacentHTML() {{}} }} }}, location = {{}}, setTimeout = () => {{}}, fetch = () => Promise.reject();
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), pl = (n, w) => `${{n}} ${{w}}s`, isOpen = () => true, vrBlocks = () => true, VDICON = {{}};
const KIT = {{ served: false, host: {{ widget_data: {json.dumps(wd)} }} }}, C = {{ prs: [{{ key: 'o/r@feat/x' }}, {{ key: 'o/r#2', number: 2 }}] }}, prs = () => C.prs, prOn = () => true;
"""
        code = stub + part + (styles.STYLES_DIR / 'scope.js').read_text() + 'console.log(JSON.stringify([wdSrcChips("rsum"), wdSrc("rsum")]));'
        done = _node(code, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        chips, body = json.loads(done.stdout)
        self.assertEqual(body, '')   # Merge risk carries it in the header, beside its level, not in the body
        self.assertIn('title="No PR yet, so Qodo has no risk assessment for this branch; this is the coding agent&#39;s own assessment."', chips.replace("'", '&#39;'))
        self.assertIn('>Local</span>', chips)
        self.assertIn('title="Couldn&#39;t fetch the risk assessment from Qodo: the Qodo CLI isn&#39;t signed in or lacks permission (auth); shown from the coding agent instead."', chips.replace("'", '&#39;'))
        self.assertIn('>Coding agent</span>', chips)
        self.assertEqual(chips.count('class="chip br-chip"'), 2)   # the Local chip's look, one per source
        self.assertNotIn('via the coding agent', chips)
        self.assertIn('wdSrcChips("rsum")', (styles.STYLES_DIR / 'package.js').read_text())

    def test_when_local_reviews_succeed_then_finding_review_counts_their_findings_and_a_failed_one_shows_none(self):
        from cockpit import styles
        js = (styles.STYLES_DIR / 'walkthrough.js').read_text()
        part = js[js.index('const triHeadSub'):js.index('const triSave')]
        stub = ("const TRI = [], prOn = () => true, isOpen = (f) => !f.status, triAll = () => [], tClosed = () => false, pl1 = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`,"
                "chip = (t) => `<span class=chip>${t}</span>`, pkDot = ([, t]) => t;")
        ok = {'kind': 'branch', 'local_review': {'commit': 'c', 'at_head': True}, 'findings': [{}, {}, {'status': 'dismissed'}]}
        bad = {'kind': 'branch', 'local_review': {'commit': 'c', 'failed': {'code': 'x'}}, 'findings': []}
        out = {}
        for name, prs in (('ok', [{**ok, 'key': 'o/r@a'}, {**ok, 'key': 'o/s@a'}]), ('failed', [{**bad, 'key': 'o/r@a'}]), ('mixed', [{**ok, 'key': 'o/r@a'}, {**bad, 'key': 'o/s@a'}])):
            done = _node(stub + f'const C = {{ prs: {json.dumps(prs)} }};' + part + 'console.log(JSON.stringify(triHeadSub()));', capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            out[name] = json.loads(done.stdout)
        self.assertEqual(out, {'ok': '<span class=chip>4 open findings</span>', 'failed': '', 'mixed': '<span class=chip>2 open findings</span>'})

    def test_when_a_branch_package_is_named_then_the_branch_keeps_its_spelling_and_icons_say_local(self):
        from cockpit import server, styles, view
        data = {'prs': [{'kind': 'branch', 'head': 'feat/room-session-start-time', 'title': 'feat/room-session-start-time'}]}
        self.assertEqual(view.friendly('feat/room-session-start-time', data), 'feat/room-session-start-time')
        self.assertEqual(view.friendly('feat: add rooms'), 'Add rooms')   # a PR title still reads as a feature name
        pkg, walk = (styles.STYLES_DIR / 'package.js').read_text(), (styles.STYLES_DIR / 'walkthrough.js').read_text()
        self.assertIn('g.ps.every((p) => p.kind === "branch")) ? "Branches" : "Pull requests"', pkg)   # Package contents' column
        self.assertIn('(p && globalThis.brHost?.([p])) || GHICON', walk)   # Code changes' header: the computer for a branch never pushed
        self.assertIn('const brHost = (ps) => ps.length && ps.every(', (styles.STYLES_DIR / 'scope.js').read_text())   # no branches: the GitHub mark

    def test_when_unchanged_code_is_cited_on_a_branch_then_it_is_read_from_the_checkout(self):
        from cockpit import system
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        text, cut, ev = system._local_excerpt(e, 'a.py', e['base_sha'], 1, 2)
        self.assertEqual((text, cut, ev['source'], ev['complete'], ev['resolved_ref']), ('a\nb', 0, 'local_git', True, e['base_sha']))
        self.assertIsNone(system._local_excerpt(e, 'missing.py', e['base_sha'], 1, 2))
        self.assertIsNone(system._local_excerpt({**e, 'kind': None}, 'a.py', e['base_sha'], 1, 2))   # a PR still goes through Qodo
        warn, budget = [], {'n': 0, 'until': time.monotonic() + 30}
        ref = system._ref({'repo': 'o/r', 'path': 'a.py', 'from': 1, 'to': 2}, {e['key']: e}, 'x', warn, budget)
        self.assertEqual((ref['excerpt'], budget['n']), ('a\nb', 0))   # no provider read spent
        with mock.patch.object(system, '_excerpt', side_effect=AssertionError('a provider read')):
            missing = system._ref({'repo': 'o/r', 'path': 'nope.py', 'from': 1, 'to': 2}, {e['key']: e}, 'x', warn, budget)
        self.assertEqual((missing.get('excerpt'), missing['source_evidence']['source']), (None, 'local_git'))   # unreadable locally: never sent to a provider

    def test_when_a_branch_has_no_local_review_then_finding_review_is_an_empty_state_not_an_error(self):
        from cockpit import widget_schema
        e = {**B.collect({'checkout': str(self.repo)}, resolve=False), 'findings': [], 'local_review': None}
        res = widget_schema.validate({'prs': [e]}, self.root)
        self.assertEqual(res['widgets']['triage']['state'], 'valid')   # no banner, no warning in the header
        self.assertEqual({r['state'] for r in res['widgets']['triage']['fields']}, {'awaiting_local'})
        rows = widget_schema.gap_rows(res)
        self.assertTrue(any(r['field'] == 'pr.triage' and r['blocking'] and 'local Qodo review' in r['write'] for r in rows))   # gaps still asks the agent
        e['local_review'] = {'commit': 'c', 'failed': {'code': 'repo_not_connected', 'message': 'not connected'}}
        res = widget_schema.validate({'prs': [e]}, self.root)
        self.assertEqual(res['widgets']['triage']['state'], 'unavailable')   # a review that ran and failed is the error
        self.assertIn('repo_not_connected', res['widgets']['triage']['fields'][0]['attempts'][0]['error'])
        e['local_review']['failed']['message'] = 'Repository is not connected.\n' + 'x' * 400
        why = widget_schema.validate({'prs': [e]}, self.root)['widgets']['triage']['fields'][0]['attempts'][0]['error']
        self.assertEqual(why, 'repo_not_connected: Repository is not connected.')   # one line: the message's first, never the rest
        js = (Path(widget_schema.__file__).parents[1] / 'app' / 'styles' / 'widgetdata.js').read_text()
        self.assertIn('r.state !== "awaiting_local"', js)

    def test_when_a_local_review_fails_then_its_reason_is_kept_for_the_page(self):
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        with mock.patch.object(qodo_local, 'STORE', self.root / 'local-findings'):
            rec = qodo_local.add({'error': {'code': 'repo_not_connected', 'message': 'Repository is not connected'}}, cwd=str(self.repo), commit=e['head_sha'])
            self.assertEqual(rec['result']['failed']['code'], 'repo_not_connected')
            self.assertEqual(branch_findings(e, {}), [])
        self.assertEqual((e['qodo_source'], e['local_review']['at_head'], e['local_review']['failed']['code']), ('none', False, 'repo_not_connected'))
        with self.assertRaises(ValueError):
            qodo_local.add({'something': 'else'}, cwd=str(self.repo))   # neither findings nor a failure: refused as before

    def test_qodo_review_findings_on_branch_reviews_runs_and_promotion(self):
        from cockpit import widget_schema, impact
        e = B.collect({'checkout': str(self.repo)}, resolve=False)
        store = self.root / 'local-findings'
        good = {'findings': [{'id': 'f1', 'title': 'Off by one', 'file_path': 'a.py', 'line': 2, 'side': 'right', 'action_level': 'high'}],
                'meta': {'run': {'timing': {'finished_at': '2026-01-01T00:00:00Z'}}}}   # ran before the failed run
        with mock.patch.object(qodo_local, 'STORE', store):
            qodo_local.add(good, cwd=str(self.repo), commit=e['head_sha'])
            qodo_local.add({'error': {'code': 'repo_not_connected', 'message': 'x'}}, cwd=str(self.repo), commit=e['head_sha'])
            self.assertEqual(branch_findings(e, {}), [])   # the latest run failed: the earlier run's findings don't stand in for it
            e2 = {**B.collect({'checkout': str(self.repo)}, resolve=False)}
            shutil_rm = [p.unlink() for p in store.glob('*.json')]
            qodo_local.add(good, cwd=str(self.repo), commit='0' * 40)   # reviewed an older commit
            self.assertEqual(branch_findings(e2, {}), [])   # an older commit's findings aren't counted as the branch tip's
            self.assertEqual([f['title'] for f in e2['local_review']['older_findings']], ['Off by one'])   # but kept apart, to show as that commit's
        stale = widget_schema._local_review('pr.findings', e2)
        self.assertEqual(stale['state'], 'awaiting_local')   # a review of an older commit asks for a new one
        self.assertEqual(B.remote_repo('https://dev.azure.com/org/proj/_git/r'), ('dev.azure.com', 'org/proj/r'))   # as qodo names it
        self.assertEqual(B.web_url('dev.azure.com', 'org/proj/r'), 'https://dev.azure.com/org/proj/_git/r')
        self.assertEqual(B.remote_repo('git@ssh.dev.azure.com:v3/org/proj/r'), ('ssh.dev.azure.com', 'org/proj/r'))
        self.assertEqual(B.remote_repo('org@vs-ssh.visualstudio.com:v3/org/proj/r'), ('vs-ssh.visualstudio.com', 'org/proj/r'))
        self.assertEqual(B.web_url('ssh.dev.azure.com', 'org/proj/r', 'feat/x'), 'https://dev.azure.com/org/proj/_git/r?version=GBfeat%2Fx')   # Azure's branch view, on its web host
        self.assertEqual(B.web_url('github.com', 'o/r', 'feat/x'), 'https://github.com/o/r/tree/feat/x')
        self.assertEqual(B.remote_repo('https://acme.visualstudio.com/proj/_git/r'), ('acme.visualstudio.com', 'proj/r'))
        self.assertEqual(B.web_url('acme.visualstudio.com', 'proj/r', 'feat/x'), 'https://acme.visualstudio.com/proj/_git/r?version=GBfeat%2Fx')   # the legacy host's two-part path
        git(self.repo, 'update-ref', 'refs/remotes/origin/feat/x', e['head_sha'])   # pushed, no upstream configured
        self.assertTrue(B.local_state(str(self.repo), 'feat/x', e['head_sha'], 'main')['pushed'])
        self.assertIsNone(B.pr_relation(e, 'f' * 40))   # a fork's commit isn't this branch's work
        self.assertEqual((B.pr_relation(e, e['head_sha']), B.pr_relation(e, e['base_sha'])), ('covers', 'behind'))   # behind: local commits the PR lacks
        ident = {'repo': 'o/r', 'provider': 'github'}
        with mock.patch('cockpit.adapters.managed.Client') as client:
            client.return_value.read.return_value = {'pull_requests': [{'number': i, 'head_branch': 'other'} for i in range(B.LIST_CAP)]}
            with self.assertRaises(B.PrLookupError):
                B.open_pr({**e, 'identity': ident})   # a full page can't prove the branch has no PR: unknown, said so
            for more in ({'has_more': True}, {'total_count': 250}, {'next_page_token': 't'}):
                client.return_value.read.return_value = {'pull_requests': [{'number': 1, 'head_branch': 'other'}], **more}
                with self.assertRaises(B.PrLookupError):
                    B.open_pr({**e, 'identity': ident})
            client.return_value.read.return_value = {'pull_requests': [{'number': 7, 'head_branch': 'feat/x'}] + [{'number': i, 'head_branch': 'other'} for i in range(10, 10 + B.LIST_CAP)]}
            self.assertEqual(B.open_pr({**e, 'identity': ident})['number'], 7)   # a match in a capped list is used; pr_relation then checks it
        old = {'collection': {'requested_branches': [e['spec']]}, 'prs': [{**e, 'key': 'o/r@feat/x'}]}
        with mock.patch.object(B, 'open_pr', return_value={'number': 7, 'head_branch': 'feat/x'}):   # a list row without html_url
            self.assertEqual(M._branches(old, [], [], False)[1], ['o/r#7'])
        from cockpit import adapters
        with mock.patch.object(adapters.qodo_local, 'collect', return_value=[{'id': 'L1', 'source': 'qodo-local'}]) as local:
            got = adapters.collect_findings({'key': 'o/r@feat/x', 'repo': 'o/r', 'number': 7, 'promoted_from': 'o/r@feat/x'}, {'adapters': []})
        self.assertEqual(([f['id'] for f in got], local.called), (['L1'], True))   # the branch's local findings stay after its PR opens
        prs = {'o/r@feat/x': {'number': 7}, 'o/r@fix/#123': {'number': None}}
        self.assertEqual((impact._pr_key('7', prs), impact._pr_key('#123', prs)), ('o/r@feat/x', '#123'))   # by number, not by the key's text
        no_remote = self.root / 'bare'
        no_remote.mkdir(); git(no_remote, 'init', '-q', '-b', 'main'); git(no_remote, 'config', 'user.email', 't@e'); git(no_remote, 'config', 'user.name', 'T')
        (no_remote / 'f').write_text('1'); git(no_remote, 'add', 'f'); git(no_remote, 'commit', '-qm', 'one')
        with mock.patch.object(qodo_local, 'STORE', store):
            rec = qodo_local.add(dict(good), cwd=str(no_remote), commit='c')
        self.assertEqual(rec['repo'], 'local/bare')   # the name branch collection gives a checkout with no remote
        with mock.patch.object(qodo_local, 'STORE', self.root / 'short'):
            qodo_local.add(dict(good), cwd=str(self.repo), commit=e['head_sha'][:7])   # a short --commit
            e3 = B.collect({'checkout': str(self.repo)}, resolve=False)
            self.assertEqual(len(branch_findings(e3, {})), 1)
        self.assertTrue(e3['local_review']['at_head'])   # stored as the full SHA, so the review is current

    def test_when_the_branch_gains_commits_after_its_pr_opened_then_refresh_keeps_the_local_branch(self):
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        opened = B.collect(spec, resolve=False)['head_sha']   # what the PR has
        git(self.repo, 'commit', '-qam', 'more, not pushed yet')
        sdir = self.root / 'sessions' / '20261129-000000-abcd'; sdir.mkdir(parents=True)
        old = {'collection': {'requested_branches': [spec], 'requested_refs': []}, 'prs': [{**B.collect(spec, resolve=False), 'key': 'o/r@feat/x'}]}
        (sdir / 'review-data.json').write_text(json.dumps(old))
        built = []
        pr7 = {'key': 'o/r#7', 'repo': 'o/r', 'number': 7, 'head_sha': opened, 'url': 'https://github.com/o/r/pull/7'}
        with mock.patch.object(B, 'open_pr', return_value={'number': 7, 'head_branch': 'feat/x', 'html_url': pr7['url']}), \
             mock.patch.object(M, 'Client') as client, mock.patch.object(M, 'validate_identities'), \
             mock.patch('cockpit.collect.build', side_effect=lambda prs, cfg, **k: built.append(prs)):
            client.return_value.change.return_value = dict(pr7)
            done = M._refresh(sdir, old, {})
            self.assertEqual([(p['key'], p.get('kind')) for p in built[0]], [('o/r@feat/x', 'branch')])   # the PR lacks a commit: the branch stays, with its full diff
            self.assertIn("has local commits", ' '.join(done['warnings']))
            client.return_value.change.return_value = {**pr7, 'head_sha': B.collect(spec, resolve=False)['head_sha']}   # pushed: the PR holds every commit
            built.clear(); M._refresh(sdir, old, {})
            self.assertEqual([p['key'] for p in built[0]], ['o/r@feat/x'])
            self.assertEqual(built[0][0].get('promoted_from'), 'o/r@feat/x')   # now the PR, under the branch's key

    def test_when_the_package_asked_for_the_pr_and_the_branch_then_refresh_keeps_both_until_the_pr_covers_it(self):
        spec = {'checkout': str(self.repo), 'branch': 'feat/x'}
        opened = B.collect(spec, resolve=False)['head_sha']
        git(self.repo, 'commit', '-qam', 'more, not pushed yet')
        sdir = self.root / 'sessions' / '20261129-000000-abcd'; sdir.mkdir(parents=True)
        url = 'https://github.com/o/r/pull/7'
        pr7 = {'key': 'o/r#7', 'repo': 'o/r', 'number': 7, 'head_sha': opened, 'url': url}
        old = {'collection': {'requested_branches': [spec], 'requested_refs': [url]},
               'prs': [{**B.collect(spec, resolve=False), 'key': 'o/r@feat/x'}]}
        (sdir / 'review-data.json').write_text(json.dumps(old))
        built = []
        with mock.patch.object(B, 'open_pr', return_value={'number': 7, 'head_branch': 'feat/x', 'html_url': url}), \
             mock.patch.object(M, 'Client') as client, mock.patch.object(M, 'validate_identities'), \
             mock.patch('cockpit.collect.build', side_effect=lambda prs, cfg, **k: built.append((prs, k['collection_meta']))):
            client.return_value.change.return_value = dict(pr7)
            M._refresh(sdir, old, {})
        prs, meta = built[0]
        self.assertEqual(sorted((p['key'], p.get('kind')) for p in prs), [('o/r#7', None), ('o/r@feat/x', 'branch')])   # the asked-for PR stays, under its own key
        self.assertIn(url, meta['requested_refs'])
        self.assertNotIn(url, meta.get('scope_keys') or {})   # the branch's key isn't saved for it
        old = {'collection': meta, 'prs': prs}
        (sdir / 'review-data.json').write_text(json.dumps(old))
        with mock.patch.object(B, 'open_pr', return_value={'number': 7, 'head_branch': 'feat/x', 'html_url': url}), \
             mock.patch.object(M, 'Client') as client, mock.patch.object(M, 'validate_identities'), \
             mock.patch('cockpit.collect.build', side_effect=lambda prs, cfg, **k: built.append((prs, k['collection_meta']))):
            client.return_value.change.return_value = {**pr7, 'head_sha': B.collect(spec, resolve=False)['head_sha']}   # pushed: the PR covers the branch
            M._refresh(sdir, old, {})
        self.assertEqual([p['key'] for p in built[1][0]], ['o/r#7'])   # it keeps its own key, so its enrichment still matches

    def test_when_the_budget_cuts_prs_short_then_branches_dont_count_as_collected_refs(self):
        from cockpit.adapters.managed import BudgetExceeded
        spec = {'checkout': str(self.repo)}
        pr1 = {'key': 'o/r#1', 'repo': 'o/r', 'number': 1, 'identity': {'repo': 'o/r', 'provider_host': 'github.com'}}
        with mock.patch.object(M, 'Client') as client, mock.patch('cockpit.collect.build', side_effect=lambda prs, cfg, collection_meta: collection_meta), \
             mock.patch.object(M, 'validate_identities'):
            client.return_value.change.side_effect = [pr1, BudgetExceeded('out of reads')]
            meta = M.collect(['o/r#1', 'o/r#2', 'o/r#3'], None, {}, branches=[spec])
        self.assertEqual((meta['collected_refs'], meta['omitted_refs']), (['o/r#1'], ['o/r#2', 'o/r#3']))   # the branch isn't one of the PR refs

    def test_when_local_add_gets_something_that_isnt_a_review_then_nothing_is_kept(self):
        runtime = Path(__file__).resolve().parents[3] / 'skills' / 'qodo-agent-session-review' / 'runtime'
        env = {**os.environ, 'QODO_AGENT_SESSION_REVIEW_HOME': str(self.root / 'home'), 'PYTHONPATH': str(runtime)}
        def add(text):
            f = self.root / 'in.txt'; f.write_text(text)
            return subprocess.run([os.sys.executable, '-B', '-m', 'cockpit', 'local', 'add', str(f), '--dir', str(self.repo), '--commit', 'c'],
                                  capture_output=True, text=True, env=env, cwd=str(runtime))
        for junk in ('{"findings": [{"id": "f1"', 'INFO starting review\n{"findings": []}', 'just some notes', 'Build failed: 3 errors\n'):   # cut-off JSON, log lines, another file, another tool's failure
            done = add(junk)
            self.assertNotEqual(done.returncode, 0, junk)
            self.assertIn('nothing kept', done.stderr)
        done = add('Error: repo_not_connected: the repository is not connected\n')   # what a failed run prints
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_when_the_page_labels_a_key_then_the_package_entry_decides(self):
        from cockpit import styles
        js = (styles.STYLES_DIR / 'package.js').read_text()
        part = js[js.index('const shortPr = '):js.index('\n', js.index('return (multiRepo'))]
        prs = [{'key': 'o/r@feat/x', 'number': 42, 'head': 'feat/x'}, {'key': 'o/r@fix/#123', 'number': None, 'head': 'fix/#123'}]
        done = _node(f'const C = {{ prs: {json.dumps(prs)} }}, multiRepo = false;' + part + '\nconsole.log(JSON.stringify([shortPr("o/r@feat/x"), shortPr("o/r@fix/#123"), shortPr("o/r#9"), shortPr("o/r@new")]))', capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), ['#42', 'fix/#123', '#9', 'new'], done.stderr)   # a promoted PR shows its number; a branch's "#" stays its name
        for f, needle in (('kit.js', 'p.number != null ? "#" + p.number'), ('contract-map.js', 'p.number != null ? "#" + p.number'), ('evidence.js', 'p.number != null ? "#" + p.number')):
            self.assertIn(needle, (styles.STYLES_DIR / f).read_text())
        self.assertIn('globalThis.brNotReady?.(B)', js)   # a mixed package isn't ready while a branch isn't

    def test_when_package_contents_shows_a_branch_card_then_it_shows_its_local_review_not_pr_state(self):
        from cockpit import styles
        js = (styles.STYLES_DIR / 'package.js').read_text()
        self.assertIn('br && globalThis.brIcon?.() ||', js[js.index('const card = (p, step)'):])
        self.assertIn('br && globalThis.brChips?.(p) || prChips(p)', js)   # no "State not checked yet" or "CI: Unknown" on a branch
        stub = ('globalThis.document = { addEventListener() {}, head: { insertAdjacentHTML() {} } };'
                'const pl = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`, esc = (s) => s, isOpen = (f) => !f.done, prs = () => [], C = {}, KIT = {};')
        cases = [{'local_review': {'commit': 'a', 'at_head': True}, 'findings': [{}, {}]}, {'local_review': {'commit': 'a', 'at_head': True}, 'findings': []},
                 {'local_review': {'commit': 'a', 'at_head': False}}, {'local_review': {'failed': {}}}, {}]
        code = stub + (styles.STYLES_DIR / 'scope.js').read_text() + f'\nconsole.log(JSON.stringify({json.dumps(cases)}.map((p) => [brChips(p), brReviewed(p)])))'
        done = _node(code, capture_output=True, text=True)
        got = json.loads(done.stdout or 'null')
        self.assertEqual(got, [['<span class="pchip warn">2 open findings</span>', True], ['<span class="pchip ok">No open findings</span>', True],
                               ['<span class="pchip warn">Local review out of date</span>', False], ['<span class="pchip bad">Review failed</span>', False],
                               ['<span class="pchip bad">Not reviewed yet</span>', False]], done.stderr)

    def test_when_two_branches_fail_the_same_way_then_each_keeps_its_own_review(self):
        git(self.repo, 'commit', '-qam', 'more on x'); git(self.repo, 'checkout', '-qb', 'feat/y', 'main')
        (self.repo / 'y.py').write_text('y\n'); git(self.repo, 'add', 'y.py'); git(self.repo, 'commit', '-qm', 'feat: y')
        x, y = (B.collect({'checkout': str(self.repo), 'branch': b}, resolve=False) for b in ('feat/x', 'feat/y'))
        same = {'error': {'code': 'repo_not_connected', 'message': 'Repository is not connected'}}   # identical output from both runs
        store = self.root / 'local-findings'
        with mock.patch.object(qodo_local, 'STORE', store):
            ids = [qodo_local.add(dict(same), cwd=str(self.repo), branch=e['head'], commit=e['head_sha'])['local_review_id'] for e in (x, y)]
            qodo_local.add(dict(same), cwd=str(self.repo), branch='feat/y', commit=y['head_sha'])   # the same one handed over again: still one
            for e in (x, y):
                branch_findings(e, {})
        self.assertNotEqual(*ids)
        self.assertEqual(len(list(store.glob('*.json'))), 2)
        self.assertEqual([e['local_review']['failed']['code'] for e in (x, y)], ['repo_not_connected'] * 2)   # neither shows "No local review yet"

    def test_when_triage_files_are_named_for_a_branch_then_gaps_the_check_and_walkthrough_agree(self):
        from cockpit import walkthrough, widget_schema
        e = {**B.collect({'checkout': str(self.repo)}, resolve=False), 'findings': []}
        e['local_review'] = {'commit': e['head_sha'], 'at_head': True, 'runs': 1}   # reviewed: the triage files are what's left
        sdir = self.root / 'sessions' / '20261128-000000-abcd'
        (sdir / 'triage').mkdir(parents=True)
        data, fid = {'prs': [e]}, walkthrough.file_id(e)
        rows = [r for r in widget_schema.gap_rows(widget_schema.validate(data, sdir)) if r['field'] == 'pr.triage']
        self.assertIn(f'triage-{fid}.json', rows[0]['write'])
        src = self.root / 'built'
        src.mkdir()
        built = {f'triage-{fid}.json': json.dumps({'pr': {'repo': 'o/r'}, 'findings': [{'id': 'f1', 'title': 'Off by one'}]}),
                 f'triage-{fid}.html': '<script>\nconst TARGETS = [{"num": "1", "id": "f1", "title": "Off by one", "sev": "High"}];\n</script>',
                 f'findings-{fid}.json': json.dumps({'review_session': {'status': 'completed'}, 'findings': [{'id': 'f1', 'attribution_status': 'pending'}]}),
                 'notes.txt': '{}'}   # a built page with a finding on it: what Finding review loads
        for name, body in built.items():
            (src / name).write_text(body)
        walkthrough.attach(sdir, None, src)
        self.assertEqual(sorted(p.name for p in (sdir / 'triage').iterdir()), [f'findings-{fid}.json', f'triage-{fid}.html', f'triage-{fid}.json'])
        self.assertFalse([r for r in widget_schema.gap_rows(widget_schema.validate(data, sdir)) if r['field'] == 'pr.triage'])
        warn = []
        self.assertEqual([t['pr'] for t in walkthrough.load_triage(sdir / 'triage', data, warn) if t.get('targets')], ['o/r@feat/x'], warn)   # walkthrough loads the same page

if __name__ == '__main__':
    unittest.main()


class PrePrDisplayTests(unittest.TestCase):
    """The Pre-PR e2e run's display bugs: Merge status counts, failure hovers, source chips, no-remote branches, wording."""
    STUB = ('globalThis.document = { addEventListener() {}, head: { insertAdjacentHTML() {} }, body: {} }; globalThis.MutationObserver = class { observe() {} };'
            'const pl = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`, esc = (s) => String(s), isOpen = (f) => !f.status, prOn = () => true, VDICON = { no: "", ok: "" }, vrBlocks = () => false;'
            'const KIT = { host: { widget_data: WDATA }, openFindings: (c) => c.prs.flatMap((p) => (p.findings || []).filter(isOpen)) };')

    def run_js(self, prs, wdata, expr):
        from cockpit import styles
        code = (f'const WDATA = {json.dumps(wdata)}, C = {{ prs: {json.dumps(prs)}, session: "s1" }}, prs = () => C.prs;' + self.STUB
                + (styles.STYLES_DIR / 'widgetdata.js').read_text() + '\n' + (styles.STYLES_DIR / 'scope.js').read_text() + f'\nconsole.log(JSON.stringify({expr}))')
        done = _node(code, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_when_one_branch_failed_and_another_has_findings_then_merge_status_counts_them(self):
        ok = {'key': 'o/a@feat/a', 'kind': 'branch', 'repo': 'o/a', 'head': 'feat/a', 'local_review': {'commit': 'c', 'at_head': True}, 'findings': [{}, {}, {}]}
        bad = {'key': 'o/b@feat/b', 'kind': 'branch', 'repo': 'o/b', 'head': 'feat/b', 'local_review': {'commit': 'c', 'failed': {'message': 'x'}}, 'findings': []}
        html = self.run_js([ok, bad], None, 'brVerdict(C.prs)')
        tile = html[html.index('Open findings'):html.index('Local reviews current')]
        self.assertIn('>3<', tile)   # the findings that exist, not "—"
        self.assertIn('1 failed', tile)   # and the branch still without a review

    def test_when_a_branch_has_no_remote_then_the_page_says_it_needs_one_instead_of_the_prompt(self):
        p = {'key': 'local/room@e2e/x', 'kind': 'branch', 'repo': 'local/room', 'head': 'e2e/x', 'local_review': {'commit': 'c', 'failed': {'message': 'could not determine the repository'}}, 'findings': []}
        got = self.run_js([p], None, '[brTodo().length, brVerdict(C.prs).includes("Needs an origin remote"), brAction(), brTriage().includes("git remote add origin")]')
        self.assertEqual(got, [0, True, '', True])

    def test_when_a_local_review_failed_without_a_code_then_the_hover_says_its_message_and_the_full_branch(self):
        msg = 'could not determine the repository - run inside a git repo with an `origin` remote, or pass --repo <repository>'
        wd = {'widgets': {'triage': {'state': 'unavailable', 'fields': [{'field': 'pr.findings', 'pr': 'local/room@e2e/prepr-room-start', 'state': 'unavailable',
                                                                       'attempts': [{'via': 'local', 'ok': False, 'error': msg}]}]}},
              'fields': {'pr.findings': {'label': 'Findings', 'fill': [{'via': 'qodo'}]}}}
        p = {'key': 'local/room@e2e/prepr-room-start', 'kind': 'branch', 'repo': 'local/room', 'head': 'e2e/prepr-room-start'}
        text = self.run_js([p], wd, 'wdReason("triage").text')
        self.assertEqual(text, f'the local Qodo review of room · e2e/prepr-room-start failed: {msg}')

    def test_when_a_branch_review_supplied_its_findings_then_no_extra_local_source_chip_shows(self):
        wd = {'widgets': {'merge': {'state': 'valid', 'fields': [{'field': 'pr.findings', 'pr': 'o/r@feat/x', 'state': 'valid', 'supplied_by': 'local', 'attempts': []}]}},
              'fields': {'pr.findings': {'label': 'Findings', 'fill': [{'via': 'qodo'}]}}}
        p = {'key': 'o/r@feat/x', 'kind': 'branch', 'repo': 'o/r', 'head': 'feat/x', 'local_review': {'commit': 'c', 'at_head': True}, 'findings': []}
        self.assertEqual(self.run_js([p], wd, 'wdSrc("merge")'), '')   # the header's Local chip already says it

    def test_when_a_review_is_out_of_date_then_its_findings_show_marked_with_their_commit(self):
        p = {'key': 'o/r@feat/x', 'kind': 'branch', 'repo': 'o/r', 'head': 'feat/x', 'findings': [],
             'local_review': {'commit': 'abc1234def', 'at_head': False, 'older_findings': [{'title': 'Off by one', 'path': 'a.py', 'line': 2}]}}
        chip, triage, tile = self.run_js([p], None, '[brChips(C.prs[0]), brTriage(), brVerdict(C.prs)]')
        self.assertIn('Out of date: 1 finding on abc1234', chip)
        self.assertIn('On abc1234', triage); self.assertIn('Off by one', triage); self.assertIn('a.py:2', triage)
        self.assertIn('1 out of date', tile)
        from cockpit import styles
        wt = (styles.STYLES_DIR / 'walkthrough.js').read_text()
        part = wt[wt.index('const triHeadSub = '):wt.index('const triSave')]
        code = (f'const C = {{ prs: {json.dumps([p])} }}, TRI = [], prOn = () => true, isOpen = (f) => !f.status, triAll = () => [], tClosed = () => false,'
                'chip = (t) => `[${t}]`, pkDot = (d) => d[1], pl1 = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;' + part + 'console.log(JSON.stringify(triHeadSub()))')
        done = _node(code, capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), '[1 open finding on an older commit]', done.stderr)   # Finding review's header, not "0 open findings"

    def test_when_a_package_holds_branches_then_counts_and_names_say_branches(self):
        from cockpit import server as srv, util as U2, view
        a = {'key': 'o/a@feat/a', 'kind': 'branch', 'repo': 'o/a', 'head': 'feat/a', 'title': 'feat/a', 'additions': 1, 'deletions': 0}
        b = {**a, 'key': 'o/b@feat/b', 'repo': 'o/b', 'head': 'feat/b', 'title': 'feat/b'}
        pr = {'key': 'o/b#3', 'repo': 'o/b', 'number': 3, 'title': 'Add x', 'additions': 2, 'deletions': 1}
        self.assertEqual(view.blurb_of({'prs': [a, b]}), '2 local branches in 2 repos · 2 changed lines')
        self.assertEqual(view.blurb_of({'prs': [pr, a]}), '1 PR · 1 local branch in 2 repos · 4 changed lines')
        with tempfile.TemporaryDirectory() as t:
            base = Path(t) / 'sessions'
            for n, ps in (('pkg-one', [a]), ('pkg-two', [a, b])):
                (base / n).mkdir(parents=True); (base / n / 'review-data.json').write_text(json.dumps({'prs': ps, 'created': n}))
            with mock.patch.object(srv, 'SESSIONS', base), mock.patch.object(U2, 'HOME', Path(t)):
                got = {s['id']: s for s in srv.list_sessions()}
        self.assertEqual((got['pkg-one']['title'], got['pkg-two']['title']), ('feat/a', 'feat/a + 1 more'))   # two packages never share a name
        self.assertEqual(got['pkg-two']['branches'], 2)
        self.assertEqual(view.auto_title({'prs': [a, b]}), 'feat/a + 1 more')   # the page's title, as the switcher names it
        self.assertEqual(view.auto_title({'prs': [a, b], 'story': [{'title': 'Billing: refunds'}]}), 'Billing: refunds')   # a story's headline as written
        from cockpit import styles
        js = (styles.STYLES_DIR / 'package.js').read_text()
        self.assertIn('`${b} local branch${b === 1 ? "" : "es"}`, pl1(repos, "repo")', js)   # the switcher
        rleg = js[js.index('const RLEG'):js.index('\n', js.index('const RLEG'))]
        done = _node(rleg + '\nconst B = { kind: "branch" }, P = {}; console.log(JSON.stringify([RLEG([B, B]), RLEG([P, B]), RLEG([P])]))', capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), ['Local branches', 'Pull requests and branches', 'Pull requests'], done.stderr)   # Merge risk's legend
        self.assertIn('RLEG(prs().filter((p) => ser.some((sc) => sc.i === p.key)))', js)   # given what the chart draws: filtered, with a scenario
        part = js[js.index('const pkNr = '):js.index('function pkCells')]
        done = _node(part + 'console.log(JSON.stringify([pkNr([{ nr: ["bad", "Review failed"] }, { nr: null }]), pkNr([{ nr: ["bad", "Review failed"] }, { nr: ["warn", "Local review out of date"] }])]))', capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), [['bad', 'Review failed'], ['bad', '2 branches without a current review']], done.stderr)   # a repo row keeps the branch's state


class PrePrReviewRoundSevenTests(unittest.TestCase):
    def test_when_a_review_result_says_it_failed_or_was_partial_then_it_is_kept_as_failed(self):
        self.assertEqual(qodo_local.failure({'findings': [], 'meta': {'coverage': {'complete': False}}})['code'], 'incomplete')
        self.assertEqual(qodo_local.failure({'findings': [], 'finding_state': {'complete': False}})['code'], 'incomplete')
        self.assertEqual(qodo_local.failure({'findings': [], 'error': {'code': 'boom', 'message': 'x'}})['code'], 'boom')
        self.assertIsNone(qodo_local.failure({'findings': [], 'finding_state': {'complete': True}, 'meta': {'coverage': {'complete': True}}}))

    def test_when_the_branch_pr_targets_another_base_or_the_list_fails_then_refresh_knows(self):
        e = {'identity': {'repo': 'o/r'}, 'repo': 'o/r', 'head': 'feat/x', 'base': 'main'}
        with mock.patch('cockpit.adapters.managed.Client') as client:
            client.return_value.read.side_effect = [{'pull_requests': []}, {'pull_requests': [{'number': 9, 'head_branch': 'feat/x'}]}]
            self.assertEqual(B.open_pr(e)['number'], 9)   # into another base: found on the second read
            self.assertNotIn('base_branch', client.return_value.read.call_args.kwargs)
            client.return_value.read.side_effect = RuntimeError('MT-AUTH-FORBIDDEN: denied')
            with self.assertRaises(B.PrLookupError):
                B.open_pr(e)   # unknown, not "no PR"

    def test_when_qodo_marks_the_pr_list_truncated_then_the_lookup_is_inconclusive(self):
        e = {'identity': {'repo': 'o/r'}, 'repo': 'o/r', 'head': 'feat/x', 'base': 'main'}
        with mock.patch('cockpit.adapters.managed.Client') as client:
            for got in ({'qar_operation_result_truncated': True},   # the marker alone
                        {'pull_requests': [{'number': 1, 'head_branch': 'other'}], 'qar_operation_result_truncated': True}):   # with a short list
                client.return_value.read.return_value = got
                with self.assertRaises(B.PrLookupError):
                    B.open_pr(e)   # warned, not taken as "no PR"

    def test_when_a_fork_pr_shares_the_branch_name_then_the_one_holding_its_commits_is_chosen(self):
        e = {'identity': {'repo': 'o/r', 'provider_host': 'github.com'}, 'repo': 'o/r', 'head': 'feat/x', 'base': 'main'}
        rows = {'pull_requests': [{'number': 7, 'head_branch': 'feat/x'}, {'number': 8, 'head_branch': 'feat/x'}]}   # own repo's, a fork's
        heads = {7: 'own', 8: 'fork'}
        with mock.patch('cockpit.adapters.managed.Client') as client, \
             mock.patch.object(B, 'pr_relation', side_effect=lambda pr, sha: 'covers' if sha == 'own' else None):
            client.return_value.read.return_value = rows
            client.return_value.change.side_effect = lambda repo, n, host=None, identity=None: {'head_sha': heads[n]}
            self.assertEqual(B.open_pr(e)['number'], 7)
            heads[8] = 'own'   # both hold the commits: can't tell, so the branch stays and refresh says why
            with self.assertRaises(B.PrLookupError):
                B.open_pr(e)
            heads.update({7: 'fork', 8: 'fork'})   # neither does
            with self.assertRaisesRegex(B.PrLookupError, 'none of them hold'):
                B.open_pr(e)

    def test_when_the_pr_lookup_fails_then_refresh_says_so_and_keeps_the_branch(self):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t) / 'r'; repo.mkdir()
            for cmd in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@e'], ['config', 'user.name', 'T']):
                subprocess.run(['git', '-C', str(repo), *cmd], check=True)
            (repo / 'a').write_text('1'); subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True); subprocess.run(['git', '-C', str(repo), 'commit', '-qm', 'a'], check=True)
            subprocess.run(['git', '-C', str(repo), 'checkout', '-qb', 'feat/x'], check=True)
            (repo / 'a').write_text('2'); subprocess.run(['git', '-C', str(repo), 'commit', '-qam', 'b'], check=True)
            spec = {'checkout': str(repo), 'branch': 'feat/x', 'base': 'main'}
            with mock.patch.object(B, 'open_pr', side_effect=B.PrLookupError('denied')):
                out = M._branches({'prs': [], 'collection': {}}, [], [spec], True)[0]
        self.assertIn("couldn't check for an open PR (denied)", out[0]['collection_warning'])

    def test_when_the_page_shows_a_branch_then_a_moved_tip_and_its_commits_link_are_right(self):
        from cockpit import styles
        p = {'key': 'o/r@feat/x', 'kind': 'branch', 'repo': 'o/r', 'head': 'feat/x', 'local_review': {'commit': 'c', 'at_head': True}, 'findings': []}
        code = ('globalThis.document = { addEventListener() {}, head: { insertAdjacentHTML() {} } }; const LIVE = { "o/r@feat/x": { moved: true } };'
                'const pl = (n, w) => `${n} ${w}s`, esc = (s) => s, isOpen = () => true, prs = () => [], C = {}, KIT = {};'
                + (styles.STYLES_DIR / 'scope.js').read_text() + f'\nconsole.log(JSON.stringify(brLocal({json.dumps(p)})[0]))')
        done = _node(code, capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), 'stale', done.stderr)   # the live check saw new commits: not ready
        ev = (styles.STYLES_DIR / 'evidence.js').read_text()
        part = ev[ev.index('const evCommitsUrl'):ev.index('\n', ev.index('const evCommitsUrl'))]
        done = _node(part + '\nconsole.log(JSON.stringify([evCommitsUrl({ kind: "branch", url: "https://github.com/o/r/tree/feat/x" }), evCommitsUrl({ url: "https://github.com/o/r/pull/7" }), evCommitsUrl({ kind: "branch" })]))', capture_output=True, text=True)
        self.assertEqual(json.loads(done.stdout or 'null'), ['https://github.com/o/r/commits/feat/x', 'https://github.com/o/r/pull/7/commits', '#'], done.stderr)


    def test_when_a_changed_file_has_a_space_in_its_name_then_it_keeps_its_hunks(self):
        with tempfile.TemporaryDirectory() as t:
            repo = Path(t)
            for cmd in (['init', '-q', '-b', 'main'], ['config', 'user.email', 't@e'], ['config', 'user.name', 'T']):
                subprocess.run(['git', '-C', t, *cmd], check=True)
            (repo / 'base').write_text('1'); subprocess.run(['git', '-C', t, 'add', '.'], check=True); subprocess.run(['git', '-C', t, 'commit', '-qm', 'a'], check=True)
            base = subprocess.run(['git', '-C', t, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
            tab = os.name != 'nt'   # Windows forbids a tab in a file name
            (repo / 'a b.txt').write_text('x\ny\n')
            if tab:
                (repo / 'tab\tq.txt').write_text('z\n')
            subprocess.run(['git', '-C', t, 'add', '.'], check=True); subprocess.run(['git', '-C', t, 'commit', '-qm', 'b'], check=True)
            files = {f['path']: f for f in B._files(t, base, 'HEAD')}
        self.assertTrue(files['a b.txt']['hunks'])   # git doesn't quote a space in its diff header, so the header still matches
        if tab:
            self.assertTrue(files['tab\tq.txt']['hunks'])   # a tab it does quote, as _gq does
