"""M3 window: five tabs, one signal, and a deep link that actually lands.

The window is the only place that owns the polling and the jobs; the tabs receive
data. These tests drive it offscreen with fake job layers — the real child path
is covered in test_ui_tune_jobs.py.
"""
from types import SimpleNamespace
import os

import pytest

from folego.core.exclusions import ExclusionError
from folego.core.sessions import ACTIVE, Session, SessionError
from folego.core.snapshot import AppRSS, BatteryInfo, MemInfo, Pressure, Snapshot, SourceQuality
from folego.orchestration.config import ConfigError
from folego.ui.compact import COMPACT_WIDTH, CompactWindow
from folego.ui.main_window import MainWindow
from fixtures_automation import StaticConfig, StaticGrants, stores
from fixtures_proc import proc_info

pytest.importorskip("PySide6")

GIB = 1024 ** 3


def wait_history(qapp, win):
    import time
    deadline = time.monotonic() + 3
    while win._history_text == "aguardando leitura do histórico" and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(.005)
    assert win._history_text != "aguardando leitura do histórico"


def test_health_expires_without_another_snapshot_or_journal_read(window, monkeypatch):
    import time
    view = window
    sampled_at = time.monotonic()
    view.apply_snapshot(snap(mono=sampled_at))
    assert view._last_signal.level == "green"
    def forbidden():
        raise AssertionError("freshness timer must not read history")
    monkeypatch.setattr(view, "_last_operation_text", forbidden)
    view._refresh_freshness(now_mono=sampled_at + 16.0)
    assert view._last_signal.level == "unknown"
    assert "antiga" in view.windowTitle()
    assert "não comprovada" in view.dashboard.resources.text()
    assert view.dashboard.rows == []


def test_paused_widget_hides_stale_battery_without_new_sample(window):
    import time
    sampled_at = time.monotonic()
    window.show_compact()
    window.apply_snapshot(snap(mono=sampled_at,
                               battery=BatteryInfo(25, 'Discharging', 3600),
                               sources=(SourceQuality('battery', 'ok'),)))
    assert window._compact.battery_label.isVisible()
    window.pause_watching()
    window._refresh_freshness(now_mono=sampled_at + 16)
    assert not window._compact.battery_label.isVisible()
    window.quit()


def test_collection_failure_and_monitoring_pause_remove_old_green_health(window):
    view = window
    view.apply_snapshot(snap())
    view.show_error("permission denied")
    assert view._last_signal.level == "unknown"
    assert "permission denied" in view.windowTitle()
    assert "Coleta indisponível" in view.dashboard.headline.text()
    view.apply_snapshot(snap())
    assert view._last_signal.level == "green"
    view.pause_watching()
    assert view._last_signal.level == "unknown"
    assert "monitoramento pausado" in view.windowTitle()
    assert "Monitoramento pausado" in view.dashboard.headline.text()
    view.apply_snapshot(snap())  # a sample already queued before pause
    assert view._last_signal.level == "unknown"


def test_pause_before_first_sample_is_named_in_central_and_compact(window, qapp):
    window.show_compact()
    window.pause_watching()
    assert "monitoramento pausado" in window.windowTitle()
    assert "monitoramento pausado" in window._compact.signal_label.text()
    assert window._last_snapshot is None
    window.quit()


def snap(**over):
    base = dict(ts=0.0, mem=MemInfo(14_374_304, 5_000_000), swap_used_kb=0,
                swap_total_kb=7_208_724, pressure_memory=Pressure(0, 0, 0, 0),
                pressure_io=None, pressure_cpu=None, load=None,
                apps=(AppRSS("edge", 3 * GIB, 21),), self_rss_kb=90_000)
    base.update(over)
    return Snapshot(**base)


class FakeJobs:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def run(self, acao, tuning_id, *, confirm=False, done):
        self.calls.append((acao, tuning_id, confirm))
        done(self.answers(acao, tuning_id))

    def shutdown(self):
        """Part of the job-layer surface the window closes children through."""
        self.calls.append(("shutdown", "*", False))


def detect_answer(acao, tuning_id):
    return {"acao": "detect", "ok": True, "exit": 0, "exists": True, "present": True,
            "current": True, "desired": False, "change_needed": True, "error": None,
            "file": f"/home/u/{tuning_id}", "key": "a.b", "label": tuning_id,
            "why": "motivo"}


def plan_answer(acao, tuning_id):
    return {"acao": "plan", "ok": True, "exit": 0, "digest": "d", "total_bytes": 2 * GIB,
            "scanned_bytes": 2 * GIB, "volumes": [],
            "items": [{"target_id": "thumbnails", "label": "Miniaturas",
                       "path": "/home/u/.cache/thumbnails", "bytes": 2 * GIB,
                       "files": 10, "age_days": 1.0, "reclaimable": True,
                       "reason": "ok", "errors": [], "truncated": False}]}


def tmpfs_answer(acao, tuning_id):
    return {"acao": acao, "ok": True, "exit": 0, "generated_at": "x", "volumes": [],
            "policy": {}, "reclaimable": [], "protected": [], "total_bytes": 0,
            "scanned_entries": 0, "scanned_bytes": 0, "digest": "d" * 64, "errors": [],
            "records": [], "budget": {"retained_bytes": 0, "retained_count": 0,
                                      "oldest_days": 0.0, "slack_bytes": 0,
                                      "freed_bytes": 0, "by_volume": {},
                                      "max_bytes": 0, "days": 14.0}}


