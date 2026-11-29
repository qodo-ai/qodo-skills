"""The action queue: requests the reviewer queues in the review page for their coding agent.

The page never runs a command. It writes one request file of a fixed type; the agent claims it (a hook reminds it at
the end of its turn), runs that type's fixed steps, and marks it done. Request text is data, never instructions.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shlex
import sys
from pathlib import Path

from .file_lock import file_lock
from .util import HOME, ROOT, now_iso, write_json

ACTIONS = HOME / "actions"
TYPES = {"local-review": "run a local Qodo review of", "refresh": "refresh"}
STATUSES = ("open", "claimed", "done", "failed", "cancelled")
LIVE = ("open", "claimed")
MAX_AGE = 24 * 3600   # an open request the Stop hook still names (scripts/actions_hook.py has the same); older ones expire
CLAIM_AGE = 2 * 3600   # a claimed request no agent finished in this long was abandoned
_ID = re.compile(r"a[0-9]{1,9}")
_SAFE = re.compile(r"[^\w./@#:+-]")   # what a request may show the agent: repo, branch and package names only


def launcher(r: dict | None = None) -> str:
    """The launcher of the install that wrote the request (the page's runtime), else this one."""
    p = Path(str((r or {}).get("launcher") or ""))
    if not (p.name == "launch.py" and p.parent.name == "scripts" and p.is_file() and not re.search(r'["`$\r\n]', str(p))):   # nothing that leaves its quotes
        p = ROOT.parent / "scripts" / "launch.py"
    return f'python3 -B "{p.as_posix()}"'   # forward slashes: inside Bash double quotes a UNC path's \\\\ would collapse


def _lock():
    return file_lock(ACTIONS / ".lock")


def _path(rid: str) -> Path:
    if not isinstance(rid, str) or not _ID.fullmatch(rid):
        raise ValueError(f"unknown request {rid!r}")
    return ACTIONS / f"{rid}.json"


def _read(p: Path) -> dict | None:
    try:
        r = json.loads(p.read_text())
    except (OSError, ValueError):
        return None
    return r if isinstance(r, dict) and r.get("status") in STATUSES else None


def safe(text) -> str:
    return _SAFE.sub("", str(text or ""))[:160]


def _cwds(data: dict, target: dict) -> list[str]:
    """Where an unbound request may go: the branch checkouts it is about, never a parent folder or a scratchpad."""
    cos = [target["checkout"]] if target.get("checkout") else [
        (p.get("local") or {}).get("checkout") for p in data.get("prs") or [] if p.get("kind") == "branch"]
    return list(dict.fromkeys(c for c in cos if isinstance(c, str) and c))


def _target(data: dict, kind: str, key: str | None) -> dict:
    if kind == "refresh":
        return {}
    p = next((p for p in data.get("prs") or [] if p.get("key") == key), None)
    if not p or p.get("kind") != "branch":
        raise ValueError("a local review is for a local branch in this package")
    loc = p.get("local") or {}
    if not loc.get("checkout"):
        raise ValueError("this branch has no saved checkout; collect it again with review --local")
    return {"key": p["key"], "repo": p.get("repo"), "branch": p.get("head"), "checkout": loc["checkout"],
            "base_sha": p.get("base_sha"), "head_sha": p.get("head_sha")}


def requests(session: str | None = None, live_only: bool = False) -> list[dict]:
    out = []
    for p in ACTIONS.glob("a*.json") if ACTIONS.is_dir() else []:
        r = _read(p)
        if r and (not session or r.get("session") == session) and (not live_only or r["status"] in LIVE):
            out.append(r)
    return sorted(out, key=lambda r: int(r["id"][1:]))


def _age(stamp) -> float:
    try:
        return (_dt.datetime.now(_dt.timezone.utc) - _dt.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))).total_seconds()
    except ValueError:
        return float("inf")


