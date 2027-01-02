"""A real Qt preview and menu with private settings, fake SNI items and no audio output."""
from dataclasses import replace
import time

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QSystemTrayIcon

from folego.core.snapshot import BatteryInfo
from folego.core.tray_metrics import LABELS
from folego.ui import desktop_preferences as prefs
from folego.ui.options_tab import OptionsTab
from folego.ui.tray import Tray
from test_tray_metrics import frame
from test_ui_tray import FakeTray, FakeWindow


@pytest.fixture
def private(qapp, monkeypatch, tmp_path):
    class Settings(QSettings):
        def __init__(self, *unused):
            super().__init__(str(tmp_path / "private.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(prefs, "QSettings", Settings)
    return Settings()


class Item(FakeTray):
    deleted = False

    def hide(self):
        self.setVisible(False)

    def deleteLater(self):
        self.deleted = True


class Jobs:
    def run(self, *args, **kwargs):
        pass

    def shutdown(self):
        pass


def test_visuals_are_off_by_default_and_independent_on_reopen(private, qapp):
    tab = OptionsTab(jobs=Jobs())
    tab.resize(530, 440)
    tab.show()
    tab.show_indicators()
    qapp.processEvents()
    controls = tab.indicator_panel
    sent = []
    tab.indicators_changed.connect(sent.append)
    assert private.allKeys() == []
    assert not any(box.isChecked() for box in controls.show_boxes.values())
    assert not any(box.isEnabled() for box in controls.alarm_boxes.values())
    assert tab.sections.currentWidget().horizontalScrollBar().maximum() == 0
    for key in LABELS:
        controls.show_boxes[key].click()
        assert sent[-1][key] == "show"
        assert controls.alarm_boxes[key].isEnabled()
        assert controls.alarm_boxes[key].accessibleName()
        controls.alarm_boxes[key].click()
        assert sent[-1][key] == "alarm"
    controls.show_boxes["memory"].click()
    controls.alarm_boxes["acpi"].click()
    assert not controls.alarm_boxes["memory"].isChecked()
    assert not controls.alarm_boxes["memory"].isEnabled()
    modes = {"cpu": "alarm", "memory": "off", "acpi": "show", "battery": "alarm"}
    assert prefs.tray_modes() == modes == tab.indicator_modes
    again = OptionsTab(jobs=Jobs())
    again.build_desktop_options()
    assert again.indicator_modes == modes
    assert again.indicator_panel.alarm_boxes["battery"].isChecked()
    assert not again.indicator_panel.show_boxes["memory"].isChecked()
    sounds = []
    tab.sound_preview.connect(sounds.append)
    assert not sounds
    controls.test_button.click()
    assert sounds == ["indicator"]
    tab.sound_choice.click()
    assert not controls.alarm_boxes["cpu"].isEnabled()
    assert "ligue" in controls.status.text()
    tab.sound_choice.click()
    tab.show_audit_profile({"enabled": True})
    assert not controls.test_button.isEnabled()
    assert not controls.alarm_boxes["battery"].isEnabled()
    assert controls.show_boxes["cpu"].isEnabled()
    assert prefs.tray_modes() == modes
    again.stop()
    tab.stop()


def test_unreadable_mode_and_write_failure_protect_only_that_row(private, monkeypatch):
    private.setValue("tray/acpi", "enabled")
    private.setValue("tray/memory", "show")
    private.sync()
    tab = OptionsTab(jobs=Jobs())
    tab.build_desktop_options()
    group = tab.indicator_panel
    assert group.show_boxes["acpi"].checkState() == Qt.CheckState.PartiallyChecked
    assert not group.show_boxes["acpi"].isEnabled()
    assert group.show_boxes["memory"].isChecked()
    assert private.value("tray/acpi") == "enabled"

    def failure(key, value):
        raise RuntimeError("Gravação não confirmada")

    monkeypatch.setattr(prefs, "_save", failure)
    group.alarm_boxes["memory"].click()
    assert tab.indicator_modes["memory"] is None
    assert not group.alarm_boxes["memory"].isEnabled()
    assert "não confirmada" in group.status.text()
    assert group.show_boxes["cpu"].isEnabled()
    tab.stop()


def test_multiple_items_use_current_frame_and_dispose_only_what_was_disabled(qapp):
    host = FakeWindow()
    alarms = []
    tray = Tray(host, available_fn=lambda: True, tray_factory=Item,
                indicator_alarm=lambda: alarms.append(1))
    assert tray.install()
    primary = tray.tray
    assert not tray.indicators.items
    modes = dict.fromkeys(LABELS, "show")
    modes["acpi"] = "alarm"
    tray.configure_indicators(modes)
    items = tray.indicators.items.copy()
    assert len(items) == 4 and primary not in items.values()
    start = time.monotonic() - 12
    first = frame(mono=start, temperature_c=93)
    tray.show_snapshot(first)
    counts = {k: (v.icon_changes, len(v.tooltips)) for k, v in items.items()}
    tray.show_snapshot(first)
    assert not alarms
    for key, item in items.items():
        assert item.visible and not item.icon.isNull()
        assert counts[key] == (item.icon_changes, len(item.tooltips))
    assert "93 °C" in items["acpi"].tooltips[-1]
    assert "1400 MHz" in items["cpu"].tooltips[-1]
    assert "60%" in items["memory"].tooltips[-1]
    assert "73%" in items["battery"].tooltips[-1]
    tray.show_snapshot(replace(first, mono=start + 5))
    tray.show_snapshot(replace(first, mono=start + 10))
    assert alarms == [1]
    items["cpu"].activated.handlers[0](QSystemTrayIcon.ActivationReason.Trigger)
    assert host.raise_calls == 1
    tray.set_paused(True)
    assert all("pausado" in v.tooltips[-1] for v in items.values())
    tray.set_paused(False)
    tray.show_snapshot(replace(first, mono=start - 50))
    assert all("93 °C" not in v.tooltips[-1] for v in items.values())
    tray.configure_indicators({"battery": "show"})
    assert items["battery"] is tray.indicators.items["battery"]
    assert items["memory"].deleted and not items["memory"].visible
    assert tray.tray is primary and primary.visible
    tray.close_shortcuts()
    assert items["battery"].deleted and not tray.indicators.items


def test_no_tray_means_no_extra_items_or_alarm(qapp):
    def forbidden(*args):
        raise AssertionError("Unexpected tray effect")

    tray = Tray(FakeWindow(), available_fn=lambda: False, tray_factory=forbidden,
                indicator_alarm=forbidden)
    tray.configure_indicators(dict.fromkeys(LABELS, "alarm"))
    assert not tray.install()
    for delta in (10, 5, 0):
        tray.show_snapshot(frame(mono=time.monotonic() - delta, temperature_c=95))
    assert not tray.indicators.items


def test_busy_output_waits_for_a_distinct_live_frame_and_drops_recovered_alarm(qapp):
    attempts = []

    def notify():
        attempts.append(1)
        return len(attempts) > 1

    tray = Tray(FakeWindow(), available_fn=lambda: True, tray_factory=Item, indicator_alarm=notify)
    tray.configure_indicators({"acpi": "alarm"})
    tray.install()
    start = time.monotonic() - 12
    for delta, temp, calls in ((0, 96, 0), (2, 96, 1), (2, 96, 1), (4, 68, 1),
                               (6, 96, 1), (8, 96, 2), (10, 96, 2)):
        tray.show_snapshot(frame(mono=start + delta, temperature_c=temp))
        assert len(attempts) == calls
    tray.close_shortcuts()


def test_alarm_respects_mute_and_never_raises_volume_or_replays_on_busy(private):
    from folego.ui.alert_sounds import AlertSounds
    from folego.ui.desktop_shortcuts import DesktopController
    controller = DesktopController()
    calls = []
    controller.request = lambda *args: calls.append(args)
    sounds = AlertSounds(controller=controller)
    prefs.set_enabled(prefs.SOUNDS, False)
    sounds.indicator_alarm()
    assert not calls
    prefs.set_enabled(prefs.SOUNDS, True)
    prefs.set_enabled(prefs.RAISE_VOLUME, True)
    sounds.indicator_alarm()
    assert calls == [("alert-play", {"tone": "indicator", "raise_volume": False})]
    controller.future = object()
    sounds.indicator_alarm()
    controller.future = None
    sounds._busy(False)
    assert len(calls) == 1 and not sounds.pending
    sounds.preview("indicator")
    assert calls[-1] == calls[0] and len(calls) == 2
    sounds.shutdown()


def test_window_applies_each_change_immediately_and_stops_on_loss_of_freshness(
        private, monkeypatch, qapp):
    from test_ui_main_window_tabs import make_window
    monkeypatch.setattr("folego.ui.tray._default_tray", Item)
    prefs.set_tray_mode("cpu", "show")
    window = make_window()
    window.resize(800, 600)
    window.options.jobs = Jobs()
    window.tray._available = lambda: True
    events = []
    monkeypatch.setattr(window.ai_monitor.alerts, "indicator_alarm", lambda: events.append("alarm"))
    monkeypatch.setattr(window.ai_monitor.alerts, "battery_cue", events.append)
    monkeypatch.setattr(window, "_observe_power_profile", lambda *args: None)
    monkeypatch.setattr(window, "_request_history", lambda: None)
    monkeypatch.setattr(window, "_observe_cooperative_pressure", lambda *args: None)
    try:
        assert window.tray.install()
        assert list(window.tray.indicators.items) == ["cpu"]
        now = time.monotonic()
        window.apply_snapshot(frame(mono=now - 12))
        action = next(a for a in window.tray._context_menu.actions()
                      if a.text().startswith("Configurar indicadores"))
        action.trigger()
        qapp.processEvents()
        panel = window.options.indicator_panel
        assert panel.isVisible() and window.tabs.currentWidget() is window.options
        assert "1400 MHz" in panel.previews["cpu"].toolTip()
        panel.show_boxes["battery"].click()
        battery = window.tray.indicators.items["battery"]
        assert "73%" in battery.tooltips[-1]
        panel.alarm_boxes["battery"].click()
        assert not events
        window.hide()
        for mono in (now - 8, now - 4, now):
            window.apply_snapshot(frame(mono=mono, battery=BatteryInfo(10, "Discharging")))
        assert events == ["alarm"]
        assert "10%" in battery.tooltips[-1]
        window._refresh_freshness(now_mono=now + 16)
        assert "10%" not in battery.tooltips[-1]
        window._audit_restricted = True
        window._indicator_alarm()
        assert events == ["alarm"]
    finally:
        window.quit()
    assert not window.tray.indicators.items
