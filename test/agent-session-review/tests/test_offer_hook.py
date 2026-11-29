import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[3] / 'skills' / 'qodo-agent-session-review' / 'scripts' / 'offer_hook.py'
FAKE_GH = '''import json, os, sys
args = sys.argv[1:]
if os.environ.get('FAKE_GH_LOG'):
    with open(os.environ['FAKE_GH_LOG'], 'a') as log: log.write(' '.join(args) + '\\n')
if args[:2] != ['pr', 'view']: sys.exit(1)
if len(args) > 2 and args[2].startswith('http'):
    pr = json.loads(os.environ.get('FAKE_GH_PRS', '{}')).get(args[2])
    if not pr: sys.exit(1)
    print(json.dumps(pr))
else:
    url = os.environ.get('FAKE_GH_BRANCH_PR')
    if not url: sys.exit(1)
    print(json.dumps({'url': url, 'state': 'OPEN'}))
'''


def install_fake_gh(bin_dir):
    """A gh on PATH that runs FAKE_GH: gh.cmd on Windows (no shebangs there), a shell launcher elsewhere."""
    (bin_dir / 'gh.py').write_text(FAKE_GH)
    if os.name == 'nt':
        (bin_dir / 'gh.cmd').write_text(f'@"{sys.executable}" "%~dp0gh.py" %*\n')  # write_text adds the \r
    else:
        (bin_dir / 'gh').write_text(f'#!/bin/sh\nexec "{sys.executable}" "{bin_dir / "gh.py"}" "$@"\n')
        (bin_dir / 'gh').chmod(0o755)


NOW = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
OLD = '2026-01-01T00:00:00Z'


class OfferHookTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        self.addCleanup(self.home.cleanup)
        bin_dir = Path(self.home.name, 'bin'); bin_dir.mkdir()
        install_fake_gh(bin_dir)
        self.env = {'QODO_AGENT_SESSION_REVIEW_HOME': self.home.name, 'PATH': f'{bin_dir}{os.pathsep}{os.environ["PATH"]}'}

    def fire(self, event, *args, **env):
        # The hook runs as installed, outside the suite's provider guard; the fake gh first on PATH is its only gh.
        child = {k: v for k, v in {**os.environ, **self.env, **env}.items() if k != 'COCKPIT_TEST_ISOLATED'}
        done = subprocess.run([sys.executable, '-B', str(HOOK), *args], input=json.dumps(event), capture_output=True,
                              text=True, env=child)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout) if done.stdout.strip() else None

    def bash(self, command, stdout, session='s1', cwd=None):
        event = {'hook_event_name': 'PostToolUse', 'session_id': session, 'tool_name': 'Bash',
                 'tool_input': {'command': command}, 'tool_response': {'stdout': stdout}}
        return {**event, 'cwd': cwd} if cwd else event

    def opened(self, url='https://github.com/o/r/pull/12', session='s1'):
        return self.bash('gh pr create -t x', f'{url}\n', session)

    def stop(self, said='The PR is open.', session='s1'):
        return {'hook_event_name': 'Stop', 'session_id': session, 'last_assistant_message': said}

    def prs(self, **prs):
        return json.dumps({f'https://github.com/o/{name}/pull/1': pr for name, pr in prs.items()})

    def repo(self):
        root = Path(self.home.name)
        def git(*args, cwd=root / 'work'):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.test', *args], cwd=cwd,
                           check=True, capture_output=True)
        git('init', '-q', '--bare', '-b', 'main', str(root / 'remote.git'), cwd=root)
        git('clone', '-q', str(root / 'remote.git'), str(root / 'work'), cwd=root)
        git('commit', '-q', '--allow-empty', '-m', 'base'); git('push', '-q', '-u', 'origin', 'HEAD:main')
        git('checkout', '-qb', 'feat'); git('push', '-q', '-u', 'origin', 'feat')
        return root / 'work', git

    def test_when_a_pr_is_opened_then_the_offer_context_is_added_once(self):
        context = self.fire(self.opened())['hookSpecificOutput']['additionalContext']
        self.assertIn('https://github.com/o/r/pull/12 was just opened', context)
        self.assertIn('do not start it before they say yes', context)
        self.assertIsNone(self.fire(self.opened()))

    def test_when_a_wrapper_script_opens_prs_then_one_reminder_names_them_all(self):
        prs = self.prs(room={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'src/room.ts'}]},
                       app={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'src/app.tsx'}]})
        out = 'https://github.com/o/room/pull/1\nhttps://github.com/o/app/pull/1\n'
        context = self.fire(self.bash('"/work/open-prs.sh"', out), FAKE_GH_PRS=prs)['hookSpecificOutput']['additionalContext']
        self.assertIn('https://github.com/o/room/pull/1 was just opened; https://github.com/o/app/pull/1 was just opened', context)

    def test_when_an_old_pr_url_is_printed_or_viewed_then_nothing_is_added(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': OLD, 'files': [{'path': 'app.py'}]})
        self.assertIsNone(self.fire(self.bash('./status.sh', 'see https://github.com/o/r/pull/1'), FAKE_GH_PRS=prs))
        new = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'app.py'}]})
        self.assertIsNone(self.fire(self.bash('gh pr view https://github.com/o/r/pull/1', 'https://github.com/o/r/pull/1',
                                              session='s2'), FAKE_GH_PRS=new))

    def test_when_a_command_only_prints_a_fresh_pr_link_then_nothing_is_added(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'app.py'}]})
        for session, command in enumerate(('cat ~/.qodo/agent-session-review/offer-hook/s1.json',
                                           'cd repo && cat notes.md | grep pull', 'jq . state.json',
                                           'gh pr view https://github.com/o/r/pull/1 --json url')):
            event = self.bash(command, '{"seen": ["https://github.com/o/r/pull/1"]}', session=f'read{session}')
            self.assertIsNone(self.fire(event, FAKE_GH_PRS=prs), command)
        self.assertIsNotNone(self.fire(self.bash('./open-pr.sh', 'https://github.com/o/r/pull/1', session='w'), FAKE_GH_PRS=prs))

    def test_when_a_script_is_run_by_a_windows_or_posix_path_then_it_could_open_a_pr(self):
        spec = importlib.util.spec_from_file_location('offer_hook', HOOK)
        hook = importlib.util.module_from_spec(spec); spec.loader.exec_module(hook)
        for command in ('./ship.sh', '"/work/open-prs.sh"', r'.\open-pr.ps1', r'"C:\work\open-prs.cmd"', 'C:/work/ship.sh',
                        'pwsh -File open-pr.ps1', 'powershell.exe -File open-pr.ps1', 'py tools\\open.py', 'open-pr.bat'):
            self.assertTrue(hook.could_write(command), command)
        for command in (r'type C:\work\state.json', 'cmd /c type state.json', 'cat state.json'):
            self.assertFalse(hook.could_write(command), command)

    def test_when_a_script_opens_a_docs_only_pr_then_nothing_is_added(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'README.md'}, {'path': 'docs/a.md'}]})
        self.assertIsNone(self.fire(self.bash('./open-docs-pr.sh', 'https://github.com/o/r/pull/1'), FAKE_GH_PRS=prs))

    def test_when_a_script_pushes_to_an_open_pr_then_the_offer_context_is_added_once(self):
        work, git = self.repo()
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code'); git('push', '-q')
        url = {'FAKE_GH_BRANCH_PR': 'https://github.com/o/r/pull/7'}
        context = self.fire(self.bash('./ship.sh', '', cwd=str(work)), **url)['hookSpecificOutput']['additionalContext']
        self.assertIn('new commits were pushed to https://github.com/o/r/pull/7', context)
        self.assertIsNone(self.fire(self.bash('./ship.sh', '', cwd=str(work)), **url))
        (work / 'README.md').write_text('docs\n'); git('add', '-A'); git('commit', '-q', '-m', 'docs'); git('push', '-q')
        self.assertIsNone(self.fire(self.bash('./ship.sh', '', cwd=str(work)), **url))

    def test_when_a_branch_without_upstream_is_pushed_to_its_pr_then_the_offer_context_is_added(self):
        work, git = self.repo()
        git('checkout', '-qb', 'loose'); git('push', '-q', 'origin', 'HEAD')  # no -u: the branch has no upstream
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code')
        git('push', '-q', 'origin', 'HEAD')
        event = self.bash('git push origin HEAD', '', cwd=str(work))
        context = self.fire(event, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/8')['hookSpecificOutput']['additionalContext']
        self.assertIn('new commits were pushed to https://github.com/o/r/pull/8', context)

    def test_when_a_new_docs_branch_is_pushed_and_its_pr_opened_then_nothing_is_added(self):
        work, git = self.repo()
        git('update-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main'); git('checkout', '-qb', 'docs')
        (work / 'README.md').write_text('typo fixed\n'); git('add', '-A'); git('commit', '-q', '-m', 'docs')
        git('push', '-q', '-u', 'origin', 'docs')
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'README.md'}]})
        event = self.bash('git push -u origin docs && gh pr create -f', 'https://github.com/o/r/pull/1', cwd=str(work))
        self.assertIsNone(self.fire(event, FAKE_GH_PRS=prs, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/1'))
        self.assertIsNone(self.fire(self.bash('./later.sh', '', session='s9', cwd=str(work)),
                                    FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/1'))

    def test_when_the_push_happened_before_the_turn_began_then_nothing_is_added(self):
        work, git = self.repo()
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code'); git('push', '-q')
        time.sleep(1.1)  # the reflog keeps whole seconds
        url = {'FAKE_GH_BRANCH_PR': 'https://github.com/o/r/pull/7'}
        self.fire({'hook_event_name': 'UserPromptSubmit', 'session_id': 'later', 'prompt': 'run the tests'})
        self.assertIsNone(self.fire(self.bash('node --test', '', session='later', cwd=str(work)), **url))
        (work / 'app.py').write_text('print(2)\n'); git('add', '-A'); git('commit', '-q', '-m', 'more'); git('push', '-q')
        self.assertIsNotNone(self.fire(self.bash('./ship.sh', '', session='later', cwd=str(work)), **url))

    def test_when_the_turn_ends_without_the_offer_then_the_stop_is_blocked_once(self):
        self.fire(self.opened())
        self.assertEqual(self.fire(self.stop(), '--stop')['decision'], 'block')
        self.assertEqual(self.fire(self.stop(), '--stop'), {'continue': True})

    def test_when_the_offer_was_made_or_stop_mode_is_off_then_the_stop_passes(self):
        self.fire(self.opened())
        self.assertIsNone(self.fire(self.stop()))
        self.assertEqual(self.fire(self.stop('Open the Agent Session Review for o/r#12?'), '--stop'), {'continue': True})

    def test_when_another_hook_continued_the_stop_then_it_still_blocks_once_per_pr(self):
        self.fire(self.opened())
        self.assertEqual(self.fire({**self.stop(), 'stop_hook_active': True}, '--stop')['decision'], 'block')
        self.assertEqual(self.fire({**self.stop(), 'stop_hook_active': True}, '--stop'), {'continue': True})

    def test_when_the_closing_only_mentions_the_review_then_the_stop_is_blocked(self):
        self.fire(self.opened())
        said = "PR is open. I haven't asked yet whether you want the Agent Session Review opened."
        self.assertEqual(self.fire(self.stop(said), '--stop')['decision'], 'block')

    def test_when_a_comment_prints_a_fresh_pr_link_then_it_is_not_reported_as_opened(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'app.py'}]})
        for n, command in enumerate(('gh pr comment https://github.com/o/r/pull/1 -b "looks good"',
                                     'gh pr edit 1 --add-label review', 'git push origin feat')):
            self.assertIsNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/1', session=f'c{n}'), FAKE_GH_PRS=prs), command)
        self.assertIsNotNone(self.fire(self.bash('gh api -X POST repos/o/r/pulls -f head=feat', 'https://github.com/o/r/pull/1',
                                                 session='api'), FAKE_GH_PRS=prs))

    def test_when_the_closing_only_says_the_review_is_available_then_the_stop_is_blocked(self):
        self.fire(self.opened())
        said = 'The PR is open. I can open the Agent Session Review later.'
        self.assertEqual(self.fire(self.stop(said), '--stop')['decision'], 'block')
        self.fire(self.opened(session='s2'))
        said = 'The PR is open. I can open the Agent Session Review if you want.'
        self.assertEqual(self.fire(self.stop(said, session='s2'), '--stop'), {'continue': True})

    def test_when_another_hook_continues_after_the_offer_then_the_final_closing_is_checked(self):
        self.fire(self.opened())
        self.assertEqual(self.fire(self.stop('Open the Agent Session Review for o/r#12?'), '--stop'), {'continue': True})
        self.assertEqual(self.fire({**self.stop('Lint passes now.'), 'stop_hook_active': True}, '--stop')['decision'], 'block')
        self.fire({'hook_event_name': 'UserPromptSubmit', 'session_id': 's1', 'prompt': 'not now'})
        self.assertEqual(self.fire(self.stop('Done.'), '--stop'), {'continue': True})

    def test_when_the_offer_was_asked_in_a_dialog_this_turn_then_the_stop_passes(self):
        self.fire({'hook_event_name': 'UserPromptSubmit', 'session_id': 's1', 'prompt': 'open the PR'})
        self.fire(self.opened())
        transcript = Path(self.home.name, 'transcript.jsonl')
        now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        ask = {'type': 'assistant', 'timestamp': now, 'message': {'content': [{'type': 'tool_use', 'name': 'AskUserQuestion',
               'input': {'questions': [{'question': 'Open the Agent Session Review for o/r#12?'}]}}]}}
        transcript.write_text(json.dumps(ask) + '\n')
        event = {**self.stop('OK, not opening it.'), 'transcript_path': str(transcript)}
        self.assertEqual(self.fire(event, '--stop'), {'continue': True})
        transcript.write_text(json.dumps({**ask, 'timestamp': OLD}) + '\n')  # a dialog from an earlier turn
        self.assertEqual(self.fire(event, '--stop')['decision'], 'block')

    def test_when_the_default_branch_is_master_then_a_docs_only_pr_is_still_skipped(self):
        work, git = self.repo()
        git('push', '-q', 'origin', 'main:master'); git('update-ref', '-d', 'refs/remotes/origin/main')
        (work / 'README.md').write_text('typo fixed\n'); git('add', '-A'); git('commit', '-q', '-m', 'docs')
        self.assertIsNone(self.fire({**self.opened(), 'cwd': str(work)}))

    def test_when_git_c_names_a_quoted_folder_with_spaces_then_its_push_counts(self):
        work, git = self.repo()
        spaced = work.with_name('work tree'); work.rename(spaced)
        (spaced / 'app.py').write_text('print(1)\n')
        git('add', '-A', cwd=spaced); git('commit', '-q', '-m', 'code', cwd=spaced); git('push', '-q', cwd=spaced)
        for n, quoted in enumerate((f'"{spaced}"', f"'{spaced}'")):
            event = self.bash(f'git -C {quoted} push', '', session=f'q{n}', cwd=self.home.name)
            self.assertIsNotNone(self.fire(event, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/7'), quoted)

    def test_when_a_shell_wraps_a_gitlab_or_azure_create_then_its_new_request_counts(self):
        for n, (command, url) in enumerate((('cmd /c glab mr create -f', 'https://gitlab.com/o/r/-/merge_requests/4'),
                                            ('bash -c "az repos pr create --title x"', 'https://dev.azure.com/o/p/_git/r/pullrequest/9'))):
            context = self.fire(self.bash(command, url + '\n', session=f'g{n}'))['hookSpecificOutput']['additionalContext']
            self.assertIn(f'{url} was just opened', context)
        self.assertIsNone(self.fire(self.bash('echo "cmd /c glab mr create"', 'https://gitlab.com/o/r/-/merge_requests/5', session='e')))

    def test_when_python_runs_a_module_or_inline_code_then_it_could_open_or_push(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'app.py'}]})
        for n, command in enumerate(('python3 -m tools.release', 'python -c "import ship; ship.main()"', 'node -e "require(\'./ship\')"')):
            self.assertIsNotNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/1', session=f'p{n}'), FAKE_GH_PRS=prs), command)
        for n, command in enumerate(('python3 --version', 'python3 -m json.tool state.json', 'python3 -m pytest -q')):
            self.assertIsNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/1', session=f'i{n}'), FAKE_GH_PRS=prs), command)

    def test_when_a_pr_already_blocked_a_stop_then_later_pushes_do_not_block_again(self):
        self.fire(self.opened(url='https://github.com/o/r/pull/7'))
        self.assertEqual(self.fire(self.stop(), '--stop')['decision'], 'block')
        state_file = next(Path(self.home.name, 'offer-hook').glob('s1.json'))
        state = json.loads(state_file.read_text())
        state['pending'].append({'pr': 'https://github.com/o/r/pull/7', 'what': 'new commits were pushed'})
        state_file.write_text(json.dumps(state))
        self.assertEqual(self.fire(self.stop('Pushed the lint fix.'), '--stop'), {'continue': True})

    def test_when_gh_pr_create_prints_an_existing_old_pr_then_nothing_is_added(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': OLD, 'files': [{'path': 'app.py'}]})
        out = 'a pull request for branch "feat" into branch "main" already exists:\nhttps://github.com/o/r/pull/1'
        self.assertIsNone(self.fire(self.bash('gh pr create -f', out), FAKE_GH_PRS=prs))

    def test_when_a_pr_changes_only_requirements_txt_then_the_offer_is_still_added(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'requirements.txt'}]})
        self.assertIsNotNone(self.fire(self.bash('./open-pr.sh', 'https://github.com/o/r/pull/1'), FAKE_GH_PRS=prs))

    def test_when_many_pr_links_are_printed_then_only_the_last_few_are_looked_up(self):
        log = Path(self.home.name, 'gh.log')
        out = '\n'.join(f'https://github.com/o/r/pull/{n}' for n in range(1, 11))
        self.assertIsNone(self.fire(self.bash('./release-notes.sh', out), FAKE_GH_LOG=str(log)))
        self.assertEqual(len(log.read_text().splitlines()), 3)
        self.fire(self.bash('./release-notes.sh', out), FAKE_GH_LOG=str(log))
        self.assertEqual(len(log.read_text().splitlines()), 3)  # all ten are remembered as old

    def test_when_windows_or_inline_shells_only_read_then_a_fresh_link_adds_nothing(self):
        prs = self.prs(r={'state': 'OPEN', 'createdAt': NOW, 'files': [{'path': 'app.py'}]})
        for n, command in enumerate(('cmd /c more state.json', 'powershell -Command Get-Content state.json',
                                     'pwsh -c "Get-Content state.json"', 'bash -c "cat state.json"')):
            self.assertIsNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/1', session=f'r{n}'),
                                        FAKE_GH_PRS=prs), command)
        for n, command in enumerate(('cmd /c gh pr create -f', 'bash -c "./open-pr.sh"', 'pwsh -File open-pr.ps1')):
            self.assertIsNotNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/1', session=f'w{n}'),
                                           FAKE_GH_PRS=prs), command)

    def test_when_a_push_prints_its_existing_pr_link_then_the_push_still_counts(self):
        work, git = self.repo()
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code'); git('push', '-q')
        prs = self.prs(r={'state': 'OPEN', 'createdAt': OLD, 'files': [{'path': 'app.py'}]})
        event = self.bash('git push && gh pr view --json url -q .url', 'https://github.com/o/r/pull/1', cwd=str(work))
        context = self.fire(event, FAKE_GH_PRS=prs, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/1')
        self.assertIn('new commits were pushed to https://github.com/o/r/pull/1', context['hookSpecificOutput']['additionalContext'])

    def test_when_a_command_pushes_after_changing_directory_then_that_checkout_is_checked(self):
        work, git = self.repo()
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code'); git('push', '-q')
        event = self.bash(f'cd "{work}" && git push', '', cwd=self.home.name)
        self.assertIsNotNone(self.fire(event, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/7'))

    def test_when_a_gh_write_follows_a_push_it_did_not_make_then_nothing_is_added(self):
        work, git = self.repo()
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code'); git('push', '-q')
        event = self.bash('gh pr comment 7 -b "thanks"', '', session='other', cwd=str(work))
        self.assertIsNone(self.fire(event, FAKE_GH_BRANCH_PR='https://github.com/o/r/pull/7'))

    def test_when_codex_reports_the_command_as_cmd_then_the_pr_is_still_found(self):
        event = {**self.opened(session='codex'), 'tool_input': {'cmd': 'gh pr create --fill'}}
        self.assertIn('was just opened', self.fire(event)['hookSpecificOutput']['additionalContext'])

    def test_when_the_pr_only_changes_docs_then_nothing_is_added(self):
        work, git = self.repo()
        git('update-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        (work / 'README.md').write_text('typo fixed\n'); git('add', '-A'); git('commit', '-q', '-m', 'docs')
        self.assertIsNone(self.fire({**self.opened(), 'cwd': str(work)}))
        (work / 'app.py').write_text('print(1)\n'); git('add', '-A'); git('commit', '-q', '-m', 'code')
        self.assertIsNotNone(self.fire({**self.opened(url='https://github.com/o/r/pull/13'), 'cwd': str(work)}))

    def test_when_a_command_only_mentions_pr_create_then_nothing_is_added(self):
        for command in ('echo "run gh pr create next"', "grep -n 'gh pr create' notes.md"):
            self.assertIsNone(self.fire(self.bash(command, 'https://github.com/o/r/pull/12', session=command)), command)

    def test_when_pr_creation_fails_or_the_hook_is_off_then_nothing_is_added(self):
        self.assertIsNone(self.fire(self.bash('gh pr create', 'aborted: you must first push the current branch')))
        self.assertIsNone(self.fire(self.opened(session='s2'), QODO_AGENT_SESSION_REVIEW_OFFER='off'))


if __name__ == '__main__':
    unittest.main()