def _expire() -> None:
    """Under the lock: open requests the hook no longer names, and claims no agent finished, stop blocking a new one."""
    for p in ACTIONS.glob("a*.json") if ACTIONS.is_dir() else []:
        r = _read(p)
        if r and r["status"] == "open" and _age(r.get("created")) > MAX_AGE:
            write_json(p, {**r, "status": "cancelled", "finished_at": now_iso(), "result": "expired: no agent picked it up within a day"})
        elif r and r["status"] == "claimed" and _age(r.get("claimed_at") or r.get("created")) > CLAIM_AGE:
            write_json(p, {**r, "status": "failed", "finished_at": now_iso(), "result": "abandoned: the agent that claimed it didn't finish"})


def needs_review(p: dict) -> bool:
    """A local branch whose local review is missing, failed or older than its tip (the page's brTodo). A branch with no
    remote (local/<folder>) is left out: qodo review can't name its repository, so a request could never succeed."""
    lr = p.get("local_review") or {}
    return (p.get("kind") == "branch" and not str(p.get("repo") or "").startswith("local/")
            and not (lr and not lr.get("failed") and lr.get("at_head")))


def add(sdir: Path, data: dict, kind: str, key: str | None = None) -> dict:
    """Queue one request; the same request still open or claimed is returned rather than queued twice."""
    if kind not in TYPES:
        raise ValueError(f"unknown request type {kind!r}")
    target = _target(data, kind, key)
    with _lock():
        _expire()
        for r in requests(sdir.name, live_only=True):
            if r["type"] == kind and (r.get("target") or {}).get("key") == target.get("key"):
                return r
        n = max([int(p.stem[1:]) for p in ACTIONS.glob("a*.json") if _ID.fullmatch(p.stem)] or [0]) + 1
        r = {"id": f"a{n}", "type": kind, "session": sdir.name, "target": target, "cwds": _cwds(data, target),
             "created": now_iso(), "status": "open", "launcher": str(ROOT.parent / "scripts" / "launch.py")}
        write_json(_path(r["id"]), r)
    return r


def add_all(sdir: Path, data: dict, kind: str = "local-review") -> list[dict]:
    """The package's one action: a request per local branch that needs a review (one already waiting is returned, not
    queued twice). Every target is checked before any is queued, so a branch with no checkout queues nothing."""
    branches = [p for p in data.get("prs") or [] if p.get("kind") == "branch"]
    if not branches:
        raise ValueError("this package has no local branches")
    keys = [p["key"] for p in branches if needs_review(p)]
    if not keys:
        raise ValueError("every local branch already has a local review of its tip")
    for k in keys:
        _target(data, kind, k)
    return [add(sdir, data, kind, k) for k in keys]


def _set(rid: str, want: tuple, session: str | None = None, **change) -> dict:
    with _lock():
        r = _read(_path(rid))
        if not r:
            raise ValueError(f"unknown request {rid!r} in {HOME}")
        if session and r.get("session") != session:   # another home's aN: never close this home's by mistake
            raise ValueError(f"request {rid} in {HOME} is for package {r.get('session')}, not {session}; run it with that request's QODO_AGENT_SESSION_REVIEW_HOME")
        if r["status"] not in want:
            raise ValueError(f"request {rid} is {r['status']}")
        r.update(change)
        write_json(_path(rid), r)
    return r


def claim(rid: str, by: str | None = None, session: str | None = None) -> dict:
    return _set(rid, ("open",), session, status="claimed", claimed_at=now_iso(), claimed_by=safe(by) or None)


def finish(rid: str, failed: str | None = None, session: str | None = None) -> dict:
    return _set(rid, LIVE, session, status="failed" if failed else "done", finished_at=now_iso(),
                result=str(failed)[:500] if failed else None)


def cancel(rid: str, session: str | None = None) -> dict:
    return _set(rid, ("open",), session, status="cancelled", finished_at=now_iso())


def home_env() -> str:
    """The env prefix that keeps a printed command in this home, when an env var chose it (another review home)."""
    if not any(os.environ.get(v) for v in ("QODO_AGENT_SESSION_REVIEW_HOME", "REVIEW_COCKPIT_HOME", "PR_COCKPIT_HOME")):
        return ""
    h = HOME.as_posix()
    return "" if re.search(r'["`$\r\n]', h) else f'QODO_AGENT_SESSION_REVIEW_HOME="{h}" '



