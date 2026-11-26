import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[3] / 'skills' / 'qodo-agent-session-review' / 'scripts' / 'offer_hook.py'


class OfferHookTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)

    def fire(self, event, *args, **env):
        done = subprocess.run([sys.executable, '-B', str(HOOK), *args], input=json.dumps(event), capture_output=True,
                              text=True, env={**os.environ, 'QODO_AGENT_SESSION_REVIEW_HOME': self.home.name, **env})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout) if done.stdout.strip() else None

    def opened(self, url='https://github.com/o/r/pull/12', session='s1'):
        return {'hook_event_name': 'PostToolUse', 'session_id': session, 'tool_input': {'command': 'gh pr create -t x'},
                'tool_response': {'stdout': f'{url}\n'}}

    def stop(self, said='The PR is open.', session='s1'):
        return {'hook_event_name': 'Stop', 'session_id': session, 'last_assistant_message': said}

    def test_when_a_pr_is_opened_then_the_offer_context_is_added_once(self):
        context = self.fire(self.opened())['hookSpecificOutput']['additionalContext']
        self.assertIn('https://github.com/o/r/pull/12 was just opened', context)
        self.assertIn('do not start it before they say yes', context)
        self.assertIsNone(self.fire(self.opened()))

    def test_when_the_turn_ends_without_the_offer_then_the_stop_is_blocked_once(self):
        self.fire(self.opened())
        self.assertEqual(self.fire(self.stop(), '--stop')['decision'], 'block')
        self.assertEqual(self.fire(self.stop(), '--stop'), {'continue': True})

    def test_when_the_offer_was_made_or_stop_mode_is_off_then_the_stop_passes(self):
        self.fire(self.opened())
        self.assertIsNone(self.fire(self.stop()))
        self.assertEqual(self.fire(self.stop('Open the Agent Session Review for o/r#12?'), '--stop'), {'continue': True})

    def test_when_another_hook_continued_the_stop_then_it_is_not_blocked_again(self):
        self.fire(self.opened())
        self.assertEqual(self.fire({**self.stop(), 'stop_hook_active': True}, '--stop'), {'continue': True})
        self.assertEqual(self.fire(self.stop(), '--stop'), {'continue': True})

    def test_when_codex_reports_the_command_as_cmd_then_the_pr_is_still_found(self):
        event = {**self.opened(session='codex'), 'tool_input': {'cmd': 'gh pr create --fill'}}
        self.assertIn('was just opened', self.fire(event)['hookSpecificOutput']['additionalContext'])

    def test_when_the_pr_only_changes_docs_then_nothing_is_added(self):
        repo = Path(self.home.name, 'repo')
        def git(*args): subprocess.run(['git', '-C', str(repo), *args], check=True, capture_output=True)
        repo.mkdir(); git('init', '-q', '-b', 'main')
        git('-c', 'user.name=t', '-c', 'user.email=t@example.test', 'commit', '-q', '--allow-empty', '-m', 'base')
        git('update-ref', 'refs/remotes/origin/main', 'HEAD'); git('checkout', '-qb', 'docs')
        (repo / 'README.md').write_text('typo fixed\n'); git('add', '-A')
        git('-c', 'user.name=t', '-c', 'user.email=t@example.test', 'commit', '-q', '-m', 'docs')
        self.assertIsNone(self.fire({**self.opened(), 'cwd': str(repo)}))
        (repo / 'app.py').write_text('print(1)\n'); git('add', '-A')
        git('-c', 'user.name=t', '-c', 'user.email=t@example.test', 'commit', '-q', '-m', 'code')
        self.assertIsNotNone(self.fire({**self.opened(url='https://github.com/o/r/pull/13'), 'cwd': str(repo)}))

    def test_when_a_command_only_mentions_pr_create_then_nothing_is_added(self):
        for command in ('echo "run gh pr create next"', "grep -n 'gh pr create' notes.md"):
            self.assertIsNone(self.fire({**self.opened(session=command), 'tool_input': {'command': command}}), command)
        chained = {**self.opened(session='chain'), 'tool_input': {'command': 'git push -u origin x && GH_PROMPT_DISABLED=1 gh pr create -f'}}
        self.assertIsNotNone(self.fire(chained))

    def test_when_pr_creation_fails_or_the_hook_is_off_then_nothing_is_added(self):
        failed = {**self.opened(), 'tool_response': {'stderr': 'aborted: you must first push the current branch'}}
        self.assertIsNone(self.fire(failed))
        self.assertIsNone(self.fire(self.opened(session='s2'), QODO_AGENT_SESSION_REVIEW_OFFER='off'))


if __name__ == '__main__':
    unittest.main()
