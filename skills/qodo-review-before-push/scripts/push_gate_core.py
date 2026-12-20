"""Receipts and push evaluation for the Qodo review-before-push gate.

A push may go ahead when every commit it sends that the remote lacks is covered by a
recorded, completed Qodo local review. Python 3.8+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VERSION = "1.3.0"
GATE_NAME = "qodo-review-before-push"
RECEIPT_DIR = "qodo-review-before-push"  # under `git rev-parse --git-common-dir`
CONFIG_FILE = Path(".qodo") / "push-gate.json"
ACTION_LEVELS = ("action_required", "remediation_recommended", "informational")
DEFAULT_CONFIG: Dict[str, Any] = {
    # Open findings at these levels block the push. Empty = only require a review.
    "block_on_action_levels": [],
    # Refuse receipts whose review reported incomplete coverage.
    "require_complete_coverage": True,
    # true: the reviewed tree must equal the pushed commit's tree exactly.
    # false: a review of HEAD's commit that also included uncommitted or untracked
    # files (a superset of what is pushed) is accepted and flagged in the receipt.
    "require_exact_tree": False,
}


# --------------------------------------------------------------------------- git helpers

class GateError(Exception):
    """A condition that must block a push (fail closed)."""


def git(args: List[str], cwd: str, check: bool = True) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise GateError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.returncode}")
    return proc.stdout.strip() if proc.returncode == 0 else ""


def repo_root(cwd: str) -> str:
    root = git(["rev-parse", "--show-toplevel"], cwd, check=False)
    if not root:
        raise GateError(f"{cwd} is not inside a git repository")
    return root


def receipts_dir(root: str) -> Path:
    common = git(["rev-parse", "--git-common-dir"], root)
    path = Path(common)
    if not path.is_absolute():
        path = Path(root) / path
    return path / RECEIPT_DIR / "receipts"


def is_ancestor(root: str, ancestor: str, descendant: str) -> bool:
    proc = subprocess.run(["git", "merge-base", "--is-ancestor", ancestor, descendant], cwd=root, capture_output=True)
    return proc.returncode == 0


def resolve(root: str, rev: str) -> str:
    return git(["rev-parse", "--verify", "--quiet", rev + "^{commit}"], root, check=False)


def tree_of(root: str, rev: str) -> str:
    return git(["rev-parse", rev + "^{tree}"], root)


def default_remote(root: str) -> str:
    branch = git(["symbolic-ref", "--quiet", "--short", "HEAD"], root, check=False)
    remote = git(["config", f"branch.{branch}.remote"], root, check=False) if branch else ""
    return remote or "origin"


def load_config(root: str) -> Dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    path = Path(root) / CONFIG_FILE
    if path.is_file():
        try:
            user = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise GateError(f"cannot read {CONFIG_FILE}: {exc}")
        if not isinstance(user, dict):
            raise GateError(f"{CONFIG_FILE} must contain a JSON object")
        cfg.update({k: v for k, v in user.items() if k in DEFAULT_CONFIG})
    levels = cfg["block_on_action_levels"]
    if not isinstance(levels, list) or any(lvl not in ACTION_LEVELS for lvl in levels):
        raise GateError(f"block_on_action_levels must be a list drawn from {list(ACTION_LEVELS)}")
    return cfg


def is_zero(sha: Optional[str]) -> bool:
    return not sha or set(sha) == {"0"}


def not_on_remote(root: str, rev: str, remote: Optional[str], remote_sha: Optional[str] = None) -> List[str]:
    """Commits reachable from `rev` that the destination remote does not already have,
    judged by its remote-tracking refs as of the last fetch (and the destination tip git
    reports, if any). Missing refs make this stricter. A remote branch deleted or rewound
    since the last fetch is still trusted: a known, documented limitation."""
    args = ["rev-list", rev, "--not"]
    if remote:
        require_same_push_and_fetch_url(root, remote)
        args.append(f"--remotes={remote}")
    if not is_zero(remote_sha) and resolve(root, remote_sha):
        args.append(remote_sha)
    out = git(args, root)
    return out.split() if out else []


# --------------------------------------------------------------------------- receipts

def find_receipt(root: str, sha: str, cfg: Dict[str, Any]) -> Tuple[Optional[Dict[str, Any]], str]:
    tree = tree_of(root, sha)
    path = receipts_dir(root) / f"{tree}.json"
    if not path.is_file() and not cfg["require_exact_tree"]:
        path = receipts_dir(root) / f"commit-{sha}.json"
    if not path.is_file():
        return None, f"no completed Qodo review is recorded for commit {sha[:12]} (tree {tree[:12]})"
    try:
        return json.loads(path.read_text(encoding="utf-8")), "ok"
    except (OSError, ValueError) as exc:
        return None, f"receipt {path} is unreadable: {exc}"


def blocking_findings(receipt: Dict[str, Any], cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    levels = set(cfg["block_on_action_levels"])
    # A finding whose level the result did not report counts as blocking whenever any level blocks.
    return [f for f in receipt.get("open_findings", [])
            if f.get("action_level") in levels or (levels and not f.get("action_level"))]


def evaluate(root: str, sha: str, remote: Optional[str] = "origin", remote_sha: Optional[str] = None) -> Tuple[bool, str]:
    """Decide whether commit `sha` may be pushed to `remote`. Returns (allowed, message).

    Allowed when the remote already has every commit, or when a recorded, complete
    review covers `sha` and its base is already on the remote, so that every commit
    being transferred lies inside the reviewed base..sha range."""
    cfg = load_config(root)
    if not not_on_remote(root, sha, remote, remote_sha):
        return True, f"{sha[:12]} is already on {remote or 'the remote'}; nothing new to review"
    receipt, why = find_receipt(root, sha, cfg)
    if receipt is None:
        return False, why
    base = (receipt.get("snapshot") or {}).get("base_sha") or ""
    if not base or not resolve(root, base) or not is_ancestor(root, base, sha):
        return False, f"recorded review base {base[:12] or '?'} is not an ancestor of {sha[:12]}"
    if not_on_remote(root, base, remote, remote_sha):
        return False, (
            f"the recorded review started at {base[:12]}, which {remote or 'the remote'} does not have, so some "
            "commits being pushed were not reviewed. Review from the merge base with the target branch "
            f"(run `git fetch {remote or 'origin'}` first if tracking refs are stale)")
    if cfg["require_complete_coverage"] and receipt.get("coverage_complete") is not True:
        return False, f"the recorded review of {sha[:12]} did not report complete coverage; review again"
    blockers = blocking_findings(receipt, cfg)
    if blockers:
        listed = "; ".join(f"[{f.get('action_level')}] {f.get('title')} ({f.get('id')})" for f in blockers[:5])
        return False, f"the Qodo review of {sha[:12]} has open findings that block pushing: {listed}"
    opens = receipt.get("open_findings", [])
    note = f"; {len(opens)} open finding(s) recorded, none at a blocking level" if opens else ""
    if receipt.get("reviewed_with_uncommitted_changes"):
        note += "; the review also included uncommitted files outside the pushed changes"
    return True, f"Qodo review {receipt.get('operation_id') or receipt.get('run_id')} covers {sha[:12]}{note}"


# --------------------------------------------------------------------------- qodo CLI

def qodo_executable() -> str:
    for candidate in (os.environ.get("QODO_BIN"), shutil.which("qodo"),
                      str(Path(os.environ.get("QODO_HOME", Path.home() / ".qodo")) / "bin" / "qodo")):
        if candidate and Path(candidate).exists():
            return candidate
    raise GateError("Qodo CLI not found (set QODO_BIN or install the Qodo Agentic Toolbox CLI)")


def fetch_result(operation_id: str) -> Dict[str, Any]:
    proc = subprocess.run([qodo_executable(), "review", "status", operation_id, "--json"],
                          capture_output=True, text=True)
    if proc.returncode == 2:
        raise GateError(f"review {operation_id} is still running; record it after it completes")
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        raise GateError(f"qodo review status exited {proc.returncode} without JSON: {proc.stderr.strip()[:300]}")
    if proc.returncode != 0:
        raise GateError(f"qodo review status failed: {json.dumps(data.get('error', data))[:300]}")
    return data


def working_snapshot_tree(root: str) -> str:
    """Tree of HEAD plus staged, unstaged and untracked (non-ignored) files, built in a
    temporary index so the user's index is untouched."""
    tmp_index = receipts_dir(root).parent / f"index.{os.getpid()}"
    tmp_index.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GIT_INDEX_FILE=str(tmp_index))
    try:
        for args in (["read-tree", "HEAD"], ["add", "-A"]):
            subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=True)
        return subprocess.run(["git", "write-tree"], cwd=root, env=env, capture_output=True,
                              text=True, check=True).stdout.strip()
    except subprocess.CalledProcessError as exc:
        raise GateError(f"could not snapshot the working tree: {exc.stderr!r}")
    finally:
        tmp_index.unlink(missing_ok=True)


