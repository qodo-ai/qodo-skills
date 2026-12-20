"""Find the `git push` commands in a shell command line and what each would send.

Python 3.8+, standard library only.
"""
from __future__ import annotations

import os
import re
import shlex
from typing import Any, Dict, List, Optional, Tuple

from push_gate_core import GateError, default_remote, git, remote_name_for, resolve

GIT_GLOBAL_OPTS_WITH_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
SHELL_WRAPPERS = {"sh", "bash", "zsh", "dash", "ksh"}
WRAPPER_OPTS_WITH_ARG = {
    "sudo": {"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-C", "--close-from",
             "-D", "--chdir", "-r", "--role", "-t", "--type", "-T", "--command-timeout", "-U", "--other-user"},
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
}
# Git commands that can create or move commits and refs before a push in the same command line.
REF_CHANGING = {"commit", "merge", "rebase", "cherry-pick", "revert", "am", "reset", "pull", "tag",
                "update-ref", "checkout", "switch", "stash", "notes", "replace", "filter-branch"}
SKIP_SET = re.compile(r"\bQODO_PUSH_GATE_SKIP\s*=|\bexport\s+QODO_PUSH_GATE_SKIP\b")
CONFIG_READS = {"--get", "--get-all", "--get-regexp", "--list", "-l", "--show-origin", "get", "list"}


def _env_assignments(tokens: List[str]) -> List[str]:
    return [t.split("=", 1)[0] for t in tokens if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t)]


def _strip_env(tokens: List[str]) -> List[str]:
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    while i < len(tokens) and tokens[i] in ("if", "then", "elif", "else", "do", "while", "until", "!", "time"):
        i += 1
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    while i < len(tokens) and tokens[i] in ("env", "command", "exec", "nohup", "time", "sudo"):
        takes_arg = WRAPPER_OPTS_WITH_ARG.get(tokens[i], set())
        wrapper = tokens[i]
        i += 1
        while i < len(tokens) and (tokens[i].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i])):
            split = _split_string(wrapper, tokens, i)
            if split is not None:  # env -S 'cmd args': the value is the command itself
                return _strip_env(split)
            i += 2 if tokens[i] in takes_arg else 1
    return tokens[i:]


def _split_string(wrapper: str, tokens: List[str], i: int) -> Optional[List[str]]:
    """For `env -S STRING` / `--split-string=STRING`, the command line env would run."""
    if wrapper != "env":
        return None
    tok = tokens[i]
    if tok in ("-S", "--split-string") and i + 1 < len(tokens):
        value, rest = tokens[i + 1], tokens[i + 2:]
    elif tok.startswith("--split-string="):
        value, rest = tok.split("=", 1)[1], tokens[i + 1:]
    elif tok.startswith("-S") and len(tok) > 2:
        value, rest = tok[2:], tokens[i + 1:]
    else:
        return None
    try:
        return shlex.split(value) + rest
    except ValueError:
        return [value] + rest


def _dir_for(opt: str, value: str, base: str) -> str:
    target = os.path.expanduser(value)
    target = target if os.path.isabs(target) else os.path.normpath(os.path.join(base, target))
    target = target.rstrip("/")
    if opt == "--git-dir" and os.path.basename(target) == ".git":
        return os.path.dirname(target)  # a bare repository has no work tree: repo_root() then denies
    return target


