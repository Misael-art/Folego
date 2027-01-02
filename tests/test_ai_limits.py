"""Provider contracts with synthetic observations, no account or network access."""

import datetime as dt
import json
import os

import pytest

from folego.core import ai_sessions as ai
from test_ai_sessions import NOW, codex_auth, credentials


def read(tmp_path, payload, details=None):
    root, _ = codex_auth(tmp_path)
    def fetch(url, headers):
        if url.endswith('/usage'):
            return payload
        if details is None:
            raise OSError('no details')
        return details
    return ai.codex(root, NOW, fetch=fetch)


def codex_limit(used, seconds=18000, *, at=NOW + 520):
    return dict(primary_window=dict(used_percent=used, reset_at=at, limit_window_seconds=seconds))


def test_only_true_exhaustion_can_zero_the_meter_and_start_a_reset():
    w = ai.quota_window('Sessão', 99.75, NOW + 42, NOW, 300)
    item = dict(observed_at=NOW, windows=[w])
    assert ai.effective(item, NOW) == pytest.approx(.25)
    assert ai.session_reset_at(item, NOW) is None
    assert ai.band(ai.quota_window('Semana', 79.9, NOW + 600, NOW)['remaining']) == 'yellow'


def test_codex_general_and_model_windows_are_identified_and_expire_independently(tmp_path):
    data = dict(rate_limit=codex_limit(35),
        additional_rate_limits=[dict(metered_feature='codex_fast', limit_name='Fast',
                                     rate_limit=codex_limit(98, 604800, at=NOW + 7300))],
        code_review_rate_limit=codex_limit(100, 604800, at=NOW + 7200))
    row = read(tmp_path, data)
    assert row['remaining'] == 65
    assert [w['remaining'] for w in row['scoped_windows']] == [2, 0]
    assert 'Fast' in ai.describe(row, NOW) and 'Revisão' in ai.describe(row, NOW)
    assert ai.effective(row, NOW + 521) is None
    assert ai.window_remaining(row, row['scoped_windows'][0], NOW + 521) == 2
    assert ai.window_remaining(row, row['scoped_windows'][0], NOW + 901) is None


def test_individual_limit_and_block_do_not_paint_a_false_green(tmp_path):
    data = dict(rate_limit=codex_limit(2), spend_control=dict(reached=False,
                individual_limit=dict(remaining_percent=14, resets_at=NOW + 900)))
    item = read(tmp_path, data)
    assert item['remaining'] == 14
    assert item['windows'][-1]['name'] == 'Limite individual'
    for field in [dict(allowed=False), dict(limit_reached=True)]:
        blocked = read(tmp_path, dict(rate_limit=dict(codex_limit(2), **field)))
        assert ai.effective(blocked, NOW) is None and 'bloque' in ai.describe(blocked, NOW).lower()
        assert '98% livre' not in ai.describe(blocked, NOW)
    data['spend_control']['reached'] = True
    assert ai.effective(read(tmp_path, data), NOW) is None


def test_applicable_reset_count_survives_detail_without_applicability(tmp_path):
    item = read(tmp_path, dict(rate_limit=codex_limit(85),
                rate_limit_reset_credits=dict(available_count=3, applicable_available_count=0)),
                dict(available_count=3, credits=[dict(status='available', expires_at=NOW + 40)]))
    assert ai.available_resets(item, NOW) == 0
    assert item['reset_credits']['available'] == 3
    assert 'aplicáveis' in ai.describe(item, NOW)
    assert ai.available_resets(item, NOW + 41) is None


def test_untrusted_ticket_or_scoped_limit_does_not_erase_the_general_quota(tmp_path):
    row = read(tmp_path, dict(rate_limit=codex_limit(10),
               additional_rate_limits=[dict(limit_name='Bad', rate_limit=codex_limit('90'))],
               rate_limit_reset_credits=dict(available_count='unreadable')))
    assert ai.effective(row, NOW) == 90 and ai.available_resets(row, NOW) is None
    assert 'parcial' in ai.describe(row, NOW).lower()


def test_claude_limits_only_payload_and_conflicting_duplicate(tmp_path):
    root, _ = credentials(tmp_path)
    payload = dict(limits=[dict(kind='session', percent=8, resets_at=NOW + 290),
                           dict(kind='weekly_all', percent=55, resets_at=NOW + 3200),
                           dict(kind='weekly_scoped', percent=90, resets_at=NOW + 3200,
                                scope=dict(model=dict(display_name='Opus')))])
    item = ai.claude(root, NOW, lambda *_: payload)
    assert [w['name'] for w in item['windows']] == ['Sessão (5 h)', 'Semana', 'Semana Opus']
    assert item['remaining'] == 10
    payload['seven_day_opus'] = dict(utilization=0, resets_at=NOW + 3200)
    conflict = ai.claude(root, NOW, lambda *_: payload)
    assert ai.effective(conflict, NOW) is None


