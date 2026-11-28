"""Managed-read data reliability: proved patch completeness, honest gaps and Qodo's saved merge risk."""
import copy
import json
import subprocess
import unittest
from unittest import mock

from cockpit import managed_work, product, qodo_risk, risk, util
from cockpit.adapters.managed import Client, PermissionDenied, ReadError, patch_proof
from cockpit.styles import evidence_limits
from tests.test_product import HEAD, ID, REV, fixture, page

PATCH = '@@ -1,2 +1,2 @@\n-old\n+new\n same\n'


def chunk(text, offset=0, total=None, **extra):
    return {'path': 'a.py', 'patch': text, 'offset_bytes': offset, 'available_text_complete': True,
            'total_available_bytes': len(PATCH.encode()) if total is None else total, 'patch_complete': None, **extra}


def js_block(source, start, last=None):
    """From `start` to the closing brace of the top-level function `last` (default: the block at `start`), so a test
    runs only the code it means to, whatever later layers add after it in the file."""
    begin = source.index(start)
    return source[begin:source.index('\n}\n', source.index(last or start, begin)) + 2]


def render_evidence(limits, expression):
    """Run the Fetch requests script (evidence.js) on these limits and return the expression's value."""
    source = (util.ROOT / 'app/styles/evidence.js').read_text().split('document.addEventListener')[0]
    stubs = "const KIT={host:{limits:" + json.dumps(limits) + "}},esc=String,strip=String,pl=(n,w)=>n+' '+w+(n===1?'':'s');"
    code = stubs + source + 'process.stdout.write(JSON.stringify(' + expression + '));'
    out = subprocess.run(['node', '-e', code], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def observed(*items, **extra):
    return {'items': list(items), 'pages': [], 'complete': None, 'status': 'observed', 'next_cursor': None, **extra}


class PatchProofTests(unittest.TestCase):
    FILE = {'additions': 1, 'deletions': 1}

    def test_full_chunks_with_matching_line_counts_prove_the_patch(self):
        self.assertEqual(patch_proof(observed(chunk(PATCH)), self.FILE)['method'], 'line_counts')
        split = len('@@ -1,2 +1,2 @@\n-old\n'.encode())
        two = observed(chunk(PATCH[split:], offset=split), chunk(PATCH[:split]))   # chunk order doesn't matter
        self.assertEqual(patch_proof(two, self.FILE)['chunks'], 2)

    def test_anything_short_of_full_coverage_and_matching_counts_stays_unproved(self):
        cases = {'provider truncated the patch': (observed(chunk(PATCH)), {'additions': 5, 'deletions': 1}),
                 'a byte gap': (observed(chunk(PATCH[:10]), chunk(PATCH[12:], offset=12)), self.FILE),
                 'fewer bytes than available': (observed(chunk(PATCH, total=999)), self.FILE),
                 'available text not complete': (observed(chunk(PATCH, available_text_complete=False)), self.FILE),
                 'more pages to read': (observed(chunk(PATCH), next_cursor='c'), self.FILE),
                 'no counts in the file list': (observed(chunk(PATCH)), {}),
                 'no hunk': (observed(chunk('+x\n', total=3)), {'additions': 1, 'deletions': 0}),
                 'no items': (observed(), self.FILE)}
        for name, (patch, listed) in cases.items():
            with self.subTest(name):
                self.assertIsNone(patch_proof(patch, listed))

    def test_change_records_the_proof_and_every_view_counts_the_patch(self):
        def read(group, tool, **args):
            if tool == 'read-review-data' and args['kind'] == 'files':
                return page([{'filename': 'a.py', 'additions': 1, 'deletions': 1, 'patch_available': True}])
            if tool == 'read-review-data' and args['kind'] == 'patch':
                return page([chunk(PATCH)], complete=None)
            return fixture(group, tool, **args)
        with mock.patch.object(Client, 'read', side_effect=read):
            pr = Client().change('org/repo', 1)
        evidence = pr['files'][0]['patch_evidence']
        self.assertIs(evidence['complete'], True)
        self.assertEqual(evidence['proof'], {'method': 'line_counts', 'additions': 1, 'deletions': 1, 'bytes': len(PATCH), 'chunks': 1})
        self.assertIsNone(evidence['items'][0]['patch_complete'])   # the server's own answer is kept as it came
        self.assertTrue(product.local_patch_evidence(pr)['complete'])
        limits = evidence_limits({'prs': [pr]})['prs'][0]
        self.assertEqual((limits['files_open'], limits['files_counted']), ([], 1))
        html = render_evidence({'prs': [limits]}, 'evPr(EVL.prs[0])')
        self.assertIn('1 patch was proved complete here', html)
        self.assertNotIn('Patches confirmed complete', html)

    def test_a_saved_package_without_the_proof_is_proved_from_what_it_saved(self):
        file = {'path': 'a.py', 'additions': 1, 'deletions': 1, 'patch_evidence': observed(chunk(PATCH)),
                'provider_file': {'filename': 'a.py', 'additions': 1, 'deletions': 1}}
        self.assertTrue(product.patch_confirmed(file))
        self.assertFalse(product.patch_confirmed({**file, 'provider_file': {'additions': 2, 'deletions': 1}}))
        self.assertFalse(product.patch_confirmed({**file, 'patch_evidence': {**file['patch_evidence'], 'complete': False}}))   # a server's False stands


class OverlapDiscoveryTests(unittest.TestCase):
    PRS = [{'repo': 'org/repo', 'number': 1, 'key': 'org/repo#1', 'identity': {**ID}, 'files': []},
           {'repo': 'org/other', 'number': 2, 'key': 'org/other#2', 'identity': {**ID, 'repo': 'org/other', 'repository_url': 'https://github.com/org/other'}, 'files': []}]

    def run_overlaps(self, listed):
        def read(group, tool, **args):
            if tool == 'list-prs':
                return listed(args)
            return fixture(group, tool, **args)
        with mock.patch.object(Client, 'read', side_effect=read):
            return managed_work.overlaps(copy.deepcopy(self.PRS), {})

    def test_a_short_list_is_complete_and_says_nothing(self):
        _, warnings = self.run_overlaps(lambda args: {'pull_requests': [{'number': 1}]})
        self.assertEqual(warnings, [])

    def test_a_full_or_continued_list_warns_only_for_its_own_repository(self):
        full = [{'number': n} for n in range(100, 110)]
        for name, listed in {'filled its cap': lambda a: {'pull_requests': full if a['repo'].endswith('/repo') else []},
                             'more to read': lambda a: {'pull_requests': [], 'next_page_token': 'x'} if a['repo'].endswith('/repo') else {'pull_requests': []}}.items():
            with self.subTest(name):
                prs = copy.deepcopy(self.PRS)
                with mock.patch.object(Client, 'read', side_effect=lambda g, t, **a: listed(a) if t == 'list-prs' else fixture(g, t, **a)):
                    _, warnings = managed_work.overlaps(prs, {})
                self.assertEqual([w for w in warnings if 'not exhaustive' in w],
                                 ['overlaps: org/repo open discovery bounded to 10 changes; not exhaustive',
                                  'overlaps: org/repo merged discovery bounded to 10 changes; not exhaustive'])
                self.assertTrue(prs[0]['overlap_read_warnings'])
                self.assertEqual(prs[1]['overlap_read_warnings'], [])   # another repository's limits aren't this PR's

    def test_cut_short(self):
        self.assertFalse(managed_work.cut_short({}, [1], 10))
        self.assertTrue(managed_work.cut_short({'total_count': 4}, [1], 10))
        self.assertTrue(managed_work.cut_short({'truncated': True}, [], 10))


FORBIDDEN = {'error': {'code': 'MT-AUTH-FORBIDDEN', 'metadata': {'upstream_stage': 'litegit_to_provider', 'upstream_status': 403, 'upstream_code': 'PROVIDER_FORBIDDEN'}}}


class StatusesAndAnnotationsTests(unittest.TestCase):
    def test_a_provider_refusal_is_a_capability_gap_for_that_read_only(self):
        with mock.patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1, json.dumps(FORBIDDEN), '')) as run:
            result = Client('qodo').pages(ID, 'statuses', 1, REV)
        self.assertEqual((run.call_count, result['status'], result['complete']), (1, 'permission_limited', False))
        for code in ('MT-AUTH-MISSING', 'MT-AUTH-EXPIRED'):   # the caller's own credentials still stop everything
            error = {'error': {**FORBIDDEN['error'], 'code': code}}
            with mock.patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1, json.dumps(error), '')):
                with self.assertRaises(PermissionDenied):
                    Client('qodo').pages(ID, 'files', 1, REV)

    def change(self, statuses=None, checks=None, annotations=None):
        calls = []
        def read(group, tool, **args):
            if tool == 'read-review-data':
                calls.append((args['kind'], args.get('check_id')))
                if args['kind'] == 'statuses' and statuses:
                    statuses()
                if args['kind'] == 'checks' and checks is not None:
                    return checks
                if args['kind'] == 'annotations':
                    return annotations(args) if annotations else page()
                if args['kind'] == 'files':   # a patch this change proves, so the only gaps are the ones under test
                    return page([{'filename': 'a.py', 'additions': 1, 'deletions': 1, 'patch_available': True}])
                if args['kind'] == 'patch':
                    return page([chunk(PATCH)], complete=None)
            return fixture(group, tool, **args)
        with mock.patch.object(Client, 'read', side_effect=read):
            return Client().change('org/repo', 1), calls

    def test_statuses_refused_by_the_provider_show_as_a_capability_gap(self):
        from cockpit.adapters.managed import ScopedPermissionDenied
        def refuse():
            raise ScopedPermissionDenied('codebase/read-review-data: provider permission limited (403); no retry or fallback')
        pr, _ = self.change(statuses=refuse)
        section = pr['read_evidence']['sections']['statuses']
        self.assertEqual((section['status'], section['gap']), ('permission_limited', 'capability'))
        self.assertIn("Qodo's GitHub app can't read commit statuses", section['note'])
        evidence = product.project_pr(pr)['product_evidence']
        self.assertFalse(evidence['ci_complete'])   # CI stays unknown: a commit status Qodo can't see could be failing
        self.assertEqual(evidence['ci_gaps'], [{'section': 'statuses', 'kind': 'capability', 'status': 'permission_limited'}])
        limits = evidence_limits({'prs': [pr]})
        row = limits['prs'][0]
        self.assertEqual([s['name'] for s in row['sections'] if s.get('capability')], ['statuses'])
        state, summary, html = render_evidence(limits, '[evState(EVL.prs[0]), evSummary(), evPr(EVL.prs[0])]')
        self.assertEqual(state, ['warn', '1 not readable'])
        self.assertEqual(summary[1], "Complete except what Qodo's access can't read")
        self.assertIn("Not readable with Qodo's access", html)
        self.assertNotIn('Sections not read in full', html)

    def test_annotations_are_read_per_check_run_with_its_check_id(self):
        checks = page([{'id': '11', 'name': 'lint', 'html_url': 'https://ci/11', 'output': {'annotations_count': 1}},
                       {'id': '12', 'name': 'build', 'output': {'annotations_count': 0}}])
        def annotations(args):
            return page([{'path': 'a.py', 'start_line': 3, 'end_line': 4, 'level': 'warning', 'message': 'unused'}])
        pr, calls = self.change(checks=checks, annotations=annotations)
        self.assertEqual([c for c in calls if c[0] == 'annotations'], [('annotations', '11')])   # none read for a check with no annotations
        section = pr['read_evidence']['sections']['annotations']
        self.assertEqual((section['complete'], section['status'], section['basis']), (True, 'observed', 'per_check_run'))
        self.assertEqual(pr['_annotations'][0] | {}, {'path': 'a.py', 'start_line': 3, 'end_line': 4, 'level': 'warning', 'message': 'unused',
                                                       'check': 'lint', 'app': None, 'url': 'https://ci/11', 'line': 3, 'title': ''})

    def test_annotations_are_incomplete_when_checks_or_a_check_read_are(self):
        one = page([{'id': '11', 'name': 'lint'}])
        for name, checks, annotations, status in (
                ('checks list not complete', page([{'id': '11', 'name': 'lint'}], complete=None), None, 'observed'),
                ('a check read cut short', one, lambda a: page([], complete=False, next_cursor=None), 'unknown'),
                ('a check without an id', page([{'name': 'lint'}]), None, 'malformed')):
            with self.subTest(name):
                pr, _ = self.change(checks=checks, annotations=annotations)
                section = pr['read_evidence']['sections']['annotations']
                self.assertFalse(section['complete'])
                self.assertEqual(section['status'], status)


