"""The review page: Work Package (app/styles/package.html), rendered from cockpit.view. `cockpit` is the notes app in app/."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .util import ROOT
from .view import view_data

STYLES_DIR = ROOT / "app" / "styles"

STYLES: dict[str, dict] = {
    "cockpit": {"name": "Agent Session Review", "ready": True,
                "what": "The full app: story, reading plan, walk, findings, notes, publish and memory."},
    "package": {"name": "Work Package", "ready": True, "template": "package.html",   # Work Package layout
                "what": "The review in a Qodo-themed page: the Qodo header with the review's name and icon actions (refresh, styles, keys), the PRs and product assets first, then the brief, Merge Risk with a wide radar and one fold per factor, issues and CI, and the reading plan as a file tree; rich tooltips, keys in the header instead of a dock. When the review wrote its contracts (`system`), a System tab holds Shlomo Dalezman's Contract Map: the components with each contract on the arrow between them, then every contract with its code on both sides."},
}
APP = "cockpit"      # the full app (app/index.html)
DEFAULT = "package"  # the review page; the old review styles (focus, verdict, guided, ...) are gone
# the product notice: a prominent toast over the content area (a desktop computer, the rule in bold, then what it means) until the reader acknowledges it
NOTICE_BAR = ('<style>.ck-notice{position:fixed;z-index:50;bottom:max(20px,env(safe-area-inset-bottom,0px));left:var(--nvw,0px);right:0;margin:0 auto;width:min(600px,calc(100vw - var(--nvw,0px) - 32px));'
              'display:flex;align-items:center;gap:14px;padding:14px 14px 14px 16px;border:1px solid var(--accent-line,var(--line-strong));border-radius:12px;'
              'background:color-mix(in srgb,var(--accent,#7968fa) 12%,var(--surface));box-shadow:0 18px 44px rgba(0,0,0,.4);color:var(--muted);'
              'font-size:13px;line-height:1.45;animation:ck-pop .25s ease-out}.ck-notice[hidden]{display:none}'
              '.ck-ni{flex:none;display:grid;place-items:center;width:34px;height:34px;border-radius:50%;background:var(--accent-soft,var(--sunk));color:var(--accent-text,var(--ink))}.ck-ni svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}'
              '.ck-nt{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}.ck-nt b{font-size:14px;font-weight:650;color:var(--ink)}'
              '.ck-notice button{flex:none;padding:7px 16px;border:0;border-radius:8px;background:var(--accent-fill,var(--ink));color:var(--accent-ink,var(--bg));font:inherit;font-weight:600;cursor:pointer}'
              '.ck-notice button:hover{filter:brightness(1.1)}@keyframes ck-pop{from{opacity:0;transform:translateY(12px)}}'
              'body.nv-none .ck-notice{left:0;width:min(600px,calc(100vw - 32px))}@media (max-width:900px){.ck-notice{left:0;width:calc(100vw - 32px)}}'
              ':root:not([data-qa-corner^="t"]) body:has(#qfab):not(.ask-off):not(.qa-open) .ck-notice{bottom:calc(max(20px,env(safe-area-inset-bottom,0px)) + 64px)}'   # clear of the Ask Qodo launcher
              '@media print{.ck-notice{display:none!important}}</style>'
              '<aside role="note" class="ck-notice" id="ck-notice" hidden><span class="ck-ni" aria-hidden="true"><svg viewBox="0 0 24 24"><rect width="20" height="14" x="2" y="3" rx="2"/><path d="M8 21h8M12 17v4"/></svg></span>'
              '<span class="ck-nt"><b>{{TITLE}}</b><span>{{NOTICE}}</span></span><button type="button"'
              ' onclick="this.parentNode.hidden=true;try{localStorage.setItem(\'cockpit:notice-ack\',\'1\')}catch(e){}">Got it</button></aside>'
              '<script>{const n=document.getElementById("ck-notice");try{n.hidden=!!localStorage.getItem("cockpit:notice-ack")}catch(e){n.hidden=false}}</script>')


def names(ready_only: bool = True) -> list[str]:
    return [k for k, v in STYLES.items() if v["ready"] or not ready_only]


def saved_style(cfg: dict) -> str:
    """The style a saved config opens: always Work Package. An older install may have saved an old review style in
    config "style"; those styles are gone, so that choice is ignored."""
    return DEFAULT


def require(style: str | None) -> str:
    style = (style or DEFAULT).lower()
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose one of: {', '.join(names())}")
    if not STYLES[style]["ready"]:
        raise ValueError(f"style {style!r} is planned, not built yet; ready: {', '.join(names())}")
    return style


def cli_style(style: str | None) -> str:
    """--style from the command line: Work Package, or the notes app (cockpit). An old style's name says so in one line and opens Work Package."""
    if style and style.lower() in STYLES:
        return style.lower()
    if style:
        import sys
        print(f"The {style!r} review style was removed; opening Work Package.", file=sys.stderr)
    return DEFAULT