@pytest.fixture
def window(qapp):
    config_store, grant_store = stores()
    win = MainWindow(collector_factory=lambda: snap,
                     jobs=FakeJobs(detect_answer), disk_jobs=FakeJobs(plan_answer),
                     tmpfs_jobs=FakeJobs(tmpfs_answer),
                     config_store=config_store, grant_store=grant_store)
    return win


def test_the_window_offers_resource_tabs_and_accessibility_in_order(window):
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())] == \
        ["Central", "Ajustes", "Desempenho", "Órfãos", "Disco", "Temporários", "Acessibilidade",
         "Auditoria", "Prompts", "Opções"]
    assert window.tabs.widget(0) is window.dashboard
    assert window.tabs.widget(2) is window.performance
    assert window.tabs.widget(5) is window.tmpfs


def test_memory_primary_action_opens_a_real_investigation_tab(window):
    window.apply_snapshot(snap(pressure_memory=Pressure(14, 14, 14, 0), apps=()))
    assert window.dashboard.primary_button.isEnabled()
    assert "Dar fôlego" in window.dashboard.primary_button.text()
    window.dashboard.primary_button.click()
    assert window.tabs.currentWidget() is window.performance


def test_thermal_action_stays_visible_at_800_by_600_and_opens_performance(window, qapp):
    import time
    from dataclasses import replace

    from PySide6.QtCore import QPoint

    window.resize(800, 600)
    window.show()
    sample = replace(snap(apps=()), mono=time.monotonic(), temperature_c=101,
                     temperature_sensor="acpitz", thermal_passive_c=100,
                     thermal_critical_c=105)
    window.apply_snapshot(sample)
    qapp.processEvents()
    tab = window.dashboard
    button = tab.primary_button
    assert "ACPI 101 °C atingiu o limite passivo 100 °C" in tab.hero_alert.text()
    assert button.text() == "Ver processos ativos"
    assert button.toolTip() == tab.hero_alert.text() == tab.rows[0].suggestion.text
    assert tab.hero_alert.isVisible() and button.isVisible()
    assert tab.hero_alert.mapTo(window, QPoint()).y() < button.mapTo(window, QPoint()).y()
    assert window.rect().contains(button.mapTo(window, button.rect().bottomRight()))
    button.click()
    assert window.tabs.currentWidget() is window.performance
    window._refresh_freshness(now_mono=sample.mono + 30)
    assert "Leitura antiga" in tab.headline.text()
    assert not button.isEnabled() and tab.rows == [] and tab.gauge.value is None


def test_dragging_the_memory_action_does_not_start_a_flow(window, qapp):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    window.apply_snapshot(snap(pressure_memory=Pressure(14, 14, 14, 0), apps=()))
    window.show()
    qapp.processEvents()
    button = window.dashboard.primary_button
    QTest.mousePress(button, Qt.MouseButton.LeftButton, pos=button.rect().center())
    QTest.mouseMove(button, pos=QPoint(-20, -20))
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton, pos=QPoint(-20, -20))
    assert window.tabs.currentWidget() is window.dashboard


def test_the_window_reads_automation_state_but_offers_no_grant_control(qapp):
    config = StaticConfig(mode="assistido", preset="foco", paused=True)
    grants = StaticGrants([SimpleNamespace(action="tmpfs.release")])
    win = make_window(config_store=config, grant_store=grants)

    text = win.dashboard.automation_status.text()
    assert "modo assistido" in text and "preset foco" in text
    assert "pausada" in text and "1 grant(s) ativo(s)" in text
    assert "execução real desligada" in text
    assert not hasattr(win, "grant_button"), "grant não se cria na janela"


class _CompactStore:
    def value(self, key, default=None):
        return default

    def setValue(self, key, value):
        pass

    def sync(self):
        pass


def test_the_compact_control_receives_the_same_read_only_automation_state(qapp):
    config = StaticConfig(mode="assistido", preset="foco", paused=True)
    grants = StaticGrants([SimpleNamespace(action="tmpfs.release")])
    win = make_window(
        config_store=config, grant_store=grants,
        compact_factory=lambda view, caps: CompactWindow(
            view, caps=caps, store=_CompactStore()))

    win.show_compact()
    text = win._compact.mode_label.text()

    assert "automação assistido" in text and "preset foco" in text
    assert "execução real desligada" in text
    assert win._compact.pause_button.toolTip() == "Pausar monitoramento", (
        "pausa da automação não é a pausa da coleta")
    win._compact.force_close()


def test_an_illegible_automation_record_is_named_and_fails_closed(qapp):
    class BadConfig:
        def read(self):
            raise ConfigError("registro de automação ilegível: versão 99")

    win = make_window(config_store=BadConfig(), grant_store=StaticGrants())

    text = win.dashboard.automation_status.text()
    assert "ilegível" in text and "fail-closed" in text
    assert "execução desligada" in text


def test_the_watched_volumes_land_on_the_tmpfs_tab(window):
    from folego.core.tmpfs import TmpfsVolume
    window.apply_snapshot(snap(tmpfs=(TmpfsVolume("/tmp", "tmpfs", 8 * GIB, 7 * GIB,
                                                  GIB),)))
    assert window.tmpfs.volume_rows[0]["path"] == "/tmp"


def test_the_window_never_scans_tmpfs_by_itself(window):
    """Abrir a janela não pode virar varredura: o plano é ato de quem está olhando."""
    window.apply_snapshot(snap())
    assert window._tmpfs_jobs.calls == []
    window.tmpfs.refresh()
    assert [c[0] for c in window._tmpfs_jobs.calls] == ["plan", "ledger", "diagnose", "runtime-size"]
    assert all(c[2] is False for c in window._tmpfs_jobs.calls), "atualizar nunca leva --confirmar"


