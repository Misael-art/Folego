"""Real Qt controls and account popup, isolated preferences, no network or audio."""
import time

import pytest
pytest.importorskip('PySide6')
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QDialog, QLabel, QProgressBar, QSystemTrayIcon

from folego.core import ai_sessions as ai, ai_tray
from folego.ui import desktop_preferences as prefs
from folego.ui.ai_account_panel import AccountPanel
from folego.ui.alert_sounds import AlertSounds
from folego.ui.options_tab import OptionsTab
from test_ui_main_window_tabs import make_window
from test_ui_tray_indicators import Item, Jobs


@pytest.fixture()
def private(qapp, monkeypatch, tmp_path):
    class Settings(QSettings):
        def __init__(self, *args):
            super().__init__(str(tmp_path / 'ia.ini'), QSettings.Format.IniFormat)
    monkeypatch.setattr(prefs, 'QSettings', Settings)
    return Settings()


def meter(now, left=65, label='main', *, until=600):
    return dict(provider='codex', label=label, account_id=label, default=label == 'main',
                observed_at=now, windows=[ai.quota_window('Sessão', 100 - left, now + until, now, 300)])


def test_visibility_respects_b38_and_explicit_legacy_opt_out_without_writes(private):
    private.setValue('tray/acpi', 'alarm')
    assert prefs.ai_visibility() == 'active'
    private.setValue('tray/reset_claude', 'off')
    assert prefs.ai_visibility() == 'manual'
    private.setValue('tray/ai_codex', 'alarm')
    private.setValue('tray/reset_codex', 'show')
    private.setValue('tray/ai_dot', 'show')
    saved = prefs.tray_modes()
    assert prefs.ai_visibility() == 'manual' and not private.contains(prefs.AI_VISIBILITY)
    prefs.set_ai_visibility('active')
    prefs.set_tray_mode('battery', 'show')
    assert prefs.ai_visibility() == 'active'
    prefs.set_ai_visibility('manual')
    assert prefs.tray_modes() == dict(saved, battery='show')
    with pytest.raises(ValueError):
        prefs.set_ai_visibility('always')
    private.setValue(prefs.AI_VISIBILITY, 'unsupported')
    assert prefs.ai_visibility() is None
    assert private.value(prefs.AI_VISIBILITY) == 'unsupported'


def test_unknown_visibility_or_save_failure_never_activates_the_stored_icons(private, monkeypatch):
    monkeypatch.setattr('folego.ui.tray._default_tray', Item)
    private.setValue('tray/acpi', 'show')
    private.setValue('tray/ai_codex', 'show')
    private.setValue(prefs.AI_VISIBILITY, 'unknown')
    window = make_window()
    window.options.jobs = Jobs()
    window.tray._available = lambda: True
    try:
        assert window.tray.install()
        window.options.build_desktop_options()
        panel = window.options.indicator_panel
        choice = panel.visibility_choice
        assert choice.currentIndex() == -1 and 'suspensa' in panel.visibility_note.text()
        assert private.value(prefs.AI_VISIBILITY) == 'unknown'
        icons = window.tray.indicators.items
        assert set(icons) == {'acpi'}
        choice.setCurrentIndex(choice.findData('manual'))
        assert set(icons) == {'acpi', 'ai_codex'}
        def failed(*args, **kwargs):
            raise RuntimeError('Falha ao gravar')
        monkeypatch.setattr(prefs, '_save', failed)
        choice.setCurrentIndex(choice.findData('active'))
        assert choice.currentIndex() == -1 and 'Falha ao gravar' in panel.status.text()
        assert set(icons) == {'acpi'} and prefs.ai_visibility() == 'manual'
    finally:
        window.quit()