def _json_tag(obj, **attrs) -> str:
    a = "".join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
    # inside <script>: escape every '<' so data can never close the tag or open a comment
    return f'<script type="application/json"{a}>' + json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


# what a managed read gap means, in words: the part that wasn't read, why, and what the reader can do
SECTION_NAMES = {"files": "Changed-file list", "comments": "PR comments", "inline_comments": "Inline comments", "reviews": "Reviews",
                 "threads": "Review threads", "checks": "CI checks", "statuses": "Commit statuses", "annotations": "Check annotations",
                 "readiness": "Merge readiness", "history": "Commit history"}
SECTION_STATUS = {
    "unavailable": ("Qodo can't read this from the git provider for this repository.", "Nothing to do here; the review works without it, but can't call this part clean."),
    "permission_limited": ("Qodo's app doesn't have the permission to read this, so reading again won't change it.", "Give Qodo's app that permission on the repository, then use Refresh."),
    "bounded": ("Reading stopped at its size limit before the end.", "Use Refresh to read it again."),
    "malformed": ("Qodo returned something the review couldn't read.", "Use Refresh; if it happens again, report it."),
}
SECTION_UNCONFIRMED = ("It was read, but not confirmed complete.", "Use Refresh to read it again.")


SECTION_FAILED = ("Qodo couldn't read it when the package was collected.", "Use Refresh to read it again.")   # unavailable with an error: a gateway or transport failure, not a missing capability


def section_words(name: str, status: str, error: str = "") -> dict:
    """One gap as words: {label, why, fix}; the raw name and status stay with it as the detail. An `unavailable`
    read that recorded an error failed this time (Refresh may fix it); without one, the read isn't offered."""
    why, fix = SECTION_FAILED if status == "unavailable" and error else SECTION_STATUS.get(status, SECTION_UNCONFIRMED)
    return {"label": SECTION_NAMES.get(name, name.replace("_", " ").capitalize()), "why": why, "fix": fix}


def collection_gap(data: dict) -> dict | None:
    """The PRs asked for that didn't make it into the package, as {collected, requested, omitted, why, fix}; None when it's whole."""
    coll = data.get("collection") or {}
    if coll.get("complete") is not False:
        return None
    why = ("Collection stopped at its read limit before every PR was read." if coll.get("reason") == "budget_exhausted"
           else "Some PRs couldn't be read.")
    return {"collected": len(coll.get("collected_refs") or []), "requested": len(coll.get("requested_refs") or []),
            "omitted": [str(r) for r in coll.get("omitted_refs") or []], "why": why,
            "fix": "Use Refresh to try again, or start a review of the missing PRs on their own."}


