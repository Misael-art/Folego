"""Validated quota windows, display precision and reset boundaries. No I/O."""
import datetime as dt
import math
import re
import time

MAX_AGE = 900
DAY = 86400


def timestamp(value):
    try:
        if isinstance(value, str):
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            value = parsed.timestamp() if parsed.tzinfo else None
        # Epoch seconds only. Milliseconds and out-of-range dates must never
        # survive until a local-time conversion in the UI.
        if type(value) in (int, float) and 0 < value < 253402214400:
            return float(value)
    except (ValueError, OverflowError, OSError):
        pass
    return None


def quota_window(name, used, reset, now, minutes=None):
    if type(used) not in (int, float) or not 0 <= used <= 100:
        return None
    reset = timestamp(reset)
    known_duration = type(minutes) in (int, float) and 0 < minutes < 5259600
    if known_duration:
        name = ('Semana' if minutes == 10080 else 'Dia' if minutes == 1440 else
                f'Sessão ({minutes:g} min)' if minutes < 60 else
                f'Sessão ({minutes / 60:g} h)' if minutes < 1440 else f'Janela ({minutes / 1440:g} dias)')
    # Only an actual 100% can start a zero-quota/reset episode.
    window = dict(name=name, used=used, remaining=100 - used, resets_at=reset,
                  valid=reset is not None and reset > now)
    if known_duration:
        window['duration_minutes'] = minutes
    return window


def window_remaining(item, window, now):
    """Independently validate one window, even while another one is overdue."""
    if item.get('blocked') and window in item.get('windows', ()):
        return None
    seen = timestamp(window.get('observed_at', item.get('observed_at')))
    reset = timestamp(window.get('resets_at'))
    left = window.get('remaining')
    if (seen is None or not 0 <= now - seen <= MAX_AGE or not reset or reset <= now
            or window.get('valid') is not True or type(left) not in (int, float)
            or not 0 <= left <= 100):
        return None
    return left


def effective(item, now=None):
    """Minimum across the required windows. Extra Codex buckets are independent."""
    now = time.time() if now is None else now
    windows = item.get('windows') or ()
    if not windows or item.get('blocked') or item.get('partial'):
        return None
    values = [window_remaining(item, w, now) for w in windows]
    return min(values) if None not in values else None


def percent(value, *, compact=False):
    """Format without rounding a positive balance to zero or a partial one to full."""
    if value is None:
        return '—'
    if compact:
        if 0 < value < 1: return '<1'
        if 99 < value < 100: return '>99'
        return str(math.ceil(value) if 20 < value < 21 or 60 < value < 61 else round(value))
    if 0 < value < .01: return '<0,01'
    if 99.99 < value < 100: return '>99,99'
    return f'{value:.2f}'.rstrip('0').rstrip('.').replace('.', ',')