def factor(level, *reasons, limitations=()):
    return {'level': level, 'status': 'complete' if not limitations else 'partial', 'reasons': list(reasons), 'limitations': list(limitations)}


def saved_risk(head=HEAD, **risk):
    assessment = {'status': 'partial', 'risk_level': 'medium', 'risk_range': {'lower': 'medium', 'upper': 'medium'},
                  'snapshot': {'head_sha': head, 'repository_id': '42'}, 'assessed_at': '2026-11-20T10:00:00Z',
                  'summary': 'Changes the token refresh path.', 'limitations': ['Consumers in other repositories were not inspected.'],
                  'blast_radius': factor('medium', 'Two services call it.'), 'potential_damage': factor('high', 'Sign-in breaks.'),
                  'behavioral_complexity': factor('low', 'One branch.', limitations=['Retry timing unverified.']),
                  'scenarios': [{'id': 's1', 'changed_behavior': 'Token refresh retries'}],
                  'groups': [{'scenario_id': 's1', 'group_id': 'g1', 'blast_radius': factor('medium', 'Two services call it.'),
                              'potential_damage': factor('high', 'Sign-in breaks.'), 'behavioral_complexity': factor('low', 'One branch.'),
                              'risk_level': 'medium', 'risk_range': {'lower': 'medium', 'upper': 'medium'}, 'rule_ids': ['T2.high-low']}],
                  'recommendation': {'profile': 'complete'}, **risk}
    return {'pr_url': 'https://github.com/org/repo/pull/1', 'requested_head_sha': head, 'run': {'id': 'r', 'status': 'completed'},
            'is_latest_attempt': True, 'freshness': 'unverified', 'compatible_versions': True, 'risk': assessment, 'risk_analysis_md': '...'}