def test_a_snapshot_lands_on_the_title_the_dashboard_and_the_orphans(window):
    window.apply_snapshot(snap())
    assert window.windowTitle().startswith("Fôlego 🟢 ·")
    assert [row.target for row in window.dashboard.rows] == ["ajustes"]


def test_a_suggestion_jump_selects_that_tab(window):
    window.apply_snapshot(snap())
    window.dashboard.rows[0].jump_button.click()
    assert window.tabs.currentWidget() is window.tunings


def test_jump_to_an_unknown_tab_leaves_the_view_alone(window):
    window.tabs.setCurrentWidget(window.orphans)
    window.jump_to("nada_disso")
    assert window.tabs.currentWidget() is window.orphans


def test_a_failing_poll_is_visible_and_clears_when_the_next_one_works(window):
    window.show_error("No space left on device")
    assert "No space left" in window.dashboard.status.text()
    window.apply_snapshot(snap())
    assert "No space left" not in window.dashboard.status.text()


def test_the_disk_measurement_feeds_the_dashboard_rule(window):
    window.apply_snapshot(snap())
    assert "thumbnails" not in [row.suggestion.id for row in window.dashboard.rows]

    window.disk.refresh()
    window.apply_snapshot(snap())
    assert "thumbnails" in [row.suggestion.id for row in window.dashboard.rows]


class FakePoller:
    def __init__(self):
        self.stopped = False
        self.pauses = 0
        self.resumes = 0

    def start(self):
        pass

    def pause(self):
        self.pauses += 1

    def resume(self):
        self.resumes += 1

    def stop(self):
        self.stopped = True


def test_a_live_tray_makes_closing_the_window_a_hide(window, qapp):
    """The menu promises "Abrir Fôlego": closing must keep the signal alive."""
    poller = FakePoller()
    window._poller = poller
    window.tray.tray = object()
    window.show()
    window.close()
    assert window.isHidden()
    assert poller.stopped is False


def test_pause_is_not_hide_and_not_quit(window, qapp):
    poller = FakePoller()
    window._poller = poller
    window.show()

    assert window.toggle_pause() is True
    assert window.paused and window.isVisible()
    assert poller.pauses == 1
    assert not poller.stopped

    assert window.toggle_pause() is False
    assert poller.resumes == 1 and not poller.stopped
    assert window.isVisible()

    window.tray.tray = object()
    assert window.hide_window() is True
    assert window.isHidden() and not poller.stopped


def test_sair_do_deckwellness_really_stops(window, qapp):
    poller = FakePoller()
    window._poller = poller
    window.tray.tray = object()
    window.show()
    window.quit()
    assert poller.stopped is True


def test_closing_the_window_takes_every_child_layer_down(window):
    """A child stuck in D-state must not outlive the window that spawned it."""
    window.close()
    assert window._jobs.calls == [("shutdown", "*", False)]
    assert window._disk_jobs.calls == [("shutdown", "*", False)]
    assert window._tmpfs_jobs.calls == [("shutdown", "*", False)]


def test_no_tray_close_keeps_visible_compact_and_workers_alive(window, qapp):
    poller = FakePoller()
    window._poller = poller
    window.show()
    window.show_compact()
    window.close()
    assert not window.isVisible() and window._compact.isVisible()
    assert not poller.stopped and window._jobs.calls == []
    window._compact.hide_action.trigger()
    assert window.isVisible() and not window._compact.isVisible()
    assert not poller.stopped
    assert not window.hide_window(), "hidden compact is not a route back"
    window.quit()
    assert poller.stopped


def test_position_menu_returns_to_widget_without_tray_or_losing_current_tab(window,qapp):
    from PySide6.QtCore import Qt
    poller=FakePoller();window._poller=poller
    window.tabs.setCurrentWidget(window.options)
    window.show();qapp.processEvents()
    assert window.windowFlags() & Qt.WindowType.FramelessWindowHint
    assert not hasattr(window, 'back_button')
    assert window.brand.text() == 'FÔLEGO'
    next(a for a in window.widget_position_menu.actions()
         if a.text() == 'Widget compacto').trigger();qapp.processEvents()
    assert not window.isVisible() and window._compact.isVisible() and not poller.stopped
    window._compact.open_button.click();qapp.processEvents()
    assert window.isVisible() and not window._compact.isVisible()
    assert window.tabs.currentWidget() is window.options
    next(a for a in window.widget_position_menu.actions()
         if a.text() == 'Widget compacto').trigger();qapp.processEvents()
    assert window._compact.isVisible() and not window.isVisible() and not poller.stopped
    assert [a.text() for a in window.control_menu.actions()]==[
        'Visualizações', 'Barra de tarefas', 'Bandeja do sistema', 'Tema de cores', 'Pausar monitoramento',
        '', 'Sair do Fôlego']
    window.control_menu.actions()[-1].trigger()
    assert poller.stopped


def test_dashboard_widget_button_restores_floating_mode(window, qapp, monkeypatch):
    from PySide6.QtCore import QRect
    from PySide6.QtTest import QSignalSpy
    from folego.ui.desktop_caps import detect
    monkeypatch.setattr(window, '_offer_kwin_rule', lambda: None)
    window._compact_factory = lambda owner, _: CompactWindow(
        owner, caps=detect(session_type='x11', platform='xcb', tray=True))
    window.show()
    window.show_compact()
    compact = window._compact
    compact._screen_area = lambda: QRect(0, 0, 948, 593)
    compact.set_dock_mode('top')
    assert compact.dock_animation.duration() == 260
    if compact.dock_animation.state() != compact.dock_animation.State.Stopped:
        assert QSignalSpy(compact.dock_animation.finished).wait(1000)
    compact.open_button.click()
    window.dashboard.widget_button.click()
    qapp.processEvents()  # start the queued request before observing its animation
    assert compact.dock_animation.duration() == 260
    if compact.dock_animation.state() != compact.dock_animation.State.Stopped:
        assert QSignalSpy(compact.dock_animation.finished).wait(1000)
    assert compact.isVisible() and compact._dock_mode == 'compact'
    assert compact.width() == COMPACT_WIDTH
    window.quit()


