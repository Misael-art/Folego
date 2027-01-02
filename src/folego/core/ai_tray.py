"""Small, read-only tray projections of the AI monitor. No extra polling or audio."""
import time

from . import ai_sessions as ai, dot_presence
from .tray_metrics import Reading

# The keys are stable preferences, never account names, tokens or filesystem paths.
LABELS = {'ai_codex': 'Codex', 'ai_extra': 'Codex · modelos e revisão', 'ai_tickets': 'Codex · tickets',
          'ai_claude': 'Claude', 'ai_grok': 'Grok', 'ai_web': 'Codex Web', 'ai_dot': 'Dot'}
CAPTIONS = {'ai_codex': 'CDX', 'ai_extra': 'CX+', 'ai_tickets': 'TKT', 'ai_claude': 'CLD',
            'ai_grok': 'GRK', 'ai_web': 'WEB', 'ai_dot': 'DOT'}
DEADLINES = {key: 'reset_' + key[3:] for key in ('ai_codex', 'ai_extra', 'ai_claude', 'ai_grok', 'ai_web')}
BASE = {value: key for key, value in DEADLINES.items()}
KEYS = (*LABELS, *BASE)


def provider(key):
    key = BASE.get(key, key)
    return 'codex' if key in ('ai_extra', 'ai_tickets', 'ai_dot') else key[3:]


def available_account(items, now):
    """Same selection for the mini, the ring and the tray."""
    usable = [(ai.effective(item, now), item) for item in items]
    usable = [(left, item) for left, item in usable if left is not None and left > 0]
    if not usable:
        return None, None
    default = next(((left, item) for left, item in usable if item.get('default')), None)
    return default or max(usable, key=lambda pair: (pair[0], pair[1].get('account_id') or ''))


def selected(items, now):
    item = available_account(items, now)[1]
    if item is not None:
        return item
    returning = [(at, row) for row in items if (at := ai.session_reset_at(row, now)) is not None]
    if returning:
        return min(returning, key=lambda pair: pair[0])[1]
    return next((i for i in items if i.get('default')), items[0] if items else {})


def _extra(row, now):
    windows = row.get('scoped_windows', ())
    # A missing reset on one of the required windows of a resource cannot
    # make it look healthier. Keep independent readings in the detailed view.
    valid = [w for w in windows if ai.window_remaining(row, w, now) is not None]
    tight = min(valid, key=lambda w: (w['remaining'], -w['resets_at']), default=None)
    if tight and tight['remaining'] and (len(valid) != len(windows) or row.get('extras_partial')):
        return None
    return tight


def select(items, key, now):
    """An icon always opens its own account, including an alternate with tickets."""
    key = BASE.get(key, key)
    group = [i for i in items if i.get('provider') == provider(key)]
    if key == 'ai_dot':
        return next((i for i in group if 'dot' in i), {})
    if key == 'ai_web':
        live = [i for i in group if ai.web_instances(i, now)]
        if live:
            return max(live, key=lambda i: (ai.web_instances(i, now), i.get('default', False)))
        noted = [i for i in group if i.get('declared_limit_until', 0) > now]
        return selected(noted or group, now)
    if key == 'ai_extra':
        scoped = [i for i in group if _extra(i, now)
                  or any(ai.model_state(i, m, now) is not None for m in i.get('models', ()))]
        return selected(scoped or group, now)
    if key == 'ai_tickets':
        confirmed = [i for i in group if ai.available_resets(i, now) is not None
                     and not i['reset_credits'].get('declared')]
        offers = [i for i in confirmed if ai.available_resets(i, now)]
        return selected(offers or confirmed or group, now)
    return selected(group, now)


def _ticket(row, now):
    available = ai.available_resets(row, now)
    if available is None:
        return None, 'Tickets sem confirmação'
    credits = row['reset_credits']
    expiry = credits.get('expires_at')
    until = ' · validade ' + ai.stamp(expiry) if expiry else ''
    if credits.get('declared'):
        return None, f'Lembrete pessoal · {available} ticket(s)' + until
    return available, 'Tickets · ' + ai.ticket_count(credits, available) + until


def _windows(row, now):
    windows = [*row.get('windows', ()), *row.get('scoped_windows', ())]
    lines = []
    for window in windows[:8]:
        left = ai.window_remaining(row, window, now)
        name = window['name']
        if left is None:
            lines.append(name + ' · aguardando confirmação')
        else:
            at = window['resets_at']
            lines.append(f"{name} · {ai.percent(left)}% livres · {ai.stamp(at)}")
    if len(windows) > 8:
        lines.append('Outros limites no painel da conta')
    return lines


def unavailable(key, message='Aguardando consulta de IA'):
    base = BASE.get(key, key)
    caption = ('↻' if key in BASE else '') + CAPTIONS[base]
    return Reading(caption, '—', 'unknown', LABELS[base] + ' · ' + message)