class SavedMergeRiskTests(unittest.TestCase):
    def change(self, answer, present=True, native_id='42'):
        calls = []
        def read(group, tool, **args):
            if (group, tool) == qodo_risk.TOOL:
                calls.append(args)
                return answer()
            out = fixture(group, tool, **args)
            if tool == 'get-change-context':
                out['change']['target_repository'] = {'provider': 'github', 'native_id': native_id} if native_id else {}
            return out
        with mock.patch.object(Client, 'read', side_effect=read), mock.patch.object(qodo_risk, 'available', return_value=present):
            return Client().change('org/repo', 1), calls

    def assess(self, prs, impact=()):
        return risk.assess({'prs': prs, 'impact': list(impact)})

    AGENT = {'component': 'Agent scenario', 'prs': ['org/repo#1'], 'factors': {'radius': {'level': 'small', 'why': 'w'}, 'damage': {'level': 'low', 'why': 'w'}, 'complexity': {'level': 'low', 'why': 'w'}}}

    def test_without_the_tool_nothing_is_read_and_the_review_impact_decides(self):
        pr, calls = self.change(lambda: self.fail('read without the tool'), present=False)
        self.assertEqual((calls, pr['qodo_risk']), ([], {'state': 'absent'}))
        out = self.assess([pr], [self.AGENT])
        self.assertEqual((out['source'], out['qodo'], [s['component'] for s in out['scenarios']]), ('review', [], ['Agent scenario']))
        self.assertEqual(render_risk_source(out), '')   # the absent tool leaves no trace on the page

    def test_qodo_saved_risk_for_the_head_replaces_the_review_rows_for_that_pr(self):
        pr, calls = self.change(lambda: saved_risk())
        self.assertEqual(calls, [{'pr_url': 'https://github.com/org/repo/pull/1', 'repository_id': '42', 'head_sha': HEAD}])
        self.assertEqual(pr['qodo_risk']['state'], 'observed')
        other = {'key': 'org/other#2', 'head_sha': HEAD}
        out = self.assess([pr, other], [self.AGENT, {**self.AGENT, 'component': 'Other scenario', 'prs': ['org/other#2']}])
        self.assertEqual([(s['component'], s.get('source', 'review')) for s in out['scenarios']], [('Other scenario', 'review'), ('Token refresh retries', 'qodo')])
        qodo = next(s for s in out['scenarios'] if s.get('source') == 'qodo')
        self.assertEqual((qodo['risk'], qodo['factors']['damage']['level'], qodo['factors']['damage']['why']), ('medium', 'high', 'Sign-in breaks.'))
        self.assertEqual((out['source'], out['level']), ('mixed', 'medium'))
        [summary] = out['qodo']
        self.assertTrue(summary['used'])
        self.assertEqual(summary['freshness'], 'unverified')
        self.assertEqual(summary['limitations'], ['Consumers in other repositories were not inspected.', 'Retry timing unverified.'])
        html = render_risk_source(out)
        self.assertIn("Qodo's saved assessment at <code>bbbbbbb</code>, 2026-11-20; the latest saved, not checked against the live PR; partial.", html)
        self.assertIn('Limitations: Consumers in other repositories were not inspected. · Retry timing unverified.', html)

    def test_no_saved_assessment_falls_back_to_the_review_impact(self):
        def missing():
            raise ReadError('pr-review-session/risk: MT-NOT-FOUND (exit 1)')
        cases = {'not_found': missing, 'pending': lambda: {**saved_risk(), 'risk': None, 'run': {'status': 'started'}},
                 'failed': lambda: {**saved_risk(), 'risk': None, 'run': {'status': 'failed'}},
                 'unavailable': lambda: saved_risk(status='unavailable', risk_level=None),
                 'observed': lambda: saved_risk(head='c' * 40)}   # saved for an older commit
        for state, answer in cases.items():
            with self.subTest(state):
                pr, _ = self.change(answer)
                self.assertEqual(pr['qodo_risk']['state'], state)
                out = self.assess([pr], [self.AGENT])
                self.assertEqual([s['component'] for s in out['scenarios']], ['Agent scenario'])
                self.assertFalse(out['qodo'][0]['used'])
                self.assertIn("the review's own scenarios are shown", render_risk_source(out))

    def test_without_the_provider_repository_id_it_never_guesses_one(self):
        pr, calls = self.change(lambda: self.fail('read without an id'), native_id=None)
        self.assertEqual((calls, pr['qodo_risk']['state']), ([], 'no_repository_id'))

    def test_a_failed_catalog_read_counts_as_absent(self):
        with mock.patch('cockpit.ask.catalog', side_effect=PermissionDenied('blocked')):
            self.assertFalse(qodo_risk.available())
        with mock.patch('cockpit.ask.catalog', return_value={'pr-review-session risk': {}}):
            self.assertTrue(qodo_risk.available())


