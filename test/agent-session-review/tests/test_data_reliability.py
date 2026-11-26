"""Managed-read data reliability: proved patch completeness, honest gaps and Qodo's saved merge risk."""
import json
import subprocess
import unittest
from unittest import mock

from cockpit import product, util
from cockpit.adapters.managed import Client, patch_proof
from cockpit.styles import evidence_limits
from tests.test_product import fixture, page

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


if __name__ == '__main__':
    unittest.main()
