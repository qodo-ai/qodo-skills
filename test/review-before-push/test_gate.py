import json
import subprocess
import sys
import unittest
from pathlib import Path

from fixtures import SCRIPT, Repo, agy_payload, claude_payload, gate, sh


class PushDetection(unittest.TestCase):
    CASES = {
        "git push": True,
        "git push origin HEAD 2>&1 | tail -5": True,
        "cd sub && git push -u origin feat": True,
        "git -C /x push": True,
        "bash -lc 'git push origin main'": True,
        "FOO=1 git push": True,
        "git status;git push": True,
        "git status\ngit push": True,
        "(git push)": True,
        "git log --oneline": False,
        "echo 'git push'": False,
        "git commit -m 'fix; git push later'": False,
        "git pushx": False,
        "if git push; then echo ok; fi": True,
        "while true; do git push && break; done": True,
        "git --git-dir=/x/.git push": True,
        "sudo -u alice git push": True,
        "env -u FOO git push": True,
        "env -S 'git push'": True,
        "env --split-string='git push origin x'": True,
    }

    def test_detection(self):
        for cmd, expected in self.CASES.items():
            with self.subTest(cmd=cmd):
                self.assertEqual(bool(gate.find_pushes(cmd, "/w")), expected)

    def test_cwd_tracking(self):
        self.assertEqual(gate.find_pushes("cd sub && git push", "/w")[0]["cwd"], "/w/sub")
        self.assertEqual(gate.find_pushes("git -C /other push", "/w")[0]["cwd"], "/other")

    def test_redirection_fd_is_not_a_refspec(self):
        # Regression: `2>&1` used to leave "2" behind as a push source (found in a live Claude run).
        self.assertEqual(gate.find_pushes("git push origin e2e2/claude:e2e2/claude 2>&1 | tail -5", "/w")[0]["args"],
                         ["origin", "e2e2/claude:e2e2/claude"])
        self.assertEqual(gate.find_pushes("git push origin HEAD 2> err.txt", "/w")[0]["args"], ["origin", "HEAD"])

    def test_git_dir_and_work_tree_select_repo(self):
        self.assertEqual(gate.find_pushes("git --git-dir=/other/.git push", "/w")[0]["cwd"], "/other")
        self.assertEqual(gate.find_pushes("git --work-tree /wt push", "/w")[0]["cwd"], "/w")
        self.assertEqual(gate.find_pushes("git --git-dir=/srv/bare.git push", "/w")[0]["cwd"], "/srv/bare.git")

    def test_unparseable_mentioning_push_fails_closed(self):
        self.assertTrue(gate.find_pushes("git push 'unterminated", "/w")[0].get("unparsed"))

    def test_needs_gate(self):
        self.assertTrue(gate.push_needs_gate(["origin", "feature"]))
        self.assertFalse(gate.push_needs_gate(["--dry-run"]))
        self.assertFalse(gate.push_needs_gate(["origin", "--delete", "old"]))
        self.assertFalse(gate.push_needs_gate(["origin", ":old"]))


