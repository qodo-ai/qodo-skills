"""A PR in a repository that isn't connected to the Qodo workspace: Qodo can't identify the repository, so the change
is read from GitHub with the user's own gh; when GitHub fails too, it is recorded unavailable with each reason."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cockpit import widget_schema
from cockpit.adapters import github_reads, qodo_cli
from cockpit.adapters.managed import Client, ReadError

HEAD, BASE = 'b' * 40, 'c' * 40
PATCH = '@@ -1,2 +1,2 @@\n-old\n+new\n same\n'


def qodo(group, tool, **args):
    if tool == 'search-repos':
        return {'repos': [], 'truncated': False}   # not connected to this workspace
    raise ReadError(f'{group}/{tool}: MT-NOT-FOUND (exit 1)')


PULL = {'number': 9, 'title': 'feat: rooms', 'body': 'b', 'html_url': 'https://github.com/org/room/pull/9', 'user': {'login': 'dev'},
        'head': {'ref': 'feat', 'sha': HEAD}, 'base': {'ref': 'main', 'sha': BASE, 'repo': {'id': 42, 'full_name': 'org/room', 'html_url': 'https://github.com/org/room'}},
        'labels': [{'name': 'ui'}], 'additions': 1, 'deletions': 1, 'changed_files': 1, 'created_at': '2026-11-28T10:00:00Z', 'state': 'open',
        'mergeable_state': 'clean', 'draft': False}
LISTS = {'pulls/9/files': [{'filename': 'a.py', 'status': 'modified', 'additions': 1, 'deletions': 1, 'patch': PATCH}],
         'issues/9/comments': [{'user': {'login': 'rev'}, 'body': 'hi', 'html_url': 'https://github.com/org/room/pull/9#c1', 'created_at': '2026-11-28T11:00:00Z'}],
         'pulls/9/comments': [], 'pulls/9/reviews': [{'user': {'login': 'rev', 'type': 'User'}, 'state': 'APPROVED', 'commit_id': HEAD, 'submitted_at': '2026-11-28T12:00:00Z'}],
         'pulls/9/commits': [{'sha': HEAD}]}


class UnconnectedRepoTests(unittest.TestCase):
    def github(self, failing=None):
        def fail(*a, **k):
            raise github_reads.GitHubReadError(failing)
        if failing:
            return [mock.patch.object(github_reads, 'pull', side_effect=fail)]
        return [mock.patch.object(github_reads, 'pull', return_value=PULL),
                mock.patch.object(github_reads, 'listed', side_effect=lambda identity, path, state: LISTS[path]),
                mock.patch.object(github_reads, 'checks', return_value=[{'id': '1', 'name': 'ci', 'state': 'completed', 'conclusion': 'success', 'output': {'annotations_count': 0}}]),
                mock.patch.object(github_reads, 'statuses', return_value=[]),
                mock.patch.object(github_reads, 'annotations', return_value=[])]

    def change(self, patches, ref=('org/room', 9, None)):
        with mock.patch.object(Client, 'read', side_effect=qodo):
            for p in patches:
                p.start()
            try:
                return Client().change(*ref)
            finally:
                for p in patches:
                    p.stop()

    def test_the_change_is_read_from_github(self):
        pr = self.change(self.github())
        self.assertEqual((pr['key'], pr['title'], pr['head_sha'], pr['identity']['source']), ('org/room#9', 'feat: rooms', HEAD, 'github'))
        sections = pr['read_evidence']['sections']
        for kind in ('files', 'comments', 'reviews', 'checks', 'statuses', 'annotations', 'readiness', 'history'):
            self.assertEqual((sections[kind]['source'], sections[kind]['complete']), ('github', True), kind)
            self.assertEqual([a['via'] for a in sections[kind]['attempts']], ['codebase', 'github'], kind)
        self.assertIn('not found in the Qodo workspace', sections['files']['attempts'][0]['error'])
        self.assertIn('no host given, so GitHub was read at github.com', sections['files']['attempts'][0]['error'])
        evidence = pr['files'][0]['patch_evidence']
        self.assertEqual((evidence['complete'], evidence['source'], evidence['proof']['method']), (True, 'github', 'line_counts'))
        self.assertEqual(pr['approvals'], ['rev'])
        verdict = widget_schema.validate({'product': True, 'prs': [pr]})['widgets']['verdict']
        self.assertEqual({r['field']: r.get('supplied_by') for r in verdict['fields'] if r['state'] == 'valid'}.get('pr.patches'), 'github')

    def test_when_github_fails_too_the_change_is_recorded_unavailable_with_both_reasons(self):
        pr = self.change(self.github(failing='gh api repos/org/room/pulls/9: HTTP 404: Not Found'))
        self.assertIn('GitHub: gh api repos/org/room/pulls/9: HTTP 404', pr['collection_error'])
        statuses = pr['read_evidence']['sections']['statuses']
        self.assertEqual(statuses['status'], 'unavailable')
        self.assertEqual([(a['via'], a['ok']) for a in statuses['attempts']], [('codebase', False), ('github', False)])
        rows = {r['field']: r for r in widget_schema.validate({'product': True, 'prs': [pr]})['widgets']['verdict']['fields']}
        self.assertEqual(rows['pr.statuses']['state'], 'unavailable')
        self.assertIn('HTTP 404', rows['pr.statuses']['attempts'][1]['error'])

    def test_a_non_github_host_says_there_is_no_github_fallback(self):
        with mock.patch('subprocess.run') as run:
            pr = self.change([], ref=('group/room', 9, 'gitlab.com'))
        self.assertFalse([c for c in run.call_args_list if Path(c.args[0][0]).name == 'gh'])   # gh is never tried for another provider
        self.assertIn('No GitHub fallback', pr['collection_error'])

    def test_collect_builds_the_package_for_unconnected_repositories(self):
        from cockpit import collect as c, managed_work
        from cockpit.util import load_config
        real_fetch = getattr(qodo_cli, '_real_fetch', qodo_cli.fetch)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {'REVIEW_COCKPIT_PRODUCT': '1'}), \
             mock.patch.object(c, 'SESSIONS', Path(tmp)), mock.patch.object(qodo_cli, 'fetch', real_fetch), mock.patch('cockpit.notes.collect'), \
             mock.patch.object(Client, 'read', side_effect=qodo):
            patches = self.github()
            for p in patches:
                p.start()
            try:
                cfg = load_config()
                cfg['memory']['enabled'] = False
                _, sd = managed_work.collect(['https://github.com/org/room/pull/9'], None, cfg)
            finally:
                for p in patches:
                    p.stop()
            data = json.loads((sd / 'review-data.json').read_text())
        self.assertEqual([p['key'] for p in data['prs']], ['org/room#9'])
        self.assertEqual(data['prs'][0]['read_evidence']['sections']['files']['source'], 'github')



if __name__ == '__main__':
    unittest.main()
