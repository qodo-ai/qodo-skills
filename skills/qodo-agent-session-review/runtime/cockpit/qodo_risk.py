"""Qodo's saved merge risk (`qodo read pr-review-session risk`, QAR get-pr-risk), read during collection.

Read only when the tool is in the CLI's read catalog. The saved assessment is kept as returned (no
recomputed scores); Merge Risk uses its factors for a PR when it is for the PR's head, and falls back to the
review's own `impact` rows otherwise. Freshness and limitations travel with it to the page.
"""
from __future__ import annotations

TOOL = ('pr-review-session', 'risk')
FACTORS = {'radius': 'blast_radius', 'damage': 'potential_damage', 'complexity': 'behavioral_complexity'}


def available() -> bool:
    """The CLI's read catalog lists the saved-risk read. Any failure to read the catalog counts as absent."""
    from .ask import catalog
    try:
        return ' '.join(TOOL) in catalog()
    except Exception:   # noqa: BLE001 - an optional read never fails collection
        return False


def read(client, pr: dict, context: dict) -> None:
    """Sets pr['qodo_risk'] = {state, ...}. States: absent, no_repository_id, not_found, pending, failed,
    unavailable, truncated, error, observed. Never raises for this optional read."""
    from .adapters.managed import PermissionDenied, ReadError
    if not available():
        pr['qodo_risk'] = {'state': 'absent'}
        return
    change = context.get('change') or {}
    repository_id = (change.get('target_repository') or {}).get('native_id')   # the provider's immutable id, never owner/repo
    if not repository_id or not pr.get('url'):
        pr['qodo_risk'] = {'state': 'no_repository_id', 'error': "Change context omitted the provider's repository id or PR URL"}
        return
    args = {'pr_url': pr['url'], 'repository_id': str(repository_id), 'head_sha': pr.get('head_sha')}
    try:
        out = client.read(*TOOL, **args)
    except (ReadError, PermissionDenied) as e:
        pr['qodo_risk'] = {'state': 'not_found' if 'MT-NOT-FOUND' in str(e) else 'error', 'error': str(e), 'request': args}
        return
    pr['qodo_risk'] = {'state': state(out), 'request': args, 'response': out}


def state(out: dict) -> str:
    if out.get('qar_operation_result_truncated'):
        return 'truncated'
    risk = out.get('risk')
    if not isinstance(risk, dict):
        return 'pending' if str((out.get('run') or {}).get('status') or '').lower() == 'started' else 'failed'
    return 'unavailable' if risk.get('status') == 'unavailable' else 'observed'


def summary(pr: dict) -> dict | None:
    """What the page shows about Qodo's saved risk for one PR: used or why not, with freshness and limitations."""
    saved = pr.get('qodo_risk')
    if not isinstance(saved, dict) or saved.get('state') in (None, 'absent'):
        return None
    out = saved.get('response') or {}
    risk = out.get('risk') if isinstance(out.get('risk'), dict) else {}
    head = (risk.get('snapshot') or {}).get('head_sha')
    current = bool(head and pr.get('head_sha') and head == pr['head_sha'])
    used = saved['state'] == 'observed' and current
    limits = list(dict.fromkeys(str(x) for x in (risk.get('limitations') or []) +
                                [x for f in FACTORS.values() for x in ((risk.get(f) or {}).get('limitations') or [])]))
    why = None if used else {'not_found': 'No saved Qodo assessment for this commit', 'pending': "Qodo's assessment is still running",
                             'failed': "Qodo's last assessment failed", 'unavailable': "Qodo's saved assessment is unavailable",
                             'truncated': "Qodo's saved assessment was cut short in transit", 'no_repository_id': saved.get('error'),
                             'error': saved.get('error')}.get(saved['state'], 'Saved for an older commit' if saved['state'] == 'observed' else saved['state'])
    return {'key': pr.get('key'), 'state': saved['state'], 'used': used, 'why_not': why, 'level': risk.get('risk_level'),
            'status': risk.get('status'), 'freshness': out.get('freshness'), 'latest': out.get('is_latest_attempt'),
            'compatible': out.get('compatible_versions'), 'assessed_at': risk.get('assessed_at'), 'head_sha': head,
            'summary': risk.get('summary') or '', 'limitations': limits, 'recommendation': (risk.get('recommendation') or {}).get('profile')}


def _factor(raw: dict | None) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    level = raw.get('level') or 'unknown'
    why = ' '.join(str(x) for x in raw.get('reasons') or []) or ('Not assessed.' if level == 'unknown' else '')
    return {'level': level, 'why': why, 'status': raw.get('status'), 'limitations': list(raw.get('limitations') or []), 'source': 'qodo'}


def scenarios(pr: dict, start: int) -> list[dict]:
    """Merge Risk scenarios from Qodo's saved assessment: one per assessed consequence group, else one for the PR.
    The risk is Qodo's own level (or range), not recomputed through the review's tables."""
    risk = ((pr.get('qodo_risk') or {}).get('response') or {}).get('risk') or {}
    named = {s.get('id'): s for s in risk.get('scenarios') or [] if isinstance(s, dict)}
    groups = [g for g in risk.get('groups') or [] if isinstance(g, dict)] or [{**risk, 'scenario_id': None}]
    out = []
    for n, g in enumerate(groups):
        behavior = (named.get(g.get('scenario_id')) or {}).get('changed_behavior')
        level, rng = g.get('risk_level'), g.get('risk_range') or {}
        known = level in ('low', 'medium', 'high')
        out.append({'i': start + n, 'component': behavior or risk.get('summary') or "Qodo's saved assessment", 'prs': [pr['key']],
                    'assessed': True, 'source': 'qodo', 'factors': {k: _factor(g.get(f)) for k, f in FACTORS.items()},
                    'criticality': 'undeclared', 'criticality_from': {'level': 'undeclared', 'source': 'none'},
                    'contained': None, 'flag': None, 'recoverability': '', 'risk': level if known else 'unknown',
                    'impact': None, 'rules': list(g.get('rule_ids') or []),
                    'range': None if known else [rng.get('lower') or 'low', rng.get('upper') or 'high']})
    return out
