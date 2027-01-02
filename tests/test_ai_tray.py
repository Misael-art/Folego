"""Tray values and clocks share the same confirmed account and observation."""
from folego.core import ai_sessions as ai, ai_tray as tray

NOW = 1793534400


def account(provider, left, name='main', *, reset=180, minutes=300):
    return dict(provider=provider, account_id=name, label=name, default=name == 'main',
                observed_at=NOW, windows=[ai.quota_window('Sessão', 100 - left, NOW + reset, NOW, minutes)])


def test_health_is_not_a_quota_and_tickets_are_not_a_reset_clock():
    rows = [account('codex', 18), account('claude', .25), account('grok', 61),
            dict(provider='web', web_instances=1, web_instances_at=NOW, account_id='local')]
    rows[0]['reset_credits'] = dict(available=4, applicable=2, observed_at=NOW, expires_at=NOW + 90)
    rows[0]['dot'] = dict(state='session', observed_at=NOW)
    rows[0]['scoped_windows'] = [ai.quota_window('Fast', 100, NOW + 10, NOW)]
    readings = tray.project(rows, tray.KEYS, now=NOW)
    assert readings['ai_codex'][0].number == '18'
    assert readings['reset_codex'][0].number == '3m'
    assert readings['ai_codex'][0].level == 'red'
    assert '2 aplicáveis de 4' in readings['ai_codex'][0].tooltip
    assert readings['ai_extra'][0].number == '0'
    assert readings['reset_extra'][0].number == '<1m'
    assert readings['ai_tickets'][0].number == '2'
    assert readings['ai_claude'][0].number == '<1'
    assert readings['ai_grok'][0].level == 'green'
    assert readings['ai_web'][0].number == 'OK' and '%' not in readings['ai_web'][0].tooltip
    assert readings['ai_dot'][0].number == 'ON'
    assert readings['reset_web'][0].number == '—'
    expired = tray.project(rows, tray.KEYS, now=NOW + 181)
    assert all(visible.number == '—' for visible, _ in expired.values())
    assert 0 < tray.next_update(rows, NOW) - NOW <= 10


def test_alternate_account_anchor_tracks_the_number_and_click():
    default = account('codex', 17)
    other = account('codex', 80, name='other', reset=7200)
    other['reset_credits'] = dict(available=2, observed_at=NOW)
    default['reset_credits'] = dict(available=9, declared=True, observed_at=NOW)
    main, alt = [default, other], [account('codex', 0), other]
    first = tray.project(main, tray.KEYS, now=NOW)
    assert first['ai_codex'][1] == first['reset_codex'][1] == 'main'
    assert first['ai_tickets'][1] == 'other'
    assert 'Lembrete pessoal' in first['ai_codex'][0].tooltip
    changed = tray.project(alt, tray.KEYS, now=NOW)
    assert changed['ai_codex'][1] == changed['reset_codex'][1] == 'other'
    assert changed['reset_codex'][0].number == '2h'
    assert 'other' in changed['ai_codex'][0].tooltip


def test_unknown_not_zero_confirmed_exhaustion_not_restored_by_time():
    item = account('claude', 0)
    item['windows'].append(ai.quota_window('Semana', 100, NOW + 2 * ai.DAY, NOW, 10080))
    assert tray.reading('reset_claude', item, NOW).number == '2d'
    assert tray.reading('ai_claude', item, NOW).number == '0'
    for t in (NOW + 180, NOW - 1, NOW + 901):
        assert tray.reading('ai_claude', item, t).number == '—'
    for key in tray.KEYS:
        assert tray.unavailable(key).level == 'unknown'
        assert tray.project([item], [key], now=NOW, reason='Pausa')[key][0].number == '—'


def test_web_notice_is_only_a_reminder():
    item = dict(provider='web', label='Web', declared_limit_until=NOW + 90)
    assert tray.reading('ai_web', item, NOW).number == '!'
    assert tray.reading('reset_web', item, NOW).number == '1m'
    assert 'Lembrete pessoal' in tray.reading('reset_web', item, NOW).tooltip
    assert tray.reading('reset_web', item, NOW + 90).number == '—'
    assert tray.reading('ai_web', item, NOW + 90).level == 'unknown'


def test_expired_resource_is_not_marked_ok_by_a_model_or_an_unrelated_window():
    row = account('codex', 84)
    row['models'] = [dict(name='GPT', available=True)]
    row['scoped_windows'] = [ai.quota_window('A', 90, NOW + 10, NOW),
                             ai.quota_window('B', 10, NOW + 600, NOW)]
    assert tray.reading('ai_extra', row, NOW).number == '10'
    status = tray.reading('ai_extra', row, NOW + 11)
    assert status.number == '—' and '90% livres' in status.tooltip
    assert tray.reading('ai_codex', row, NOW + 11).number == '84'
    row.update(extras_partial=True, scoped_windows=[])
    assert tray.reading('ai_extra', row, NOW + 11).number == '—'
