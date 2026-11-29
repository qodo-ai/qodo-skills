"""Stable authored-finding identity across array edits and managed refreshes."""
import hashlib
import json


def validate(findings):
    """Reject invalid authored coordinates before snapshot or memory changes."""
    if findings is None:
        return
    if not isinstance(findings, list):
        raise ValueError('Agent findings must be an array.')
    for index, finding in enumerate(findings):
        if not isinstance(finding, dict):
            raise ValueError(f'Agent finding {index} must be an object.')
        line, path = finding.get('line'), finding.get('path')
        if line is not None and (type(line) is not int or line <= 0):
            raise ValueError(f'Agent finding {index} line must be a positive integer or null.')
        if path is not None and (not isinstance(path, str) or not path.strip()):
            raise ValueError(f'Agent finding {index} path must be a nonempty string or null.')


def coordinates(finding):
    """An older saved finding's coordinates in today's shape: an ASCII-digit string line ("12") becomes 12. Anything
    else ("²", "1.5") is left as it is for validate to judge, so this never raises."""
    line = finding.get('line')
    text = line.strip() if isinstance(line, str) else ''
    return {**finding, 'line': int(text)} if text.isascii() and text.isdigit() else finding


def salvage(findings, where):
    """Saved findings a refresh re-applies, never raising after the review was rebuilt: (findings or None, warnings).
    Bad coordinates become file-level (null), and only what isn't a finding at all is left out."""
    warns = []
    if isinstance(findings, dict):
        findings = [findings]; warns.append(f'{where}: one object was read as a one-item list')
    if not isinstance(findings, list):
        return None, warns + [f'{where}: not a list, so the saved agent findings were left out']
    out = []
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            warns.append(f'{where}[{i}]: not an object; left out')
            continue
        f = coordinates(f)
        try:
            validate([f])
        except ValueError as e:
            warns.append(f'{where}[{i}]: {str(e).replace("Agent finding 0 ", "")} Kept as a file-level finding.')
            f = {**f, 'line': None, **({} if isinstance(f.get('path'), str) and f['path'].strip() else {'path': None})}
        out.append(f)
    return out, warns


def fingerprint(finding):
    fields = {key: finding.get(key, default) for key, default in (
        ('category', 'general'), ('severity', 'medium'), ('path', None), ('line', None), ('title', ''), ('body', ''))}
    fields['line'] = coordinates(fields)['line']   # "12" and 12 are one finding, so its id survives the normalization
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def remembered(pr):
    known = dict(pr.get('agent_finding_ids') or {})
    occurrences = {}
    for finding in pr.get('findings', []):
        if finding.get('source') != 'agent':
            continue
        key = fingerprint(finding)
        index = occurrences.get(key, 0); occurrences[key] = index + 1
        known.setdefault(key + ':' + str(index), finding['id'])
    return known


def assign(pr, findings, reserved_ids=()):
    known = remembered(pr)
    prefix = 'a-' + pr['key'].replace('/', '-').replace('#', '-') + '-'
    used, seen, occurrences, ids = set(known.values()) | set(reserved_ids), set(), {}, []
    number = 0
    for finding in findings:
        key = fingerprint(finding)
        index = occurrences.get(key, 0); occurrences[key] = index + 1
        key += ':' + str(index)
        explicit = finding.get('id')
        if isinstance(explicit, str) and explicit:
            fid = explicit if explicit.startswith(prefix) else prefix + 'named-' + hashlib.sha256(explicit.encode()).hexdigest()[:16]
        else:
            fid = known.get(key)
            if not fid:
                while prefix + str(number) in used:
                    number += 1
                fid = prefix + str(number)
        if fid in seen:
            raise ValueError('Agent findings need distinct IDs; do not reuse an explicit ID in one PR.')
        ids.append(fid); seen.add(fid); used.add(fid); known[key] = fid
    pr['agent_finding_ids'] = known
    return ids
