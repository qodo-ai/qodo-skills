"""The stored widget data schema, its validator, and each Qodo-read field's read chain."""
import copy
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import read_chain, util, widget_schema
from cockpit.adapters import github_reads
from cockpit.adapters.managed import Client, ScopedPermissionDenied
from tests.test_data_reliability import PATCH, chunk
from tests.test_gaps import BUILDER, session
from tests.test_product import HEAD, ID, fixture, page


def default_layout_widgets():
    source = (util.ROOT / 'app/styles/package.js').read_text()
    block = source[source.index('const LDEF = '):source.index('const VIEWDEF')]
    return {w for group in re.findall(r'widgets: \[([^\]]*)\]', block) for w in re.findall(r'"([\w-]+)"', group)}


class SchemaTests(unittest.TestCase):
    def test_every_default_layout_widget_has_a_data_contract(self):
        schema = widget_schema.load()
        self.assertEqual(default_layout_widgets() - set(schema['widgets']), set())
        self.assertEqual(len(schema['widgets']), 15)

    def test_the_schema_checks_itself(self):
        schema = copy.deepcopy(widget_schema.load())
        widget_schema.check(schema)
        for change in (lambda s: s['fields']['brief'].update(source='guess'), lambda s: s['fields']['brief'].update(rule={'type': 'vibes'}),
                       lambda s: s['widgets']['summary']['fields'].append('nope'), lambda s: s['fields']['pr.risk'].update(fallback='nope'),
                       lambda s: s['fields']['brief'].update(purpose='')):
            bad = copy.deepcopy(schema)
            change(bad)
            with self.assertRaises(AssertionError):
                widget_schema.check(bad)

    def test_every_qodo_field_declares_an_ordered_chain_and_every_agent_field_a_step(self):
        for fid, f in widget_schema.load()['fields'].items():
            vias = [s['via'] for s in f['fill']]
            if f['source'] == 'qodo':
                self.assertNotIn('agent', vias, fid)
                if 'github' in vias:
                    self.assertEqual(vias[-1], 'github', fid)   # GitHub is the last resort
            else:
                self.assertIn('agent', vias, fid)

    def test_paths_resolve_list_selectors(self):
        data = {'story': [{'kind': 'brief', 'assets': [1]}, {'kind': 'flow', 'skip': 'x'}]}
        self.assertEqual(widget_schema.resolve(data, 'story[kind=brief].assets'), [1])
        self.assertEqual(widget_schema.resolve(data, 'story[kind=flow].skip'), 'x')
        self.assertIsNone(widget_schema.resolve(data, 'story[kind=nope].assets'))


def sections(**over):
    done = {'complete': True, 'status': 'observed', 'source': 'codebase', 'attempts': [{'via': 'codebase', 'ok': True}]}
    out = {k: dict(done) for k in ('files', 'checks', 'statuses', 'annotations', 'reviews', 'readiness')}
    out.update(over)
    return out