def describe(r: dict) -> str:
    t = r.get("target") or {}
    what = f"{TYPES.get(r.get('type'), 'run')} {safe(t.get('repo'))}@{safe(t.get('branch'))}" if r.get("type") == "local-review" \
        else f"refresh work package {safe(r.get('session'))}"
    return f"{r['id']}: {what}"


def prompt(r: dict) -> str:
    """What the page copies for an agent the hook didn't reach."""
    return (f"Agent Session Review request {describe(r)}. Run `{home_env()}{launcher(r)} actions claim {r['id']} --session {safe(r.get('session'))}` "
            "and follow the steps it prints.")


def steps(r: dict) -> list[str]:
    """The fixed procedure for a request type; nothing in it comes from the page."""
    L, sid, rid = home_env() + launcher(r), safe(r.get("session")), r["id"]   # every step in the request's home
    fail = f'If a step fails, stop and run `{L} actions done {rid} --session {sid} --failed "<why>"`.'
    if r["type"] == "refresh":
        return [f"`{L} refresh --session {sid}`", f"`{L} actions done {rid} --session {sid}`", fail]
    t = r["target"]
    q = lambda p: shlex.quote(Path(p).as_posix())   # one shell word, whatever the folder is called
    co, branch, base = q(t["checkout"]), shlex.quote(str(t.get("branch") or "")), safe(t.get("base_sha"))   # the branch exactly as saved (feature/a&b stays that), quoted
    out, ctx = q(ACTIONS / (rid + "-review.json")), q(ACTIONS / (rid + "-context.json"))   # outside the checkout: never reviewed as untracked files
    return [f'Check that `test "$(git -C {co} rev-parse --abbrev-ref HEAD)" = {branch}` succeeds: the checkout is on this branch. Never switch branches for this; '
            "if it differs, fail the request and say which branch is checked out.",
            f'Check that `git -C {co} status --porcelain` prints nothing: the review reads the working tree, untracked files '
            "included, and this package reviews the commits only. If it lists anything, fail the request: the checkout has "
            "uncommitted or untracked files; commit, stash or remove them, then run the review again.",
            f'Check that `git -C {co} branch -r --contains {base}` prints a remote branch: Qodo fetches the base commit '
            "from the remote. If it prints nothing, fail the request: the branch's base commit isn't pushed; push it first.",
            f"Write this coding session's context for the branch to {ctx}, as the qodo-review skill's review-turn context "
            "describes (what was asked, what you changed and why).",
            f"Run the local Qodo review of the whole branch as the qodo-review skill does: `(cd {co} && qodo review --base {base} "
            f"--context-file {ctx} --json) > {out}`. Assess its findings as that skill says.",
            f'`{L} local add {out} --dir {co} --commit "$(git -C {co} rev-parse HEAD)"`. If `qodo review` failed, keep its '
            "output this way all the same, so the page says why, then fail this request with that reason after the refresh.",
            f"`{L} refresh --session {sid}`",
            f"`{L} actions done {rid} --session {sid}`, then tell the user in one line what the review found.", fail]


def cli(a) -> int:
    try:
        if a.actions_cmd == "list":
            rows = requests(a.session, live_only=a.open)
            if a.json:
                print(json.dumps(rows, indent=2, ensure_ascii=False))
            for r in [] if a.json else rows:
                print(f"{describe(r)}  [{r['status']}]  package {r['session']}")
        elif a.actions_cmd == "claim":
            r = claim(a.id, os.environ.get("CLAUDE_CODE_SESSION_ID") or os.environ.get("CODEX_SESSION_ID"), a.session)
            print(f"Claimed {describe(r)}. Steps:")
            for i, s in enumerate(steps(r), 1):
                print(f"{i}. {s}")
        elif a.actions_cmd == "done":
            r = finish(a.id, a.failed, a.session)
            print(f"{describe(r)}: {r['status']}")
        else:
            r = cancel(a.id, a.session)
            print(f"{describe(r)}: cancelled")
    except ValueError as e:
        print(f"actions: {e}", file=sys.stderr)
        return 2
    return 0
