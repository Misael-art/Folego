"""Host warnings stay readable in the existing Disk flow and never repair."""
import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QMessageBox

from folego.ui.main_window import MainWindow
from folego.ui.theme import apply_theme


def test_compare_kernels_runs_once_on_click_off_the_gui_thread(qapp, monkeypatch):
    import threading
    from PySide6.QtTest import QTest
    from folego.adapters import kernel_history
    from folego.ui.disk_tab import HostHealthPanel
    calls = []

    def compare():
        calls.append(threading.get_ident())
        return {"detail": "kernel 7.3 · sem registro final"}

    monkeypatch.setattr(kernel_history, "compare", compare)
    panel = HostHealthPanel()
    assert panel._kernel_worker is None and not calls
    panel.kernel_button.click()
    panel.kernel_button.click()
    assert not panel.kernel_button.isEnabled()
    for _ in range(100):
        QTest.qWait(15)
        if panel._kernel_worker is None:
            break
    assert panel._kernel_worker is None and panel.kernel_button.isEnabled()
    assert "sem registro final" in panel.kernel_result.text()
    assert len(calls) == 1 and calls[0] != threading.get_ident()
    panel.close()


def _report():
    return {"observed_at": "2026-11-05T05:18:37-03:00",
            "btrfs_quality": "ok", "baseline_quality": "ok", "btrfs": [
                {"quality": "ok", "counters": {"corruption_errs": 6741},
                 "delta": {"corruption_errs": 0}}],
            "ntfs": {"quality": "ok", "count_10m": 17,
                     "index_inodes_10m": 3,
                     "mount": {"mount": "/mnt/sdcard"}},
            "services": {"quality": "ok", "items": [
                {"unit": "codex-quota-panel.service", "restarts": 403}]},
            "boots": {"quality": "ok", "items": [{}, {}, {}, {}],
                      "reason": "sem registro de desligamento; causa desconhecida"},
            "timeline": {"quality": "ok", "last_at": "2026-11-05T05:18:30-03:00"}}


def test_host_guard_uses_one_grouped_area_and_guides_without_effect(qapp, monkeypatch):
    apply_theme(qapp)
    win = MainWindow()
    win.resize(800, 600)
    win.tabs.setCurrentWidget(win.disk)
    win._show_host_report(_report())
    win.disk.show_thermal({"state": "recent_high", "sensor": "acpitz",
                           "current_c": 81, "peak_c": 97, "passive_c": 100,
                           "fan_rpm": None, "top_process": {"name": "retro-dev-studi",
                                                             "cpu_percent_of_core": 98},
                           "pressure_cpu_avg60": 5.8, "pressure_io_avg60": 1.3})
    win.show()
    qapp.processEvents()
    panel = win.disk.host_health
    assert "ACPI: 81" in panel.thermal_value.text()
    assert "RPM indisponível" in panel.thermal_detail.text()
    assert "possível volume /mnt/sdcard" in panel.rows["ntfs"].text()
    assert "3 índices identificados" in panel.rows["ntfs"].text()
    assert "+0 desde a leitura anterior" in panel.rows["btrfs"].text()
    assert "causa desconhecida" in panel.rows["reboot"].text()
    assert "última amostra local: 05/11 05:18:30" in panel.rows["reboot"].text()
    assert "itens para revisar" in win.dashboard.host_status.text()
    assert "Saúde do host" in win.dashboard.diagnostic_text()
    panel.copy_button.click()
    assert '"host"' in qapp.clipboard().text()
    assert '"thermal"' in qapp.clipboard().text()
    assert "PSI em 60 s" in panel.rows["pressure"].text()
    assert panel.isVisible()
    assert win.disk.sections.currentWidget().horizontalScrollBar().maximum() == 0
    win.disk.show_thermal({"state": "danger", "sensor": "acpitz",
                           "current_c": 100, "peak_c": 100, "passive_c": 100,
                           "critical_c": 105, "fan_rpm": None})
    assert panel.thermal_card.property("level") == "danger"
    assert "passivo" in panel.thermal_title.text()
    assert "105 °C" in panel.thermal_detail.text()
    seen = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: seen.append(args[1:]))
    panel._guide("ntfs")
    assert seen and "Pelo Linux" in seen[0][1]
    assert "Sem destino suficiente" in seen[0][1]
    destination = os.environ.get("FOLEGO_HOST_GUARD_CAPTURE")
    if destination:
        assert win.grab().save(str(Path(destination)))
    win.quit()


def test_central_opens_host_details_in_existing_disk_tab(qapp):
    win = MainWindow()
    win.dashboard.host_button.click()
    assert win.tabs.currentWidget() is win.disk
    win.quit()


def test_host_guard_distinguishes_recorded_reboot_from_proven_boot_completion(qapp):
    win = MainWindow()
    report = _report()
    report['boots']['items'][-2].update(
        end='shutdown_recorded', end_kind='reboot', end_source='systemd-logind.service')
    win.disk.show_host_report(report)
    text = win.disk.host_health.rows['reboot'].text()
    assert 'reinício registrado pelo logind' in text
    assert 'conclusão não comprovada' in text
    win.quit()


def test_host_guard_unknown_replaces_old_warning(qapp):
    win = MainWindow()
    win.disk.show_host_report(_report())
    win.disk.show_host_error("journal indisponível")
    assert "desconhecida" in win.disk.host_health.rows["ntfs"].text()
    assert "journal indisponível" in win.disk.host_health.updated.text()
    win.quit()


