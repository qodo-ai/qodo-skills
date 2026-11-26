"""Managed-read data reliability: proved patch completeness, honest gaps and Qodo's saved merge risk."""
import copy
import json
import subprocess
import unittest
from unittest import mock

from cockpit import managed_work, product, util
from cockpit.adapters.managed import Client, patch_proof
from cockpit.styles import evidence_limits
from tests.test_product import ID, fixture, page

PATCH = '@@ -1,2 +1,2 @@\n-old\n+new\n same\n'


def chunk(text, offset=0, total=None, **extra):
    return {'path': 'a.py', 'patch': text, 'offset_bytes': offset, 'available_text_complete': True,
            'total_available_bytes': len(PATCH.encode()) if total is None else total, 'patch_complete': None, **extra}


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


if __name__ == '__main__':
    unittest.main()