def test_central_opens_mini_and_mini_returns_to_same_central(window, qapp):
    from PySide6.QtTest import QTest
    from folego.ui.desktop_caps import detect
    window._compact_factory = lambda owner, _: CompactWindow(
        owner, caps=detect(session_type='x11', platform='xcb', tray=True))
    window.tabs.setCurrentWidget(window.options)
    window.show()
    assert window.dashboard.mini_button.isVisibleTo(window.dashboard)
    window.dashboard.mini_button.click()
    QTest.qWait(350)
    widget = window._compact
    assert widget.isVisible() and widget._dock_mode == 'mini'
    assert not window.isVisible()
    widget.open_button.click()
    qapp.processEvents()
    assert window.isVisible() and not widget.isVisible()
    assert window.tabs.currentWidget() is window.options
    window.quit()


@pytest.fixture
def view_settings(tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings
    from folego.ui import desktop_preferences

    class PrivateSettings(QSettings):
        def __init__(self, *_):
            super().__init__(str(tmp_path / 'views.ini'), QSettings.Format.IniFormat)

    monkeypatch.setattr(desktop_preferences, 'QSettings', PrivateSettings)
    return PrivateSettings()


@pytest.mark.parametrize('mode', ('central', 'tray', 'taskbar', 'mini', 'compact', 'left', 'right', 'top'))
def test_launch_uses_the_view_saved_in_options(view_settings, window, qapp, mode):
    from PySide6.QtTest import QTest
    from folego.ui import desktop_preferences
    from folego.ui.desktop_caps import detect

    window._compact_factory = lambda owner, _: CompactWindow(
        owner, caps=detect(session_type='x11', platform='xcb', tray=True))
    assert desktop_preferences.startup_view() == 'tray'
    choice = window.options.startup_view_choice
    assert choice.currentData() == 'tray'
    assert choice.currentText() == 'Bandeja do sistema'
    assert not view_settings.contains(desktop_preferences.STARTUP_VIEW)
    if mode == 'tray':
        choice.setCurrentIndex(choice.findData('mini'))
    choice.setCurrentIndex(choice.findData(mode))
    assert desktop_preferences.startup_view() == mode
    assert view_settings.value(desktop_preferences.STARTUP_VIEW) == mode
    assert 'Preferência salva' in window.options.startup_view_status.text()
    assert not window.isVisible() and window._compact is None
    window.show_startup_view()
    QTest.qWait(350)
    if mode == 'taskbar':
        assert window.isVisible() and window.isMinimized() and window._compact is None
        assert 'aguardando' in window.windowTitle()
        window.raise_to_user()
        assert window.isVisible() and not window.isMinimized()
    elif mode in ('central', 'tray'):  # no system tray in this fixture
        assert window.isVisible() and window._compact is None
    else:
        assert not window.isVisible() and window._compact.isVisible()
        assert window._compact._dock_mode == mode
    window.quit()


def test_default_tray_and_dashboard_round_trip(view_settings, window, qapp):
    from test_ui_tray import FakeTray
    from folego.ui.desktop_preferences import STARTUP_VIEW

    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    window.show_startup_view()
    icon = window.tray.tray
    assert icon and icon.isVisible() and not window.isVisible() and window._compact is None
    window.tray.activated()
    qapp.processEvents()
    button = window.dashboard.tray_button
    assert button.isVisible() and button.text() == 'Bandeja do sistema'
    assert button.y() > window.dashboard.taskbar_button.y()
    assert not view_settings.contains(STARTUP_VIEW)
    view_settings.setValue(STARTUP_VIEW, 'mini')
    button.click()
    assert not window.isVisible() and window._compact is None
    assert window.tray.tray is icon and icon.shows == 1
    assert view_settings.value(STARTUP_VIEW) == 'mini'
    window.tray.activated()
    assert window.isVisible()
    window.quit()


def test_tray_button_keeps_central_reachable_without_a_tray(view_settings, window, qapp):
    window.tray._available = lambda: False
    window.show_startup_view()
    assert window.isVisible() and not window.isMinimized()
    window.dashboard.tray_button.click()
    assert window.isVisible() and window.tray.tray is None
    window.quit()


def test_unknown_startup_choice_stays_visible_and_unchanged(view_settings):
    from folego.ui.desktop_preferences import STARTUP_VIEW, startup_view

    view_settings.setValue(STARTUP_VIEW, 'future-view')
    assert startup_view() == 'central'
    assert view_settings.value(STARTUP_VIEW) == 'future-view'


def test_unreadable_startup_settings_keep_central_visible(view_settings, monkeypatch):
    from PySide6.QtCore import QSettings
    from folego.ui.desktop_preferences import STARTUP_VIEW, startup_view

    monkeypatch.setattr(type(view_settings), 'status', lambda self: QSettings.Status.AccessError)
    assert startup_view() == 'central'
    assert not view_settings.contains(STARTUP_VIEW)


def test_tray_only_from_mini_startup_and_taskbar(window, qapp, monkeypatch):
    from test_ui_tray import FakeTray

    monkeypatch.setattr('folego.ui.main_window.startup_view', lambda: 'tray')
    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    window.show_startup_view()
    assert window.tray.tray and not window.isVisible() and window._compact is None
    window.tray.activated()
    assert window.isVisible()
    window.show_widget_view('mini')
    menu = window._compact.control_menu
    next(a for a in menu.actions() if a.text() == 'Bandeja do sistema').trigger()
    assert not window.isVisible() and not window._compact.isVisible()
    window.show_taskbar()
    window.show_tray_only()
    assert not window.isVisible()
    window.tray.activated()
    assert window.isVisible() and not window.isMinimized()
    window.tray._available = lambda: False
    window.show_tray_only()
    assert window.isVisible()
    window.quit()


def test_taskbar_round_trip_defers_hidden_views_and_only_renders_the_latest_sample(
        window, qapp, monkeypatch):
    import time
    from dataclasses import replace
    from test_ui_tray import FakeTray

    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    assert window.tray.install()
    window.show()
    window.show_compact()
    window.dashboard.taskbar_button.click()
    qapp.processEvents()
    assert window.isVisible() and window.isMinimized() and not window._compact.isVisible()
    shown = []
    for widget in (window.dashboard, window._compact):
        original = widget.show_snapshot
        def render(sample, *args, target=widget, method=original, **kwargs):
            shown.append((target, sample))
            return method(sample, *args, **kwargs)
        monkeypatch.setattr(widget, 'show_snapshot', render)
    now = time.monotonic()
    sample = snap(mono=now, cpu_busy_frac=.29, temperature_c=72, temperature_sensor='acpitz',
                  sources=tuple(SourceQuality(name, 'ok') for name in
                                ('meminfo', 'processes', 'swaps', 'temperature', 'cpu', 'self_rss')))
    window.apply_snapshot(sample)
    newer = replace(sample, cpu_busy_frac=.48)
    window.apply_snapshot(newer)
    assert not shown
    assert all(t in window.windowTitle() for t in ('CPU 48%', 'RAM 65%', 'ACPI 72 °C'))
    assert window.windowIcon().cacheKey() == window.tray.tray.icon.cacheKey()
    window.tray.activated()
    qapp.processEvents()
    assert not window.isMinimized() and window.isVisible()
    assert shown == [(window.dashboard, newer)]
    assert window.dashboard.cards['cpu'].value.text() == '48%'
    window.show_taskbar()
    window._refresh_freshness(now_mono=now + 16)
    assert 'antiga' in window.windowTitle() and '%' not in window.tray.tray.tooltips[-1]
    window.showNormal()
    qapp.processEvents()
    assert window.dashboard.gauge.value is None
    assert window.dashboard.cards['cpu'].value.text() == '—'
    window.quit()


def test_view_menus_reuse_the_same_routes_and_preserve_auditor_checks(window, qapp, monkeypatch):
    from folego.ui.desktop_preferences import WIDGET_VIEWS
    from folego import audit_profile
    window.show()
    window.show_compact()
    view = window._compact
    tray_menu = window.tray._menu()
    by_text = {a.text(): a for a in tray_menu.actions()}
    menus = (window.widget_position_menu, by_text['Visualizações'].menu(), view.layout_menu)
    assert all([a.text() for a in m.actions()] == [label for _, label in WIDGET_VIEWS]
               for m in menus)
    next(a for a in view.control_menu.actions() if a.text() == 'Barra de tarefas').trigger()
    qapp.processEvents()
    assert window.isMinimized() and not view.isVisible()
    quick = {a.text(): a for a in by_text['Ir para'].menu().actions()}
    quick['Desempenho'].trigger()
    assert window.tabs.currentWidget() is window.performance and not window.isMinimized()
    monkeypatch.setattr(audit_profile, 'status', lambda: {**window._profile, 'enabled': True})
    window._refresh_profile()
    window.show_taskbar()
    quick['Desempenho'].trigger()
    assert window.isVisible() and not window.isMinimized()
    assert window.tabs.currentWidget() is window.audit
    assert 'Modo Auditor' in window.restriction_notice.text()
    assert not window._jobs.calls and not window._tmpfs_jobs.calls
    window.quit()


def test_pause_and_failure_do_not_restore_old_numbers_in_the_panel(window, qapp):
    from test_ui_tray import FakeTray
    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    window.tray.install()
    window.show_taskbar()
    window.pause_watching()
    assert 'pausado' in window.tray.tray.tooltips[-1]
    assert window.pause_action.text() == 'Retomar monitoramento'
    window.apply_snapshot(snap(cpu_busy_frac=.72))
    assert window._last_snapshot is None
    window.pause_action.trigger()
    assert 'aguardando' in window.windowTitle()
    window.apply_snapshot(snap(cpu_busy_frac=.66))
    window.show_error('falha de teste')
    window.raise_to_user()
    window.show_compact()
    qapp.processEvents()
    assert 'falha de teste' in window.tray.tray.tooltips[-1]
    assert '66%' not in window.tray.tray.tooltips[-1] + window._compact.toolTip()
    assert window._compact.gauge.value is None and window.dashboard.gauge.value is None
    window.quit()


def test_partial_sources_never_supply_numbers_or_recommendations_across_views(window, qapp):
    import time
    from dataclasses import replace
    from test_ui_tray import FakeTray

    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    window.tray.install()
    window.show()
    window.show_compact()
    compact = window._compact
    sample = snap(mono=time.monotonic(), cpu_busy_frac=.89, temperature_sensor='acpitz',
                  temperature_c=104, thermal_passive_c=100, self_rss_kb=512 * 1024,
                  mem=MemInfo(16 * 1024**2, 1024**2), battery=BatteryInfo(4, 'Discharging'),
                  pressure_memory=Pressure(17, 17, 17, 0),
                  sources=(SourceQuality('swaps', 'ok'), SourceQuality('tmpfs', 'ok'),
                           *(SourceQuality(name, 'partial') for name in
                             ('meminfo', 'temperature', 'cpu', 'pressure_memory',
                              'battery', 'self_rss', 'processes'))))
    window.apply_snapshot(sample)
    dashboard = window.dashboard
    assert window._last_signal.level == 'unknown'
    assert all(label.text() == '—' for label in dashboard.summary_values.values())
    assert not dashboard.rows and not dashboard.primary_button.isEnabled()
    assert compact.gauge.value is dashboard.gauge.value is None
    assert compact.mini_memory.text() == compact.mini_cpu.text() == '—'
    assert compact.mini_temperature.text() == '— °C' and not compact.battery_label.isVisible()
    for text in (window.windowTitle(), window._last_signal.panel_title, dashboard.diagnostic_text(),
                 window.tray.tray.tooltips[-1], compact.detail_label.text(), compact.toolTip()):
        assert not any(term in text for term in ('89%', '94%', '104 °C', '512 MB',
                                                'psi/memória', 'Bat 4%', 'edge ')), text
    # A failure in RAM must not bury an independent, verified heat warning.
    sources = tuple(replace(s, status='ok') if s.name == 'temperature' else s for s in sample.sources)
    window.apply_snapshot(replace(sample, sources=sources))
    assert window._last_signal.level == 'red'
    assert [row.suggestion.id for row in dashboard.rows] == ['thermal']
    assert '104 °C' in dashboard.hero_alert.text() and '104 °C' in window.tray.tray.tooltips[-1]
    assert compact.mini_temperature.text() == '104 °C'
    window.quit()


def test_hidden_central_tracks_volume_trend_but_skips_table_work_until_restore(window, qapp, monkeypatch):
    import time
    from folego.core.tmpfs import TmpfsVolume
    from folego.ui import tmpfs_tab

    window.show_taskbar()
    calls = []
    original = tmpfs_tab._fill
    def fill(table, *args, **kw):
        if table is window.tmpfs.volume_table:
            calls.append(table)
        return original(table, *args, **kw)
    monkeypatch.setattr(tmpfs_tab, '_fill', fill)
    for used in (10, 17, 28):
        window.apply_snapshot(snap(mono=time.monotonic(), ts=used,
                                   tmpfs=(TmpfsVolume('/tmp', 'tmpfs', 100, used, 100 - used),)))
    assert not calls
    window.raise_to_user()
    qapp.processEvents()
    assert len(calls) == 1 and window.tmpfs.volume_rows[0]['pct'] == 28
    assert window.tmpfs._samples['/tmp'] == [(10, 10), (17, 17), (28, 28)]
    window.pause_watching()
    assert not window.tmpfs.volume_rows and 'pausado' in window.tmpfs.pressure.text()
    window.quit()


def test_tray_action_opens_widget_without_treating_checked_as_mode(window, qapp):
    window.show()
    menu = window.tray._menu()
    views = next(action.menu() for action in menu.actions() if action.text() == 'Visualizações')
    next(action for action in views.actions() if action.text() == 'Widget compacto').trigger()
    qapp.processEvents()
    assert window._compact is not None and window._compact.isVisible()
    assert window._compact._dock_mode == 'compact'
    window.quit()


def test_the_window_never_detects_tunings_by_itself(window):
    window.apply_snapshot(snap())
    assert window.tunings.rows[0].state_label.text() == "consultando…"
    window.tunings.refresh()
    assert [c[0] for c in window._jobs.calls] == ["detect", "detect"]


class _Sessions:
    def __init__(self, *items):
        self.items = items

    def snapshot(self):
        return self.items


class _NoExclusions:
    def list(self):
        return ()


class _EmptyJournal:
    def load(self):
        return [], []


def make_window(**kw):
    kw.setdefault("journal", _EmptyJournal())
    kw.setdefault("config_store", stores()[0])
    kw.setdefault("grant_store", stores()[1])
    return MainWindow(collector_factory=lambda: snap(),
                      jobs=FakeJobs(detect_answer),
                      disk_jobs=FakeJobs(plan_answer),
                      tmpfs_jobs=FakeJobs(tmpfs_answer), **kw)


def test_deferred_inventory_does_not_trigger_a_retry_or_session_read(window, monkeypatch):
    import time
    def forbidden():
        pytest.fail("inventário adiado não pode disparar outra consulta")
    monkeypatch.setattr(window, "_poller", SimpleNamespace(request=forbidden, stop=lambda: None))
    monkeypatch.setattr(window, "_read_protection", forbidden)
    sample = snap(mono=time.monotonic(), sources=(SourceQuality("processes", "missing"),))
    window._collected((sample, None))
    assert window._last_snapshot.mono == sample.mono and not window._process_reading_valid


@pytest.mark.parametrize("interruption", ("pause", "expired", "error", "partial", "audit"))
def test_process_controls_lose_authority_when_the_reading_lapses(qapp, monkeypatch, interruption):
    import time
    from dataclasses import replace
    from folego import audit_profile
    from folego.core.orphans import OrphanTracker

    jobs = FakeJobs(lambda *_: pytest.fail("nenhum sinal deve ser solicitado"))
    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions(), process_jobs=jobs,
                      tracker=OrphanTracker(min_idle_s=5, self_pid=10))
    proc = proc_info(500, comm="worker", ppid=1, pgid=900, session=901, starttime=777, uid=os.getuid())
    browser = proc_info(501, comm="chrome", cmdline=("/usr/bin/google-chrome",), uid=os.getuid())
    now = time.monotonic()
    sample = snap(ts=1_000, mono=now, boot_id="fixture", procs=(proc, browser),
                  sources=(SourceQuality("processes", "ok"),))
    win.apply_snapshot(replace(sample, ts=990, mono=now-10))
    win.apply_snapshot(sample)
    panel = win.orphans
    assert panel.rows() and panel.group_options()
    panel.select(0)
    assert panel.term_button.isEnabled() and panel.group_button.isEnabled()
    target = panel.current_group()
    if interruption == "pause":
        win.pause_watching()
        win.resume_watching()
    elif interruption == "expired":
        win._refresh_freshness(now_mono=now+20)
    elif interruption == "error":
        win.show_error("erro de leitura")
    elif interruption == "partial":
        win.apply_snapshot(replace(sample, sources=(SourceQuality("processes", "partial"),)))
    else:
        profile = win._profile
        monkeypatch.setattr(audit_profile, 'status', lambda: {**profile, 'enabled': True})
        win._refresh_profile()
        monkeypatch.setattr(audit_profile, 'status', lambda: profile)
        win._refresh_profile()
    assert not panel.rows() and not panel.group_options()
    assert not any(b.isEnabled() for b in (panel.term_button, panel.group_button, panel.force_button))
    assert win._group(target, confirm=True).result()['outcome'] == 'recusa'
    assert not jobs.calls
    win.apply_snapshot(replace(sample, ts=1_001, mono=now+1))
    assert not panel.rows() and panel.group_options()
    win.quit()