def countdown(at, now, *, compact=False):
    """Never show 0 minutes while a reset is still in the future."""
    seconds = at - now
    if seconds <= 0: return '—' if compact else 'aguardando atualização'
    if compact:
        if seconds < 60: return '<1m'
        if seconds < 3600: return f'{int(seconds // 60)}m'
        if seconds < DAY: return f'{int(seconds // 3600)}h'
        return f'{int(seconds // DAY)}d'
    if seconds < 60: return '<1 min'
    days, hours = divmod(int(seconds // 3600), 24)
    minutes = int(seconds // 60) % 60
    return (f'{days}d ' if days else '') + f'{hours}h {minutes:02}min'


def band(remaining):
    return "unknown" if remaining is None else "green" if remaining > 60 else "yellow" if remaining > 20 else "red"


def session_reset_at(item, now=None):
    """Return a confirmed five-hour reset only when it clears every exhausted window."""
    now = time.time() if now is None else now
    if effective(item, now) != 0:
        return None
    exhausted = [window for window in item['windows'] if window['remaining'] == 0]
    for window in exhausted:
        duration = window.get('duration_minutes')
        if duration != 300 and not (duration is None and window.get('name') == 'Sessão (5 h)'):
            return None
    return max(window['resets_at'] for window in exhausted) if exhausted else None


def available_resets(item, now=None):
    """Confirmed redeemable tickets, independent of the quota window's reset.

    None means unknown or outdated, including after the first known expiry.
    Do not decrement a provider's count locally or assume a new allowance.
    """
    now = time.time() if now is None else now
    credits = item.get('reset_credits')
    if not isinstance(credits, dict): return None
    count = credits.get('available')
    seen = timestamp(credits.get('observed_at'))
    expiry = credits.get('expires_at')
    if (type(count) is not int or count < 0 or seen is None
            or not 0 <= now - seen <= MAX_AGE):
        return None
    if expiry is not None:
        expiry = timestamp(expiry)
        if expiry is None or expiry <= now: return None
    applicable = credits.get('applicable', count)
    return applicable if type(applicable) is int and 0 <= applicable <= count else None


def reset_credits(payload, now):
    count = payload.get('available_count', payload.get('availableCount'))
    if type(count) is not int or count < 0: raise ValueError('contagem de tickets inválida')
    details = payload.get('credits')
    if details is not None and (not isinstance(details, list) or len(details) > 128):
        raise ValueError('detalhes de tickets inválidos')
    expiry = []
    for credit in details or []:
        if not isinstance(credit, dict): raise ValueError('ticket inválido')
        if credit.get('status') != 'available': continue
        raw = credit.get('expires_at', credit.get('expiresAt'))
        at = timestamp(raw)
        if raw is not None and at is None:
            raise ValueError('validade de ticket inválida')
        # Keep an expired available entry as a freshness boundary too. A stale
        # server count must not look redeemable merely because we filtered it.
        if at: expiry.append(at)
    result = dict(available=count, expires_at=min(expiry) if expiry else None, observed_at=now)
    applicable = payload.get('applicable_available_count', payload.get('applicableAvailableCount'))
    if applicable is not None:
        if type(applicable) is not int or not 0 <= applicable <= count:
            raise ValueError('contagem de tickets aplicáveis inválida')
        result['applicable'] = applicable
    return result


def valid_scope(title):
    return (isinstance(title, str) and 0 < len(title) <= 96 and bool(title.strip())
            and title.isprintable() and not any(c in title for c in '<>&'))


def model_state(item, model, now):
    """Model availability is a switch, never a percentage or a credit balance."""
    seen = timestamp(item.get('observed_at'))
    available = model.get('available')
    until = model.get('available_at')
    if (not seen or not 0 <= now - seen <= MAX_AGE or type(available) is not bool
            or (until is not None and (not timestamp(until) or until <= now))):
        return None
    return available


def model_text(item, model, now):
    available = model_state(item, model, now)
    state = {True: 'disponível', False: 'indisponível', None: 'aguardando confirmação'}[available]
    text = model['name'] + ' · ' + state
    if available is False and model.get('available_at'):
        at = model['available_at']
        when = dt.datetime.fromtimestamp(at).strftime('%d/%m %H:%M')
        text += ' · previsão ' + when + ' (em ' + countdown(at, now) + ')'
    return text


def _models(data):
    if not isinstance(data, dict) or len(data) > 48:
        raise ValueError('inventário de modelos inválido')
    rows = []
    for name, row in data.items():
        if (not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9./:_+ -]{0,63}', name)
                or not isinstance(row, dict) or type(row.get('available')) is not bool):
            raise ValueError('modelo inválido')
        at = timestamp(row.get('available_at'))
        if row.get('available_at') is not None and not at:
            raise ValueError('data de modelo inválida')
        rows.append(dict(name=name, available=row['available'], available_at=at))
    return rows


def _codex_windows(limits, now, *, local=False):
    if limits is None:
        return []
    if not isinstance(limits, dict):
        raise ValueError('janela de cota inválida')
    rows = []
    for key, name in (('primary', 'Sessão'), ('secondary', 'Semana')):
        data = limits.get(key if local else key + '_window')
        if data is None:
            continue
        if not isinstance(data, dict):
            raise ValueError('janela de cota inválida')
        if local:
            minutes, at = data.get('window_minutes'), data.get('resets_at')
        else:
            seconds, at = data.get('limit_window_seconds'), data.get('reset_at')
            minutes = seconds / 60 if type(seconds) in (int, float) and 0 < seconds < 315576000 else None
        window = quota_window(name, data.get('used_percent'), at, now, minutes)
        if window is None:
            raise ValueError('percentual de cota inválido')
        rows.append(window)
    return rows


def _blocked(limits):
    return isinstance(limits, dict) and (limits.get('allowed') is False or limits.get('limit_reached') is True)


def _feature_windows(feature, title, group, now, *, seen=None):
    if not valid_scope(title):
        raise ValueError('nome de limite inválido')
    rows = _codex_windows(group, now, local=seen is not None)
    if not rows:
        raise ValueError('limite adicional sem janela')
    for w in rows:
        if valid_scope(feature):
            w['feature'] = feature
        w['name'] = title.strip()[:48] + ' · ' + w['name']
        if seen is not None:
            w['observed_at'] = seen
        if _blocked(group) and w['remaining'] > 0:
            w['valid'] = False
    return rows


def local_features(item, latest, now):
    """Only the current credential's own recent, named Codex feature records."""
    for feature, (when, limits) in latest.items():
        try:
            rows = _feature_windows(feature, limits['limit_name'], limits, now, seen=when)
            item.setdefault('scoped_windows', []).extend(rows)
        except (KeyError, ValueError):
            item['extras_partial'] = True
            if 'Leitura parcial dos limites adicionais' not in item.get('reason', ''):
                item['reason'] = (item.get('reason', '') + '. Leitura parcial dos limites adicionais').lstrip('. ')


def codex_limits(item, data, now, *, local=False):
    """General usage and individual spend share an account. Other features do not."""
    limits = data if local else data.get('rate_limit')
    spend = {} if local else data.get('spend_control') or {}
    notes = []
    try:
        item['windows'] = _codex_windows(limits, now, local=local)
        if not isinstance(spend, dict):
            raise ValueError('limite de gastos inválido')
        individual = data.get('individual_limit') if local else spend.get('individual_limit')
        if individual is not None:
            left = individual.get('remaining_percent') if isinstance(individual, dict) else None
            if type(left) not in (int, float) or not 0 <= left <= 100:
                raise ValueError('limite individual inválido')
            at = individual.get('resets_at', individual.get('reset_at'))
            item['windows'].append(quota_window('Limite individual', 100 - left, at, now))
        if (spend.get('reached') is True or data.get('spend_control_reached') is True
                or data.get('rate_limit_reached_type') or _blocked(limits)):
            notes.append('O provedor informou um bloqueio de uso')
            # A positive percentage cannot contradict an explicit denial.
            item['blocked'] = not any(w['remaining'] == 0 for w in item['windows'])
    except ValueError:
        item['partial'] = True
        notes.append('Resposta parcial da cota principal')

    if not local and data.get('model_usage') is not None:
        try:
            item['models'] = _models(data['model_usage'])
        except ValueError:
            item['extras_partial'] = True
            notes.append('Leitura parcial dos modelos')
    extra = data.get('additional_rate_limits')
    if not local and (extra is not None or data.get('code_review_rate_limit') is not None):
        bucket_windows = []
        if extra is not None and (not isinstance(extra, list) or len(extra) > 32):
            item['extras_partial'] = True
            notes.append('Leitura parcial dos limites adicionais')
            extra = []
        groups = list(extra or ())
        review = data.get('code_review_rate_limit')
        if review is not None:
            groups.append(dict(limit_name='Revisão de código', rate_limit=review))
        for entry in groups:
            try:
                if not isinstance(entry, dict):
                    raise ValueError
                feature = entry.get('metered_feature')
                title = entry.get('limit_name') or feature
                bucket_windows.extend(_feature_windows(feature, title, entry.get('rate_limit'), now))
            except ValueError:
                item['extras_partial'] = True
                notes.append('Leitura parcial dos limites adicionais')
        item['scoped_windows'] = bucket_windows
    summary = data.get('rate_limit_reset_credits')
    if summary is not None:
        try:
            item['reset_credits'] = reset_credits(summary, item['observed_at'])
        except (ValueError, AttributeError):
            notes.append('Leitura parcial dos tickets')
    item['remaining'] = effective(item, now)
    if item['remaining'] is None and not notes:
        notes.append('Observação vencida/incompleta. Aguardando o provedor' if local else
                     'Provedor não retornou uma janela percentual atual')
    item['reason'] = '. '.join(dict.fromkeys(notes))


def ticket_details(item, details, now):
    """A list can be capped and never supersedes the applicable count by its length."""
    result = reset_credits(details, now)
    summary = item.get('reset_credits') or {}
    if summary and (result['available'] != summary['available']
                    or 'applicable' in summary and 'applicable' in result
                    and result['applicable'] != summary['applicable']):
        item.pop('reset_credits', None)
        item['reason'] = (item.get('reason', '') + '. Tickets mudaram durante a consulta. '
                          'Aguardando confirmação').lstrip('. ')
        return
    if 'applicable' in summary and 'applicable' not in result:
        result['applicable'] = summary['applicable']
    if summary.get('expires_at') and result['available'] == summary['available']:
        result['expires_at'] = min(summary['expires_at'], result.get('expires_at') or summary['expires_at'])
    item['reset_credits'] = result


def claude_windows(payload, now):
    """Accept both the original fields and typed limits. Never merge conflicting data."""
    windows = {}
    def add(title, used, reset, minutes):
        w = quota_window(title, used, reset, now)
        if w is None:
            raise ValueError('janela inválida')
        w['duration_minutes'] = minutes
        if windows.setdefault(title, w) != w:
            raise ValueError('janelas divergentes')
    for key, name in (('five_hour', 'Sessão (5 h)'), ('seven_day', 'Semana'),
                      ('seven_day_opus', 'Semana Opus'), ('seven_day_sonnet', 'Semana Sonnet')):
        data = payload.get(key)
        if data is None:
            continue
        if not isinstance(data, dict):
            raise ValueError('janela inválida')
        add(name, data.get('utilization'), data.get('resets_at'), 300 if key == 'five_hour' else 10080)
    limits = payload.get('limits')
    if limits is not None and (not isinstance(limits, list) or len(limits) > 32):
        raise ValueError('limites inválidos')
    for limit in limits or ():
        if not isinstance(limit, dict):
            raise ValueError('janela inválida')
        kind = limit.get('kind')
        if kind not in ('session', 'weekly_all', 'weekly_scoped', 'session_scoped'):
            continue
        short = kind.startswith('session')
        name = 'Sessão (5 h)' if short else 'Semana'
        if kind.endswith('_scoped'):
            scope = limit.get('scope')
            model = scope.get('model') if isinstance(scope, dict) else None
            title = model.get('display_name') if isinstance(model, dict) else None
            name += ' ' + title.strip()[:48] if valid_scope(title) else ' · escopo'
        add(name, limit.get('percent'), limit.get('resets_at'), 300 if short else 10080)
    return list(windows.values())