class ValidatorTests(unittest.TestCase):
    PR = {'key': 'o/a#1', 'repo': 'o/a', 'number': 1, 'head_sha': HEAD, 'files_complete': True, 'files': [], 'qodo_source': 'cli',
          'qodo_review': {'status': 'completed', 'review_complete': True, 'commit': HEAD, 'run_id': 'r', 'bounded': False},
          'read_evidence': {'sections': sections()}}

    def widget(self, data, wid, sdir=None):
        return widget_schema.validate(data, sdir)['widgets'][wid]

    def test_a_qodo_field_that_failed_every_step_is_unavailable_with_each_reason(self):
        statuses = {'complete': False, 'status': 'permission_limited', 'gap': 'capability',
                    'attempts': [{'via': 'codebase', 'ok': False, 'error': "Qodo's GitHub app can't read commit statuses"},
                                 {'via': 'github', 'ok': False, 'error': 'GitHub API rate limit exceeded for your gh credentials'}]}
        pr = {**self.PR, 'read_evidence': {'sections': sections(statuses=statuses)}}
        verdict = self.widget({'product': True, 'prs': [pr]}, 'verdict')
        row = next(r for r in verdict['fields'] if r['field'] == 'pr.statuses')
        self.assertEqual((verdict['state'], row['state']), ('unavailable', 'unavailable'))
        self.assertEqual([a['error'] for a in row['attempts']], ["Qodo's GitHub app can't read commit statuses", 'GitHub API rate limit exceeded for your gh credentials'])

    def test_the_source_that_supplied_a_value_is_recorded(self):
        statuses = {'complete': True, 'status': 'observed', 'source': 'github',
                    'attempts': [{'via': 'codebase', 'ok': False, 'error': '403'}, {'via': 'github', 'ok': True}]}
        pr = {**self.PR, 'read_evidence': {'sections': sections(statuses=statuses)}}
        rows = {r['field']: r for r in self.widget({'product': True, 'prs': [pr]}, 'prstable')['fields'] + self.widget({'product': True, 'prs': [pr]}, 'verdict')['fields']}
        self.assertEqual((rows['pr.statuses']['state'], rows['pr.statuses']['supplied_by']), ('valid', 'github'))
        self.assertEqual(rows['pr.checks']['supplied_by'], 'codebase')

    def test_qodo_risk_falls_back_to_the_agents_impact(self):
        pr = {**self.PR, 'qodo_risk': {'state': 'absent'}}
        rsum = self.widget({'prs': [pr]}, 'rsum')
        row = rsum['fields'][0]
        self.assertEqual((rsum['state'], row['field'], row['state'], row['fallback_of']['state']), ('gap', 'pr.risk', 'gap', 'unavailable'))
        self.assertEqual(row['attempts'][0]['error'], 'The Qodo CLI here has no saved-risk read')
        filled = {'prs': [pr], 'impact': [{'prs': ['o/a#1'], 'factors': {'radius': {'level': 'small'}}}]}
        self.assertEqual((self.widget(filled, 'rsum')['state'], self.widget(filled, 'rsum')['fields'][0]['supplied_by']), ('valid', 'agent'))

    def test_gaps_block_only_on_what_the_agent_writes(self):
        statuses = {'complete': False, 'status': 'permission_limited', 'attempts': [{'via': 'codebase', 'ok': False, 'error': '403'}]}
        pr = {**self.PR, 'decisions': [1], 'layers': [1], 'read_evidence': {'sections': sections(statuses=statuses)}, 'files': [{'path': 'a.py', 'hunks': [], 'patch_evidence': {'complete': True, 'items': [{'patch_complete': True}]}}]}
        data = {'product': True, 'prs': [pr], 'system': {'contracts': [{'data': {'fields': [1]}}], 'contracts_with_data': ['c'], 'flows': [1], 'costs': [1], 'boundaries': [1]}, 'impact': [{'factors': {'radius': {'level': 'low'}}}],
                'story': [{'kind': 'brief', 'assets': [1]}, {'kind': 'flow', 'answers': [1], 'decisions': [1], 'contracts': [1]}]}
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'sessions').mkdir()
            sd = session(Path(tmp) / 'sessions', data, builder=BUILDER, triage=(1,))   # a builder file the page can draw
            from cockpit.gaps import gaps, unavailable
            self.assertEqual(gaps(sd), [])
            self.assertEqual([r['widget'] for r in unavailable(sd)], ['Commit statuses (o/a#1)'])
            run = subprocess.run([__import__('sys').executable, '-B', '-m', 'cockpit', 'gaps', '--session', sd.name], cwd=util.ROOT, capture_output=True, text=True,
                                 env={**__import__('os').environ, 'REVIEW_COCKPIT_HOME': tmp})
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn('Unavailable: Overview › Commit statuses (o/a#1): codebase: 403', run.stdout)

    def test_the_page_carries_each_widgets_state(self):
        from cockpit.widget_schema import for_page
        out = for_page({'prs': [self.PR]})
        self.assertEqual(out['widgets']['prstable']['state'], 'valid')
        self.assertEqual(out['fields']['pr.statuses']['fill'][-1]['via'], 'github')
        self.assertIn('pr.impact', out['fields'])   # a fallback's contract travels with the field it backs