def test_active_tray_follows_clients_without_rescans_replaying_alarms_or_losing_manual_choices(
        private, qapp, monkeypatch):
    monkeypatch.setattr('folego.ui.tray._default_tray', Item)
    prefs.set_tray_mode('memory', 'alarm')
    window = make_window()
    window.options.jobs = Jobs()
    window.tray._available = lambda: True
    monkeypatch.setattr(window.ai_monitor.poller, 'request', lambda: pytest.fail('extra collection'))
    monkeypatch.setattr(window.ai_monitor.alerts, '_enqueue', lambda *a, **k: pytest.fail('unexpected audio'))
    now = time.time() - 1
    try:
        assert window.tray.install()
        icons = window.tray.indicators.items
        memory = icons['memory']
        assert set(icons) == {'memory'}
        first = meter(now, 70)
        alt = dict(meter(now, 35, 'alt'), client_seen_at=now)
        window.ai_monitor.set_items([first, alt])
        assert set(icons) == {'memory', 'ai_codex', 'reset_codex'}
        assert 'alt' in icons['ai_codex'].tooltips[-1]
        assert 'alt' in icons['reset_codex'].tooltips[-1]
        assert private.allKeys() == ['tray/memory']
        icon = icons['ai_codex']
        changes = icon.icon_changes
        window._freshness_tick()
        assert icon.icon_changes == changes
        icon.activated.handlers[0](QSystemTrayIcon.ActivationReason.Trigger)
        qapp.processEvents()
        strip = window._compact.ai_strip
        assert strip.account_panel.selected == 'alt'
        strip.account_menu.close()
        window.ai_monitor.set_items([first])
        assert icon.deleted and set(icons) == {'memory'}
        window.options.build_desktop_options()
        panel = window.options.indicator_panel
        choice = panel.visibility_choice
        assert choice.currentData() == 'active'
        panel.show_boxes['ai_dot'].click()
        assert choice.currentData() == 'manual' and set(icons) == {'memory', 'ai_dot'}
        window.ai_monitor.set_items([first, alt])
        assert set(icons) == {'memory', 'ai_dot'}
        choice.setCurrentIndex(choice.findData('active'))
        assert panel.show_boxes['ai_dot'].isChecked()
        assert set(icons) == {'memory', 'ai_codex', 'reset_codex'}
        assert 'ai_codex' not in prefs.tray_modes()
        with monkeypatch.context() as frozen:
            frozen.setattr(time, 'time', lambda: now + 121)
            window._freshness_tick()
            assert set(icons) == {'memory'}
        window._freshness_tick()
        assert 'ai_codex' in icons
        window.pause_watching()
        assert set(icons) == {'memory'}
        choice.setCurrentIndex(choice.findData('manual'))
        assert set(icons) == {'memory', 'ai_dot'} and 'pausado' in icons['ai_dot'].tooltips[-1]
        assert icons['memory'] is memory and window.tray.indicators.armed == {'memory'}
    finally:
        window.quit()


def test_independent_ai_icons_deadlines_and_alarm_preferences(private, qapp):
    tab = OptionsTab(jobs=Jobs())
    tab.resize(530, 440)
    tab.show()
    tab.show_indicators()
    qapp.processEvents()
    group = tab.indicator_panel
    try:
        assert tab.sections.currentWidget().horizontalScrollBar().maximum() == 0
        assert 'ai_dot' not in group.alarm_boxes
        for key in ai_tray.KEYS:
            assert not group.show_boxes[key].isChecked()
            group.show_boxes[key].click()
            assert tab.indicator_modes[key] == 'show'
        group.alarm_boxes['ai_codex'].click()
        group.show_boxes['ai_grok'].click()
        assert not group.alarm_boxes['ai_grok'].isEnabled()
        assert prefs.tray_modes()['ai_codex'] == 'alarm'
        assert prefs.tray_modes()['ai_grok'] == 'off'
        assert prefs.tray_modes()['reset_grok'] == 'show'
        tab.show_audit_profile({'enabled': True})
        assert not group.alarm_boxes['ai_codex'].isEnabled()
        with pytest.raises(ValueError):
            prefs.set_tray_mode('ai_dot', 'alarm')
        again = OptionsTab(jobs=Jobs())
        again.build_desktop_options()
        assert again.indicator_panel.alarm_boxes['ai_codex'].isChecked()
        assert again.indicator_panel.show_boxes['reset_grok'].isChecked()
        again.stop()
    finally:
        tab.stop()
        tab.close()