class GateBehaviour(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.commit("a.py", "print(1)\n", "change")

    def tearDown(self):
        self.r.close()

    def hook(self, agent, payload):
        return self.r.run(["hook", "--agent", agent], stdin=payload)

    def test_claude_denies_then_allows_after_record(self):
        p = self.hook("claude", claude_payload("git push -u origin feature 2>&1 | tail -5", self.r.work))
        self.assertEqual(p.returncode, 0, p.stderr)
        out = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("qodo-review skill", out["permissionDecisionReason"])
        self.assertIn("record <operation-id>", out["permissionDecisionReason"])
        rec = self.r.record(self.r.result())
        self.assertEqual(rec.returncode, 0, rec.stdout + rec.stderr)
        p = self.hook("claude", claude_payload("git push -u origin feature 2>&1 | tail -5", self.r.work))
        self.assertEqual((p.returncode, p.stdout), (0, ""))

    def test_codex_uses_same_contract(self):
        p = self.hook("codex", claude_payload("git push", self.r.work))
        self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_non_push_and_non_shell_are_silent(self):
        self.assertEqual(self.hook("claude", claude_payload("git status", self.r.work)).stdout, "")
        self.assertEqual(self.hook("claude", claude_payload("x", self.r.work, tool="Read")).stdout, "")

    def test_antigravity_always_exits_zero_with_decision(self):
        p = self.hook("antigravity", agy_payload("git push", self.r.work))
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["decision"], "deny")
        self.assertEqual(json.loads(self.hook("antigravity", agy_payload("ls", self.r.work)).stdout)["decision"], "allow")
        self.assertEqual(json.loads(self.hook("antigravity", agy_payload("x", self.r.work, "read_file")).stdout)["decision"], "allow")
        self.r.record(self.r.result())
        self.assertEqual(json.loads(self.hook("antigravity", agy_payload("git push", self.r.work)).stdout)["decision"], "allow")

    def test_unreadable_input_blocks_only_possible_pushes(self):
        # A host that changes its hook format must not lose every shell command to this gate.
        folder = '{"renamed": "%s", "cwd": "/work/github/push-notifications"'
        shapes = (folder, "{not json %s", '["%s"]', '{"tool_name": "Bash", "tool_input": "%s"}', '{"toolCall": "%s"}')
        for agent in ("claude", "codex", "antigravity"):
            for shape in shapes[:3] + ((shapes[4],) if agent == "antigravity" else (shapes[3],)):
                for command, allowed in (("ls", True), ("npm test", True), ("git status", True), ("git push", False),
                                         ("git -C repo push origin main", False), ("git 'pu'sh", False),
                                         ("git config qodo.reviewBeforePush false", False)):
                    with self.subTest(agent=agent, shape=shape, command=command):
                        p = self.hook(agent, shape % command)
                        self.assertEqual(p.returncode, 0, p.stderr)
                        if agent == "antigravity":
                            self.assertEqual(json.loads(p.stdout)["decision"], "allow" if allowed else "deny")
                        elif allowed:
                            self.assertEqual(p.stdout, "")
                        else:
                            self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_damaged_bytes_do_not_hide_a_push(self):
        payload = claude_payload("git push", self.r.work).encode().replace(b'"command"', b'"comm\xffand"')
        p = subprocess.run([sys.executable, str(SCRIPT), "hook", "--agent", "claude"], cwd=self.r.work,
                           input=payload, capture_output=True)
        self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_recognized_push_stays_blocked_on_unexpected_error(self):
        # The raw input never spells "push", so only the parsed command shows that this is one.
        self.r.record(self.r.result())
        for receipt in (Path(self.r.work) / ".git/qodo-review-before-push/receipts").glob("*.json"):
            receipt.write_text("[]", encoding="utf-8")
        p = self.hook("claude", claude_payload("git push", self.r.work).replace("push", "\\u0070ush"))
        out = json.loads(p.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("could not evaluate", out["permissionDecisionReason"])

    def test_push_outside_repo_denied(self):
        p = self.hook("claude", claude_payload("git push", self.r.tmp))
        self.assertEqual(json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_new_commit_after_review_blocks_again(self):
        self.r.record(self.r.result())
        self.r.commit("b.py", "print(2)\n", "unreviewed")
        self.assertEqual(self.r.run(["status"]).returncode, 1)

    def test_superset_review_with_unrelated_untracked_file_accepted_unless_strict(self):
        (self.r.work / "notes.txt").write_text("scratch\n")  # unrelated untracked file
        rec = self.r.record(self.r.result(tree=self.r.snapshot_tree()))
        self.assertEqual(rec.returncode, 0, rec.stderr)
        self.assertIn("uncommitted files", self.r.run(["status"]).stdout)
        (self.r.work / ".git" / "info" / "exclude").write_text(".qodo/\n")
        (self.r.work / ".qodo").mkdir()
        (self.r.work / ".qodo" / "push-gate.json").write_text(json.dumps({"require_exact_tree": True}))
        self.assertEqual(self.r.run(["status"]).returncode, 1)
        self.assertNotEqual(self.r.record(self.r.result(tree=self.r.snapshot_tree())).returncode, 0)

    def test_review_of_locally_reverted_pushed_file_rejected(self):
        (self.r.work / "a.py").write_text("print('reverted locally')\n")  # differs from the commit
        rec = self.r.record(self.r.result(tree=self.r.snapshot_tree()))
        self.assertNotEqual(rec.returncode, 0)
        self.assertIn("uncommitted version of a.py", rec.stderr)

    def test_superset_whose_worktree_changed_since_review_rejected(self):
        rec = self.r.record(self.r.result(tree="1" * 40))
        self.assertNotEqual(rec.returncode, 0)
        self.assertIn("no longer in the working tree", rec.stderr)

    def test_tightening_coverage_policy_invalidates_incomplete_receipt(self):
        (self.r.work / ".git" / "info" / "exclude").write_text(".qodo/\n")
        (self.r.work / ".qodo").mkdir()
        cfg = self.r.work / ".qodo" / "push-gate.json"
        cfg.write_text(json.dumps({"require_complete_coverage": False}))
        self.assertEqual(self.r.record(self.r.result(complete=False)).returncode, 0)
        cfg.write_text(json.dumps({"require_complete_coverage": True}))
        self.assertIn("complete coverage", self.r.run(["status"]).stdout)

    def test_bypass_attempts_denied(self):
        self.r.record(self.r.result())
        for cmd in ("git push --no-verify", "QODO_PUSH_GATE_SKIP=1 git push", "git -c core.hooksPath=/dev/null push"):
            with self.subTest(cmd=cmd):
                out = json.loads(self.hook("claude", claude_payload(cmd, self.r.work)).stdout)
                self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_commit_then_push_in_one_command_denied(self):
        self.r.record(self.r.result())
        for cmd in ("git commit --allow-empty -m x && git push", "git add -A; git commit -m y; git push origin feature",
                    "bash -c 'git commit --allow-empty -m z && git push'"):
            with self.subTest(cmd=cmd):
                self.assertIn("separate command", self.deny(cmd))
        self.assertIsNone(self.deny("git status && git fetch -q && git push origin feature"))

    def test_skip_name_inside_a_branch_name_is_not_a_bypass(self):
        sh(["git", "branch", "feature-QODO_PUSH_GATE_SKIP"], self.r.work)
        self.r.record(self.r.result())
        self.assertIsNone(self.deny("git push origin feature-QODO_PUSH_GATE_SKIP"))
        self.assertIn("reserved", self.deny("export QODO_PUSH_GATE_SKIP; git push"))

    def test_export_skip_anywhere_denied(self):
        self.r.record(self.r.result())
        cmd = "git commit --allow-empty -m x; export QODO_PUSH_GATE_SKIP=1; git push"
        out = json.loads(self.hook("claude", claude_payload(cmd, self.r.work)).stdout)
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_repo_option_and_url_resolve_to_remote(self):
        self.r.record(self.r.result())
        url = str(self.r.remote)
        for cmd in (f"git push --repo={url}", f"git push --repo {url}", f"git push {url} feature"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.hook("claude", claude_payload(cmd, self.r.work)).stdout, "")
        sh(["git", "init", "-q", "--bare", str(self.r.tmp / "other.git")], self.r.tmp)
        out = self.hook("claude", claude_payload(f"git push --repo={self.r.tmp / 'other.git'}", self.r.work)).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_tags_only_push_does_not_check_head(self):
        sh(["git", "tag", "old", "origin/main"], self.r.work)  # a commit the remote has
        self.assertEqual(self.hook("claude", claude_payload("git push --tags", self.r.work)).stdout, "")

    def deny(self, cmd):
        out = self.hook("claude", claude_payload(cmd, self.r.work)).stdout
        return json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"] if out else None

    def test_signed_flag_does_not_swallow_the_remote(self):
        root = str(self.r.work)
        remote, targets = gate.push_targets(root, ["--signed", "origin", "main"])
        self.assertEqual((remote, [l for l, _ in targets]), ("origin", ["main"]))

    def test_split_push_and_fetch_url_refused(self):
        sh(["git", "checkout", "-q", "main"], self.r.work)  # main is on the fetch server
        sh(["git", "init", "-q", "--bare", str(self.r.tmp / "push.git")], self.r.tmp)
        sh(["git", "remote", "set-url", "--push", "origin", str(self.r.tmp / "push.git")], self.r.work)
        self.assertIn("pushes to a different URL", self.deny("git push origin main"))

    def test_bare_push_follows_remote_push_config(self):
        sh(["git", "checkout", "-q", "main"], self.r.work)  # HEAD alone would be allowed
        self.assertIsNone(self.deny("git push"))
        sh(["git", "config", "remote.origin.push", "refs/heads/feature:refs/heads/feature"], self.r.work)
        self.assertIn("feature", self.deny("git push"))

    def test_bare_push_matching_mode_checks_existing_remote_branches(self):
        sh(["git", "push", "-q", "origin", "main:feature"], self.r.work)  # feature exists remotely, behind local
        sh(["git", "fetch", "-q", "origin"], self.r.work)
        sh(["git", "checkout", "-q", "main"], self.r.work)
        sh(["git", "config", "push.default", "matching"], self.r.work)
        self.assertIn("feature", self.deny("git push origin"))

    def test_mirror_includes_custom_refs(self):
        sh(["git", "update-ref", "refs/custom/x", "HEAD"], self.r.work)
        _, targets = gate.push_targets(str(self.r.work), ["--mirror", "origin"])
        self.assertIn("refs/custom/x", [l for l, _ in targets])

    def test_wildcard_refspec_expands(self):
        self.assertIn("refs/heads/feature", self.deny("git push origin 'refs/heads/*:refs/heads/*'"))
        self.r.record(self.r.result())
        self.assertIsNone(self.deny("git push origin 'refs/heads/*:refs/heads/*'"))

    def test_pushing_other_branch_is_checked(self):
        sh(["git", "checkout", "-q", "main"], self.r.work)  # main is already on origin
        out = self.hook("claude", claude_payload("git push origin feature", self.r.work)).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(self.hook("claude", claude_payload("git push origin main", self.r.work)).stdout, "")

    def test_new_branch_to_empty_second_remote_blocked(self):
        sh(["git", "checkout", "-q", "main"], self.r.work)
        sh(["git", "init", "-q", "--bare", str(self.r.tmp / "other.git")], self.r.tmp)
        sh(["git", "remote", "add", "other", str(self.r.tmp / "other.git")], self.r.work)
        out = self.hook("claude", claude_payload("git push other main", self.r.work)).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