class ReadChainTests(unittest.TestCase):
    def change(self, refuse_statuses=True, provider='github'):
        identity = {**ID, 'provider': provider}
        def read(group, tool, **args):
            if tool == 'search-repos':
                return {'repos': [{'full_name': identity['repo'], 'provider': provider, 'html_url': identity['repository_url']}]}
            if tool == 'read-review-data' and args['kind'] == 'statuses' and refuse_statuses:
                raise ScopedPermissionDenied('codebase/read-review-data: provider permission limited (403)')
            if tool == 'read-review-data' and args['kind'] == 'files':
                return page([{'filename': 'a.py', 'additions': 1, 'deletions': 1, 'patch_available': True}])
            if tool == 'read-review-data' and args['kind'] == 'patch':
                return page([chunk(PATCH)], complete=None)
            return fixture(group, tool, **args)
        return read

    def test_statuses_refused_by_qodo_come_from_github(self):
        gh = mock.MagicMock(return_value=[{'context': 'ci/jenkins', 'state': 'failure', 'target_url': 'https://ci/1'}])
        with mock.patch.object(Client, 'read', side_effect=self.change()), mock.patch.object(github_reads, 'statuses', gh):
            pr = Client().change('org/repo', 1)
        section = pr['read_evidence']['sections']['statuses']
        self.assertEqual((section['source'], section['complete'], [a['via'] for a in section['attempts']]), ('github', True, ['codebase', 'github']))
        self.assertIn({'context': 'ci/jenkins', 'state': 'failure', 'target_url': 'https://ci/1', 'name': 'ci/jenkins', 'url': 'https://ci/1'},
                      [{k: c.get(k) for k in ('context', 'state', 'target_url', 'name', 'url')} for c in pr['checks']])   # a failing status now reaches the verdict

    def test_every_step_failing_keeps_each_reason(self):
        with mock.patch.object(Client, 'read', side_effect=self.change()), \
             mock.patch.object(github_reads, '_run', side_effect=github_reads.GitHubReadError('gh api rate_limit: HTTP 401')):
            pr = Client().change('org/repo', 1)
        section = pr['read_evidence']['sections']['statuses']
        self.assertEqual(section['status'], 'permission_limited')
        self.assertEqual([(a['via'], a['ok']) for a in section['attempts']], [('codebase', False), ('github', False)])
        self.assertIn('HTTP 401', section['attempts'][1]['error'])

    def test_other_providers_have_no_github_step(self):
        with mock.patch.object(Client, 'read', side_effect=self.change(provider='gitlab')), mock.patch('subprocess.run') as run:
            pr = Client().change('org/repo', 1)
        self.assertEqual(pr['read_evidence']['sections']['statuses']['attempts'][1]['error'], 'No GitHub fallback for a gitlab repository')
        run.assert_not_called()

    def test_the_rate_limit_is_checked_once_and_respected(self):
        state = {}
        with mock.patch.object(github_reads, '_json', return_value={'resources': {'core': {'limit': 5000, 'remaining': 20, 'reset': 0}}}) as j:
            for _ in range(2):
                with self.assertRaisesRegex(github_reads.GitHubReadError, 'rate limit nearly spent: 20 of 5000'):
                    github_reads.statuses(ID, {'head_sha': HEAD, 'number': 1}, state)
        self.assertEqual(j.call_count, 1)

    def test_an_unproved_patch_is_proved_from_the_next_step(self):
        truncated = page([chunk('@@ -1 +1 @@\n-old\n+new\n', total=999)], complete=None)   # fewer bytes than the server has
        def read(group, tool, **args):
            if tool == 'get-pr':
                return {'diff': [{'path': 'a.py', 'patch': PATCH}]}
            if tool == 'read-review-data' and args['kind'] == 'patch':
                return truncated
            return self.change(refuse_statuses=False)(group, tool, **args)
        with mock.patch.object(Client, 'read', side_effect=read), mock.patch.object(github_reads, '_run') as gh:
            pr = Client().change('org/repo', 1)
        evidence = pr['files'][0]['patch_evidence']
        self.assertEqual((evidence['complete'], evidence['source'], evidence['proof']['method']), (True, 'codebase', 'line_counts'))
        self.assertEqual([a['read'] for a in evidence['attempts']], ['codebase read-review-data kind=patch', 'codebase get-pr include_diff=true'])
        gh.assert_not_called()

    def test_github_diff_splits_per_file(self):
        text = ('diff --git a/a.py b/a.py\nindex 1..2 100644\n--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n'
                'diff --git a/b.py b/c.py\nsimilarity index 90%\n--- a/b.py\n+++ b/c.py\n@@ -1 +1 @@\n-x\n+y\n')
        with mock.patch.object(github_reads, '_run', return_value=text), mock.patch.object(github_reads, 'usable'):
            out = github_reads.diff(ID, {'number': 1}, {})
        self.assertEqual(out, {'a.py': '@@ -1 +1 @@\n-old\n+new\n', 'c.py': '@@ -1 +1 @@\n-x\n+y\n'})