def test_invalid_timestamp_not_rendered_as_a_far_future_reset(tmp_path):
    for at in (NOW * 1000, 10**450, True, 'no', float('inf')):
        row = read(tmp_path, dict(rate_limit=codex_limit(30, at=at)))
        assert ai.effective(row, NOW) is None
        assert '70% disponível' not in ai.describe(row, NOW)
    assert 'min' in ai.countdown(NOW + 19, NOW) and '00min' not in ai.countdown(NOW + 19, NOW)


def test_per_window_alert_does_not_invent_restoration_when_another_model_vanishes():
    from folego.core.ai_alerts import AlertTracker
    tracker = AlertTracker()
    def sample(at, percent, include=True):
        item = dict(provider='codex', account_id='a', observed_at=at,
                    windows=[ai.quota_window('Semana', 30, NOW + 800, at)])
        if include:
            item['scoped_windows'] = [ai.quota_window('Modelo', percent, NOW + 400, at)]
        return [item]
    assert not tracker.quota_events(sample(NOW, 79), NOW)
    event, = tracker.quota_events(sample(NOW + 1, 80), NOW + 1)
    assert (event['kind'], event['metric'], event['window']) == ('low', 'ai_extra', 'Modelo')
    assert not tracker.quota_events(sample(NOW + 2, 80, False), NOW + 2)
    assert not tracker.quota_events(sample(NOW, 5), NOW + 3)
    assert tracker.quota_changes(sample(NOW + 3, 100), NOW + 3) == ['empty']
    assert tracker.quota_changes(sample(NOW + 4, 0), NOW + 4) == ['restored']


def test_ticket_detail_mismatch_or_rollover_cannot_create_a_new_offer(tmp_path):
    from folego.core.ai_alerts import AlertTracker
    summary = dict(available_count=4, applicable_available_count=1)
    payload = dict(rate_limit=codex_limit(10), rate_limit_reset_credits=summary)
    changed = read(tmp_path, payload, dict(available_count=3))
    assert ai.available_resets(changed, NOW) is None
    conflict = read(tmp_path, payload, dict(available_count=4, applicable_available_count=2))
    assert ai.available_resets(conflict, NOW) is None
    assert 'Tickets mudaram' in ai.describe(conflict, NOW)
    tracker = AlertTracker()
    event = dict(provider='codex', account_id='id', reset_credits=ai.reset_credits(summary, NOW))
    assert not tracker.reset_changes([event], NOW)
    delayed = dict(event, reset_credits=ai.reset_credits(dict(available_count=4), NOW - 2))
    assert not tracker.reset_changes([delayed], NOW)
    assert not tracker.reset_changes([event], NOW)


def test_model_availability_has_its_own_status_timestamp_and_alerts(tmp_path):
    from folego.core import ai_tray
    from folego.core.ai_alerts import AlertTracker
    tracker = AlertTracker()
    def measure(flag, delay):
        data = dict(rate_limit=codex_limit(30), model_usage={'gpt-demo': dict(
            available=flag, available_at=None if flag else NOW + 70, credits_would_enable=True)})
        item = read(tmp_path, data)
        item.update(account_id='a', observed_at=NOW + delay)
        return item
    first = measure(True, 0)
    assert ai_tray.reading('ai_extra', first, NOW).number == 'OK'
    assert not tracker.quota_events([first], NOW)
    second = measure(False, 1)
    assert ai.effective(second, NOW + 1) == 70
    assert 'gpt-demo · indisponível' in ai.describe(second, NOW + 1)
    assert ai_tray.reading('ai_extra', second, NOW + 1).number == '!'
    assert ai_tray.reading('reset_extra', second, NOW + 1).number == '1m'
    assert [e['kind'] for e in tracker.quota_events([second], NOW + 1)] == ['model-closed']
    assert not tracker.quota_events([second], NOW + 71)
    assert ai_tray.reading('ai_extra', second, NOW + 71).number == '—'
    assert [e['kind'] for e in tracker.quota_events([measure(True, 90)], NOW + 90)] == ['model-open']


def test_only_matching_recent_codex_feature_has_an_independent_local_window(tmp_path):
    from test_ai_sessions import rollout
    path = rollout(tmp_path)
    root, auth = codex_auth(tmp_path)
    os.utime(auth, (NOW - 20, NOW - 20))
    def feature(name, used, ago):
        when = dt.datetime.fromtimestamp(NOW - ago, dt.timezone.utc).isoformat()
        limits = dict(limit_id=name, limit_name='Fast', primary=dict(
            used_percent=used, window_minutes=300, resets_at=NOW + 250))
        return json.dumps(dict(timestamp=when, type='event_msg',
                               payload=dict(type='token_count', rate_limits=limits))) + '\n'
    with path.open('a') as file:
        file.write(feature('codex_fast', 91, 3) + feature('codex_fast', 93, 15))
        file.write(feature('codex_old', 99, 21) + feature('premium', 100, 1))
    row = ai.codex(root, NOW)
    assert ai.effective(row, NOW) == 28
    window, = row['scoped_windows']
    assert window['name'] == 'Fast · Sessão (5 h)'
    assert window['remaining'] == 9 and window['observed_at'] == NOW - 3
    assert '9% livre' in ai.describe(row, NOW)
    assert ai.window_remaining(row, window, NOW + 251) is None
    assert ai.effective(row, NOW + 251) == 28