def test_host_guard_shows_timeline_capacity_without_claiming_cause(qapp):
    win = MainWindow()
    report = _report()
    report['timeline']['capacity'] = {'near_limit': True, 'at_limit': False}
    win.disk.show_host_report(report)
    text = win.disk.host_health.rows['reboot'].text()
    assert 'histórico perto do limite' in text
    assert 'causa desconhecida' in text
    win.quit()


def test_btrfs_absolute_count_survives_missing_baseline(qapp):
    win = MainWindow()
    report = _report()
    report["baseline_quality"] = "unknown"
    report["baseline_reason"] = "baseline inválido"
    report["btrfs"][0]["delta"] = None
    win.disk.show_host_report(report)
    text = win.disk.host_health.rows["btrfs"].text()
    assert "6.741 erros acumulados" in text
    assert "tendência ou cobertura desconhecida" in text
    win.quit()


def test_btrfs_recent_increase_remains_visible_after_stable_poll(qapp):
    win = MainWindow()
    report = _report()
    report["btrfs"][0]["recent_delta"] = {"corruption_errs": 1}
    win._show_host_report(report)
    assert "+0 desde a leitura anterior" in win.disk.host_health.rows["btrfs"].text()
    assert "+1 erro de corrupção nas últimas 24 h" in win.disk.host_health.rows["btrfs"].text()
    assert "itens para revisar" in win.dashboard.host_status.text()
    win.quit()


def test_cooperative_request_follows_held_relief_without_waking_screen(qapp, monkeypatch):
    win = MainWindow()
    sent = []
    monkeypatch.setattr(win, "_pressure_request", lambda action, value=None: sent.append((action, value)))
    win._observe_cooperative_pressure(1)
    win._observe_cooperative_pressure(1)
    win._observe_cooperative_pressure(2)
    win._observe_cooperative_pressure(0)
    win._observe_cooperative_pressure(0)
    assert sent == [("publish", "danger"), ("publish", "critical"), ("clear", None)]
    assert win._screen_thermal_level == 0
    win.close()


def test_crash_evidence_option_requests_effect_and_shows_confirmed_state(qapp):
    calls = []

    class Backend:
        def close(self): pass
        def perform(self, action, value=None):
            calls.append(action)
            return {"state": "enabled" if action == "enable" else "disabled",
                    "enabled": action == "enable", "message": f"estado {action}"}

    win = MainWindow(crash_evidence=Backend())
    win.options.build_desktop_options()
    win.options.show_crash_evidence({"enabled": False, "message": "Desligada"})
    assert win.options.evidence_choice.isEnabled()
    win.options.evidence_choice.click()
    for _ in range(200):
        qapp.processEvents()
        if win.options.evidence_status.text() == "estado enable":
            break
        import time; time.sleep(.01)
    assert "enable" in calls
    assert win.options.evidence_choice.isChecked()
    assert win.options.evidence_status.text() == "estado enable"
    win.close()


def test_deck_health_panel_explains_clocks_rpm_and_prevention(qapp):
    win = MainWindow()
    try:
        win.resize(800, 600)
        win.dashboard.host_button.click()
        win.show()
        sample = dict(state="observed", sensor="acpitz", current_c=82, peak_c=85,
                      thermal_guard={"band": "watch", "message": "Reduza o próximo lote."},
                      fan_status="unbound", cpu_frequency_khz=[400000] * 8,
                      desktop={"cards": {"card0": {"apu": {"state": "ok", "gpu_mhz": 200,
                                                             "socket_mw": 3200}}}},
                      frequency_low=True)
        win.disk.show_thermal(sample)
        qapp.processEvents()
        panel = win.disk.host_health
        assert panel.thermal_card.property("level") == "warning"
        assert "CPU" in panel.thermal_title.text()
        detail = panel.thermal_detail.text()
        for label in ("400 MHz", "200 MHz", "3,20 W", "sem driver", "próximo lote"):
            assert label in detail
        assert win.disk.sections.currentWidget().horizontalScrollBar().maximum() == 0
        win.disk.show_thermal(dict(sample, state="critical", current_c=105, peak_c=105))
        assert panel.thermal_card.property("level") == "danger" and "crítico" in panel.thermal_title.text()
    finally:
        win.quit()


def test_health_shows_verified_fan_fault_even_when_temperature_is_unknown(qapp):
    from folego.ui.disk_tab import HostHealthPanel
    panel = HostHealthPanel()
    try:
        reading = dict(state="unknown", current_c=None, fan_status="fault", external_power_online=True,
                       usb_pd={"state": "pending"}, cooling_notice="O sensor da ventoinha indicou falha.")
        panel.show_thermal(reading)
        assert "falha" in panel.thermal_detail.text()
        assert "confirmação" in panel.thermal_detail.text()
        assert "refrigeração" in panel.thermal_title.text() and panel.thermal_card.property("level") == "warning"
        panel.show_thermal(dict(reading, state="critical", current_c=105, peak_c=105))
        assert panel.thermal_card.property("level") == "danger"
        assert "crítico" in panel.thermal_title.text() and "falha" in panel.thermal_detail.text()
    finally:
        panel.close()
