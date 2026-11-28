"""CLI: python3 -m cockpit <command>

review   collect PRs (or --demo) and start the app
serve    start the app for an existing session
enrich   merge Claude-written summaries/diagrams/knowledge candidates into a session
note     add a note from a coding agent or terminal (appears live in the app)
mark     add an emoji mark from a coding agent or terminal
finish   distill a session into memory (same as the app's Finish button)
plan     print the review plan (must read / skim / skip with reasons); --json for other tools
refresh  re-collect a session's PRs (new commits, comments), keep notes, re-apply its enrich.json
export   write one self-contained HTML file of a session to share (no server needed)
styles   list the review styles (--style for review, serve and export)
dream    consolidate memory
validate check OKF conformance
"""
from __future__ import annotations

from pathlib import Path

import argparse
import json
import os
import secrets
import sys

from .styles import STYLES, names as style_names
from .util import SESSIONS, load_config, mem_path, memory_on, write_json

STYLE_HELP = "how the review reads: " + ", ".join(style_names()) + " (default: package)"


def _session_dir(name: str | None):
    if not name or name == "latest":
        p = SESSIONS / "latest"
        if not p.exists():
            sys.exit("No session yet. Run `python3 -m cockpit review ...` first.")
        name = p.read_text().strip()
    from .server import _SID
    if not isinstance(name, str) or not _SID.fullmatch(name) or '..' in name:
        sys.exit('Session must be a work-package name, not a path.')
    d = SESSIONS / name
    if d.resolve().parent != SESSIONS.resolve():
        sys.exit('Session must stay inside the configured work-package directory.')
    if not (d / "review-data.json").exists():
        sys.exit(f"Session {name} not found.")
    return d


def _warn_missing(sdir, style):
    from .styles import missing_content, require, saved_style
    from .util import session_config
    msg = missing_content(require(style or saved_style(session_config(sdir))), json.loads((sdir / "review-data.json").read_text()))
    if msg:
        print("note:", msg, file=sys.stderr)


