"""Fixes from Qodo's third review of the data-reliability layer: hunk-level patch proof, field-level GitHub
fallback, partial annotation reads, Enterprise hosts, saved-risk edge cases and enrich's error wording."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import collect as C, enrich as E, product, qodo_risk, read_chain, risk
from cockpit.adapters import github_change, github_reads
from cockpit.adapters.managed import Client, patch_proof
from cockpit.styles import evidence_limits
from cockpit.util import ROOT, load_config
from tests.test_data_reliability import HEAD, chunk, observed, render_evidence, saved_risk
from tests.test_product import ID
from tests import test_unconnected_repo as unconnected

FACTORS = {'radius': {'level': 'large', 'why': 'w'}, 'damage': {'level': 'high', 'why': 'w'}, 'complexity': {'level': 'high', 'why': 'w'}}


class HunkProofTests(unittest.TestCase):
    def test_when_a_hunk_is_cut_short_after_its_last_change_then_the_patch_stays_unproved(self):
        cut = '@@ -1,3 +1,3 @@\n a\n-b\n+c'   # +/- totals match, but the declared trailing context line is missing
        self.assertIsNone(patch_proof(observed(chunk(cut, total=len(cut.encode()))), {'additions': 1, 'deletions': 1}))
        full = cut + '\n d\n'
        self.assertEqual(patch_proof(observed(chunk(full, total=len(full.encode()))), {'additions': 1, 'deletions': 1})['method'], 'line_counts')

    def test_when_text_follows_the_last_hunk_then_the_patch_stays_unproved(self):
        extra = '@@ -1 +1 @@\n-b\n+c\njunk\n'
        self.assertIsNone(patch_proof(observed(chunk(extra, total=len(extra.encode()))), {'additions': 1, 'deletions': 1}))


class SavedRiskTests(unittest.TestCase):
    def pr(self, n):
        url = f'https://github.com/org/repo/pull/{n}'
        return {'key': f'org/repo#{n}', 'head_sha': HEAD, 'url': url,
                'qodo_risk': {'state': 'observed', 'request': {'pr_url': url, 'repository_id': '42'}, 'response': {**saved_risk(), 'pr_url': url}}}

    def test_when_both_prs_have_saved_risk_then_a_row_naming_both_still_counts(self):
        shared = {'component': 'Both PRs together', 'prs': ['org/repo#1', 'org/repo#2'], 'factors': FACTORS}
        alone = {'component': 'PR 1 alone', 'prs': ['org/repo#1'], 'factors': FACTORS}
        out = risk.assess({'prs': [self.pr(1), self.pr(2)], 'impact': [shared, alone]})
        names = [s['component'] for s in out['scenarios']]
        self.assertIn('Both PRs together', names)
        self.assertNotIn('PR 1 alone', names)
        self.assertEqual(out['level'], 'high')

    def test_when_a_failed_attempt_keeps_a_risk_object_then_it_is_failed_not_observed(self):
        self.assertEqual(qodo_risk.state({**saved_risk(), 'run': {'status': 'failed'}}), 'failed')
        self.assertEqual(qodo_risk.state(saved_risk(status='failed')), 'failed')
        self.assertEqual(qodo_risk.state(saved_risk()), 'observed')
        pr = self.pr(1)
        pr['qodo_risk']['state'] = qodo_risk.state({**saved_risk(), 'run': {'status': 'failed'}})
        self.assertFalse(qodo_risk.summary(pr)['used'])


class AnnotationTests(unittest.TestCase):
    RUNS = [{'id': '1', 'name': 'a', 'output': {'annotations_count': 1}}, {'id': '2', 'name': 'b', 'output': {'annotations_count': 1}}]

    def test_when_a_later_run_fails_then_the_earlier_annotations_are_kept(self):
        def read(identity, args):
            if '/2/' in args[0]:
                raise github_reads.GitHubReadError('HTTP 502')
            return [{'path': 'a.py', 'start_line': 1, 'message': 'm'}]
        with mock.patch.object(github_reads, 'usable'), mock.patch.object(github_reads, '_json', side_effect=read):
            with self.assertRaises(github_reads.PartialRead) as e:
                github_reads.annotations(ID, {}, {}, self.RUNS)
        self.assertEqual([a['path'] for a in e.exception.items], ['a.py'])
        self.assertIn('1 of 2 check runs', str(e.exception))

    def test_when_the_reserve_is_crossed_part_way_then_the_read_stops_before_the_next_run(self):
        state = {'core': {'remaining': github_reads.MIN_REMAINING, 'limit': 5000}}
        with mock.patch.object(github_reads, 'usable'), mock.patch.object(github_reads, '_json', return_value=[{'path': 'a.py'}]) as j:
            with self.assertRaises(github_reads.PartialRead) as e:
                github_reads.annotations(ID, {}, state, self.RUNS)
        self.assertEqual((j.call_count, len(e.exception.items)), (1, 1))
        self.assertIn('rate limit nearly spent', str(e.exception))

    def test_when_github_change_reads_annotations_part_way_then_the_section_keeps_them_incomplete(self):
        t = unconnected.UnconnectedRepoTests()
        patches = t.github()[:-1] + [mock.patch.object(github_reads, 'annotations', side_effect=github_reads.PartialRead('HTTP 502', [{'path': 'a.py'}]))]
        section = t.change(patches)['read_evidence']['sections']['annotations']
        self.assertEqual((section['status'], section['complete'], len(section['items'])), ('bounded', False, 1))


class HostAndPatchTests(unittest.TestCase):
    def test_when_gh_holds_a_login_for_an_enterprise_host_then_it_is_read_as_github(self):
        with mock.patch.object(github_reads, 'logged_in', return_value=True) as login:
            self.assertEqual(github_change._identity('o/r', 'code.corp')['provider'], 'github')
            self.assertIsNone(github_change._identity('o/r', 'gitlab.com')['provider'])
        login.assert_called_once_with('code.corp')
        with mock.patch.object(github_reads, 'logged_in', return_value=False):
            self.assertIsNone(github_change._identity('o/r', 'code.corp')['provider'])

    def test_when_github_omits_a_large_files_patch_then_the_full_diff_supplies_it(self):
        t = unconnected.UnconnectedRepoTests()
        lists = {**unconnected.LISTS, 'pulls/9/files': [{'filename': 'a.py', 'status': 'modified', 'additions': 1, 'deletions': 1}]}
        patches = [p for p in t.github() if p.attribute != 'listed']
        patches += [mock.patch.object(github_reads, 'listed', side_effect=lambda identity, path, state: lists[path]),
                    mock.patch.object(github_reads, 'diff', return_value={'a.py': unconnected.PATCH})]
        evidence = t.change(patches)['files'][0]['patch_evidence']
        self.assertEqual((evidence['complete'], evidence['source']), (True, 'github'))
        self.assertEqual([a['ok'] for a in evidence['attempts']], [False, False, True])


class FieldFallbackTests(unittest.TestCase):
    def test_when_qodo_reads_the_files_and_comments_short_then_github_supplies_them(self):
        short = {'items': [], 'complete': False, 'status': 'bounded', 'error': 'cut short'}
        ok = {'items': [], 'complete': True, 'status': 'observed'}
        evidence = {'files': dict(short), 'comments': dict(short), 'inline_comments': dict(ok), 'reviews': dict(ok),
                    'checks': dict(ok), 'statuses': dict(ok), 'annotations': dict(ok)}
        rows = {'pulls/1/files': [{'filename': 'big.bin', 'additions': 0, 'deletions': 0}, {'filename': 'a.py', 'additions': 3, 'deletions': 0}],
                'issues/1/comments': [{'body': 'hi'}]}
        with mock.patch.object(github_reads, 'listed', side_effect=lambda identity, path, state: rows[path]) as listed:
            read_chain.sections(Client.__new__(Client), ID, {'number': 1, 'head_sha': HEAD}, evidence)
        self.assertEqual(sorted(c.args[1] for c in listed.call_args_list), ['issues/1/comments', 'pulls/1/files'])
        files = evidence['files']
        self.assertEqual((files['source'], files['complete'], [a['via'] for a in files['attempts']]), ('github', True, ['codebase', 'github']))
        self.assertEqual([f['patch_available'] for f in files['items']], [False, True])
        self.assertEqual((evidence['comments']['source'], evidence['reviews']['source']), ('github', 'codebase'))


class EvidenceDialogTests(unittest.TestCase):
    def test_when_the_github_fallback_fails_then_the_dialog_shows_why_and_that_it_can_be_fixed_here(self):
        section = {'items': [], 'complete': False, 'status': 'permission_limited', 'note': "Qodo's GitHub app can't read commit statuses",
                   'attempts': [{'via': 'codebase', 'ok': False, 'error': '403'}, {'via': 'github', 'ok': False, 'error': 'gh is not installed'}]}
        sections = {'files': {'items': [], 'complete': True, 'status': 'observed'}, 'statuses': section}
        limits = evidence_limits({'prs': [{'key': 'org/repo#1', 'read_evidence': {'sections': sections}, 'files': []}]})
        self.assertEqual(limits['prs'][0]['sections'][1]['tried'], [{'via': 'github', 'error': 'gh is not installed'}])
        summary, html = render_evidence(limits, '[evSummary(), evPr(EVL.prs[0])]')
        self.assertIn('Then GitHub (your gh): gh is not installed; fix it here and refresh', html)
        self.assertIn('fix that here and refresh', summary[2])


class QodoNoteTests(unittest.TestCase):
    def test_when_only_a_scanner_or_the_agent_found_something_then_the_note_says_qodo_never_reviewed(self):
        for finding in ({'scanner': {'name': 'semgrep'}}, {'source': 'agent'}):
            self.assertEqual(product.qodo_note({'findings': [finding], 'qodo_source': None}), 'No Qodo review of this commit')


class EnrichErrorTests(unittest.TestCase):
    def test_when_a_normalizer_fails_then_the_warning_names_the_code_line_and_allows_an_enrich_bug(self):
        warnings = []
        self.assertIsNone(E._guard('impact', warnings, lambda: {}['missing']))
        self.assertIn('KeyError', warnings[0])
        self.assertIn('at test_review_round_three.py:', warnings[0])
        self.assertIn('this is a bug in enrich, not your input', warnings[0])

    def session(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        sessions, C.SESSIONS = C.SESSIONS, tmp / 'sessions'
        self.addCleanup(setattr, C, 'SESSIONS', sessions)
        cfg = load_config()
        shutil.copytree(ROOT / 'fixtures' / 'demo-memory', tmp / 'mem')
        cfg['memory'] = {'amr': str(tmp / 'mem/amr'), 'okf': str(tmp / 'mem/okf'), 'auto_commit': False}
        _, sdir = C.build(json.loads((ROOT / 'fixtures' / 'demo-prs.json').read_text())['prs'], cfg, demo=True, session='bh', reviewer_login='x')
        E.enrich(sdir, json.loads((ROOT / 'fixtures' / 'demo-enrich.json').read_text()))
        return sdir

    def test_when_part_of_a_behavior_sketch_is_left_out_then_the_saved_sketch_is_kept(self):
        sdir = self.session()
        before = json.loads((sdir / 'review-data.json').read_text())['behavior']
        self.assertTrue(before and before.get('files'))
        res = E.enrich(sdir, {'behavior': {'files': 7}})
        self.assertIn('behavior not saved: fix the errors above and run enrich again', res['warnings'])
        self.assertEqual(json.loads((sdir / 'review-data.json').read_text())['behavior'], before)


    def test_when_agent_findings_are_malformed_then_the_save_is_rejected_with_their_own_message(self):
        sdir = self.session()
        before = (sdir / 'review-data.json').read_text()
        key = json.loads(before)['prs'][0]['key']
        good = {'category': 'bug', 'severity': 'high', 'path': 'a.py', 'line': 3, 'title': 'New', 'body': 'b'}
        for bad, message in ((good, 'Agent findings must be an array.'), ([good, 'x'], 'Agent finding 1 must be an object.')):
            with self.subTest(bad=bad):
                with self.assertRaisesRegex(ValueError, message):
                    E.enrich(sdir, {'prs': {key: {'findings': bad}}, 'story': []})
                self.assertEqual((sdir / 'review-data.json').read_text(), before)


class RefreshFindingsTests(unittest.TestCase):
    GOOD = {'category': 'bug', 'severity': 'high', 'path': 'a.py', 'title': 'Saved', 'body': 'b'}

    def agent(self, sdir, key, ids=False):
        pr = next(p for p in json.loads((sdir / 'review-data.json').read_text())['prs'] if p['key'] == key)
        return [((f['id'],) if ids else ()) + (f['title'], f['path'], f['line']) for f in pr['findings'] if f.get('source') == 'agent']

    def test_when_a_refresh_reapplies_string_line_numbers_then_they_normalize_and_keep_the_finding_id(self):
        sdir = EnrichErrorTests.session(self)
        key = json.loads((sdir / 'review-data.json').read_text())['prs'][0]['key']
        E.enrich(sdir, {'prs': {key: {'findings': [{**self.GOOD, 'line': 3}]}}})
        [(fid, *saved)] = self.agent(sdir, key, ids=True)
        self.assertEqual(saved, ['Saved', 'a.py', 3])
        res = E.enrich(sdir, {'prs': {key: {'findings': [{**self.GOOD, 'line': '3'}]}}}, reapply=True)   # an older save's "3"
        self.assertEqual(self.agent(sdir, key, ids=True), [(fid, 'Saved', 'a.py', 3)])
        self.assertFalse([w for w in res['warnings'] if 'findings' in w])

    def test_when_a_saved_line_is_a_non_ascii_digit_then_a_refresh_keeps_it_file_level(self):
        sdir = EnrichErrorTests.session(self)
        key = json.loads((sdir / 'review-data.json').read_text())['prs'][0]['key']
        for line in ('\u00b2', '\u0663', '1.5'):   # "²" and Arabic-Indic 3 pass str.isdigit() but aren't ints to convert
            with self.subTest(line=line):
                res = E.enrich(sdir, {'prs': {key: {'findings': [{**self.GOOD, 'line': line}]}}}, reapply=True)
                self.assertEqual(self.agent(sdir, key), [('Saved', 'a.py', None)])
                self.assertIn(f'stale after refresh: prs.{key}.findings[0]: line must be a positive integer or null. Kept as a file-level finding.', res['warnings'])

    def test_when_a_refresh_reapplies_a_removed_pr_with_malformed_findings_then_the_rest_stays_and_it_warns(self):
        sdir = EnrichErrorTests.session(self)
        key = json.loads((sdir / 'review-data.json').read_text())['prs'][0]['key']
        payload = {'prs': {'org/gone#9': {'findings': 'not a list'}, key: {'findings': [{**self.GOOD, 'line': 4}]}}}
        res = E.enrich(sdir, payload, reapply=True)
        self.assertIn('stale after refresh: org/gone#9 is no longer in the package; its saved enrichment was left out', res['warnings'])
        self.assertEqual(self.agent(sdir, key), [('Saved', 'a.py', 4)])

    def test_when_a_refresh_reapplies_malformed_in_scope_findings_then_it_keeps_what_it_can_and_warns(self):
        sdir = EnrichErrorTests.session(self)
        key = json.loads((sdir / 'review-data.json').read_text())['prs'][0]['key']
        res = E.enrich(sdir, {'prs': {key: {'findings': [{**self.GOOD, 'line': 2}, 'x', {**self.GOOD, 'title': 'Odd', 'line': 'abc'}]}}}, reapply=True)
        self.assertEqual(self.agent(sdir, key), [('Saved', 'a.py', 2), ('Odd', 'a.py', None)])
        where = f'stale after refresh: prs.{key}.findings'
        self.assertIn(f'{where}[1]: not an object; left out', res['warnings'])
        self.assertIn(f'{where}[2]: line must be a positive integer or null. Kept as a file-level finding.', res['warnings'])

    def test_when_a_product_refresh_reapplies_an_older_enrich_json_then_the_findings_survive(self):
        from tests import test_product_enrich_refresh as refresh
        helper = refresh.ProductEnrichRefreshTests()
        with helper.session() as (root, sd, cfg, read):
            (sd / 'enrich.json').write_text(json.dumps({'prs': {refresh.KEY: {'findings': [{**self.GOOD, 'line': '3'}]},
                                                                 'org/gone#9': {'findings': [7]}}}))
            helper.run_cli(['--product', 'refresh', '--session', 's'])
            self.assertEqual(self.agent(sd, refresh.KEY), [('Saved', 'a.py', 3)])


if __name__ == '__main__':
    unittest.main()