def verify_superset(root: str, reviewed_tree: str, base: str, head: str) -> None:
    """A review of HEAD that also included uncommitted files is accepted only when the
    reviewed snapshot holds the committed version of every path the push changes."""
    if working_snapshot_tree(root) != reviewed_tree:
        raise GateError(
            "the review included uncommitted changes that are no longer in the working tree, so the gate cannot "
            "confirm what it saw. Commit or stash, review again, then record")
    changed = git(["diff", "--name-only", "-z", base, head], root).split("\0")
    for path in filter(None, changed):
        committed = git(["rev-parse", "--verify", "--quiet", f"{head}:{path}"], root, check=False)
        reviewed = git(["rev-parse", "--verify", "--quiet", f"{reviewed_tree}:{path}"], root, check=False)
        if committed != reviewed:
            raise GateError(
                f"the review saw an uncommitted version of {path}, not the committed one being pushed. "
                "Commit or stash local edits to pushed files, review again, then record")


def unwrap_result(data: Any) -> Any:
    """Accept MCP results as well as `qodo review status --json`:
    - a single `get-managed-agent-result` page (`chunk` plus `sha256`, no further cursor), or
    - the assembled artifact: {"output": "{\"result\": {...}, \"status\": \"completed\"}", ...}."""
    if isinstance(data, dict) and isinstance(data.get("chunk"), str) and "findings" not in data:
        if data.get("next_cursor") is not None or data.get("total_chunks", 1) != 1:
            raise GateError("this MCP result has more than one chunk: concatenate every page's chunk in order, "
                            "check the sha256, save the joined text, then record --result-file")
        digest = data.get("sha256")
        if not digest or hashlib.sha256(data["chunk"].encode("utf-8")).hexdigest() != digest:
            raise GateError("MCP result chunk is missing its sha256 or does not match it; save the page as returned")
        try:
            data = json.loads(data["chunk"])
        except ValueError:
            raise GateError("MCP result chunk is not JSON")
    if isinstance(data, dict) and isinstance(data.get("output"), str) and "findings" not in data:
        state = data.get("terminal_state")
        try:
            inner = json.loads(data["output"])
        except ValueError:
            raise GateError("MCP result artifact has an unparseable output field")
        status = inner.get("status") if isinstance(inner, dict) else None
        if status is None and state == "completed":
            status = "completed"  # the runtime may omit the inner status; the envelope says it completed
        if status != "completed" or state not in (None, "completed"):
            raise GateError(f"MCP review did not complete (terminal_state={state}, status={status})")
        data = inner.get("result")
    return data