def test_a_keep_active_session_hides_an_otherwise_proven_orphan(qapp):
    proc = proc_info(500, comm="builder", ppid=1, pgid=900, session=901,
                     starttime=777)
    session = Session(
        session_id="00000000-0000-0000-0000-000000000001", pid=500,
        starttime=777, boot_id="b", uid=proc.uid, created_at=1.0,
        heartbeat_at=1.0, state=ACTIVE, keep_active=True)
    win = make_window(sessions=_Sessions(session),
                      exclusions=_NoExclusions())

    win.apply_snapshot(snap(ts=1_000.0, procs=(proc,)))
    win.apply_snapshot(snap(ts=2_000.0, procs=(proc,)))

    assert win.orphans.rows() == [], (
        "a session that says keep-active is not a leftover, even when idle")
    protections = win.orphans.protections_text()
    assert "sessões: active 1" in protections and "keep-active" in protections


def test_an_unreadable_session_registry_hides_every_candidate(qapp):
    class Broken:
        def snapshot(self):
            raise SessionError("registro ilegível")

    proc = proc_info(500, comm="maybe-orphan", ppid=1, pgid=900, session=901,
                     starttime=777)
    win = make_window(sessions=Broken(), exclusions=_NoExclusions())

    win.apply_snapshot(snap(ts=1_000.0, procs=(proc,)))
    win.apply_snapshot(snap(ts=2_000.0, procs=(proc,)))

    assert win.orphans.rows() == [], (
        "an unknown protection state must never authorize a termination")
    assert "proteção não comprovada" in win.orphans.protections_text()


