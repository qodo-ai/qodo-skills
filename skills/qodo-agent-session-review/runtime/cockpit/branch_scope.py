"""Pre-PR: a local feature branch as one reviewable scope of work, read from the author's checkout with local git.

The entry sits in review-data.json `prs[]` with `kind: "branch"`, key `owner/repo@branch` and no number, so every
step that walks the package's changes reviews it as well. Its diff is the branch against its merge-base with the
base branch; uncommitted changes are counted and left out. Nothing here calls a provider.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import quote

from .util import now_iso

NOT_A_PR = "not a PR yet"
NA = {"items": [], "complete": None, "status": "not_applicable", "why": NOT_A_PR}
REMOTE = re.compile(r"^(?:[a-z+]+://)?(?:[^@/]+@)?(?P<host>[^:/]+)(?::\d+)?[:/](?P<path>.+?)(?:\.git)?/?$", re.I)
MAX_COMMITS, MAX_BODY = 500, 20000
# git read the whole diff from the checkout itself: every patch is complete by construction, no server proof needed
LOCAL_PATCH = {"status": "observed", "complete": True, "source": "local_git", "items": [{"patch_complete": True, "source": "local_git"}]}


class BranchError(ValueError):
    pass


def git(cwd: str, *args: str, ok=(0,)) -> str:
    try:
        p = subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=60,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        raise BranchError(f"git {args[0]} failed in {cwd}: {e}")
    if p.returncode not in ok:
        raise BranchError(f"git {' '.join(args[:2])} failed in {cwd}: {(p.stderr or '').strip()[:200]}")
    return p.stdout


def _try(cwd: str, *args: str) -> str | None:
    try:
        return git(cwd, *args).strip() or None
    except BranchError:
        return None


def _is_ancestor(cwd: str, old: str, new: str) -> bool:
    try:
        return subprocess.run(["git", "-C", cwd, "merge-base", "--is-ancestor", old, new], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def is_key(key: str | None) -> bool:
    return bool(key) and "@" in key and "#" not in key


def remote_repo(url: str | None) -> tuple[str | None, str | None]:
    """(host, owner/repo path) of a remote URL, any provider; (None, None) for a local path."""
    if not url or url.startswith(("/", ".", "file:")):
        return None, None
    m = REMOTE.match(url.strip())
    if not m:
        return None, None
    path = m["path"].strip("/")
    if m["host"] in AZURE_SSH and path.startswith("v3/"):
        path = path[3:]
    path = re.sub(r"/_git/", "/", path)   # Azure's HTTPS form: org/project/_git/repo is the repository org/project/repo, as qodo names it
    return m["host"].lower(), path


AZURE_SSH = ("ssh.dev.azure.com", "vs-ssh.visualstudio.com")   # Azure's SSH hosts: v3/org/project/repo


def web_url(host: str | None, repo: str | None, branch: str | None = None) -> str | None:
    if not host or not repo:
        return None
    azure = "azure" in host or "visualstudio" in host
    if azure:   # the web address puts /_git/ back; an SSH remote's repo opens on dev.azure.com
        parts = repo.split("/")
        repo = "/".join(parts[:-1] + ["_git", parts[-1]]) if len(parts) >= 2 and "_git" not in parts else repo   # org/project/repo, or project/repo on <org>.visualstudio.com
        host = "dev.azure.com" if host in AZURE_SSH else host
    base = f"https://{host}/{repo}"
    if not branch:
        return base
    b = quote(branch, safe="/")
    if azure:
        return f"{base}?version=GB{quote(branch, safe='')}"
    if "gitlab" in host:
        return f"{base}/-/tree/{b}"
    if "bitbucket" in host:
        return f"{base}/src/{b}"
    return f"{base}/tree/{b}"


def _base(cwd: str, remote: str, given: str | None) -> str:
    if given:
        if not _try(cwd, "rev-parse", "--verify", "--quiet", given + "^{commit}"):
            raise BranchError(f"base {given!r} is not a commit in {cwd}")
        return given
    head = _try(cwd, "symbolic-ref", "--short", f"refs/remotes/{remote}/HEAD")
    for cand in [head] + [f"{remote}/main", f"{remote}/master", "main", "master"]:
        if cand and _try(cwd, "rev-parse", "--verify", "--quiet", cand + "^{commit}"):
            return cand
    raise BranchError("can't find the base branch (no origin/HEAD, main or master); pass --base")


_GQ = {"\a": "\\a", "\b": "\\b", "\t": "\\t", "\n": "\\n", "\v": "\\v", "\f": "\\f", "\r": "\\r", '"': '\\"', "\\": "\\\\"}


def _gq(path: str) -> str:
    """A path as a diff header spells it (core.quotePath): quoted, with C escapes and octal bytes, when it needs to be."""
    odd = lambda c: c in _GQ or ord(c) < 0x20 or ord(c) >= 0x7f
    if not any(odd(c) for c in path):
        return path
    return '"' + "".join(_GQ.get(c) or ("".join(f"\\{b:03o}" for b in c.encode()) if odd(c) else c) for c in path) + '"'


def _files(cwd: str, base_sha: str, head_sha: str) -> list[dict]:
    from .collect import parse_diff
    counts, renames = {}, {}
    fields = git(cwd, "diff", "--no-color", "--no-ext-diff", "-M", "--numstat", "-z", base_sha, head_sha).split("\0")
    i = 0
    while i < len(fields) - 1:
        add, dele, path = (fields[i].split("\t", 2) + ["", ""])[:3]
        if not path and i + 2 < len(fields):   # a rename: "a\td\t" then old\0new\0
            old, path = fields[i + 1], fields[i + 2]
            renames[path] = old
            i += 3
        else:
            i += 1
        if path:
            counts[path] = (int(add) if add.isdigit() else 0, int(dele) if dele.isdigit() else 0, add == "-")
    status = {}
    names = git(cwd, "diff", "--no-color", "--no-ext-diff", "-M", "--name-status", "-z", base_sha, head_sha).split("\0")
    j = 0
    while j < len(names) - 1:
        code = names[j][:1]
        step = 3 if code in ("R", "C") else 2
        if j + step - 1 < len(names):
            status[names[j + step - 1]] = {"A": "added", "D": "removed"}.get(code, "modified")
        j += step
    diff = git(cwd, "-c", "core.quotePath=true", "diff", "--no-color", "--no-ext-diff", "-M", base_sha, head_sha)
    chunks = re.split(r"(?m)^(?=diff --git )", diff)
    heads = {f"diff --git {_gq('a/' + renames.get(p, p))} {_gq('b/' + p)}": p for p in counts}   # each file's header, quoted as git quotes it
    hunks = {}
    for chunk in chunks:
        first = chunk.split("\n", 1)[0]
        path = heads.get(first)
        if path is None:
            m = re.match(r"diff --git a/(.+?) b/(.+)$", first)
            if not m:
                continue
            path = m.group(2) if m.group(2) in counts else m.group(1)
        parsed = parse_diff(chunk, deleted_path=renames.get(path, path))
        hunks[path] = next(iter(parsed.values()), [])
    out = []
    for path, (add, dele, binary) in counts.items():
        out.append({"path": path, "status": status.get(path, "modified"), "additions": add, "deletions": dele, "hunks": hunks.get(path, []),
                    **({"previous": renames[path]} if path in renames else {}), **({"binary": True} if binary else {}),
                    "patch_evidence": LOCAL_PATCH})
    return out


def _commits(cwd: str, base_sha: str, head_sha: str) -> list[dict]:
    raw = git(cwd, "log", "--reverse", f"--max-count={MAX_COMMITS}", "--format=%H%x1f%an%x1f%aI%x1f%s%x1f%b%x1e",
              f"{base_sha}..{head_sha}")
    out = []
    for rec in raw.split("\x1e"):
        parts = rec.strip("\n").split("\x1f")
        if len(parts) >= 5 and parts[0]:
            out.append({"sha": parts[0], "author": parts[1], "date": parts[2], "subject": parts[3], "body": parts[4].strip()})
    return out


def checkout_repo(cwd: str, branch: str | None = None) -> str | None:
    """The repo a checkout's branch belongs to, as branch collection names it: its remote's path, else local/<folder>."""
    top = _try(cwd, "rev-parse", "--show-toplevel")
    if not top:
        return None
    remote = (_try(top, "config", f"branch.{branch}.remote") if branch else None) or "origin"
    return remote_repo(_try(top, "remote", "get-url", remote))[1] or f"local/{Path(top).name}"


def local_state(cwd: str, branch: str, head_sha: str, base_ref: str) -> dict:
    upstream = _try(cwd, "rev-parse", "--abbrev-ref", f"{branch}@{{upstream}}")
    up_sha = _try(cwd, "rev-parse", f"{branch}@{{upstream}}") if upstream else None
    unpushed = int(_try(cwd, "rev-list", "--count", f"{up_sha}..{head_sha}") or 0) if up_sha else None
    current = _try(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    remote = _try(cwd, "config", f"branch.{branch}.remote") or "origin"
    tracked = _try(cwd, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}")   # pushed or fetched, upstream configured or not
    on_remote = upstream == f"{remote}/{branch}" or bool(tracked)
    dirty = git(cwd, "status", "--porcelain").splitlines() if current == branch else []
    return {"checkout": cwd, "checked_out": current == branch, "upstream": upstream,
            "on_remote": on_remote,   # the branch exists on the remote (an upstream of origin/main doesn't count): only then a web link
            "pushed": on_remote and head_sha in ((up_sha if upstream == f"{remote}/{branch}" else None), tracked), "unpushed": unpushed,
            "behind_base": int(_try(cwd, "rev-list", "--count", f"{head_sha}..{base_ref}") or 0),
            "uncommitted": sum(not l.startswith("??") for l in dirty),   # tracked files changed or staged
            "untracked": sum(l.startswith("??") for l in dirty)}   # new files git doesn't track (a dependency symlink, say): counted apart


def _identity(repo: str | None, host: str | None) -> dict | None:
    """The repository as Qodo knows it (for links and spotting a PR later); None when it isn't registered."""
    if not repo:
        return None
    try:
        from .adapters.managed import Client, ReadError
        return Client().identity(repo, host)
    except Exception:   # unregistered, offline or out of budget: the branch is still reviewable
        return None


