#!/usr/bin/env python3
"""Qodo review before push: block a coding agent's `git push` until a completed Qodo local
review covers the commits being pushed.

The Qodo Review Before Push plugin runs this script as a PreToolUse hook (`--hook`) in
Claude Code, Codex and Antigravity. Commands:
  --hook                                     plugin hook entry point (stdin JSON)
  hook --agent {claude,codex,antigravity}    the same, naming the host
  record (<operation-id> | --result-file F)  store a receipt for a completed review (CLI or MCP)
  status                                     show whether HEAD may be pushed
  backstop [--remove]                        add or remove the optional git pre-push hook
  git-pre-push <remote> <url>                git pre-push hook entry point

Turn it off for one repository with `git config qodo.reviewBeforePush false`.
This is a workflow guardrail, not a security boundary: an agent with shell access can still
change its own configuration or receipts. Python 3.8+, standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from push_gate_core import (  # noqa: E402
    GATE_NAME, VERSION, GateError, cmd_record, cmd_status, evaluate, git, is_zero, receipts_dir,
    remote_name_for, repo_root, require_same_push_and_fetch_url, resolve)
from push_gate_parse import bypass_attempt, changes_config_key, find_pushes, push_needs_gate, push_targets  # noqa: E402

OPT_OUT_KEY = "qodo.reviewBeforePush"


def opted_out(root: str) -> bool:
    """The user turned the gate off for this repository."""
    value = git(["config", "--type=bool", "--get", OPT_OUT_KEY], root, check=False).strip()
    return value == "false"


def changes_opt_out(command: str) -> bool:
    return changes_config_key(command, OPT_OUT_KEY)


def may_push(raw: str) -> bool:
    """Whether hook input we could not evaluate might hold a push or a change to the gate's opt-out."""
    text = re.sub(r"[\"'\\]", "", raw)  # the shell drops quotes, so `git 'pu'sh` is a push too
    # `push` must start a word, so a folder such as github/push-service does not count
    pushes = re.search(r"[\s,]push", text.partition("git")[2])
    return pushes is not None or OPT_OUT_KEY.lower() in text.lower()


def extract(agent: str, payload: Dict[str, Any]) -> Tuple[Optional[str], str]:
    """Return (shell command or None if not a shell tool, cwd) per agent contract."""
    if agent in ("claude", "codex"):
        if payload.get("tool_name") not in ("Bash", "PowerShell", "shell", "exec_command"):
            return None, payload.get("cwd") or os.getcwd()
        command = (payload.get("tool_input") or {}).get("command")
        if isinstance(command, list):
            command = " ".join(shlex.quote(c) for c in command)
        return command, payload.get("cwd") or os.getcwd()
    if agent == "antigravity":
        call = payload.get("toolCall") or {}
        if call.get("name") != "run_command":
            return None, payload.get("cwd") or os.getcwd()
        args = call.get("args") or {}
        cwd = args.get("Cwd") or payload.get("cwd") or (payload.get("workspacePaths") or [os.getcwd()])[0]
        return args.get("CommandLine"), cwd
    raise GateError(f"unknown agent {agent}")


def emit(agent: str, allowed: bool, reason: str) -> int:
    if agent == "antigravity":
        # Antigravity fails open on non-zero exits: a gate must exit 0 with a JSON decision.
        print(json.dumps({"decision": "allow"} if allowed else {"decision": "deny", "reason": reason}))
        return 0
    if allowed:
        return 0  # no output: normal permission flow continues
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}))
    return 0


def deny_reason(message: str, root: Optional[str]) -> str:
    script = Path(__file__).resolve()
    where = f" in {root}" if root else ""
    return (
        f"Qodo pre-push gate blocked this push{where}: {message}.\n"
        "Required before pushing: use the qodo-review skill to review the commits being pushed, with its "
        "defaults: no --fast, --deep or --full (the backend picks the effort) and honest session context. When the review "
        "completes, assess its findings, then record it with:\n"
        f"  python3 \"{script}\" record <operation-id>\n"
        f"(or `record --result-file <saved-result.json>` for a synchronous review). Run record as its own "
        "command, then retry the push in a separate command: this gate checks a command before any part of "
        "it runs, so `record ... && git push` is always blocked. Do not bypass, disable or edit this gate or its receipts; if the review "
        "cannot run, stop and tell the user why."
    )


def cmd_hook(args: argparse.Namespace) -> int:
    agent = args.agent
    data = sys.stdin.buffer.read()
    pushes = []
    try:
        payload = json.loads(data) if data.strip() else {}
        command, cwd = extract(agent, payload)
        if not command:
            return emit(agent, True, "")
        if changes_opt_out(command):
            return emit(agent, False, f"Qodo pre-push gate: only the user turns the gate off ({OPT_OUT_KEY}). "
                                      "Stop and ask the user instead of changing it.")
        pushes = [p for p in find_pushes(command, cwd) if p.get("unparsed") or push_needs_gate(p["args"])]
        if not pushes:
            return emit(agent, True, "")
        for push in pushes:
            root = None
            bypass = bypass_attempt(push)
            if bypass:
                return emit(agent, False, f"Qodo pre-push gate: {bypass}. Remove it and follow the review "
                                          "process; if you believe the gate is wrong, stop and ask the user.")
            try:
                root = repo_root(push["cwd"])
                if opted_out(root):
                    continue
                remote, targets = push_targets(root, push["args"])
                allowed, message = True, ""
                for label, sha in targets:
                    allowed, message = evaluate(root, sha, remote)
                    if not allowed:
                        message = f"{message} [push source {label} -> {remote}]"
                        break
            except GateError as exc:
                allowed, message = False, str(exc)
            if not allowed:
                return emit(agent, False, deny_reason(message, root))
        return emit(agent, True, "")
    except Exception as exc:  # e.g. the host changed its hook format: block a possible push, never other commands
        if not pushes and not may_push(data.decode("utf-8", "replace")):
            return emit(agent, True, "")
        return emit(agent, False, f"Qodo pre-push gate could not evaluate this command ({exc}). "
                                  "Stop and tell the user; do not bypass the gate.")


