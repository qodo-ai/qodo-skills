"""Read-safety fixes from Qodo's review of the data-reliability layer: where GitHub may be read and with which
credentials, complete pagination and diff paths, and saved-risk answers that can't break or mislead Merge Risk."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import qodo_risk, read_chain, risk, widget_schema
from cockpit.adapters import github_change, github_reads
from cockpit.adapters.managed import Client, ReadError
from tests.test_product import HEAD, ID, fixture

ENV = {'GH_TOKEN': 't1', 'GITHUB_TOKEN': 't2', 'GH_ENTERPRISE_TOKEN': 't3', 'GITHUB_ENTERPRISE_TOKEN': 't4', 'KEEP': 'yes'}


def ran(identity):
    with mock.patch('shutil.which', return_value='/usr/bin/gh'), mock.patch.dict(os.environ, ENV), \
         mock.patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, '{}', '')) as run:
        github_reads._run(identity, ['rate_limit'])
    return run.call_args.kwargs['env']


class CredentialTests(unittest.TestCase):
    def test_a_host_only_the_pr_link_named_never_gets_an_environment_token(self):
        env = ran({'repo': 'o/r', 'provider_host': 'github.attacker.example', 'host_verified': False})
        self.assertEqual({k for k in ENV if k in env}, {'KEEP'})

    def test_github_com_and_hosts_qodo_identified_keep_the_users_setup(self):
        self.assertIsNone(ran({'repo': 'o/r', 'provider_host': 'github.com', 'host_verified': False}))
        self.assertIsNone(ran({'repo': 'o/r', 'provider_host': 'ghe.corp', 'host_verified': True}))
        self.assertIsNone(ran({'repo': 'o/r', 'provider_host': 'ghe.corp'}))   # a read chain on a Qodo identity


class HostTests(unittest.TestCase):
    def test_every_gh_call_names_its_host_so_gh_host_cant_redirect_it(self):
        for host in ('github.com', 'ghe.corp'):
            with mock.patch('shutil.which', return_value='/usr/bin/gh'), mock.patch.dict(os.environ, {'GH_HOST': 'ghe.other'}), \
                 mock.patch('subprocess.run', return_value=subprocess.CompletedProcess([], 0, '{}', '')) as run:
                github_reads._run({'repo': 'o/r', 'provider_host': host}, ['rate_limit'])
            self.assertEqual(run.call_args.args[0][:4], ['gh', 'api', '--hostname', host])


class GitHubReadTests(unittest.TestCase):
    def test_commit_statuses_read_every_page(self):
        with mock.patch.object(github_reads, 'usable'), mock.patch.object(github_reads, '_json', return_value=[{'context': f'c{i}', 'state': 'success'} for i in range(130)]) as j:
            rows = github_reads.statuses(ID, {'head_sha': HEAD}, {})
        self.assertEqual(len(rows), 130)
        self.assertIn('--paginate', j.call_args.args[1])

    def test_diff_paths_come_from_the_file_lines(self):
        text = ('diff --git a/x b/y b/x b/y\n--- a/x b/y\n+++ b/x b/y\n@@ -1 +1 @@\n-x\n+y\n'
                'diff --git "a/tab\\there" "b/tab\\there"\n--- "a/tab\\there"\n+++ "b/tab\\there"\n@@ -1 +1 @@\n-1\n+2\n'
                'diff --git a/gone.py b/gone.py\ndeleted file mode 100644\n--- a/gone.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-bye\n'
                'diff --git a/d.py b/d.py\n--- a/d.py\n+++ b/d.py\n@@ -1 +1 @@\n--- a removed line that looks like a header\n+-- new\n')
        with mock.patch.object(github_reads, '_run', return_value=text), mock.patch.object(github_reads, 'usable'):
            out = github_reads.diff(ID, {'number': 1}, {})
        self.assertEqual(set(out), {'x b/y', 'tab\there', 'gone.py', 'd.py'})
        spaced = 'diff --git a/docs/a b.md b/docs/a b.md\n--- a/docs/a b.md\t\n+++ b/docs/a b.md\t\n@@ -1 +1 @@\n-a\n+b\n'   # git's TAB after a path with a space
        with mock.patch.object(github_reads, '_run', return_value=spaced), mock.patch.object(github_reads, 'usable'):
            self.assertEqual(list(github_reads.diff(ID, {'number': 1}, {})), ['docs/a b.md'])
        self.assertEqual(out['d.py'], '@@ -1 +1 @@\n--- a removed line that looks like a header\n+-- new\n')

    def test_annotations_are_not_complete_when_the_check_runs_arent(self):
        evidence = {'checks': {'items': [{'id': '1'}], 'complete': False, 'status': 'bounded'},
                    'statuses': {'items': [], 'complete': True, 'status': 'observed'},
                    'annotations': {'items': [], 'complete': False, 'status': 'bounded'}}
        with mock.patch.object(github_reads, 'checks', side_effect=github_reads.GitHubReadError('rate limit')), \
             mock.patch.object(github_reads, 'annotations', return_value=[]) as ann:
            read_chain.sections(Client.__new__(Client), ID, {'number': 1, 'head_sha': HEAD}, evidence)
        ann.assert_not_called()
        self.assertFalse(evidence['annotations']['complete'])
        self.assertIn("Check runs weren't read in full", evidence['annotations']['attempts'][-1]['error'])
        got = widget_schema._qodo(widget_schema.load()['fields']['pr.annotations'], {'read_evidence': {'sections': evidence}})
        self.assertEqual(got['state'], 'unavailable')   # never "none exist"


class FallbackScopeTests(unittest.TestCase):
    def change(self, qodo, ref=('org/room', 9, None)):
        with mock.patch.object(Client, 'read', side_effect=qodo), mock.patch.object(github_change, 'change', return_value={'key': 'gh'}) as gh:
            try:
                return Client().change(*ref), gh
            except ReadError as e:
                return e, gh

    def test_an_ambiguous_or_cut_short_search_never_guesses_a_github_repository(self):
        for answer in ({'repos': [{'full_name': 'org/room', 'provider': 'github', 'html_url': 'https://github.com/org/room'},
                                  {'full_name': 'org/room', 'provider': 'github', 'html_url': 'https://ghe.corp/org/room'}]},
                       {'repos': [], 'truncated': True}):
            result, gh = self.change(lambda g, t, **a: answer if t == 'search-repos' else fixture(g, t, **a))
            self.assertIsInstance(result, ReadError)
            gh.assert_not_called()

    def test_a_repository_not_in_the_workspace_is_read_from_github(self):
        result, gh = self.change(lambda g, t, **a: {'repos': []} if t == 'search-repos' else fixture(g, t, **a))
        self.assertEqual(result, {'key': 'gh'})
        self.assertIn('not connected', gh.call_args.kwargs['reason'])
        self.assertNotIn('identity', gh.call_args.kwargs)

    def test_a_repository_qodo_identified_falls_back_at_its_own_host_and_provider(self):
        def qodo(group, tool, **args):
            if tool == 'search-repos':
                return {'repos': [{'full_name': 'grp/room', 'provider': 'gitlab', 'html_url': 'https://gitlab.corp/grp/room'}]}
            raise ReadError(f'{group}/{tool}: MT-UPSTREAM-DOWN')
        result, gh = self.change(qodo, ('grp/room', 9, None))
        self.assertEqual(gh.call_args.kwargs['identity']['provider_host'], 'gitlab.corp')
        with mock.patch.object(Client, 'read', side_effect=qodo):
            pr = Client().change('grp/room', 9)
        self.assertIn('No GitHub fallback for a gitlab repository', pr['collection_error'])


def saved(**over):
    assessment = {'status': 'complete', 'risk_level': 'medium', 'risk_range': {'lower': 'medium', 'upper': 'medium'},
                  'snapshot': {'head_sha': HEAD, 'repository_id': '42'}, 'summary': 's',
                  'blast_radius': {'level': 'medium', 'reasons': ['r']}, 'potential_damage': {'level': 'high', 'reasons': ['d']},
                  'behavioral_complexity': {'level': 'low', 'reasons': ['c']}, 'groups': [], **over.pop('risk', {})}
    return {'key': 'o/r#1', 'head_sha': HEAD, 'identity': {'provider': 'github', 'repo': 'o/r'}, 'qodo_risk': {
        'state': 'observed', 'request': {'pr_url': 'https://github.com/o/r/pull/1', 'repository_id': '42', 'head_sha': HEAD},
        'response': {'pr_url': 'https://github.com/o/r/pull/1', 'freshness': 'unverified', 'risk': assessment, **over}}}


class SavedRiskTests(unittest.TestCase):
    def test_an_answer_for_another_pr_or_repository_is_not_used(self):
        self.assertTrue(qodo_risk.summary(saved())['used'])
        other_pr = qodo_risk.summary(saved(pr_url='https://github.com/o/r/pull/2'))
        self.assertEqual((other_pr['used'], other_pr['why_not']), (False, 'Saved for another PR or repository'))
        self.assertFalse(qodo_risk.summary(saved(risk={'snapshot': {'head_sha': HEAD, 'repository_id': '99'}}))['used'])

    def test_an_older_attempt_is_shown_but_never_replaces_the_review(self):
        for over in ({'freshness': 'historical'}, {'is_latest_attempt': False}):
            s = qodo_risk.summary(saved(**over))
            self.assertEqual((s['used'], s['why_not']), (False, "Qodo's saved assessment for this commit isn't its latest"))
        self.assertTrue(qodo_risk.summary(saved(freshness='unverified', is_latest_attempt=True))['used'])

    def test_malformed_or_unexpected_saved_values_dont_break_merge_risk(self):
        for bad in ({'blast_radius': 'large', 'potential_damage': ['high'], 'limitations': 'one'},
                    {'blast_radius': {'level': 'huge'}, 'potential_damage': {'level': 'catastrophic'}},
                    {'risk_level': 'severe', 'risk_range': {'lower': 'zero', 'upper': 'max'}},
                    {'risk_level': None, 'risk_range': {'lower': 'high', 'upper': 'low'}}, {'recommendation': 'x', 'snapshot': 'y'}):
            with self.subTest(bad):
                pr = saved(risk={**bad, 'snapshot': bad.get('snapshot', {'head_sha': HEAD, 'repository_id': '42'})})
                qodo_risk.summary(pr)
                for s in qodo_risk.scenarios(pr, 0):
                    self.assertIn(s['factors']['radius']['level'], ('small', 'medium', 'large', 'unknown'))
                    self.assertTrue(s['range'] is None or s['range'][0] in risk.LEVELS)
                risk.assess({'prs': [pr], 'impact': []})   # no KeyError or ValueError

    def test_a_qodo_scenario_carries_the_impact_its_table_explanation_shows(self):
        [s] = qodo_risk.scenarios(saved(), 0)
        self.assertEqual(s['impact'], risk.T1['medium'][risk.SCALES['damage'].index('high')])

    def test_github_gives_the_repository_id_when_the_change_context_omits_it(self):
        pr = {'key': 'o/r#1', 'url': 'https://github.com/o/r/pull/1', 'head_sha': HEAD, 'identity': {'provider': 'github', 'repo': 'o/r', 'provider_host': 'github.com'}}
        client = mock.MagicMock()
        client.read.return_value = saved()['qodo_risk']['response']
        with mock.patch.object(qodo_risk, 'available', return_value=True), mock.patch.object(github_reads, 'repository_id', return_value='42'):
            qodo_risk.read(client, pr, {'change': {}})
        self.assertEqual(client.read.call_args.kwargs['repository_id'], '42')
        self.assertEqual(pr['qodo_risk']['state'], 'observed')


class AgentDataTests(unittest.TestCase):
    def test_the_findings_review_needs_what_its_page_loads(self):
        pr = {'key': 'o/a#1', 'repo': 'o/a', 'number': 1}
        def state(files):
            with tempfile.TemporaryDirectory() as tmp:
                sd = Path(tmp)
                (sd / 'triage').mkdir()
                for name, body in files.items():
                    (sd / 'triage' / name).write_text(body if isinstance(body, str) else json.dumps(body))
                return widget_schema.validate({'prs': [pr]}, sd)['widgets']['triage']['fields'][0]['state']
        self.assertEqual(state({'triage-1.json': {}}), 'gap')   # a spec without its page
        self.assertEqual(state({'findings-1.json': {'findings': [{'id': 'f', 'attribution_status': 'pending'}]}}), 'gap')   # open findings, no page
        self.assertEqual(state({'findings-1.json': {'review_session': {'status': 'completed'}, 'findings': []}}), 'valid')   # nothing to triage
        self.assertEqual(state({'triage-1.json': {'pr': {'repo': 'o/z'}}, 'findings-1.json': {'findings': []}}), 'gap')   # another repository's files
        self.assertEqual(state({'triage-1.html': '<html></html>', 'triage-1.json': {}}), 'gap')   # a built page counts only with findings on it

    def test_an_empty_system_reads_as_none_and_absent_stays_a_gap(self):
        state = lambda data: widget_schema.validate({'prs': [], **data})['widgets']['system']['state']
        self.assertEqual(state({'system': {'summary': '', 'components': [], 'contracts': [], 'flows': []}}), 'none')   # what enrich saves for [] or {}
        self.assertEqual(state({}), 'gap')
        self.assertEqual(state({'system': {'contracts': [{'id': 'c'}]}}), 'valid')
        from cockpit.enrich import _shape
        self.assertEqual(_shape({'system': []}, [])['system'], {})

    def test_product_decisions_and_rollback_stay_all_or_nothing_on_a_shape_error(self):
        from cockpit.enrich import _guard
        with self.assertRaisesRegex(ValueError, 'Invalid rollback; saved review unchanged: TypeError'):
            _guard('rollback', [], lambda: None + 1, strict=True)
        warnings = []
        self.assertIsNone(_guard('rollback', warnings, lambda: None + 1))
        self.assertTrue(warnings[0].startswith('rollback not saved'))
        source = (Path(widget_schema.__file__).parent / 'enrich.py').read_text()
        self.assertIn('strict=enabled() and not reapply)', source)
        self.assertIn('set(by_key), strict=enabled() and not reapply)', source)


if __name__ == '__main__':
    unittest.main()