def _same_repo(identity: dict, path: str, host: str | None) -> bool:
    """A saved identity still describes the checkout's remote (Azure's /_git/ aside)."""
    norm = lambda s: re.sub(r"/_git/", "/", str(s or "").lower()).strip("/")
    ih = str(identity.get("provider_host") or "").lower()
    return norm(identity.get("repo")) == norm(path) and (not ih or not host or ih == host.lower())


def collect(spec: dict, identity: dict | None = None, resolve: bool = True) -> dict:
    """One branch entry from {checkout, branch?, base?}."""
    raw = spec.get("checkout") or "."
    cwd = _try(str(Path(raw).expanduser()), "rev-parse", "--show-toplevel")
    if not cwd:
        raise BranchError(f"{raw} is not a git checkout")
    branch = spec.get("branch") or _try(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    if not branch or branch == "HEAD":
        raise BranchError("the checkout is on a detached HEAD; pass --branch")
    head_sha = _try(cwd, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}")
    if not head_sha:
        raise BranchError(f"no local branch {branch!r} in {cwd}")
    remote = _try(cwd, "config", f"branch.{branch}.remote") or "origin"
    host, path = remote_repo(_try(cwd, "remote", "get-url", remote))
    base_ref = _base(cwd, remote, spec.get("base"))
    base_sha = _try(cwd, "merge-base", base_ref, head_sha)
    if not base_sha:
        raise BranchError(f"{branch} and {base_ref} share no history")
    if base_sha == head_sha:
        raise BranchError(f"{branch} has no commits of its own on top of {base_ref}")
    if identity and path and not _same_repo(identity, path, host):
        identity = None   # the checkout's remote moved: the saved identity is another repository's
    if identity is None and resolve:
        identity = _identity(path, host)
    repo = (identity or {}).get("repo") or path or f"local/{Path(cwd).name}"
    commits = _commits(cwd, base_sha, head_sha)
    files = _files(cwd, base_sha, head_sha)
    loc = local_state(cwd, branch, head_sha, base_ref)
    authors: dict[str, int] = {}
    for c in commits:
        authors[c["author"]] = authors.get(c["author"], 0) + 1
    body = "\n\n".join(c["subject"] + ("\n\n" + c["body"] if c["body"] else "") for c in commits)[:MAX_BODY]
    base_name = base_ref.split("/", 1)[1] if base_ref.startswith(remote + "/") else base_ref
    sections = {"files": {"items": [], "complete": True, "status": "observed", "source": "local_git"},
                "patches": {"items": [], "complete": True, "status": "observed", "source": "local_git"},
                **{k: dict(NA) for k in ("checks", "statuses", "annotations", "threads", "comments", "reviews", "readiness")}}
    return {"key": f"{repo}@{branch}", "kind": "branch", "repo": repo, "number": None,
            "provider": (identity or {}).get("provider"), "provider_host": (identity or {}).get("provider_host") or host,
            "repository_url": (identity or {}).get("repository_url") or web_url(host, path),
            **({"identity": identity} if identity else {}), "product": True,
            "title": branch, "body": body, "url": web_url(host, path, branch) if loc["on_remote"] else None,
            "author": max(authors, key=authors.get) if authors else None, "authors": authors,
            "head": branch, "base": base_name, "head_sha": head_sha, "base_sha": base_sha, "prior_bases": [],
            "labels": [], "additions": sum(f["additions"] for f in files), "deletions": sum(f["deletions"] for f in files),
            "created": commits[0]["date"] if commits else None, "files": files, "files_complete": True, "files_missing": 0,
            "commits": commits, "commits_complete": len(commits) < MAX_COMMITS, "local": {**loc, "base_ref": base_ref},
            "checks": [], "approvals": [], "changes_requested": [], "review_decision_complete": None,
            "_raw_comments": [], "_annotations": [], "_threads": None, "summary": "", "risk": "", "diagrams": [],
            "read_evidence": {"source": "local_git", "sections": sections}, "spec": _spec(cwd, branch, spec.get("base"))}


def _spec(cwd, branch, base):
    return {"checkout": cwd, "branch": branch, **({"base": base} if base else {})}


def same_spec(a: dict, b: dict) -> bool:
    def norm(s):
        try:
            return str(Path(s.get("checkout") or "").expanduser().resolve()).lower()
        except OSError:
            return str(s.get("checkout") or "").lower()
    return norm(a) == norm(b) and (a.get("branch") or None) == (b.get("branch") or None)


def live(pr: dict) -> dict:
    """What changed in the checkout since the snapshot: new local commits, pushes, uncommitted work."""
    loc = pr.get("local") or {}
    cwd, branch = loc.get("checkout"), pr.get("head")
    head = _try(cwd, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}") if cwd else None
    if not head:
        return {"error": f"the checkout {cwd} no longer has branch {branch}", "kind": "branch"}
    old = pr.get("head_sha")
    ahead = int(_try(cwd, "rev-list", "--count", f"{old}..{head}") or 0) if old and head != old else 0
    if head != old and old and not _is_ancestor(cwd, old, head):
        ahead = -1   # rebased or amended
    now = local_state(cwd, branch, head, loc.get("base_ref") or pr.get("base") or "HEAD")
    return {"kind": "branch", "state": "LOCAL", "head": head, "snapshot_head": old, "moved": head != old, "new_commits": ahead,
            "local": now, "checks": None, "unresolved": None, "threads": None, "new_comments": 0, "approved_by": [],
            "approved_head": [], "changes_requested": [], "checked_at": now_iso()}


LIST_CAP = 100   # open PRs read per repository when looking for a branch's PR


def pr_relation(pr: dict, sha: str | None) -> str | None:
    """How a PR's head commit stands to this branch's tip: "covers" when it holds every local commit (the PR can take
    the branch's place), "behind" when the branch has local commits the PR lacks yet, None when it isn't this branch's
    work (a fork's same-named branch)."""
    co, head = (pr.get("local") or {}).get("checkout"), pr.get("head_sha")
    if not co or not sha or not head:
        return None
    if sha == head or _is_ancestor(co, head, sha):
        return "covers"
    return "behind" if _is_ancestor(co, sha, head) else None


def _covering(pr: dict, hits: list[dict], ident: dict) -> dict:
    """Of several open PRs named for this branch, the one whose head holds every local commit; PrLookupError when
    none or more than one does (the branch stays, and refresh says why)."""
    from .adapters.managed import Client
    ok = []
    for r in hits:
        try:
            sha = r.get("head_sha") or (Client().change(pr["repo"], r["number"], ident.get("provider_host"), identity=ident) or {}).get("head_sha")
        except Exception as e:
            raise PrLookupError(f"couldn't read PR #{r['number']}: {str(e).splitlines()[0][:160] if str(e) else type(e).__name__}") from e
        if pr_relation(pr, sha) == "covers":
            ok.append(r)
    if len(ok) == 1:
        return ok[0]
    raise PrLookupError(f"{len(hits)} open PRs use this branch's name and {len(ok) or 'none'} of them hold its commits")


class PrLookupError(Exception):
    """Qodo couldn't list the repository's open PRs: whether the branch has one is unknown, not "no"."""


def open_pr(pr: dict) -> dict | None:
    """The open PR whose head is this branch, through Qodo's bounded list: first among PRs into the branch's base, then
    into any base (a PR can target another branch). None when there is none; PrLookupError when the list can't be read."""
    ident = pr.get("identity")
    if not ident:
        return None
    from .adapters.managed import Client
    from .managed_work import cut_short
    capped = False
    for base in dict.fromkeys([pr.get("base"), None]):
        try:
            got = Client().read("codebase", "list-prs", repo=ident.get("repository_url") or pr["repo"], state="open",
                                max_results=LIST_CAP, **({"base_branch": base} if base else {})) or {}
        except Exception as e:
            raise PrLookupError(str(e).splitlines()[0][:200] if str(e) else type(e).__name__) from e
        rows = got.get("pull_requests") or []
        capped = capped or cut_short(got, rows, LIST_CAP)   # its cap, a next page, or Qodo's truncation marker
        hits = [r for r in rows if r.get("head_branch") == pr.get("head") and r.get("number")]
        if len(hits) == 1:   # refresh still checks it holds the branch's commits (pr_relation), so a fork's can't take its place
            return hits[0]
        if hits:   # several share the name (a fork's, say): the one whose head holds the branch tip
            return _covering(pr, hits, ident)
    if capped:   # more open PRs than the list returns: the branch's PR may be among them
        raise PrLookupError(f"the open-PR list stopped at {LIST_CAP}, so a PR for this branch may not be listed")
    return None