def evidence_limits(data: dict) -> dict:
    """What the managed reads couldn't confirm, per PR: sections not read in full, a changed-file list not confirmed complete,
    changed files missing from the review, patches not confirmed complete, overlap read warnings and a Qodo read error. `recorded` is false when the PR carries no completeness records at all (a package
    collected before product reads recorded them), so the page says that once instead of flagging every file."""
    prs = []
    for pr in data.get('prs', []):
        read = pr.get('read_evidence') or {}
        files = pr.get('files', [])
        from .product import patch_confirmed as done   # the same proof local_patch_evidence() requires
        listed = pr.get('files_complete', ((read.get('sections') or {}).get('files') or {}).get('complete'))
        prs.append({'key': pr.get('key', ''), 'title': pr.get('title', ''), 'recorded': bool(read) or any(f.get('patch_evidence') for f in files),
                    'files_list_complete': listed is True, 'files_missing': max(0, int(pr.get('files_missing') or 0)),
                    'sections': [{'name': k, 'status': str(v.get('status') or ''), 'complete': v.get('complete') is True, 'source': str(v.get('source') or ''), **section_words(k, str(v.get('status') or ''), str(v.get('error') or '')),
                                  **({'capability': True, 'note': str(v.get('note') or '')} if v.get('status') == 'permission_limited' else {}),   # a permission Qodo's access lacks
                                  'tried': [{'via': str(a.get('via') or ''), 'error': str(a.get('error') or '')} for a in (v.get('attempts') or [])[1:]
                                            if isinstance(a, dict) and not a.get('ok')]}   # the fallback steps that failed after Qodo's read, each fixable here
                                 for k, v in (read.get('sections') or {}).items()],
                    'files': len(files), 'files_open': [f.get('path', '') for f in files if f.get('patch_evidence') and not done(f)],
                    'files_unrecorded': sum(1 for f in files if not f.get('patch_evidence')),
                    'files_github': sum(1 for f in files if (f.get('patch_evidence') or {}).get('source') == 'github'),
                    'files_counted': sum(1 for f in files if f.get('patch_evidence') and done(f) and not all(isinstance(x, dict) and x.get('patch_complete') is True for x in f['patch_evidence'].get('items') or [])),   # proved by line counts, not by the server
                    'overlaps': [str(w) for w in pr.get('overlap_read_warnings') or []], 'qodo_error': str(pr.get('qodo_read_error') or '')})
    return {'prs': prs}


def _esc(s: str) -> str:
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def menu(sdir: Path, data: dict, mode: str, links: dict[str, str] | None = None) -> list[dict]:
    """How to open each page from this one: served, at its route; a snapshot, the file exported next to it (`links`:
    style -> file), else the ask to copy for Claude."""
    out = []
    for k, v in STYLES.items():
        if not v["ready"]:
            continue
        url = ("/index.html" if k == APP else f"/s/{k}") if mode == "serve" else (links or {}).get(k)
        e = {"id": k, "name": v["name"], "what": v["what"], "url": url}
        if not url:
            e["ask"] = f"/review-prs export review session {sdir.name} in the {v['name']} style"
        out.append(e)
    return out


def _recipes() -> list[dict]:
    from .recipes import load_all
    try:
        return load_all()
    except Exception:   # your styles are extras: never the reason a review page fails
        return []


from .product import session_operation