def find_pushes(command: str, cwd: str, depth: int = 0) -> List[Dict[str, Any]]:
    """Return one entry per `git push` found in a shell command line, with the directory
    it would run in. Unparseable commands that mention git and push count as a push."""
    pushes: List[Dict[str, Any]] = []
    current = cwd
    try:
        lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        all_tokens = list(lexer)
    except ValueError:
        if re.search(r"\bgit\b", command) and re.search(r"\bpush\b", command):
            return [{"cwd": cwd, "args": [], "unparsed": command}]
        return []
    segments: List[List[str]] = [[]]
    for tok in all_tokens:
        if tok and set(tok) <= set(";&|()<>"):
            if set(tok) & set("<>") and segments[-1] and segments[-1][-1].isdigit():
                segments[-1].pop()  # file-descriptor number of a redirection such as 2>&1
            segments.append([])  # operator or redirection: start a new segment
        else:
            segments[-1].append(tok)
    seen: List[str] = []  # git subcommands that run before the next push in this command line
    for raw_tokens in segments:
        raw_tokens = [t for t in raw_tokens if t not in ("{", "}")]
        tokens = _strip_env(raw_tokens)
        env_names = _env_assignments(raw_tokens[: len(raw_tokens) - len(tokens)])
        if not tokens:
            continue
        exe = os.path.basename(tokens[0])
        if exe in ("cd", "pushd") and len(tokens) > 1:
            target = os.path.expanduser(tokens[1])
            current = target if os.path.isabs(target) else os.path.normpath(os.path.join(current, target))
            continue
        if exe in SHELL_WRAPPERS and depth < 3:
            for j, tok in enumerate(tokens[1:], start=1):
                if tok.startswith("-") and "c" in tok[1:] and j + 1 < len(tokens):
                    for inner in find_pushes(tokens[j + 1], current, depth + 1):
                        inner["prior"] = seen + inner.get("prior", [])
                        pushes.append(inner)
                    break
            continue
        if exe not in ("git", "git.exe"):
            continue
        i, run_dir = 1, current
        while i < len(tokens) and tokens[i].startswith("-"):
            opt = tokens[i]
            if opt in GIT_GLOBAL_OPTS_WITH_ARG and i + 1 < len(tokens):
                if opt in ("-C", "--git-dir"):  # --work-tree does not change which refs are pushed
                    run_dir = _dir_for(opt, tokens[i + 1], run_dir)
                i += 2
            elif opt.startswith("--git-dir="):
                name, value = opt.split("=", 1)
                run_dir = _dir_for(name, value, run_dir)
                i += 1
            else:
                i += 1
        if i < len(tokens) and tokens[i] == "push":
            pushes.append({"cwd": run_dir, "args": tokens[i + 1:], "env": env_names,
                           "git_opts": tokens[1:i], "command": command, "prior": list(seen)})
        elif i < len(tokens):
            seen.append(tokens[i])
    return pushes


def push_needs_gate(args: List[str]) -> bool:
    """Dry runs and pure deletions transfer no new commits."""
    if any(a in ("-n", "--dry-run", "-d", "--delete", "-h", "--help") for a in args):
        return False
    refspecs = [a for a in args if not a.startswith("-")][1:]  # first positional = remote
    if refspecs and all(r.startswith(":") for r in refspecs):
        return False
    return True


PUSH_OPTS_WITH_ARG = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}  # --signed[=x] is one token


def bypass_attempt(push: Dict[str, Any]) -> Optional[str]:
    if "--no-verify" in push.get("args", []):
        return "`--no-verify` skips the git pre-push gate"
    if "QODO_PUSH_GATE_SKIP" in push.get("env", []) or SKIP_SET.search(push.get("command", "")):
        return "QODO_PUSH_GATE_SKIP is reserved for a human skipping the gate"
    if any("hookspath" in o.lower() for o in push.get("git_opts", [])):
        return "overriding core.hooksPath disables the git pre-push gate"
    changed = sorted(set(push.get("prior", [])) & REF_CHANGING)
    if changed:
        return (f"`git {changed[0]}` runs before the push in the same command, so the gate cannot check what "
                "it creates. Run it as a separate command, then review and push")
    return None


