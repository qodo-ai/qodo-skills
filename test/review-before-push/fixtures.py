"""Shared fixtures for the Qodo Review Before Push gate tests (Python 3.8+, stdlib only)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills" / "qodo-review-before-push" / "scripts"
SCRIPT = SCRIPTS / "qodo_push_gate.py"
sys.path.insert(0, str(SCRIPTS))
import push_gate_core as core  # noqa: E402
import push_gate_parse as parse  # noqa: E402
import qodo_push_gate as entry  # noqa: E402

# One namespace for read-only use; patch the defining module (core, parse or entry) instead.
gate = types.SimpleNamespace(**{**vars(core), **vars(parse), **vars(entry)})
RECEIPTS = Path(".git") / "qodo-review-before-push" / "receipts"


def sh(args, cwd, **kw):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True, **kw).stdout.strip()


class Repo:
    """A work repo with an `origin` bare remote and one commit on main."""

    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="qrbp-"))
        self.remote = self.tmp / "remote.git"
        self.work = self.tmp / "work"
        sh(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], self.tmp)
        sh(["git", "init", "-q", "-b", "main", str(self.work)], self.tmp)
        for k, v in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false"),
                     ("tag.gpgsign", "false")):
            sh(["git", "config", k, v], self.work)
        sh(["git", "remote", "add", "origin", str(self.remote)], self.work)
        self.commit("README.md", "hello\n", "init")
        sh(["git", "push", "-q", "-u", "origin", "main"], self.work)
        sh(["git", "checkout", "-q", "-b", "feature"], self.work)

    def commit(self, name, content, msg):
        (self.work / name).write_text(content)
        sh(["git", "add", "-A"], self.work)
        sh(["git", "commit", "-q", "-m", msg], self.work)
        return sh(["git", "rev-parse", "HEAD"], self.work)

    def snapshot_tree(self):
        idx = self.tmp / "snap.idx"
        env = dict(os.environ, GIT_INDEX_FILE=str(idx))
        for args in (["read-tree", "HEAD"], ["add", "-A"]):
            subprocess.run(["git", *args], cwd=self.work, env=env, check=True, capture_output=True)
        tree = subprocess.run(["git", "write-tree"], cwd=self.work, env=env, check=True,
                              capture_output=True, text=True).stdout.strip()
        idx.unlink()
        return tree

    def rev(self, r):
        return sh(["git", "rev-parse", r], self.work)

    def result(self, *, base=None, tree=None, complete=True, findings=()):
        findings = list(findings)
        return {
            "findings": findings,
            "finding_state": {"complete": complete, "introduced": [f["id"] for f in findings],
                              "still_open": [], "resolved": [], "dismissed": []},
            "review_agent_comment": None,
            "meta": {"coverage": {"complete": complete}, "analysis": {"mode": "full"},
                     "run": {"id": "run1", "effort": {"requested": "auto", "effective": "lite"},
                             "snapshot": {"base_sha": base or self.rev("origin/main"),
                                          "commit_sha": self.rev("HEAD"),
                                          "tree_sha": tree or self.rev("HEAD^{tree}")}}},
        }

    def run(self, args, stdin="", env=None):
        e = dict(os.environ)
        e.update(env or {})
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.work, input=stdin,
                              capture_output=True, text=True, env=e)

    def record(self, result, env=None):
        f = self.tmp / "result.json"
        f.write_text(json.dumps(result))
        return self.run(["record", "--result-file", str(f)], env=env)

    def close(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def claude_payload(cmd, cwd, tool="Bash"):
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": {"command": cmd},
                       "cwd": str(cwd), "session_id": "s"})


def agy_payload(cmd, cwd, tool="run_command"):
    return json.dumps({"hookEventName": "PreToolUse", "cwd": str(cwd), "workspacePaths": [str(cwd)],
                       "toolCall": {"id": "t1", "name": tool, "args": {"CommandLine": cmd, "Cwd": str(cwd)}}})