def test_an_unreadable_exclusion_file_also_fails_closed(qapp):
    class Broken:
        def list(self):
            raise ExclusionError("lista ilegível")

    proc = proc_info(500, comm="maybe-orphan", ppid=1, pgid=900, session=901,
                     starttime=777)
    win = make_window(sessions=_Sessions(), exclusions=Broken())

    win.apply_snapshot(snap(ts=1_000.0, procs=(proc,)))
    win.apply_snapshot(snap(ts=2_000.0, procs=(proc,)))

    assert win.orphans.rows() == []
    assert "exclusões ilegíveis" in win.orphans.protections_text()


def test_the_overview_shows_the_journal_last_word(qapp):
    class Journal:
        def load(self):
            return ([SimpleNamespace(
                kind="result", ts=1_700_000_000.0,
                result=SimpleNamespace(action="disk.quarantine",
                                       outcome="sucesso", reason=None))], [])

    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions(),
                      journal=Journal())
    win.apply_snapshot(snap())

    wait_history(qapp, win)

    text = win.dashboard.last_operation.text()
    assert "disk.quarantine · sucesso" in text
    assert "nenhuma operação" not in text


def test_an_absurd_journal_timestamp_does_not_break_the_overview(qapp):
    class Journal:
        def load(self):
            return ([SimpleNamespace(
                kind="result", ts=1e300,
                result=SimpleNamespace(action="disk.quarantine",
                                       outcome="sucesso", reason=None))], [])

    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions(),
                      journal=Journal())
    win.apply_snapshot(snap())

    wait_history(qapp, win)

    assert "data inválida" in win.dashboard.last_operation.text()