NA = {'items': [], 'complete': None, 'status': 'not_applicable', 'why': 'not a PR yet'}


class NoneStateTests(unittest.TestCase):
    BRANCH = {'key': 'o/r@feat', 'kind': 'branch', 'files_complete': True,
              'files': [{'path': 'a.py', 'patch_evidence': {'status': 'observed', 'complete': True, 'source': 'local_git', 'items': [{'patch_complete': True}]}}],
              'read_evidence': {'sections': {'files': {'items': [], 'complete': True, 'status': 'observed', 'source': 'local_git'},
                                             **{k: dict(NA) for k in ('checks', 'statuses', 'annotations', 'reviews', 'readiness')}}}}

    def rows(self, data, wid):
        w = widget_schema.validate(data)['widgets'][wid]
        return w['state'], {r['field']: r for r in w['fields']}

    def test_written_empty_is_none_and_absent_stays_a_gap(self):
        state, rows = self.rows({'prs': [], 'story': [{'kind': 'brief', 'assets': []}]}, 'assets')
        self.assertEqual((state, rows['brief.assets']['state'], rows['brief.assets']['none_why']), ('none', 'none', 'The review recorded that none exist'))
        self.assertEqual(self.rows({'prs': [], 'story': [{'kind': 'brief'}]}, 'assets')[1]['brief.assets']['state'], 'gap')
        self.assertEqual(self.rows({'prs': [], 'story': [{'kind': 'brief'}]}, 'summary')[0], 'valid')
        self.assertEqual(self.rows({'prs': [], 'story': []}, 'summary')[0], 'gap')   # brief has no none_when: empty is never "none" for it

    def test_reads_that_dont_apply_to_a_branch_are_none_with_their_record(self):
        state, rows = self.rows({'product': True, 'prs': [self.BRANCH]}, 'verdict')
        self.assertEqual(state, 'valid')   # patches were read; nothing else exists for a branch
        for f in ('pr.checks', 'pr.statuses', 'pr.annotations', 'pr.reviews'):
            self.assertEqual(rows[f]['state'], 'none', f)
        self.assertEqual(rows['pr.statuses']['none_why'], 'not a PR yet')
        self.assertEqual(rows['pr.statuses']['attempts'][0]['error'], 'read not_applicable')   # kept for the record
        # a branch's findings come from its local review: before it runs, an empty state with Run local review, never none
        self.assertEqual(rows['pr.findings']['state'], 'awaiting_local')
        self.assertEqual(self.rows({'product': True, 'prs': [self.BRANCH]}, 'triage')[0], 'valid')

    def test_a_failed_read_is_never_none(self):
        pr = copy.deepcopy(self.BRANCH)
        del pr['kind']
        for status in ('permission_limited', 'unavailable', 'bounded', 'malformed'):
            pr['read_evidence']['sections']['statuses'] = {'items': [], 'complete': False, 'status': status, 'error': 'boom'}
            self.assertEqual(self.rows({'product': True, 'prs': [pr]}, 'verdict')[1]['pr.statuses']['state'], 'unavailable', status)
        schema = copy.deepcopy(widget_schema.load())
        schema['fields']['pr.statuses']['none_when'] = {'status': ['permission_limited']}
        with self.assertRaisesRegex(AssertionError, 'never a failed one'):
            widget_schema.check(schema)

    def test_a_complete_read_with_nothing_in_it_is_none(self):
        pr = copy.deepcopy(self.BRANCH)
        del pr['kind']
        pr['read_evidence']['sections']['annotations'] = {'items': [], 'complete': True, 'status': 'observed', 'source': 'codebase'}
        row = self.rows({'product': True, 'prs': [pr]}, 'verdict')[1]['pr.annotations']
        self.assertEqual((row['state'], row['none_why']), ('none', 'None exist: the read was complete and returned no check annotations'))

    def test_qodo_risk_on_a_branch_still_falls_back_to_the_agents_impact(self):
        state, rows = self.rows({'prs': [self.BRANCH]}, 'rsum')
        self.assertEqual((state, rows['pr.risk']['state'], rows['pr.risk']['fallback_of']['state']), ('gap', 'gap', 'none'))

    def test_a_flow_skip_makes_its_widgets_none(self):
        data = {'prs': [], 'story': [{'kind': 'flow', 'skip': 'config only'}]}
        for wid in ('bhv', 'bdec', 'bcon'):
            self.assertEqual(self.rows(data, wid)[0], 'none', wid)

    def test_when_a_flow_has_hops_but_no_answers_then_primary_behaviors_is_a_gap(self):
        data = {'prs': [], 'story': [{'kind': 'flow', 'hops': [{'name': 'request'}]}]}
        state, rows = self.rows(data, 'bhv')
        self.assertEqual((state, rows['flow.behaviors']['state']), ('gap', 'gap'))
        row = next(r for r in widget_schema.gap_rows(widget_schema.validate(data)) if r['field'] == 'flow.behaviors')
        self.assertIn('story[kind=flow].answers', str(row))
        data['story'][0]['answers'] = [{'q': 'What changes?', 'a': 'x'}]
        self.assertEqual(self.rows(data, 'bhv')[0], 'valid')

    def test_none_fields_never_reach_the_agents_loop_or_the_unavailable_list(self):
        data = {'product': True, 'prs': [self.BRANCH], 'story': [{'kind': 'brief', 'assets': []}, {'kind': 'flow', 'skip': 'x'}], 'system': {}}
        result = widget_schema.validate(data)
        listed = {r['field'] for r in widget_schema.gap_rows(result, ('gap', 'unavailable', 'unrecorded'))}
        self.assertEqual(listed & {'brief.assets', 'system', 'flow.decisions', 'flow.contracts', 'pr.checks', 'pr.statuses', 'pr.triage', 'pr.findings'}, set())
        page = widget_schema.for_page(data)
        self.assertEqual(page['widgets']['assets']['fields'][0]['none_why'], 'The review recorded that none exist')

    def test_the_read_chain_never_falls_back_for_a_read_that_doesnt_apply(self):
        evidence = {k: dict(NA) for k in ('checks', 'statuses', 'annotations')}
        with mock.patch.object(github_reads, 'statuses') as gh:
            read_chain.sections(Client.__new__(Client), ID, {'number': None, 'head_sha': None}, evidence)
        gh.assert_not_called()
        self.assertEqual(evidence['statuses'], NA)


if __name__ == '__main__':
    unittest.main()