def _target(spec: str, path: str | None, line: int | None) -> dict:
    if line is not None:
        if type(line) is not int or line < 1 or not path:
            raise ValueError("A line target needs --path and a positive --line.")
        return {"kind": "line", "id": f"{path}:{line}", "label": f"{path}:{line}"}
    kind, _, ident = spec.partition(":")
    return {"kind": kind or "pr", "id": ident or spec}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="cockpit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--product', action='store_true', help='managed Qodo reads; local review and export only')
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("review"); r.add_argument("refs", nargs="*"); r.add_argument("--repo")
    r.add_argument("--demo", action="store_true"); r.add_argument("--port", type=int)
    r.add_argument("--no-open", action="store_true"); r.add_argument("--collect-only", action="store_true")
    r.add_argument("--new", action="store_true", help="collect a separate work package even when a saved one shares these PRs")
    r.add_argument("--into", metavar="SESSION", help="change that saved package's scope to exactly these PRs (adding and removing PRs) and refresh it")
    r.add_argument("--style", choices=style_names(), help=STYLE_HELP)
    r.add_argument("--local", action="append", metavar="CHECKOUT", help="Pre-PR: review this checkout's feature branch against its base (repeatable, one per repo)")
    r.add_argument("--branch", help="with one --local: the branch (default: the one checked out)")
    r.add_argument("--base", help="with one --local: the base to compare with (default: origin's default branch)")

    sub.add_parser("packages", help="the saved work packages as JSON (id, title, PRs, created), newest first")
    g = sub.add_parser("gaps", help="the default layout's widgets that are still empty, and what fills each one"); g.add_argument("--session"); g.add_argument("--json", action="store_true")
    s = sub.add_parser("serve"); s.add_argument("--session"); s.add_argument("--port", type=int); s.add_argument("--no-open", action="store_true")
    s.add_argument("--style", choices=style_names(), help=STYLE_HELP)
    s.add_argument("--invite", action="store_true", help="print a one-time sign-in link for the agent's integrated browser instead of opening the default browser")

    e = sub.add_parser("enrich"); e.add_argument("file"); e.add_argument("--session")

    for name in ("note", "mark"):
        n = sub.add_parser(name)
        n.add_argument("--session"); n.add_argument("--pr", required=True, help="owner/repo#123")
        n.add_argument("--target", default="pr", help="kind:id, e.g. finding:q-..., file:src/a.py, panel:diagram")
        n.add_argument("--path"); n.add_argument("--line", type=int)
        if name == "note":
            n.add_argument("--emoji"); n.add_argument("--post", action="store_true", help="queue for GitHub review")
            n.add_argument("text")
        else:
            n.add_argument("emoji"); n.add_argument("--undo", action="store_true")

    f = sub.add_parser("finish"); f.add_argument("--session")
    rf = sub.add_parser("refresh"); rf.add_argument("--session")
    rv = sub.add_parser("reviewers", help="suggest who should review: people who know the changed code, from read-only signals")
    rv.add_argument("--session"); rv.add_argument("--json", action="store_true")
    rr = sub.add_parser("risk-report", help="the work package's Merge Risk Report, for the coding agent: each scenario, its factors and what lowers it")
    rr.add_argument("--session"); rr.add_argument("--json", action="store_true")
    pl = sub.add_parser("plan"); pl.add_argument("--session"); pl.add_argument("--json", action="store_true")
    pl.add_argument("--pr", help="only this PR (number or owner/repo#n)")
    pl.add_argument("--code", action="store_true", help="print the changed lines of each block (for triage)")
    x = sub.add_parser("export"); x.add_argument("--session"); x.add_argument("--out")
    x.add_argument("--title", help="page name, e.g. 'Repo Access Filtering Review'")
    x.add_argument("--fragment", action="store_true", help="no html/head/body skeleton (for Claude Artifacts)")
    x.add_argument("--style", choices=style_names(), help=STYLE_HELP)
    x.add_argument("--with-styles", action="store_true", help="also write every other ready style next to it, linked from the style switcher")
    wk = sub.add_parser("walkthrough", help="the Work Package's Execution paths, Code changes and Finding review pages: check builder.json and triage pages, copy them into the session")
    wk.add_argument("--session"); wk.add_argument("--builder", help="builder.json (files, parts and flows)")
    wk.add_argument("--triage-dir", help="a folder of triage-<n>.html, triage-<n>.json and findings-<n>.json")
    wk.add_argument("--check", action="store_true", help="only report what's wrong; copy nothing")
    lc = sub.add_parser("local", help="local findings: what the author's `qodo review` found before the PR")
    lsub = lc.add_subparsers(dest="local_cmd", required=True)
    la = lsub.add_parser("add", help="keep a `qodo review --json` result for its PR (`-` reads stdin)")
    la.add_argument("file"); la.add_argument("--pr", help="owner/repo#123 (default: the PR of this repo's branch)")
    la.add_argument("--dir", help="the author's checkout, for its repo, branch and commit (default: here, unless here is Agent Session Review)")
    la.add_argument("--repo"); la.add_argument("--branch"); la.add_argument("--commit")
    lsub.add_parser("list", help="the local reviews kept, newest last")
    ac = sub.add_parser("actions", help="requests the reviewer queued in the page for the coding agent")
    acs = ac.add_subparsers(dest="actions_cmd", required=True)
    al = acs.add_parser("list", help="queued requests, oldest first"); al.add_argument("--session"); al.add_argument("--open", action="store_true", help="only open or claimed ones"); al.add_argument("--json", action="store_true")
    acs.add_parser("claim", help="take an open request and print its steps").add_argument("id")
    ad = acs.add_parser("done", help="record a claimed request's outcome"); ad.add_argument("id"); ad.add_argument("--failed", metavar="WHY")
    acs.add_parser("cancel", help="drop an open request").add_argument("id")
    sub.add_parser("dream"); sub.add_parser("validate"); sub.add_parser("styles"); sub.add_parser("memory")
    sub.add_parser("home", help="where your reviews, memory and config live")
    st = sub.add_parser("style", help="your own review styles: recipes Focus draws, and the requests readers typed")
    ssub = st.add_subparsers(dest="scmd", required=True)
    ssub.add_parser("list", help="saved recipes")
    sr = ssub.add_parser("requests", help="what readers asked for in Describe it"); sr.add_argument("--all", action="store_true")
    sa = ssub.add_parser("add", help="check and save a recipe (JSON file, `-` reads stdin)")
    sa.add_argument("file"); sa.add_argument("--request", help="the request this recipe answers (closes it)")
    sa.add_argument("--replace", action="store_true", help="overwrite a saved style with the same id (default: save as a new one)")
    ssub.add_parser("blocks", help="the blocks a recipe can arrange")
    mg = sub.add_parser("migrate", help="copy this checkout's sessions, memory and config to a data home")
    mg.add_argument("--to", help="the data home (default: selected data home, including retained earlier data)")
    a = ap.parse_args(argv)
    # This maintained distribution is the local-only product, including direct module invocations.
    if a.product or (Path(__file__).resolve().parents[2] / 'SKILL.md').is_file():
        from .product import activate
        activate()
    from .product import enabled
    if a.cmd == 'migrate' and enabled():
        sys.exit('Migration is outside this skill. Existing external data stays in place; use an owner-led standalone migration separately.')

    if a.cmd == "review":
        from .collect import collect, collect_demo
        from .server import serve
        if a.demo:
            session, sdir = collect_demo()
        elif a.refs or a.local:
            from .collect import existing_sessions, refresh
            if (a.branch or a.base) and len(a.local or []) != 1:
                sys.exit("--branch and --base go with exactly one --local checkout.")
            branches = [{"checkout": str(Path(c).expanduser().resolve()), **({"branch": a.branch} if a.branch else {}),
                         **({"base": a.base} if a.base else {})} for c in a.local or []]
            if branches and not all(b.get("branch") for b in branches):
                from .branch_scope import BranchError, git
                for b in branches:
                    try:
                        b.setdefault("branch", git(b["checkout"], "rev-parse", "--abbrev-ref", "HEAD").strip())
                    except BranchError as e:
                        sys.exit(str(e))
            from .adapters.managed import BudgetExceeded
            if a.new and a.into:
                sys.exit("Use --new or --into, not both.")
            sdir, similar = (_session_dir(a.into), []) if a.into else (None, []) if a.new else existing_sessions(a.refs, a.repo, branches)
            if similar and not sdir:   # the same outcome, perhaps: the user decides the scope before anything is collected
                print("Similar work packages already exist. Nothing was collected; ask the user which they want:")
                for s in similar[:5]:
                    more = [f"has {len(s['held'])}: {', '.join(s['held'])}" if s["held"] else "asked for some of these but holds none yet"]
                    more += [f"lacks: {', '.join(s['missing'])}"] if s["missing"] else []
                    more += [f"also has: {', '.join(s['extra'])}"] if s["extra"] else []
                    print(f"  {s['id']}  {s['title']}  ({'; '.join(more)})")
                print("Then rerun with --into <id> to make that package exactly these PRs (adds the missing ones, drops the extra ones; notes, marks and enrichment stay), or --new for a separate package.")
                sys.exit(3)
            if sdir:   # the same PRs again, or a package the user chose to rescope: update it in place rather than duplicate it
                print(f"Updating work package {sdir.name} with these PRs" + (" (new scope)." if a.into else " instead of creating a duplicate (--new collects a separate one)."))
                for s in similar:
                    print(f"Note: work package {s['id']} ({s['title']}) also holds {len(s['held'])} of these PRs.")
                try:
                    done = refresh(sdir, refs=a.refs if a.into else None, default_repo=a.repo,
                                   **({"branches": branches} if a.into and branches else {}))
                except BudgetExceeded as e:   # the saved package is rolled back untouched rather than overwritten with part of the evidence
                    sys.exit(f"{e}. Work package {sdir.name} was left as it was; retry, or use --new to collect what fits into a separate package.")
                session = done["session"]; (sdir.parent / "latest").write_text(session)
                for w in done.get("warnings") or []:
                    print(f"warning: {w}")
            else:
                from .branch_scope import BranchError
                try:
                    session, sdir = collect(a.refs, a.repo, branches)
                except BranchError as e:
                    sys.exit(f"Pre-PR: {e}")
        else:
            sys.exit("Give PR refs, --local <checkout> for a local branch, or --demo.")
        print(f"Collected session {session} -> {sdir / 'review-data.json'}")
        from .actions import remember_cwd
        remember_cwd(sdir)
        if not a.collect_only:
            serve(sdir, a.port, not a.no_open, a.style)
    elif a.cmd == "actions":
        from .actions import cli
        sys.exit(cli(a))
    elif a.cmd == "gaps":
        from .gaps import gaps, unavailable
        sd = _session_dir(a.session)
        rows, missing = gaps(sd), unavailable(sd)
        if a.json:
            print(json.dumps(rows + missing, indent=2, ensure_ascii=False))
        else:
            print("Every widget in the default layout has content." if not rows else "\n".join(
                f"{r['page']} › {r['widget']}{' (if the sources have it)' if r['optional'] else ''}: {r['write']}  [{r['via']}]" for r in rows))
            for r in missing:   # not the agent's to write: each read step tried, and why it failed
                why = "; ".join(f"{x.get('via')}: {x.get('error')}" for x in r["attempts"] if not x.get("ok")) or "not recorded; refresh the session"
                print(f"Unavailable: {r['page']} › {r['widget']}: {why}")
        sys.exit(1 if any(r["blocking"] for r in rows) else 0)
    elif a.cmd == "packages":
        from .server import list_sessions
        print(json.dumps([{k: s[k] for k in ("id", "title", "prs", "created")} for s in list_sessions() if not (s["demo"] or s["dummy"])], indent=2, ensure_ascii=False))
    elif a.cmd == "serve":
        from .server import serve
        sdir = _session_dir(a.session)
        _warn_missing(sdir, a.style)
        from .actions import remember_cwd
        remember_cwd(sdir)
        serve(sdir, a.port, not a.no_open and not a.invite, a.style, invite=a.invite)
    elif a.cmd == "style":
        from . import recipes as R
        if a.scmd == "list":
            for r in R.load_all():
                print(f"{r['id']:24} {r['layout']:5} {' | '.join(t['label'] + ': ' + ','.join(t['blocks']) for t in r['tabs'])}")
        elif a.scmd == "requests":
            print(json.dumps(R.requests(open_only=not a.all), indent=2, ensure_ascii=False))
        elif a.scmd == "blocks":
            print(json.dumps({"blocks": R.BLOCKS, "layout": R.LAYOUTS, "density": R.DENSITIES, "accent": R.ACCENTS, "brief": R.BRIEF_VIEWS}, indent=2))
        else:
            from pathlib import Path as _P
            raw = sys.stdin.read() if a.file == "-" else _P(a.file).read_text()
            try:
                clean, notes = R.save(json.loads(raw), a.request, replace=a.replace)
            except ValueError as e:
                sys.exit(f"style: {e}")
            print(json.dumps({"saved": clean, "notes": notes}, indent=2))
    elif a.cmd == "styles":
        for k, v in STYLES.items():
            print(f"{k:9} {'ready  ' if v['ready'] else 'planned'}  {v['what']}")
    elif a.cmd == "enrich":
        from .enrich import enrich
        from .util import HOME
        f = Path(a.file)
        if not f.exists() and (HOME / f).exists():   # sessions/<id>/enrich.json, written in the data home
            f = HOME / f
        try:
            payload = json.load(open(f))
        except ValueError as e:
            sys.exit(f"enrich: {f} is not valid JSON ({e}); nothing was saved")
        try:
            print(json.dumps(enrich(_session_dir(a.session), payload), indent=2))
        except ValueError as e:   # a rejected section (agent findings; in product mode also decisions, rollback): its message, not a traceback
            sys.exit(f"enrich: {e}")
    elif a.cmd == "reviewers":
        from .reviewers import suggest, basis
        from .session_writer import session_writer
        sd = _session_dir(a.session); p = sd / "review-data.json"
        with session_writer(sd):
            before = p.read_text()
            data = json.loads(before)
            res = suggest(data, load_config())
            after = p.read_text()   # retain the legacy late-read mitigation for non-cooperating writers
            data = json.loads(after)
            res = {**res, 'stale': before != after or res.get('basis') != basis(data)}
            data["reviewers"] = res
            write_json(p, data)
        if a.json:
            print(json.dumps(res, indent=2))
        else:
            for r in res["suggested"]:
                print(f"{r['login']}{' (weak)' if r['weak'] else ''}: {'; '.join(r['evidence'])}")
            print(f"({res['calls']} GitHub calls; left out: {', '.join(res['excluded'])})")
    elif a.cmd == "risk-report":
        from .view import view_data   # the page's rows, derived from the diff when the review wrote none
        r = view_data(_session_dir(a.session))["risk"]
        print(json.dumps(r, indent=2) if a.json else r["report"])
    elif a.cmd == "plan":
        from .attention import plan
        data = json.loads((_session_dir(a.session) / "review-data.json").read_text())
        prs = [p for p in data["prs"] if not a.pr or a.pr in (p["key"], str(p["number"]))]
        plans = [plan(p) for p in prs]
        files = {(p["key"], f["path"]): f for p in prs for f in p.get("files", [])}
        if a.json:
            print(json.dumps(plans, indent=2, ensure_ascii=False))
        else:
            for p in plans:
                s = p["summary"]
                print(f"{p['pr']}: deep-read {s.get('deep', 0)}, read {s.get('review', 0)} of {s.get('total', 0)} changed lines")
                for m in p["must_read"]:
                    deep = m["tier"] == "deep"
                    why = ", ".join(m["why_deep"]) if deep else m["reason"]
                    side = f" ({m['side']})" if m["side"] == "old" else ""
                    print(f"  {'deep' if deep else 'read':5} {m['path']}:{m['from']}-{m['to']}{side}  {m['lines']} lines  {why}" + (f"  [{m['layer']}]" if m["layer"] else ""))
                    if a.code:
                        f = files.get((p["pr"], m["path"])) or {}
                        mark, col = ("+", 2) if m["side"] == "new" else ("-", 1)
                        for h in f.get("hunks", []):
                            for l in h["lines"]:
                                if l[0] == mark and m["from"] <= l[col] <= m["to"]:
                                    print(f"      {l[col]:5} {l[0]} {l[3]}")
                for g in p["safe_to_skip"]:
                    print(f"  {g['tier']:5} {g['lines']:5} lines  {g['reason']}  ({g['evidence']})")
    elif a.cmd == "refresh":
        from .collect import refresh
        print(json.dumps(refresh(_session_dir(a.session)), indent=2))
    elif a.cmd == "export":
        from .export import export
        sdir = _session_dir(a.session)
        _warn_missing(sdir, a.style)
        more = []
        out = export(sdir, Path(a.out) if a.out else None, fragment=a.fragment, title=a.title, style=a.style,
                     with_styles=a.with_styles, written=more)
        print(f"Shared snapshot: {out} ({out.stat().st_size // 1024} KB)")
        for f in more:
            print(f"  with: {f} ({f.stat().st_size // 1024} KB)")
    elif a.cmd == "walkthrough":
        from .walkthrough import attach, check_files
        sdir = _session_dir(a.session)
        data = json.loads((sdir / "review-data.json").read_text())
        bf, td = Path(a.builder) if a.builder else None, Path(a.triage_dir) if a.triage_dir else None
        builder, triage, warn = check_files(sdir, data, bf, td)
        for w in warn:
            print("warning: " + w)
        if builder:
            print(f"builder: {len(builder['files'])} files, {sum(len(f['methods']) for f in builder['files'])} parts, {len(builder.get('flows') or [])} flows")
        if triage:
            print("triage: " + ", ".join(f"{t['pr']} ({t['counts']['open']} open)" for t in triage))
        if not a.check and (bf or td):
            attach(sdir, bf, td)
            print(f"Copied into {sdir.name}: the Work Package shows Execution paths, Code changes and Finding review on the next load")
    elif a.cmd in ("note", "mark"):
        from .server import append_events
        sdir = _session_dir(a.session)
        data = json.loads((sdir / "review-data.json").read_text())
        try:
            target = _target(a.target, a.path, a.line)
        except ValueError as error:
            ap.error(str(error))
        ev = {"type": a.cmd, "pr": a.pr, "target": target, "path": a.path, "line": a.line}
        if a.cmd == "note":
            ev.update({"text": a.text, "emoji": a.emoji, "post": a.post, "note_id": "n-" + secrets.token_hex(4)})
        else:
            ev.update({"emoji": a.emoji, "undo": a.undo})
        append_events(sdir, [ev], data["session"], source="agent")
        print(f"Recorded {a.cmd} on {a.pr} ({ev['target']['kind']}:{ev['target']['id']})")
    elif a.cmd == "finish":
        from .distill import distill
        from .memory import git_commit
        from .util import session_config
        sdir = _session_dir(a.session)
        cfg = session_config(sdir)
        if not memory_on(cfg):
            sys.exit("Memory is off (config memory.enabled); nothing to finish.")
        print(json.dumps(distill(sdir, cfg), indent=2, ensure_ascii=False))
        if cfg["memory"].get("auto_commit"):
            print(git_commit([mem_path(cfg, "amr"), mem_path(cfg, "okf")], f"memory: review session {sdir.name}"))
    elif a.cmd == "local":
        from .adapters import qodo_local
        if a.local_cmd == "add":
            try:
                text = sys.stdin.read() if a.file == "-" else open(a.file).read()
                try:
                    result = json.loads(text)
                except ValueError:   # a failed run that printed words, not JSON: kept as that failure, with its first line
                    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
                    if not first:
                        raise ValueError("empty file: not a `qodo review --json` result")
                    result = {"error": {"message": first[:300]}}
                rec = qodo_local.add(result, pr=a.pr, repo=a.repo, branch=a.branch, commit=a.commit, cwd=a.dir or os.getcwd())
            except (OSError, ValueError) as e:
                sys.exit(f"local add: {e}")
            if "qodo_local" not in (load_config().get("adapters") or []):
                print("note: your config's `adapters` leaves out qodo_local, so reviews won't show these; add it", file=sys.stderr)
            n = qodo_local.count(rec["result"])
            fail = rec["result"].get("failed")
            if fail:
                print(f"Kept a failed local review for {rec['pr'] or rec['repo'] + ' ' + rec['branch']}: "
                      f"{': '.join(x for x in (fail.get('code'), fail.get('message')) if x)}. The page shows why; `refresh` an open session")
            else:
                print(f"Kept local review {rec['local_review_id']} ({n} finding{'s' * (n != 1)}) for "
                      f"{rec['pr'] or rec['repo'] + ' ' + rec['branch']}; `refresh` shows it in an open session")
        else:
            for r in qodo_local.records():
                print(f"{r.get('added_at')}  {r.get('local_review_id')}  {r.get('pr') or (r.get('repo') or '?') + ' ' + (r.get('branch') or '?')}"
                      f"  {qodo_local.count(r['result'])} findings")
    elif a.cmd == "dream":
        from .dream import dream
        print(json.dumps(dream(), indent=2, ensure_ascii=False))
    elif a.cmd == "memory":   # where memory lives, or that it's off (the skill reads this first)
        cfg = load_config()
        print(json.dumps({"enabled": memory_on(cfg), "amr": str(mem_path(cfg, "amr")), "okf": str(mem_path(cfg, "okf")),
                          "threshold": cfg["distill"]["dismiss_threshold"]}, indent=2))
    elif a.cmd == "home":
        from .home import describe
        print(json.dumps(describe(), indent=2))
    elif a.cmd == "migrate":
        from .home import migrate
        out = migrate(Path(a.to) if a.to else None)
        print(json.dumps(out, indent=2))
        sys.exit(1 if out.get("error") else 0)
    elif a.cmd == "validate":
        from .memory import OKF
        probs = OKF(mem_path(load_config(), "okf")).validate()
        print("\n".join(probs) if probs else "OKF bundle conforms.")
        sys.exit(1 if probs else 0)


if __name__ == "__main__":
    from .adapters.managed import PermissionDenied, ReadError
    try:
        main()
    except (ReadError, PermissionDenied) as e:   # a read Qodo and its fallbacks couldn't make: the reason, not a traceback
        sys.exit(f"cockpit: {e}")