def test_a_corrupt_journal_is_named_and_never_read_as_empty(qapp):
    class Journal:
        def load(self):
            return [], ["linha 1: JSON ilegível"]

    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions(),
                      journal=Journal())
    win.apply_snapshot(snap())

    wait_history(qapp, win)

    text = win.dashboard.last_operation.text()
    assert "histórico com 1 problema" in text
    assert "mutações devem ser recusadas" in text


def test_an_unreadable_journal_file_is_unknown_not_empty(qapp):
    class Journal:
        def load(self):
            raise OSError("sem permissão")

    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions(),
                      journal=Journal())
    win.apply_snapshot(snap())

    wait_history(qapp, win)

    assert "histórico ilegível" in win.dashboard.last_operation.text()


def test_a_cpu_active_adopted_process_surfaces_as_investigation(qapp):
    proc = proc_info(700, comm="runaway", ppid=1, pgid=900, session=901,
                     starttime=5_000, cpu_frac=77.0, uid=os.getuid())
    win = make_window(sessions=_Sessions(), exclusions=_NoExclusions())

    win.apply_snapshot(snap(ts=1_000.0, procs=(proc,)))

    text = win.orphans.investigation_text()
    assert "pid 700" in text and "cpu 77%" in text
    assert "abandono não provado" in text
    assert win.orphans.rows() == [], "not offered as a terminable orphan"


