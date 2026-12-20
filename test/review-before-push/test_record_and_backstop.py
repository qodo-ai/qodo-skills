import hashlib
import json
import os
import shutil
import subprocess
import types
import unittest

from fixtures import RECEIPTS, SCRIPTS, Repo, agy_payload, claude_payload, core, entry, sh


class Record(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.commit("a.py", "print(1)\n", "change")

    def tearDown(self):
        self.r.close()

    def test_record_rejects_other_commit_review(self):
        res = self.r.result(tree="2" * 40)
        res["meta"]["run"]["snapshot"]["commit_sha"] = self.r.rev("HEAD~1")
        rec = self.r.record(res)
        self.assertNotEqual(rec.returncode, 0)
        self.assertIn("Review the commit you are pushing", rec.stderr)

    def test_record_rejects_incomplete_coverage(self):
        rec = self.r.record(self.r.result(complete=False))
        self.assertNotEqual(rec.returncode, 0)
        self.assertIn("coverage is not complete", rec.stderr)

    def test_record_rejects_error_envelope(self):
        bad = self.r.result()
        bad["error"] = {"code": "x"}
        rec = self.r.record(bad)
        self.assertNotEqual(rec.returncode, 0)
        self.assertIn("not a completed Qodo review result", rec.stderr)

    def test_review_base_newer_than_remote_blocks(self):
        # Review based on a local-only commit leaves that commit unreviewed.
        local_only = self.r.rev("HEAD")
        self.r.commit("c.py", "print(3)\n", "second")
        self.r.record(self.r.result(base=local_only))
        st = self.r.run(["status"])
        self.assertEqual(st.returncode, 1)
        self.assertIn("which origin does not have", st.stdout)

    def test_already_pushed_head_is_allowed(self):
        sh(["git", "checkout", "-q", "main"], self.r.work)
        self.assertEqual(self.r.run(["status"]).returncode, 0)

    def test_block_on_action_levels(self):
        (self.r.work / ".qodo").mkdir()
        (self.r.work / ".qodo" / "push-gate.json").write_text(json.dumps({"block_on_action_levels": ["action_required"]}))
        sh(["git", "add", "-A"], self.r.work)
        sh(["git", "commit", "-q", "-m", "config"], self.r.work)
        finding = {"id": "f1", "title": "Bad", "action_level": "action_required", "category": "Correctness"}
        rec = self.r.record(self.r.result(findings=[finding]))
        self.assertEqual(rec.returncode, 3, rec.stdout + rec.stderr)
        st = self.r.run(["status"])
        self.assertIn("block pushing", st.stdout)
        info = dict(finding, id="f2", action_level="informational")
        self.assertEqual(self.r.record(self.r.result(findings=[info])).returncode, 0)

    def test_open_finding_without_details_blocks_when_policy_blocks(self):
        (self.r.work / ".qodo").mkdir()
        (self.r.work / ".qodo" / "push-gate.json").write_text(json.dumps({"block_on_action_levels": ["action_required"]}))
        sh(["git", "add", "-A"], self.r.work)
        sh(["git", "commit", "-q", "-m", "config"], self.r.work)
        res = self.r.result()
        res["finding_state"]["introduced"] = ["ghost"]  # reported open, no details in findings[]
        self.assertEqual(self.r.record(res).returncode, 3)

    def test_record_by_operation_id_uses_qodo_status(self):
        fake = self.r.tmp / "qodo"
        result = self.r.tmp / "status.json"
        result.write_text(json.dumps(self.r.result()))
        fake.write_text(f"#!/bin/sh\n[ \"$1 $2\" = 'review status' ] || exit 9\ncat '{result}'\nexit ${{FAKE_RC:-0}}\n")
        fake.chmod(0o755)
        running = self.r.run(["record", "op-1"], env={"QODO_BIN": str(fake), "FAKE_RC": "2"})
        self.assertIn("still running", running.stderr)
        ok = self.r.run(["record", "op-1"], env={"QODO_BIN": str(fake)})
        self.assertEqual(ok.returncode, 0, ok.stderr)
        receipt = json.loads(next((self.r.work / RECEIPTS).glob("*.json")).read_text())
        self.assertEqual(receipt["operation_id"], "op-1")

    def test_record_accepts_mcp_result_artifact(self):
        # get-managed-agent-result returns the review as a JSON string inside an envelope
        inner = json.dumps({"result": self.r.result(), "status": "completed"})
        envelope = {"agent_id": "a2a:pre-pr-review", "output": inner, "terminal_state": "completed"}
        ok = self.r.record(envelope)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        failed = {"agent_id": "a2a:pre-pr-review", "output": json.dumps({"result": self.r.result(), "status": "failed"}),
                  "terminal_state": "failed"}
        self.assertNotEqual(self.r.record(failed).returncode, 0)
        no_status = {"agent_id": "a2a:pre-pr-review", "output": json.dumps({"result": self.r.result()})}
        self.assertIn("did not complete", self.r.record(no_status).stderr)
        # The runtime may omit the inner status; the envelope's terminal_state then says it completed.
        completed_envelope = dict(no_status, terminal_state="completed")
        self.assertEqual(self.r.record(completed_envelope).returncode, 0)

    def test_record_accepts_single_mcp_result_page(self):
        envelope = json.dumps({"agent_id": "a2a:pre-pr-review", "terminal_state": "completed",
                               "output": json.dumps({"result": self.r.result(), "status": "completed"})})
        page = {"operation_id": "op-1", "status": "completed", "terminal": True, "chunk": envelope,
                "encoding": "json-ascii", "offset_bytes": 0, "total_chunks": 1, "next_cursor": None,
                "total_bytes": len(envelope), "sha256": hashlib.sha256(envelope.encode()).hexdigest()}
        self.assertEqual(self.r.record(page).returncode, 0)
        partial = dict(page, total_chunks=2, next_cursor="c2")
        self.assertIn("concatenate", self.r.record(partial).stderr)
        corrupt = dict(page, sha256="0" * 64)
        self.assertIn("sha256", self.r.record(corrupt).stderr)
        no_digest = {k: v for k, v in page.items() if k != "sha256"}
        self.assertIn("sha256", self.r.record(no_digest).stderr)

    def test_record_fails_when_post_check_fails_for_other_reasons(self):
        f = self.r.tmp / "result.json"
        f.write_text(json.dumps(self.r.result()))
        old_cwd, old_eval = os.getcwd(), core.evaluate
        def boom(*a, **k):
            raise core.GateError("git exploded")
        try:
            os.chdir(self.r.work)
            core.evaluate = boom
            with self.assertRaisesRegex(core.GateError, "git exploded"):
                core.cmd_record(types.SimpleNamespace(result_file=str(f), operation_id=None))
        finally:
            core.evaluate = old_eval
            os.chdir(old_cwd)

    def test_record_and_status_survive_split_url_default_remote(self):
        sh(["git", "remote", "set-url", "--push", "origin", str(self.r.tmp / "elsewhere.git")], self.r.work)
        rec = self.r.record(self.r.result())
        self.assertEqual(rec.returncode, 0, rec.stderr)
        self.assertTrue(any((self.r.work / RECEIPTS).glob("*.json")))
        self.assertIn("pushes to a different URL", rec.stdout)
        st = self.r.run(["status"])
        self.assertEqual(st.returncode, 1)
        self.assertIn("BLOCK", st.stdout)



class GitBackstop(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.r.commit("a.py", "print(1)\n", "change")

    def tearDown(self):
        self.r.close()

    def test_real_git_push_blocked_then_allowed(self):
        inst = self.r.run(["backstop"])
        self.assertEqual(inst.returncode, 0, inst.stderr)
        blocked = subprocess.run(["git", "push", "-q", "origin", "feature"], cwd=self.r.work, capture_output=True, text=True)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("push blocked", blocked.stderr)
        self.r.record(self.r.result())
        ok = subprocess.run(["git", "push", "-q", "origin", "feature"], cwd=self.r.work, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_skip_env(self):
        self.r.run(["backstop"])
        ok = subprocess.run(["git", "push", "-q", "origin", "feature"], cwd=self.r.work, capture_output=True, text=True,
                            env=dict(os.environ, QODO_PUSH_GATE_SKIP="1"))
        self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_tag_on_local_only_commit_blocked(self):
        self.r.run(["backstop"])
        sh(["git", "tag", "-a", "v1", "-m", "v1"], self.r.work)
        blocked = subprocess.run(["git", "push", "-q", "origin", "v1"], cwd=self.r.work, capture_output=True, text=True)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertIn("refs/tags/v1", blocked.stderr)

    def test_new_branch_to_empty_second_remote_blocked(self):
        self.r.run(["backstop"])
        sh(["git", "checkout", "-q", "main"], self.r.work)
        sh(["git", "init", "-q", "--bare", str(self.r.tmp / "other.git")], self.r.tmp)
        sh(["git", "remote", "add", "other", str(self.r.tmp / "other.git")], self.r.work)
        blocked = subprocess.run(["git", "push", "-q", "other", "main"], cwd=self.r.work, capture_output=True, text=True)
        self.assertNotEqual(blocked.returncode, 0)

    def test_foreign_git_hook_preserved_and_remove_is_clean(self):
        hook = self.r.work / ".git" / "hooks" / "pre-push"
        hook.write_text("#!/bin/sh\nexit 0\n")
        res = self.r.run(["backstop"])
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("left it unchanged", res.stderr)
        self.assertEqual(hook.read_text(), "#!/bin/sh\nexit 0\n")
        hook.unlink()
        self.assertEqual(self.r.run(["backstop"]).returncode, 0)
        copy = self.r.work / ".git" / "qodo-review-before-push" / "gate"
        self.assertEqual(sorted(p.name for p in copy.iterdir()), sorted(entry.GATE_FILES))
        self.assertEqual(self.r.run(["backstop", "--remove"]).returncode, 0)
        self.assertFalse(hook.exists())
        self.assertFalse(copy.exists())

    def test_backstop_survives_the_plugin_moving(self):
        self.r.run(["backstop"])
        moved = self.r.tmp / "plugin-cache"
        shutil.copytree(SCRIPTS, moved)  # the hook must not depend on the plugin's path
        blocked = subprocess.run(["git", "push", "-q", "origin", "feature"], cwd=self.r.work, capture_output=True, text=True)
        self.assertIn("push blocked", blocked.stderr)
        self.assertIn(str(self.r.work / ".git" / "qodo-review-before-push" / "gate"), blocked.stderr)


class PluginEntry(unittest.TestCase):
    """The plugin runs `qodo_push_gate.py --hook`; QODO_PLUGIN_HOST picks Antigravity's format."""

    def setUp(self):
        self.r = Repo()
        self.r.commit("a.py", "print(1)\n", "change")

    def tearDown(self):
        self.r.close()

    def test_host_format_follows_plugin_host(self):
        out = self.r.run(["--hook"], stdin=claude_payload("git push", self.r.work)).stdout
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        out = self.r.run(["--hook"], stdin=agy_payload("git push", self.r.work), env={"QODO_PLUGIN_HOST": "antigravity"}).stdout
        self.assertEqual(json.loads(out)["decision"], "deny")

    def test_repo_opt_out_allows_push_and_skips_backstop(self):
        self.r.run(["backstop"])
        sh(["git", "config", "qodo.reviewBeforePush", "false"], self.r.work)
        self.assertEqual(self.r.run(["--hook"], stdin=claude_payload("git push", self.r.work)).stdout, "")
        ok = subprocess.run(["git", "push", "-q", "origin", "feature"], cwd=self.r.work, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)

    def test_agent_cannot_change_the_opt_out(self):
        for cmd in ("git config qodo.reviewBeforePush false", "git config --local qodo.reviewbeforepush 0"):
            with self.subTest(cmd=cmd):
                out = self.r.run(["--hook"], stdin=claude_payload(cmd, self.r.work)).stdout
                self.assertIn("only the user", json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"])
        self.assertEqual(self.r.run(["--hook"], stdin=claude_payload("git config --get qodo.reviewBeforePush", self.r.work)).stdout, "")
        wrapped_read = "bash -c 'git config --get qodo.reviewBeforePush'"
        self.assertEqual(self.r.run(["--hook"], stdin=claude_payload(wrapped_read, self.r.work)).stdout, "")
        wrapped_write = "bash -c 'git config qodo.reviewBeforePush false'"
        self.assertIn("only the user", self.r.run(["--hook"], stdin=claude_payload(wrapped_write, self.r.work)).stdout)
        sneaky = "git config qodo.reviewBeforePush false; git config --get qodo.reviewBeforePush; git push"
        out = self.r.run(["--hook"], stdin=claude_payload(sneaky, self.r.work)).stdout
        self.assertIn("only the user", json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"])


if __name__ == "__main__":
    unittest.main()
