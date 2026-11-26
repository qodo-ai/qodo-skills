import json
import subprocess
import unittest

from cockpit import util
from cockpit.styles import evidence_limits

SCRIPT = ("const vm=require('node:vm'),x=JSON.parse(require('node:fs').readFileSync(0,'utf8')),c={};"
          "vm.createContext(c);vm.runInContext(x.code,c);process.stdout.write(JSON.stringify(c.result));")
DONE = {'complete': True, 'items': [{'patch_complete': True}]}


class EvidenceLimitsTests(unittest.TestCase):
    def test_limits_say_not_recorded_once_and_list_real_gaps(self):
        data = {'prs': [
            {'key': 'o/a#1', 'title': 'Old', 'files': [{'path': 'a.py'}, {'path': 'b.py'}]},
            {'key': 'o/b#2', 'title': 'New', 'read_evidence': {'sections': {'checks': {'status': 'truncated', 'complete': False}, 'reviews': {'status': 'exhausted', 'complete': True}, 'files': {'status': 'exhausted', 'complete': True}}},
             'files': [{'path': 'c.py', 'patch_evidence': DONE}, {'path': 'd.py', 'patch_evidence': {'complete': False, 'items': []}}], 'qodo_read_error': 'Qodo unavailable'},
            {'key': 'o/c#3', 'title': 'Clean', 'read_evidence': {'sections': {'checks': {'status': 'exhausted', 'complete': True}, 'files': {'status': 'exhausted', 'complete': True}}}, 'files': [{'path': 'e.py', 'patch_evidence': DONE}]}]}
        old, new, clean = evidence_limits(data)['prs']
        self.assertFalse(old['recorded'])
        self.assertEqual(old['files_unrecorded'], 2)
        self.assertTrue(new['recorded'])
        self.assertEqual(new['files_open'], ['d.py'])
        self.assertEqual([s['name'] for s in new['sections'] if not s['complete']], ['checks'])
        self.assertEqual(new['qodo_error'], 'Qodo unavailable')
        self.assertEqual((clean['files_open'], clean['files_unrecorded']), ([], 0))
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        stubs = "const KIT={host:{limits:" + json.dumps(evidence_limits(data)) + "}},esc=String,strip=String,pl=(n,w)=>n+' '+w+(n===1?'':'s');"
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': stubs + source.split('document.addEventListener')[0]
                             + 'result=[evSummary(),EVL.prs.map(evState),evPr(EVL.prs[0]),evPr(EVL.prs[1]),evTip()];'}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        summary, states, old_html, new_html, tip = json.loads(out.stdout)
        self.assertEqual(summary[:2], ['warn', 'Gaps on 2 of 3 PRs'])
        self.assertEqual(states, [['none', 'Not recorded'], ['warn', '3 gaps'], ['ok', 'Complete']])
        self.assertIn('No completeness was recorded for this PR', old_html)
        self.assertNotIn('a.py', old_html)   # not one line per file
        self.assertIn('Full patch confirmed for 1 of 2 changed files', new_html)
        self.assertIn('<code>d.py</code>', new_html)
        self.assertIn('<b>CI checks</b><span>It was read, but not confirmed complete.</span>', new_html)   # the section in words, why and what to do
        self.assertIn('checks: truncated', new_html)   # the raw code kept in Technical details
        self.assertIn('data-ev-open', tip)

    def test_missing_changed_files_and_an_unconfirmed_file_list_are_gaps(self):
        data = {'prs': [{'key': 'o/a#1', 'title': 'A', 'read_evidence': {'sections': {'files': {'status': 'exhausted', 'complete': True}}}, 'files_complete': False, 'files_missing': 3,
                         'files': [{'path': 'a.py', 'patch_evidence': {'complete': True, 'items': []}}]}]}
        pr = evidence_limits(data)['prs'][0]
        self.assertFalse(pr['files_list_complete'])
        self.assertEqual(pr['files_missing'], 3)
        self.assertEqual(pr['files_open'], ['a.py'])   # a patch with no items isn't confirmed
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        stubs = "const KIT={host:{limits:" + json.dumps(evidence_limits(data)) + "}},esc=String,strip=String,pl=(n,w)=>n+' '+w+(n===1?'':'s');"
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': stubs + source.split('document.addEventListener')[0] + 'result=[evState(EVL.prs[0]),evPr(EVL.prs[0])];'}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        state, html = json.loads(out.stdout)
        self.assertEqual(state, ['warn', '3 gaps'])
        self.assertIn('Changed-file list', html); self.assertIn("3 changed files the PR reports aren't in the review", html)

    def test_an_incomplete_files_section_counts_once(self):
        data = {'prs': [{'key': 'o/a#1', 'title': 'A', 'read_evidence': {'sections': {'files': {'status': 'truncated', 'complete': False}}}, 'files_complete': False,
                         'files': [{'path': 'a.py', 'patch_evidence': {'complete': True, 'items': [{'patch_complete': True}]}}]}]}
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        stubs = "const KIT={host:{limits:" + json.dumps(evidence_limits(data)) + "}},esc=String,strip=String,pl=(n,w)=>n+' '+w+(n===1?'':'s');"
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': stubs + source.split('document.addEventListener')[0] + 'result=evState(EVL.prs[0]);'}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), ['warn', '1 gap'])   # the files section and the file list are one failed read

    def test_session_auth_link_is_for_served_pages_only(self):
        styles = (util.ROOT / 'cockpit/styles.py').read_text()
        self.assertIn('if mode == "serve" and access_link:', styles)   # a snapshot never offers it
        self.assertNotIn("host['access_url']", styles)   # the page never holds a key
        server = (util.ROOT / 'cockpit/server.py').read_text()
        self.assertIn('render(name, self.sdir, mode="serve", access_link=link)', server)
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        fn = source[source.index('let EVLINK'):source.index('function evLink(')]
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': "const esc=String,KIT={host:{access_link:true}};" + fn + "result=[authTip(),(KIT.host={},authTip())];"}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        html, none = json.loads(out.stdout)
        self.assertIn('Session auth', html); self.assertIn('data-open-external', html); self.assertIn('>Open in external browser</button>', html); self.assertNotIn('href=', html)
        self.assertEqual(none, '')
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': "const esc=String,KIT={host:{access_link:true}};" + fn + "EVLINK={url:'http://127.0.0.1:1/_access#key=k',until:Date.now()+1000};result=authTip();"}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('class="ft-link" readonly value="http://127.0.0.1:1/_access#key=k"', json.loads(out.stdout))   # a refused link survives a footer redraw
        self.assertIn('fetch("/api/open-external"', source); self.assertIn('evLink(j.url)', source)   # the server opens the browser; the link shows only if it can't
        self.assertIn("return self._json({'opened': True})", server)   # an opened browser keeps the link out of the page

    def test_copied_access_links_work_once_and_expire(self):
        from types import SimpleNamespace
        from cockpit import local_access
        server = SimpleNamespace(access_key='master')
        key = local_access.mint_invite(server)
        ask = lambda k: SimpleNamespace(server=server, headers={'Authorization': 'Bearer ' + k})
        self.assertFalse(local_access.authorized(ask(key)))   # an invite is not the server's key
        self.assertTrue(local_access.redeem_invite(ask(key)))
        self.assertFalse(local_access.redeem_invite(ask(key)))   # once only
        old = local_access.mint_invite(server); server.access_invites[old] = 0
        self.assertFalse(local_access.redeem_invite(ask(old)))   # expired
        self.assertFalse(local_access.redeem_invite(ask('')))

    def test_other_styles_keep_an_evidence_limits_block(self):
        from cockpit.styles import limits_block
        html = limits_block({'prs': [{'key': 'o/a#1', 'recorded': True, 'sections': [{'name': 'files', 'status': 'partial', 'complete': False}], 'files_list_complete': False,
                                      'files_missing': 0, 'files': 3, 'files_open': ['a.py'], 'files_unrecorded': 0, 'overlaps': [], 'qodo_error': ''},
                                     {'key': 'o/b#2', 'recorded': False}]})
        self.assertIn('<summary', html); self.assertIn('Fetch requests', html)
        self.assertIn('<span title="files: partial">files</span> wasn\'t read in full.', html)   # the raw section and status in a tooltip
        self.assertIn('The full patch was confirmed for 2 of 3 changed files.', html); self.assertNotIn('changed-file list', html)   # the list gap folds into the files section
        self.assertIn('collected before reads recorded whether they were complete', html)
        old = limits_block({'prs': [{'key': 'o/c#3', 'recorded': False, 'overlaps': ['o/d#4 touches a.py'], 'qodo_error': 'findings read timed out'}]})
        self.assertIn('Use Refresh to read it again.</li><li>Couldn\'t read overlapping work: o/d#4 touches a.py</li><li>Couldn\'t read Qodo\'s findings: findings read timed out</li>', old)   # failures still show without records
        source = (util.ROOT / 'app/styles/evidence.js').read_text()
        self.assertIn('none of its reads can be confirmed complete.</p>${fails}', source)   # and in the Work Package dialog
        stubs = "const KIT={host:{limits:{prs:[{key:'o/c#3',recorded:false,sections:[],overlaps:[],qodo_error:'timed out'}]}}},esc=String,strip=String,pl=(n,w)=>n+' '+w+(n===1?'':'s');"
        out = subprocess.run(['node', '-e', SCRIPT], input=json.dumps({'code': stubs + source.split('document.addEventListener')[0] + 'result=[evState(EVL.prs[0]),evSummary()[0]];'}), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), [['warn', 'Not recorded · 1 read warning'], 'warn'])   # a read failure warns even without records
        styles = (util.ROOT / 'cockpit/styles.py').read_text()
        self.assertIn("if '{{PACKAGE_SCRIPT}}' not in (STYLES_DIR / meta['template']).read_text():", styles)   # Work Package shows them in its refresh details instead

    def test_saving_a_setting_keeps_keys_from_a_newer_runtime(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        from cockpit import appstate
        with tempfile.TemporaryDirectory() as d, mock.patch.object(appstate, "path", lambda: Path(d) / "app-state.json"):
            (Path(d) / "app-state.json").write_text(json.dumps({"cockpit:theme": "dark", "cockpit:from-newer": {"x": 1}, "junk": 1}))
            self.assertNotIn("cockpit:from-newer", appstate.load())   # only known keys reach the page
            out = appstate.update({"cockpit:theme": "light"})
            self.assertEqual(out, {"cockpit:theme": "light"})
            saved = json.loads((Path(d) / "app-state.json").read_text())
            self.assertEqual(saved, {"cockpit:theme": "light", "cockpit:from-newer": {"x": 1}})   # another runtime's key survives the write; non-cockpit junk doesn't
            (Path(d) / "app-state.json").write_text(json.dumps({"cockpit:from-newer": "x" * (appstate.MAX_BYTES + 10)}))
            self.assertEqual(appstate.update({"cockpit:theme": "dark"}), {"cockpit:theme": "dark"})   # a foreign key over the budget never blocks a save
            with self.assertRaises(ValueError):
                appstate.update({"cockpit:my-layouts": "y" * (appstate.MAX_BYTES + 10)})   # this runtime's own settings still have the cap

    def test_the_page_no_longer_appends_the_limits_block(self):
        styles = (util.ROOT / 'cockpit/styles.py').read_text()
        self.assertNotIn('Managed source evidence and limits', styles)
        self.assertIn("host['limits'] = evidence_limits(data)", styles)
        package = (util.ROOT / 'app/styles/package.js').read_text()
        tip = package[package.index('function freshTip()'):package.index('const SRV =')]
        self.assertTrue(tip.index('ft-ago') < tip.index('data-srv') < tip.index('data-commits-open') < tip.index('evTip()'))   # fetch time, server, commits link, then the limits
        self.assertNotIn('<ul>${rows}</ul>', tip)   # the PR list moved into its dialog
        self.assertIn('function evCommits()', (util.ROOT / 'app/styles/evidence.js').read_text())


if __name__ == '__main__':
    unittest.main()