def test_navigation_is_a_left_sidebar_with_horizontal_labels(window):
    from PySide6.QtWidgets import QTabWidget
    from folego.ui.main_window import SidebarTabBar
    assert window.tabs.tabPosition() == QTabWidget.TabPosition.West
    bar = window.tabs.tabBar()
    assert isinstance(bar, SidebarTabBar)
    hint = bar.tabSizeHint(0)
    assert hint.width() > hint.height(), "rótulo horizontal: aba mais larga que alta"
    assert [window.tabs.tabText(i) for i in range(window.tabs.count())][0] == "Central"


def test_widget_mode_opens_the_widget_and_folds_the_window_without_touching_kwin(qapp, monkeypatch):
    from folego.ui import kwin_rule
    calls = []
    monkeypatch.setattr(kwin_rule, "installed", lambda **kw: calls.append("installed") or False)
    monkeypatch.setattr(kwin_rule, "install", lambda *a, **kw: calls.append(("install", a, kw)) or {})
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    asked = []
    win = make_window(compact_factory=lambda view, caps: CompactWindow(view, caps=caps, store=_CompactStore()))
    win._widget_confirm = lambda title, text: asked.append(title) or False
    win._widget_settings = lambda: _CompactStore()
    win.show()
    win.tray.tray = object()  # a way back exists: the window may hide
    assert win.dashboard.widget_button.isVisible()
    win.dashboard.widget_button.click()
    assert win._compact.isVisible() and not win.isVisible()
    assert asked == ["Manter o widget em primeiro plano"]
    assert not any(isinstance(c, tuple) for c in calls), "recusar não cria regra"
    win._compact.open_button.click()
    assert win.isVisible() and not win._compact.isVisible()
    win._compact.force_close()


def test_accepting_the_offer_installs_the_rule_with_the_widget_title(qapp, monkeypatch):
    from folego.ui import kwin_rule
    installs = []
    monkeypatch.setattr(kwin_rule, "installed", lambda **kw: False)
    monkeypatch.setattr(kwin_rule, "install", lambda title, x, y, **kw: installs.append((title, kw)) or {})
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    win = make_window(compact_factory=lambda view, caps: CompactWindow(view, caps=caps, store=_CompactStore()))
    win._widget_confirm = lambda title, text: True
    win._widget_settings = lambda: _CompactStore()
    win.tray.tray = object()
    win.enter_widget_mode()
    assert installs == [("Fôlego — widget", {"confirmed": True})]
    win._compact.force_close()


def test_accessibility_opens_existing_fallback_keyboard_without_showing_widget(window, monkeypatch):
    from folego.ui.desktop_shortcuts import ShortcutTabs
    calls = []
    monkeypatch.setattr(ShortcutTabs, "open_keyboard", lambda self, position: calls.append(position))
    window.accessibility.fallback_keyboard.click()
    assert calls == ["bottom"]
    assert not window._compact.isVisible()


def test_tray_shortcuts_keep_focus_and_route_without_repair_effects(window, monkeypatch):
    from test_ui_tray import FakeTray
    from PySide6.QtTest import QTest
    window.tray._available = lambda: True
    window.tray._factory = FakeTray
    window.show_tray_only()
    tray = window.tray
    menu = tray._context_menu
    labels = [a.text() for a in menu.actions() if not a.isSeparator()]
    assert labels[1:7] == ['Copiar', 'Colar', 'Teclado', 'Reparo', 'Prompts', 'Custom']
    actions = {a.text(): a for a in menu.actions()}
    window._ensure_compact()
    tabs = window._compact.shortcut_tabs
    calls = []
    monkeypatch.setattr(tabs, 'activate', calls.append)
    monkeypatch.setattr(tabs, 'copy_prompt', calls.append)
    for key in ('Copiar', 'Colar', 'Teclado'):
        actions[key].trigger()
    actions['Prompts'].menu().actions()[0].menu().actions()[0].trigger()
    assert calls == ['copy', 'paste', 'keyboard', 'diagnose']
    for _ in range(100):
        if tray._library.future is None:
            break
        QTest.qWait(20)
    assert tray._library.future is None
    window.custom_prompts.library_changed.emit(dict(revision='r1', entries=[
        dict(kind='text', id='txt', title='A & B'), dict(kind='macro', id='m', title='M')]))
    monkeypatch.setattr(tabs.controller, 'request', lambda *args: calls.append(args))
    custom = actions['Custom'].menu().actions()
    for group in custom[:2]:
        group.menu().actions()[0].trigger()
    assert calls[-2:] == [('custom-use', dict(id='txt', revision='r1')),
                          ('custom-use', dict(id='m', revision='r1'))]
    assert not window.isVisible() and not window._compact.isVisible()
    actions['Reparo'].trigger()
    assert window.isVisible() and window.tabs.currentWidget() is window.accessibility
    custom[-2].trigger()
    assert window.tabs.currentWidget() is window.custom_prompts
    window.quit()
    assert tray._library.closed
