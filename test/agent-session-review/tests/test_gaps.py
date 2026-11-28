import json
import tempfile
import unittest
from pathlib import Path

from cockpit.gaps import gaps


def session(root, data, builder=None, triage=()):
    d = Path(root) / '20261115-000000-abcd'
    d.mkdir()
    (d / 'review-data.json').write_text(json.dumps(data))
    if builder is not None:
        (d / 'builder.json').write_text(json.dumps(builder))
    if triage:
        (d / 'triage').mkdir()
        for n, files in (triage.items() if isinstance(triage, dict) else ((n, None) for n in triage)):
            for name, body in (files or {f'triage-{n}.json': {}, f'findings-{n}.json': {'review_session': {'status': 'completed'}, 'findings': []}}).items():
                (d / 'triage' / name).write_text(body if isinstance(body, str) else json.dumps(body))
    return d


PRS = [{'key': 'o/a#1', 'repo': 'o/a', 'number': 1, 'head_sha': 'a1', 'files': [{'path': 'a.py', 'hunks': []}]},
       {'key': 'o/b#2', 'repo': 'o/b', 'number': 2, 'head_sha': 'b2', 'files': []}]
BUILDER = {'files': [{'pr': 'o/a#1', 'path': 'a.py', 'purpose': 'x', 'methods': []}], 'flows': [{'title': 'x', 'steps': [{'pr': 'o/a#1', 'path': 'a.py', 'name': 'f'}]}]}
OPEN = {'review_session': {'status': 'completed'}, 'findings': [{'id': 'f1', 'attribution_status': 'pending'}]}


class GapsTests(unittest.TestCase):
    def test_a_fresh_collection_lists_every_empty_widget(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = gaps(session(tmp, {'prs': PRS}))
        names = [r['widget'] for r in rows]
        for w in ('Product summary', 'Primary behaviors', 'Human decisions', 'Contract changes', 'System', 'Qodo risk assessment (o/a#1)',
                  'Execution paths', 'Code changes', 'Agent decisions (o/a#1)', 'Guided reading (o/b#2)', 'Findings review (o/b#2)'):
            self.assertIn(w, names)
        self.assertTrue(next(r for r in rows if r['widget'] == 'Product assets')['optional'])   # only if the sources have links
        self.assertEqual(next(r for r in rows if r['widget'] == 'Execution paths')['via'], 'walkthrough --builder')

    def test_a_filled_review_has_no_gaps(self):
        prs = [{**p, 'decisions': [{'text': 'x'}], 'layers': [{'title': 'x'}]} for p in PRS]
        data = {'prs': prs, 'system': {'contracts': [{'data': {'fields': [1]}}], 'contracts_with_data': ['c'], 'flows': [1], 'costs': [1], 'boundaries': [1]}, 'impact': [{'factors': {'radius': {'level': 'low'}}}],
                'story': [{'kind': 'brief', 'assets': [{'kind': 'prd', 'url': 'https://x'}]},
                          {'kind': 'flow', 'answers': [{'q': 'q', 'a': 'a'}], 'decisions': [{}], 'contracts': [{}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(gaps(session(tmp, data, builder=BUILDER, triage=(1, 2))), [])

    def test_a_flow_skip_settles_the_flow_widgets(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = [r['widget'] for r in gaps(session(tmp, {'prs': [], 'story': [{'kind': 'flow', 'skip': 'config only'}]}))]
        self.assertNotIn('Primary behaviors', names); self.assertNotIn('Contract changes', names)

    def test_when_a_pr_has_open_findings_but_no_triage_page_then_its_findings_review_is_a_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            names = [r['widget'] for r in gaps(session(tmp, {'prs': PRS}, triage={1: {'triage-1.json': {}, 'findings-1.json': OPEN}}))]
        self.assertIn('Findings review (o/a#1)', names)

    def test_when_the_triage_files_name_another_repository_then_the_findings_review_is_a_gap(self):
        spec = {'triage-1.json': {'pr': {'repo': 'o/z'}}, 'findings-1.json': {'review_session': {'status': 'completed'}, 'findings': []}}
        with tempfile.TemporaryDirectory() as tmp:
            names = [r['widget'] for r in gaps(session(tmp, {'prs': PRS}, triage={1: spec}))]
        self.assertIn('Findings review (o/a#1)', names)

    def test_when_builder_files_match_no_changed_file_then_code_changes_is_a_gap(self):
        for builder in ({'files': [{'pr': 'o/a#1', 'path': 'other.py'}]}, {'files': {'a.py': {}}}):
            with tempfile.TemporaryDirectory() as tmp:
                self.assertIn('Code changes', [r['widget'] for r in gaps(session(tmp, {'prs': PRS}, builder=builder))])

    def test_when_no_flow_has_steps_then_execution_paths_is_a_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn('Execution paths', [r['widget'] for r in gaps(session(tmp, {'prs': PRS}, builder={**BUILDER, 'flows': [{'title': 'x'}]}))])

    def test_when_a_triage_page_shows_no_findings_then_the_findings_review_is_a_gap(self):
        files = {'triage-1.json': {}, 'findings-1.json': OPEN, 'triage-1.html': '<p>empty</p>'}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn('Findings review (o/a#1)', [r['widget'] for r in gaps(session(tmp, {'prs': PRS}, triage={1: files}))])

    def test_when_an_unused_triage_spec_is_broken_then_the_snapshot_still_shows(self):
        from cockpit.walkthrough import load_triage
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'triage-1.json').write_text('{')
            (Path(tmp) / 'findings-1.json').write_text(json.dumps({'review_session': {'status': 'completed'}, 'findings': []}))
            warn = []
            self.assertEqual([t['pr'] for t in load_triage(Path(tmp), {'prs': PRS[:1]}, warn)], ['o/a#1'])
        self.assertIn('not valid JSON', warn[0])

    def test_the_skill_fills_gaps_instead_of_asking(self):
        root = Path(__file__).resolve().parents[3] / 'skills/qodo-agent-session-review'
        skill = (root / 'SKILL.md').read_text()
        self.assertIn('gaps --session <id>', skill); self.assertIn('Repeat until `gaps` exits 0', skill)
        self.assertIn('never ask the user to supply missing information', skill)
        for f in ('runtime/app/styles/package.js', 'runtime/app/styles/walkthrough.js'):
            text = (root / f).read_text()
            self.assertNotIn('code-review-master', text); self.assertNotIn('qodo-findings-triage', text)   # personal skills customers don't have



class QuietFindingsTests(unittest.TestCase):
    def counts(self, review):
        from cockpit.walkthrough import load_triage
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'findings-1.json').write_text(json.dumps({'review_session': review, 'findings': []}))
            return load_triage(Path(tmp), {'prs': PRS[:1]}, [])[0]['counts']

    def test_when_qodo_is_still_reviewing_then_the_pr_says_so_instead_of_every_finding_closed(self):
        self.assertEqual(self.counts({'status': 'started'})['state'], 'started')
        self.assertEqual(self.counts({'status': 'completed', 'review_complete': False})['state'], 'incomplete')
        self.assertNotIn('state', self.counts({'status': 'completed'}))

    def test_when_a_completed_review_has_no_findings_then_the_widget_says_no_findings(self):
        js = (Path(__file__).resolve().parents[3] / 'skills/qodo-agent-session-review/runtime/app/styles/walkthrough.js').read_text()
        self.assertIn('c.closed ? "every finding is closed" : "no Qodo findings"', js)
        self.assertEqual(self.counts({'status': 'completed'})['closed'], 0)


if __name__ == '__main__':
    unittest.main()