def test_indicator_uses_shared_monitor_opens_same_account_and_invalidates(private, qapp, monkeypatch):
    monkeypatch.setattr('folego.ui.tray._default_tray', Item)
    for key in ('ai_codex', 'reset_codex', 'ai_dot', 'memory'):
        prefs.set_tray_mode(key, 'show')
    window = make_window()
    window.options.jobs = Jobs()
    window.tray._available = lambda: True
    monkeypatch.setattr(window.ai_monitor.poller, 'request', lambda: pytest.fail('new collection'))
    monkeypatch.setattr(window.ai_monitor.alerts, '_enqueue', lambda *a, **k: pytest.fail('no audio'))
    now = time.time() - 1
    try:
        assert window.tray.install()
        first = meter(now, 0)
        first['dot'] = dict(state='open', observed_at=now)
        alt = meter(now, 19, 'alt', until=20)
        window.ai_monitor.set_items([first, alt])
        icons = window.tray.indicators.items
        assert '19% disponíveis' in icons['ai_codex'].tooltips[-1]
        assert 'tela aberta' in icons['ai_dot'].tooltips[-1]
        assert 'alt' in icons['reset_codex'].tooltips[-1]
        changes = icons['ai_codex'].icon_changes
        window.tray.show_snapshot(None)
        window._freshness_tick()
        assert icons['ai_codex'].icon_changes == changes
        icons['ai_codex'].activated.handlers[0](QSystemTrayIcon.ActivationReason.Trigger)
        qapp.processEvents()
        strip = window._compact.ai_strip
        assert isinstance(strip.account_menu, QDialog) and strip.account_menu.isVisible()
        assert not window.isVisible() and not window._compact.isVisible()
        assert strip.account_panel.selected == 'alt'
        assert strip.freshness.isActive()
        strip.account_menu.close()
        qapp.processEvents()
        assert not strip.freshness.isActive()
        monkeypatch.setattr(time, 'time', lambda: now + 121)
        window._freshness_tick()
        assert '19% disponíveis' not in icons['ai_codex'].tooltips[-1]
        assert 'sem confirmação recente' in icons['ai_dot'].tooltips[-1]
        window.pause_watching()
        strip.refresh()
        window.ai_monitor.set_items([meter(now + 121)])
        assert 'pausado' in icons['ai_codex'].tooltips[-1]
        assert not window.ai_monitor.poller._timer.isActive()
    finally:
        window.quit()
    assert not window.tray.indicators.items


def test_scope_detail_displays_percentages_and_removes_expired_bar(private, qapp, monkeypatch):
    now = time.time() - 1
    row = meter(now, .25, until=12)
    row['scoped_windows'] = [ai.quota_window('Revisão', 25, now + 991, now)]
    panel = AccountPanel('codex', [row])
    panel.update_items([row])
    qapp.processEvents()
    def labels():
        return '\n'.join(widget.text() for widget in panel.findChildren(QLabel))
    assert '99,75% usado' in labels() and '0,25% livre' in labels()
    assert 'Revisão' in labels() and '<1 min' in labels()
    monkeypatch.setattr(time, 'time', lambda: now + 13)
    panel.update_items([row])
    assert panel.content.count()
    assert 'Reset passou' in labels()
    cards = [panel.content.itemAt(i).widget() for i in range(panel.content.count())]
    bars = [bar for card in cards if card and (bar := card.findChild(QProgressBar)) is not None]
    assert len(bars) == 1 and bars[0].value() == 2500
    panel.close()