def reading(key, row, now):
    clock = key in BASE
    base = BASE.get(key, key)
    caption = CAPTIONS[base]
    if not row:
        return unavailable(key, 'Sem confirmação recente')
    if base == 'ai_dot':
        active = dot_presence.current(row.get('dot'), now)
        tip = dot_presence.describe(row.get('dot'), now)
        return Reading(caption, 'ON' if active else '—', 'green' if active else 'unknown',
                       tip + '\nSinal local do ChatGPT. Cota e execução remota não verificadas.')
    lines = [LABELS[base] + ' · ' + row.get('label', 'Conta')]
    at = None
    if base == 'ai_web':
        web = ai.web_instances(row, now)
        lines.append('Instâncias locais · ' + (str(web) if web is not None else 'sem confirmação'))
        lines.append('Cota e reposição não informadas pelo provedor')
        until = row.get('declared_limit_until')
        if until:
            lines.append('Lembrete pessoal · ' + ai.stamp(until))
            if until > now:
                at = until
        number, level = ('!', 'yellow') if at else ('OK', 'green') if web else ('—', 'unknown')
    elif base == 'ai_tickets':
        count, text = _ticket(row, now)
        lines.append(text)
        number = '—' if count is None else str(count) if count < 100 else '99+'
        level = 'green' if count else 'unknown'
    else:
        extra = base == 'ai_extra'
        if extra:
            window = _extra(row, now)
            left = window['remaining'] if window else None
        else:
            left = ai.effective(row, now)
            # Tied exhausted windows: the later reset is the earliest possible
            # recovery. Never promise recovery until a new observation.
            tight = [w for w in row.get('windows', ()) if left is not None and w['remaining'] == left]
            window = max(tight, key=lambda w: w['resets_at'], default=None)
        number, level = ai.percent(left, compact=True), ai.band(left)
        if window:
            lines.append(f"{window['name']} · {ai.percent(left)}% disponíveis")
            at = window['resets_at']
            lines.append('Reposição em ' + ai.countdown(at, now) + ' · ' + ai.stamp(at))
        else:
            lines.append('Sem confirmação atual')
        models = row.get('models', ())
        if extra and models:
            denied = [m for m in models if ai.model_state(row, m, now) is False]
            if denied:
                first = min(denied, key=lambda m: m.get('available_at') or float('inf'))
                number, level, at = '!', 'red', first.get('available_at')
                lines[1:] = [ai.model_text(row, first, now)]
            elif (not row.get('scoped_windows') and not row.get('extras_partial')
                  and all(ai.model_state(row, m, now) is True for m in models)):
                number, level = 'OK', 'green'
                lines[1:] = ['Modelos informados disponíveis · sem percentual individual']
        lines.extend(_windows(row, now))
        lines.extend(ai.model_text(row, m, now) for m in models[:6])
        if len(models) > 6:
            lines.append('Mais modelos no painel da conta')
        lines.append(_ticket(row, now)[1])
        if row.get('reason'):
            lines.append(row['reason'][:160])
        seen = (window or {}).get('observed_at', row.get('observed_at'))
        if seen:
            lines.append('Leitura · ' + ai.stamp(seen))
    if clock:
        caption = '↻' + caption
        number = ai.countdown(at, now, compact=True) if at else '—'
        if not at:
            level = 'unknown'
    return Reading(caption, number, level, '\n'.join(lines))


def project(items, keys, *, now=None, reason=None):
    now = time.time() if now is None else now
    output = {}
    for key in keys:
        row = {} if reason else select(items, key, now)
        value = unavailable(key, reason) if reason else reading(key, row, now)
        output[key] = value, row.get('account_id')
    return output


def project_active(items, *, now):
    """Keep each metric, deadline and click on the same open account."""
    live = [row for row in items if ai.client_open(row, now)]
    output = {}
    for key in LABELS:
        if key == 'ai_dot':
            # The ChatGPT signal travels on the default row, independent of Codex.
            row = select(items, key, now)
            if not dot_presence.current(row.get('dot'), now):
                continue
        else:
            row = select(live, key, now)
            if not row:
                continue
        value = reading(key, row, now)
        if key in ('ai_extra', 'ai_tickets') and value.level == 'unknown':
            continue
        account = row.get('account_id')
        output[key] = value, account
        if clock := DEADLINES.get(key):
            deadline = reading(clock, row, now)
            if deadline.level != 'unknown':
                output[clock] = deadline, account
    return output


def next_update(items, now):
    """Next real change in a displayed minute, a deadline or a freshness boundary."""
    due = now + 60
    for row in items:
        credits = row.get('reset_credits') or {}
        dot = row.get('dot') or {}
        for seen, age in ((row.get('observed_at'), ai.MAX_AGE),
                          (credits.get('observed_at'), ai.MAX_AGE),
                          (row.get('web_instances_at'), ai.CLIENT_MAX_AGE),
                          (row.get('client_seen_at'), ai.CLIENT_MAX_AGE),
                          (dot.get('observed_at'), dot_presence.MAX_AGE)):
            at = ai.timestamp(seen)
            if at and at > now:
                due = min(due, at)
            elif at and at + age >= now:
                due = min(due, at + age + .001)
        moments = [row.get('declared_limit_until'), credits.get('expires_at')]
        moments.extend(m.get('available_at') for m in row.get('models', ()))
        for group in ('windows', 'scoped_windows'):
            for window in row.get(group, ()):
                moments.append(window.get('resets_at'))
                seen = ai.timestamp(window.get('observed_at'))
                if seen and seen + ai.MAX_AGE >= now:
                    due = min(due, seen if seen > now else seen + ai.MAX_AGE + .001)
        for value in moments:
            at = ai.timestamp(value)
            if at and at > now:
                due = min(due, at, now + (at - now) % 60 + .001)
    return due