def render_risk_source(assessment):
    source = (util.ROOT / 'app/styles/evidence.js').read_text()
    code = js_block(source, 'const RKFRESH', 'function rkSrc')
    stubs = 'const esc=String,C={risk:' + json.dumps(assessment) + '};'
    out = subprocess.run(['node', '-e', stubs + code + ';process.stdout.write(JSON.stringify(rkSrc()));'], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class StaleFindingsTests(unittest.TestCase):
    PR = {'key': 'o/r#1', 'head_sha': HEAD, 'findings': [{'id': 'f1', 'source': 'qodo', 'title': 't'}]}

    def test_findings_that_arent_qodos_review_at_the_head_say_why(self):
        cases = ((dict(qodo_source='comments'), "From Qodo's PR comments, not its review of this commit"),
                 (dict(qodo_source='cli', qodo_review={'commit': 'c' * 40, 'status': 'completed'}), "From Qodo's review of an earlier commit (ccccccc)"),
                 (dict(qodo_read_error='MT-NOT-FOUND'), "Qodo's findings couldn't be read: MT-NOT-FOUND"),
                 (dict(findings=[], qodo_source='none'), 'No Qodo review of this commit'))
        for extra, note in cases:
            with self.subTest(note):
                self.assertEqual(product.project_pr({**self.PR, **extra})['product_evidence']['qodo_note'], note)
        current = {**self.PR, 'qodo_source': 'cli', 'qodo_review': {'status': 'completed', 'review_complete': True, 'commit': HEAD, 'run_id': 'r', 'bounded': False}}
        self.assertIsNone(product.project_pr(current)['product_evidence']['qodo_note'])

    def stale(self, prs):
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        code = 'const esc=String;' + js_block(source, 'function vdStale') + ';process.stdout.write(JSON.stringify(vdStale(' + json.dumps(prs) + ')));'
        out = subprocess.run(['node', '-e', code], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_merge_status_labels_the_count_instead_of_saying_coverage_unknown(self):
        prs = [{'product_evidence': {'qodo_note': "From Qodo's PR comments, not its review of this commit"}}]
        self.assertIn("From Qodo's PR comments, not its review of this commit",
                      self.stale(prs))
        both = prs + [{'product_evidence': {'qodo_note': 'From Qodo\'s review of an earlier commit (ccccccc)'}}]
        self.assertIn("Not Qodo's review of these commits", self.stale(both))
        self.assertIn('coverage unknown', self.stale([{}]))
        source = (util.ROOT / 'app/styles/package.js').read_text()
        self.assertIn('${fdKnown ? "" : vdStale(ps)}', source)


if __name__ == '__main__':
    unittest.main()
