"""What a read proves on its own: a refused read as a capability gap, and a patch proved complete from its bytes and
its +/- line counts when the server leaves completeness unknown."""
from __future__ import annotations

import re


PROVIDER_NAMES = {'github': 'GitHub', 'gitlab': 'GitLab', 'azure_devops': 'Azure DevOps', 'bitbucket': 'Bitbucket',
                  'bitbucket_server': 'Bitbucket Server', 'gerrit': 'Gerrit'}
READ_NAMES = {'statuses': 'commit statuses', 'checks': 'check runs', 'inline_comments': 'inline comments'}


def capability_gap(section, kind, identity):
    """A provider 403/401 on a read is a permission Qodo's app lacks, not unreliable data: re-reading can't fix it."""
    if section.get('status') != 'permission_limited':
        return section
    host = PROVIDER_NAMES.get(str(identity.get('provider') or ''), 'the Git provider')
    return {**section, 'gap': 'capability', 'note': f"Qodo's {host} app can't read {READ_NAMES.get(kind, kind.replace('_', ' '))} "
            '(the provider refused the read); re-reading won\'t change this. A repository admin can grant the permission.'}


def patch_proof(patch, provider_file):
    """How a fully read patch is proved complete when the server leaves it unknown: every page read, the chunks
    cover the available bytes from 0 with no gap, and the +/- lines equal the changed-file list's additions/deletions
    (a provider-truncated patch has fewer). None when that can't be shown; never overrides a server's False."""
    items = patch.get('items') or []
    if patch.get('status') != 'observed' or patch.get('next_cursor') or patch.get('complete') is False or not items:
        return None
    adds, dels = (provider_file or {}).get('additions'), (provider_file or {}).get('deletions')
    if not all(isinstance(n, int) and not isinstance(n, bool) for n in (adds, dels)):
        return None
    offset, total = 0, None
    for item in sorted(items, key=lambda x: x.get('offset_bytes') if isinstance(x, dict) and isinstance(x.get('offset_bytes'), int) else -1):
        text = item.get('patch') if isinstance(item, dict) else None
        if not isinstance(text, str) or item.get('available_text_complete') is not True or item.get('offset_bytes') != offset:
            return None
        offset += len(text.encode('utf-8'))
        total = item.get('total_available_bytes', total)
    if total != offset:
        return None
    text = ''.join(x['patch'] for x in sorted(items, key=lambda x: x['offset_bytes']))
    counted = hunk_counts(text.split('\n'))
    if counted != (adds, dels):
        return None
    plus, minus = counted
    return {'method': 'line_counts', 'additions': plus, 'deletions': minus, 'bytes': total, 'chunks': len(items)}


HUNK = re.compile(r'^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@')


def hunk_counts(lines):
    """(+, -) lines of a patch whose every hunk body holds exactly the old/new lines its header declares; None when a
    hunk is cut short or text sits outside any hunk (a truncated patch can still match the +/- totals)."""
    plus = minus = 0
    i = next((n for n, line in enumerate(lines) if line.startswith('@@')), None)
    if i is None:
        return None
    while i < len(lines):
        m = HUNK.match(lines[i])
        if not m:
            return None if any(lines[i:]) else (plus, minus)   # only the trailing newline may follow the last hunk
        old, new, i = int(m.group(1) or 1), int(m.group(2) or 1), i + 1
        while old or new:
            if i >= len(lines):
                return None
            line = lines[i]
            if line.startswith('\\'):
                i += 1
                continue
            kind = line[:1] or ' '
            if kind == '+' and new: new -= 1; plus += 1
            elif kind == '-' and old: old -= 1; minus += 1
            elif kind == ' ' and old and new: old -= 1; new -= 1
            else:
                return None
            i += 1
        while i < len(lines) and lines[i].startswith('\\'):
            i += 1
    return plus, minus


def prove_patch(patch, provider_file):
    """Record the local proof on a patch the server left unknown (complete: None)."""
    if patch.get('complete') is None:
        proof = patch_proof(patch, provider_file)
        if proof:
            return {**patch, 'complete': True, 'proof': proof}
    return patch