def test_ai_alerts_independent_mute_and_no_replay_or_duplicate(private, monkeypatch):
    alerts = AlertSounds()
    notices, calls = [], []
    alerts.accounts_observed.connect(notices.extend)
    monkeypatch.setattr(alerts.controller, 'request', lambda op, args: calls.append((op, args)))
    prefs.set_enabled(prefs.SOUNDS, True)
    prefs.set_enabled(prefs.RAISE_VOLUME, True)
    now = time.time() - 30
    try:
        alerts.configure_quotas({'ai_codex':'show'})
        alerts.observe('quotas', [meter(now, 60)])
        alerts.observe('quotas', [meter(now + 1, 20)])
        assert [e['kind'] for e in notices] == ['low'] and not calls
        alerts.configure_quotas({'ai_codex':'alarm'})
        alerts.observe('quotas', [meter(now + 1, 20)])
        assert not calls
        alerts.observe('quotas', [meter(now + 2, 0)])
        alerts.observe('quotas', [meter(now + 2, 0)])
        assert calls == [('alert-play', dict(tone='empty', raise_volume=False))]
        alerts.configure_quotas({'ai_codex':'alarm'}, paused=True)
        alerts.observe('quotas', [meter(now + 3, 70)])
        assert len(calls) == 1 and len(notices) == 2
        prefs.set_enabled(prefs.SOUNDS, False)
        alerts.configure_quotas({'ai_codex':'alarm'})
        alerts.observe('quotas', [meter(now + 4, 10)])
        assert len(calls) == 1 and notices[-1]['kind'] == 'low'
    finally:
        alerts.shutdown()


def test_simultaneous_resets_coalesce_and_ticket_alert_can_be_disabled(private, monkeypatch):
    from folego.ui.tray import Tray
    from test_ui_tray import FakeWindow
    alerts = AlertSounds()
    calls, sent = [], []
    monkeypatch.setattr(alerts.controller, 'request', lambda op, args: calls.append(args))
    tray = Tray(FakeWindow(), send_notice=lambda notice: sent.append(notice) or True)
    alerts.accounts_observed.connect(tray.show_account_events)
    prefs.set_enabled(prefs.SOUNDS, True)
    now = time.time() - 8
    try:
        alerts.configure_quotas({'ai_codex': 'alarm', 'ai_tickets': 'off'})
        alerts.observe('quotas', [meter(now, 0, str(n)) for n in range(5)])
        rows = [meter(now + 1, 70, str(n)) for n in range(5)]
        alerts.observe('quotas', rows)
        assert len(calls) == len(sent) == 1 and calls[0]['tone'] == 'restored'
        assert '5 avisos' in sent[0].title and 'Codex (5)' in sent[0].body
        rows[0]['reset_credits'] = dict(available=1, observed_at=now + 2, expires_at=now + 200)
        alerts.observe('quotas', rows)
        assert len(calls) == len(sent) == 1
    finally:
        alerts.shutdown()


def test_leaving_auditor_while_paused_only_resumes_background_until_user_resumes(private, monkeypatch):
    from folego import audit_profile

    profile = dict(audit_profile.status(), enabled=True)
    monkeypatch.setattr(audit_profile, 'status', lambda: dict(profile))
    window = make_window()
    window._started = True
    monitor = window.ai_monitor
    calls = []
    monkeypatch.setattr(window._screen_controller, 'request', lambda *a: None)
    monkeypatch.setattr(monitor.alerts, 'start', lambda: None)
    for name, poller in (('deliveries', monitor.delivery_poller), ('state', monitor.state_poller),
                         ('quotas', monitor.poller)):
        monkeypatch.setattr(poller, 'request', lambda k=name: calls.append(k))
    try:
        window.pause_watching()
        profile['enabled'] = False
        window._refresh_profile()
        assert calls == ['deliveries', 'state']
        assert monitor.quotas_paused and not monitor.poller._timer.isActive()
        window.resume_watching()
        assert calls == ['deliveries', 'state', 'quotas']
        assert not monitor.quotas_paused and monitor.poller._timer.isActive()
    finally:
        window.quit()