def cmd_git_pre_push(args: argparse.Namespace) -> int:
    if os.environ.get("QODO_PUSH_GATE_SKIP") == "1":
        print(f"{GATE_NAME}: skipped by QODO_PUSH_GATE_SKIP=1", file=sys.stderr)
        return 0
    root = repo_root(os.getcwd())
    if opted_out(root):
        return 0
    names = git(["remote"], root).split()
    remote = remote_name_for(root, args.remote, names) if args.remote else None
    if remote not in names:
        remote = None  # an unknown URL: only the destination tip git reports counts
    else:
        try:
            require_same_push_and_fetch_url(root, remote)
        except GateError:
            remote = None  # tracking refs describe another server: trust only the tip git reports
    failures = []
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if len(parts) != 4:
            continue
        local_ref, local_sha, _remote_ref, remote_sha = parts
        if is_zero(local_sha):
            continue  # deletion
        sha = resolve(root, local_sha)  # peels annotated tags to their commit
        if not sha:
            continue  # tag of a tree or blob: no commits transferred
        try:
            allowed, message = evaluate(root, sha, remote, remote_sha)
        except GateError as exc:
            allowed, message = False, str(exc)
        if not allowed:
            failures.append(f"{local_ref}: {message}")
    if failures:
        print(f"{GATE_NAME}: push blocked.\n  " + "\n  ".join(failures), file=sys.stderr)
        print("Run the Qodo review (qodo-review skill or `qodo review`), then "
              f"`python3 \"{Path(__file__).resolve()}\" record <operation-id>`. "
              "Humans can skip once with QODO_PUSH_GATE_SKIP=1.", file=sys.stderr)
        return 1
    return 0


# --------------------------------------------------------------------------- git backstop

GIT_HOOK_HEADER = f"# generated by {GATE_NAME} backstop; run `backstop --remove` to remove"
GATE_FILES = ("qodo_push_gate.py", "push_gate_core.py", "push_gate_parse.py")


def git_hook_path(root: str) -> Path:
    hooks_dir = git(["rev-parse", "--git-path", "hooks"], root)
    return (Path(hooks_dir) if os.path.isabs(hooks_dir) else Path(root) / hooks_dir) / "pre-push"


def git_hook_is_ours(hook: Path) -> bool:
    lines = hook.read_text(encoding="utf-8", errors="replace").splitlines()
    return len(lines) == 3 and lines[1] == GIT_HOOK_HEADER and lines[2].endswith(' git-pre-push "$@"')


def cmd_backstop(args: argparse.Namespace) -> int:
    """The git hook runs a copy kept with the receipts, so plugin updates cannot move it."""
    root = repo_root(os.getcwd())
    hook, copy = git_hook_path(root), receipts_dir(root).parent / "gate"
    if args.remove:
        if hook.exists() and git_hook_is_ours(hook):
            hook.unlink()
            print(f"git: removed {hook}")
        shutil.rmtree(copy, ignore_errors=True)
        return 0
    if hook.exists() and not git_hook_is_ours(hook):
        raise GateError(f"{hook} already exists and was not written by {GATE_NAME}; left it unchanged. "
                        f"To add the backstop, call `python3 {shlex.quote(str(copy / GATE_FILES[0]))} "
                        "git-pre-push \"$@\"` from it after running backstop once with that hook moved aside")
    copy.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    for name in GATE_FILES:
        shutil.copy2(here / name, copy / name)
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(f"#!/bin/sh\n{GIT_HOOK_HEADER}\n"
                    f"exec python3 {shlex.quote(str(copy / GATE_FILES[0]))} git-pre-push \"$@\"\n", encoding="utf-8")
    hook.chmod(0o755)
    print(f"git: wrote {hook} (humans can skip once with QODO_PUSH_GATE_SKIP=1)")
    return 0


# --------------------------------------------------------------------------- main

def main(argv: Optional[Iterable[str]] = None) -> int:
    argv = list(argv) if argv is not None else sys.argv[1:]
    if argv == ["--hook"]:  # plugin entry: Antigravity needs its own output format
        agent = "antigravity" if os.environ.get("QODO_PLUGIN_HOST") == "antigravity" else "claude"
        return cmd_hook(argparse.Namespace(agent=agent))
    parser = argparse.ArgumentParser(prog=GATE_NAME, description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("hook"); p.add_argument("--agent", required=True, choices=["claude", "codex", "antigravity"])
    p.set_defaults(func=cmd_hook)
    p = sub.add_parser("record"); g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("operation_id", nargs="?"); g.add_argument("--result-file")
    p.set_defaults(func=cmd_record)
    p = sub.add_parser("status"); p.set_defaults(func=cmd_status)
    p = sub.add_parser("backstop"); p.add_argument("--remove", action="store_true"); p.set_defaults(func=cmd_backstop)
    p = sub.add_parser("git-pre-push"); p.add_argument("remote", nargs="?"); p.add_argument("url", nargs="?")
    p.set_defaults(func=cmd_git_pre_push)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except GateError as exc:
        print(f"{GATE_NAME}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