def changes_config_key(command: str, key: str) -> bool:
    """True if any git config call in the command line could set or unset `key`."""
    try:
        lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return key.lower() in command.lower()
    segments: List[List[str]] = [[]]
    for tok in tokens:
        if tok and set(tok) <= set(";&|()<>"):
            segments.append([])
        else:
            segments[-1].append(tok)
    for segment in segments:
        mentions = [tok for tok in segment if key.lower() in tok.lower()]
        for tok in mentions:
            if any(ch.isspace() for ch in tok):  # an inner command (bash -c '...'): judge it on its own
                if changes_config_key(tok, key):
                    return True
        if any(not any(ch.isspace() for ch in tok) for tok in mentions) \
                and not any(tok in CONFIG_READS for tok in segment):
            return True
    return False


def expand_pattern(root: str, pattern: str) -> List[str]:
    """Refs matching a refspec source with one `*`, as git push expands it."""
    full = pattern if pattern.startswith("refs/") else f"refs/heads/{pattern}"
    prefix, _, suffix = full.partition("*")
    refs = git(["for-each-ref", "--format=%(refname)", prefix.rsplit("/", 1)[0] or "refs/"], root).split()
    return [r for r in refs if r.startswith(prefix) and r.endswith(suffix) and len(r) > len(prefix) + len(suffix) - 1]


def default_push_specs(root: str, remote: str) -> List[str]:
    """What a bare `git push [remote]` sends: remote.<name>.push, else push.default."""
    configured = git(["config", "--get-all", f"remote.{remote}.push"], root, check=False).split()
    if configured:
        return configured
    mode = git(["config", "--get", "push.default"], root, check=False).strip() or "simple"
    if mode == "nothing":
        return []
    if mode == "matching":  # every local branch that already exists on the remote
        tracked = set(git(["for-each-ref", "--format=%(refname:lstrip=3)", f"refs/remotes/{remote}"], root).split())
        return [b for b in git(["for-each-ref", "--format=%(refname:short)", "refs/heads"], root).split()
                if b in tracked]
    return ["HEAD"]  # simple, current, upstream


def push_targets(root: str, args: List[str]) -> Tuple[str, List[Tuple[str, str]]]:
    """Return (remote, [(label, commit sha)]) for what `git push <args>` would send.
    Unresolvable sources raise GateError (fail closed)."""
    positionals, flags, i, repo_opt = [], set(), 0, None
    while i < len(args):
        a = args[i]
        if a == "--repo" and i + 1 < len(args):
            repo_opt = args[i + 1]
        if a.startswith("--repo="):
            repo_opt = a.split("=", 1)[1]
        if a in PUSH_OPTS_WITH_ARG:
            i += 2
            continue
        if a.startswith("-"):
            flags.add(a.split("=", 1)[0])
        else:
            positionals.append(a)
        i += 1
    remote = positionals[0] if positionals else (repo_opt or default_remote(root))
    remote = remote_name_for(root, remote)
    specs = positionals[1:]
    sources: List[str] = []
    if "--mirror" in flags:
        sources += git(["for-each-ref", "--format=%(refname)", "refs/"], root).split()
    if flags & {"--all", "--branches"}:
        sources += git(["for-each-ref", "--format=%(refname)", "refs/heads"], root).split()
    if "--tags" in flags:
        sources += git(["for-each-ref", "--format=%(refname)", "refs/tags"], root).split()
    if not specs and not flags & {"--all", "--branches", "--mirror", "--tags"}:
        specs = default_push_specs(root, remote)
    j = 0
    while j < len(specs):
        spec = specs[j].lstrip("+")
        if spec == "tag" and j + 1 < len(specs):
            sources.append(f"refs/tags/{specs[j + 1]}")
            j += 2
            continue
        src = spec.split(":", 1)[0]
        if "*" in src:
            sources += expand_pattern(root, src)
        elif src:  # an empty source is a deletion
            sources.append(src)
        j += 1
    targets = []
    for src in dict.fromkeys(sources):
        sha = resolve(root, src)
        if not sha:
            if git(["cat-file", "-t", src], root, check=False) in ("tree", "blob"):
                continue
            raise GateError(f"cannot resolve push source {src!r} to a commit")
        targets.append((src, sha))
    return remote, targets