def validate_result(data: Dict[str, Any], root: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    data = unwrap_result(data)
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list) or data.get("error"):
        raise GateError("not a completed Qodo review result (expected a findings list and no error)")
    run = (data.get("meta") or {}).get("run") or {}
    snap = run.get("snapshot") or {}
    tree, base, commit = snap.get("tree_sha"), snap.get("base_sha"), snap.get("commit_sha")
    if not tree or not base:
        raise GateError("review result has no meta.run.snapshot tree_sha/base_sha; upgrade the Qodo CLI")
    state_complete = (data.get("finding_state") or {}).get("complete")
    cov_complete = ((data.get("meta") or {}).get("coverage") or {}).get("complete")
    coverage_complete = state_complete is True and cov_complete is True
    if cfg["require_complete_coverage"] and not coverage_complete:
        raise GateError(f"review coverage is not complete (finding_state.complete={state_complete}, "
                        f"meta.coverage.complete={cov_complete}); rerun the review")
    head_tree = tree_of(root, "HEAD")
    head = git(["rev-parse", "HEAD"], root)
    superset = False
    if tree != head_tree:
        if cfg["require_exact_tree"] or commit != head:
            raise GateError(
                f"review covered tree {tree[:12]} (commit {str(commit)[:12]}) but HEAD is {head[:12]} with tree "
                f"{head_tree[:12]}. Review the commit you are pushing (commit the reviewed changes, or review "
                "again after committing), then record")
        verify_superset(root, tree, base, head)
        superset = True
    state = data.get("finding_state") or {}
    open_ids = {i if isinstance(i, str) else i.get("id") for key in ("introduced", "still_open") for i in state.get(key, [])}
    by_id = {f.get("id"): f for f in data["findings"]}
    open_findings = [
        dict({k: by_id.get(fid, {}).get(k) for k in ("title", "action_level", "category")}, id=fid)
        for fid in sorted(i for i in open_ids if i)
    ]
    return {
        "gate_version": VERSION,
        "recorded_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "run_id": run.get("id"),
        "snapshot": {"base_sha": base, "commit_sha": commit, "tree_sha": tree},
        "head_at_record": head,
        "reviewed_with_uncommitted_changes": superset,
        "coverage_complete": coverage_complete,
        "effort": run.get("effort"),
        "analysis_mode": ((data.get("meta") or {}).get("analysis") or {}).get("mode"),
        "open_findings": open_findings,
    }


