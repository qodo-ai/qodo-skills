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
    repository_id = _obj(change.get('target_repository')).get('native_id')   # the provider's immutable id, never owner/repo
    identity = pr.get('identity') or {}
    if not repository_id and str(identity.get('provider') or '').lower() == 'github':   # older change contexts omit it: GitHub's own repository id
        from .adapters import github_reads
        try:
            repository_id = github_reads.repository_id(identity, getattr(getattr(client, 'budget', None), 'github', None) or {})
        except Exception:   # noqa: BLE001 - recorded below as no_repository_id
            repository_id = None
    if not repository_id or not pr.get('url'):
        pr['qodo_risk'] = {'state': 'no_repository_id', 'error': "Neither the change context nor GitHub gave the provider's repository id, or the PR URL is missing"}
        return
    args = {'pr_url': pr['url'], 'repository_id': str(repository_id), 'head_sha': pr.get('head_sha')}
    try:
        out = client.read(*TOOL, **args)
    except (ReadError, PermissionDenied) as e:
        pr['qodo_risk'] = {'state': 'not_found' if 'MT-NOT-FOUND' in str(e) else 'error', 'error': str(e), 'request': args}
        return
    pr['qodo_risk'] = {'state': state(out), 'request': args, 'response': out}


FAILED = {'failed', 'error', 'errored', 'cancelled', 'canceled', 'timed_out'}   # terminal run/assessment statuses: never a usable risk


def state(out: dict) -> str:
    if out.get('qar_operation_result_truncated'):
        return 'truncated'
    risk, run = out.get('risk'), str(_obj(out.get('run')).get('status') or '').lower()
    if not isinstance(risk, dict):
        return 'pending' if run == 'started' else 'failed'
    status = str(risk.get('status') or '').lower()
    if status == 'unavailable':
        return 'unavailable'
    return 'failed' if status in FAILED or run in FAILED else 'observed'   # a failed attempt that kept a risk object stays failed


def summary(pr: dict) -> dict | None:
    """What the page shows about Qodo's saved risk for one PR: used or why not, with freshness and limitations."""
    saved = pr.get('qodo_risk')
    if not isinstance(saved, dict) or saved.get('state') in (None, 'absent'):
        return None
    out = saved.get('response') if isinstance(saved.get('response'), dict) else {}
    risk = out.get('risk') if isinstance(out.get('risk'), dict) else {}
    snapshot = _obj(risk.get('snapshot'))
    head = snapshot.get('head_sha')
    current = bool(head and pr.get('head_sha') and head == pr['head_sha'])
    request = _obj(saved.get('request'))   # the answer must be for the PR and repository asked about, not another sharing the commit
    same_pr = not out.get('pr_url') or out.get('pr_url') == request.get('pr_url')
    same_repo = not snapshot.get('repository_id') or not request.get('repository_id') or str(snapshot['repository_id']) == str(request['repository_id'])
    latest = out.get('freshness') != 'historical' and out.get('is_latest_attempt') is not False   # an older attempt while a newer one exists: shown, never in place of the review's rows
    used = saved['state'] == 'observed' and current and same_pr and same_repo and latest
    limits = list(dict.fromkeys(str(x) for x in _list(risk.get('limitations')) +
                                [x for f in FACTORS.values() for x in _list(_obj(risk.get(f)).get('limitations'))]))
    why = None if used else {'not_found': 'No saved Qodo assessment for this commit', 'pending': "Qodo's assessment is still running",
                             'failed': "Qodo's last assessment failed", 'unavailable': "Qodo's saved assessment is unavailable",
                             'truncated': "Qodo's saved assessment was cut short in transit", 'no_repository_id': saved.get('error'),
                             'error': saved.get('error')}.get(saved['state'], saved['state'])
    if saved['state'] == 'observed' and not used:
        why = ("Qodo's saved assessment for this commit isn't its latest" if current and same_pr and same_repo else
               'Saved for another PR or repository' if current else 'Saved for an older commit')
    return {'key': pr.get('key'), 'state': saved['state'], 'used': used, 'why_not': why, 'level': risk.get('risk_level'),
            'status': risk.get('status'), 'freshness': out.get('freshness'), 'latest': out.get('is_latest_attempt'),
            'compatible': out.get('compatible_versions'), 'assessed_at': risk.get('assessed_at'), 'head_sha': head,
            'summary': risk.get('summary') or '', 'limitations': limits, 'recommendation': _obj(risk.get('recommendation')).get('profile')}


def _obj(v) -> dict:
    return v if isinstance(v, dict) else {}


def _list(v) -> list:
    return v if isinstance(v, list) else []


def _factor(raw, factor: str) -> dict:
    """One saved factor, its level kept only when it is on the factor's scale (anything else is Unknown)."""
    from .risk import SCALES
    raw = _obj(raw)
    level = raw.get('level') if raw.get('level') in SCALES[factor] else 'unknown'
    why = ' '.join(str(x) for x in _list(raw.get('reasons'))) or ('Not assessed.' if level == 'unknown' else '')
    return {'level': level, 'why': why, 'status': raw.get('status'), 'limitations': [str(x) for x in _list(raw.get('limitations'))], 'source': 'qodo'}


def scenarios(pr: dict, start: int) -> list[dict]:
    """Merge Risk scenarios from Qodo's saved assessment: one per assessed consequence group, else one for the PR.
    The risk is Qodo's own level (or range), not recomputed through the review's tables."""
    from .risk import LEVELS, SCALES, T1
    risk = _obj(_obj(_obj(pr.get('qodo_risk')).get('response')).get('risk'))
    named = {s.get('id'): s for s in _list(risk.get('scenarios')) if isinstance(s, dict)}
    groups = [g for g in _list(risk.get('groups')) if isinstance(g, dict)] or [{**risk, 'scenario_id': None}]
    out = []
    for n, g in enumerate(groups):
        behavior = _obj(named.get(g.get('scenario_id'))).get('changed_behavior')
        level, rng = g.get('risk_level'), _obj(g.get('risk_range'))
        known = level in LEVELS
        factors = {k: _factor(g.get(f), k) for k, f in FACTORS.items()}
        lo, hi = (rng.get('lower') if rng.get('lower') in LEVELS else 'low'), (rng.get('upper') if rng.get('upper') in LEVELS else 'high')
        radius, damage = factors['radius']['level'], factors['damage']['level']
        impact = T1[radius][SCALES['damage'].index(damage)] if radius in T1 and damage in SCALES['damage'] else None   # the step the table shows
        out.append({'i': start + n, 'component': str(behavior or risk.get('summary') or "Qodo's saved assessment"), 'prs': [pr['key']],
                    'assessed': True, 'source': 'qodo', 'factors': factors,
                    'criticality': 'undeclared', 'criticality_from': {'level': 'undeclared', 'source': 'none'},
                    'contained': None, 'flag': None, 'recoverability': '', 'risk': level if known else 'unknown',
                    'impact': impact, 'rules': [str(x) for x in _list(g.get('rule_ids'))] if impact else [],
                    'range': None if known else ([lo, hi] if LEVELS.index(lo) <= LEVELS.index(hi) else ['low', 'high'])})
    return out