@session_operation
def render(style: str, sdir: Path, *, mode: str = "snapshot", title: str | None = None, data: dict | None = None,
           links: dict[str, str] | None = None, access_link: bool = False) -> str:
    """The style as a page fragment (title, fonts, styles, markup, scripts; no html/head/body).
    mode: "serve" (notes go to the local server) or "snapshot" (they stay in the reader's browser).
    links: in a snapshot, the other pages exported next to it (style -> file name)."""
    style = require(style)
    if style == APP:
        raise ValueError("Agent Session Review style is the app itself; use export.build")
    data = data or json.loads((sdir / "review-data.json").read_text())
    view = view_data(sdir, inline_media=(mode != "serve"), data=data)
    if mode != "serve":   # a shared page never carries or applies the exporter's personal preferences to its readers
        view["prefs"] = {"enabled": False, "rules": []}
    meta = STYLES[style]
    host = {"mode": mode, "style": style, "cockpit": "/index.html" if mode == "serve" else None,
            "styles": menu(sdir, data, mode, links),
            "recipes": _recipes(),
            "session": sdir.name if mode == "serve" else None}
    from .widget_schema import for_page
    host["widget_data"] = for_page(data, sdir)   # each displayed widget: valid, gap or unavailable, by the stored widget data schema
    if mode == "serve":   # your app settings, the same in every session; a snapshot keeps its reader's own
        from . import appstate
        host["app"] = {"keys": list(appstate.APP_KEYS), "state": appstate.load(), "path": str(appstate.path())}
    tpl = (STYLES_DIR / meta["template"]).read_text()
    if '{{PACKAGE_SCRIPT}}' in tpl:
        script = (STYLES_DIR / 'package.js').read_text()
        for mark, part in (('/*@READER@*/', 'reader.js'), ('/*@EVIDENCE@*/', 'evidence.js'), ('/*@WIDGETDATA@*/', 'widgetdata.js'), ('/*@HUMANDEC@*/', 'humandec.js'), ('/*@SCOPE@*/', 'scope.js'), ('/*@WELCOME@*/', 'welcome.js'), ('/*@NAV@*/', 'nav.js'), ('/*@OWNSTYLES@*/', 'ownstyles.js')):   # parts in their own files keep package.js under the 512 KiB limit
            script = script.replace(mark, (STYLES_DIR / part).read_text(), 1)
        tpl = tpl.replace('{{PACKAGE_SCRIPT}}', (STYLES_DIR / 'product-state.js').read_text() + '\n' + script)
    kit = (STYLES_DIR / "kit.js").read_text()
    page_title = title or f"{view['title']} · {meta['name']}"
    from .product import enabled, NOTICE
    if enabled(data):
        host['product'] = True
        host['notice'] = NOTICE
        head, _, rest = NOTICE.partition('. ')   # the rule as its title, the rest below it
        tpl += NOTICE_BAR.replace('{{TITLE}}', head).replace('{{NOTICE}}', rest)
        host['limits'] = evidence_limits(data)   # shown in the refresh details, in full in a dialog
    if mode == "serve" and access_link:   # served to a browser that already holds access: Open in external browser asks the server to open a one-time link (never in a snapshot, never a key in the page)
        host['access_link'] = True
    gap = collection_gap(data) if enabled(data) else None
    if gap:   # drawn above every page, never above <body> where the fixed header and nav cover it
        host['collection_gap'] = gap
    html = tpl.replace("{{TITLE}}", _esc(page_title), 1)
    extra = ""
    if "{{WALKTHROUGH}}" in html:   # Execution paths, Code changes and Finding review: always drawn, with data only when the session has their files
        from .walkthrough import page_data
        wt = page_data(sdir, data)
        html = html.replace("{{WALKTHROUGH}}", (STYLES_DIR / "walkthrough.js").read_text().replace("</script", "<\\/script"), 1)
        extra = f"<style>\n{(STYLES_DIR / 'walkthrough.css').read_text()}\n</style>\n" + (_json_tag(wt, id="wt-data") + "\n" if wt else "")
    html = html.replace("{{DATA}}", extra + _json_tag(host, id="cockpit-host") + "\n" + _json_tag(view, **{"class": "case-data", "data_case": view["case"]}))
    if "{{CONTRACT_MAP}}" in html:
        html = html.replace("{{CONTRACT_MAP}}", (STYLES_DIR / "contract-map.js").read_text().replace("</script", "<\\/script"))
    return html.replace("{{KIT}}", kit)


def favicon_link() -> str:
    """The Qodo icon for a browser tab, inline so a saved page keeps it too."""
    import base64
    svg = (ROOT / "app" / "favicon.svg").read_bytes()
    return f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{base64.b64encode(svg).decode()}">'


def as_document(fragment: str) -> str:
    """A full HTML document around a style fragment (for serve and plain export), with the Qodo tab icon in its head
    (a style's own icon link moves there too: browsers ignore one in the body)."""
    m = re.search(r"<title>.*?</title>", fragment, re.S)
    head_title = m.group(0) if m else "<title>PR review</title>"
    body = fragment[m.end():] if m else fragment
    body = re.sub(r'<link rel="icon"[^>]*>\s*', "", body, count=1)
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            f"{head_title}\n{favicon_link()}\n</head>\n<body>\n{body.strip()}\n</body>\n</html>\n")