def cmd_record(args: argparse.Namespace) -> int:
    root = repo_root(os.getcwd())
    cfg = load_config(root)
    if args.result_file:
        data = json.loads(Path(args.result_file).read_text(encoding="utf-8"))
        source = {"type": "result-file", "path": str(Path(args.result_file).resolve())}
    else:
        data = fetch_result(args.operation_id)
        source = {"type": "qodo review status", "operation_id": args.operation_id}
    receipt = validate_result(data, root, cfg)
    receipt["operation_id"] = args.operation_id
    receipt["source"] = source
    out_dir = receipts_dir(root)
    out_dir.mkdir(parents=True, exist_ok=True)
    if receipt["reviewed_with_uncommitted_changes"]:
        out = out_dir / f"commit-{receipt['head_at_record']}.json"
    else:
        out = out_dir / f"{receipt['snapshot']['tree_sha']}.json"
    out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Recorded Qodo review receipt: {out}")
    try:
        allowed, message = evaluate(root, git(["rev-parse", "HEAD"], root), default_remote(root))
    except SplitRemoteError as exc:  # the receipt is valid; the default remote just cannot be judged
        print(f"{len(receipt['open_findings'])} open finding(s); could not check HEAD against the default remote: {exc}")
        return 0
    print(f"{len(receipt['open_findings'])} open finding(s); push {'allowed' if allowed else 'still blocked'}: {message}")
    return 0 if allowed else 3


def cmd_status(_: argparse.Namespace) -> int:
    root = repo_root(os.getcwd())
    sha = git(["rev-parse", "HEAD"], root)
    try:
        allowed, message = evaluate(root, sha, default_remote(root))
    except GateError as exc:
        allowed, message = False, str(exc)
    print(f"{'ALLOW' if allowed else 'BLOCK'}: {message}")
    return 0 if allowed else 1


class SplitRemoteError(GateError):
    """The remote pushes to a different URL than it fetches from."""


def require_same_push_and_fetch_url(root: str, remote: str) -> None:
    """Tracking refs describe the fetch server. If the remote pushes somewhere else, they say
    nothing about what the push server has, so refuse rather than trust them."""
    fetch = set(git(["remote", "get-url", "--all", remote], root, check=False).split())
    push = set(git(["remote", "get-url", "--push", "--all", remote], root, check=False).split())
    if fetch and push and fetch != push:
        raise SplitRemoteError(
            f"remote {remote!r} pushes to a different URL than it fetches from, so the gate cannot tell "
            "which commits the push server already has. Add the push server as its own remote, "
            "`git fetch` it, and push to that remote")


def remote_name_for(root: str, remote: str, names: Optional[List[str]] = None) -> str:
    """Map a push URL back to a configured remote with that URL, so its tracking refs apply."""
    names = names if names is not None else git(["remote"], root).split()
    if remote in names:
        return remote
    for name in names:
        urls = git(["remote", "get-url", "--all", name], root, check=False).split()
        urls += git(["remote", "get-url", "--push", "--all", name], root, check=False).split()
        if remote in urls:
            return name
    return remote
