"""Only the Central collects live data. Graphs load the selected boot off-thread."""
from dataclasses import replace
from datetime import datetime
from threading import Event, get_ident
import time

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from folego.adapters.diagnostic_graph import History, live_point
from folego.adapters.host_timeline import HostTimelineRecorder
from folego.ui.diagnostic_dialog import DiagnosticDialog
from folego.ui.main_window import MainWindow
from folego.ui.theme import apply_theme
from test_diagnostic_graph import BOOT, OTHER, _reading


def test_latency_view_uses_existing_points_and_never_probes_hardware(qapp):
    from folego.ui.host_plot import _tracks
    p = live_point(replace(_reading(7), system_read_ms=1.2,
                           desktop=dict(state="ok", age_s=1, drm_ms=2.4, kwin_status="timeout", kwin_age_s=2)))
    dialog = DiagnosticDialog()
    try:
        dialog.resize(744, 524)
        dialog.view.setCurrentIndex(dialog.view.findData("latency"))
        dialog.plot.set_data((p,), p.at - 60, p.at, None)
        assert [v[1] for v in _tracks([p], dialog.plot.mode)] == ["system_ms", "kwin_ms", "drm_ms"]
        assert all(key in dialog.details.text() for key in ("1,2 ms", "2,4 ms", "KWin"))
        assert dialog._worker is None and not dialog.plot.grab().isNull()
    finally:
        dialog.stop()


def _wait(predicate):
    until = time.monotonic() + 4
    while not predicate() and time.monotonic() < until:
        QTest.qWait(10)
    assert predicate()


def test_graph_freeze_focus_and_live_without_a_polling_loop(qapp):
    requests = []
    main = get_ident()

    def read(boot, **kwargs):
        requests.append((boot, get_ident()))
        return History(boot, (live_point(_reading(10)), live_point(_reading(25, False, temp=93))),
                       (), ("Linha do tempo parcial",))

    dialog = DiagnosticDialog(reader=read)
    try:
        dialog.display(_reading(25, False, temp=93), [])
        _wait(lambda: not dialog._loading)
        assert requests[0][0] == BOOT and requests[0][1] != main
        assert dialog._worker is None
        assert len(dialog.plot.samples) == 2 and "parcial" in dialog.state.text()
        assert dialog.events.count() == 4
        dialog.observe(_reading(30, False))
        dialog.observe(_reading(30, False))
        assert len(requests) == 1 and len(dialog.plot.samples) == 3
        dialog.back.click()
        dialog.observe(_reading(45, False))
        assert len(dialog.plot.samples) == 3 and "fixado" in dialog.state.text()
        dialog.back.click()
        assert len(dialog.plot.samples) == 4
        QTest.keyClick(dialog.plot, Qt.Key.Key_Home)
        assert dialog.plot.cursor == dialog.plot.samples[0]
        QTest.keyClick(dialog.plot, Qt.Key.Key_Right)
        assert "93,0 °C" in dialog.details.text()
        QTest.keyClick(dialog.plot, Qt.Key.Key_End)
        assert dialog.plot.cursor is None
        dialog.events.setCurrentIndex(1)
        assert dialog.plot.end - dialog.plot.start == 600
        assert "antes e depois" in dialog.state.text()
        dialog.back.click()
        assert "Ao vivo" in dialog.state.text()
        dialog.reject()
        dialog.observe(_reading(60))
        assert len(dialog.plot.samples) == 4
    finally:
        dialog.stop()


def test_switch_boot_during_slow_read_discards_old_result(qapp):
    entered, release = Event(), Event()
    calls = []

    def read(boot, **kwargs):
        calls.append(boot)
        if boot == BOOT:
            entered.set()
            release.wait(3)
        row = _reading(10 if boot == BOOT else 100, mhz=1400)
        return History(boot, (live_point(replace(row, boot_id=boot)),), (), ())

    dialog = DiagnosticDialog(reader=read)
    try:
        dialog.display(_reading(15), [{"boot_id": OTHER.replace("-", "")}])
        _wait(entered.is_set)
        dialog.boots.setCurrentIndex(1)
        assert not dialog.plot.samples
        release.set()
        _wait(lambda: not dialog._loading)
        assert calls == [BOOT, OTHER]
        assert [p.mono_ns for p in dialog.plot.samples] == [100_000_000_000]
        dialog.observe(_reading(25))
        assert len(dialog.plot.samples) == 1
    finally:
        release.set()
        dialog.stop()


def test_audit_focus_uses_event_time_and_boot_even_without_data(qapp):
    event_at = "2026-12-01T12:30:00-03:00"
    calls = []

    def read(boot, **kw):
        calls.append((boot, kw["anchor"]))
        raise OSError("no archive")

    dialog = DiagnosticDialog(reader=read)
    try:
        assert not dialog.display(_reading(40), [], event={"at": event_at, "boot_id": "?"})
        assert not dialog.display(_reading(40), [], event={"at": event_at[:19], "boot_id": OTHER})
        assert not dialog.isVisible() and not calls
        dialog.display(_reading(40), [], event={"at": event_at, "boot_id": OTHER})
        _wait(lambda: not dialog._loading)
        assert calls == [(OTHER, datetime.fromisoformat(event_at).timestamp())]
        assert not dialog.plot.samples and "indisponível" in dialog.state.text()
        assert "Ao vivo" not in dialog.state.text()
        assert dialog.plot.end - dialog.plot.start == 600
        dialog.back.click()
        _wait(lambda: not dialog._loading)
        assert calls[-1] == (BOOT, None)
        assert dialog.plot.samples[0].mhz == 400
    finally:
        dialog.stop()


def test_diagnostic_routes_and_freshness(qapp, fake_home, monkeypatch):
    apply_theme(qapp)
    win = MainWindow()
    for name in ("_power_request", "_evidence_request", "_pressure_request"):
        monkeypatch.setattr(win, name, lambda *a, **kw: None)
    try:
        win.resize(800, 600)
        win.show()
        now = time.monotonic()
        sample = replace(_reading(now, mhz=1800), ts=time.time())
        rec = HostTimelineRecorder()
        rec.record(sample)
        win.apply_snapshot(sample)
        win.options.host_graphs.click()
        dialog = win._diagnostics
        _wait(lambda: not dialog._loading)
        assert dialog.isVisible() and len(dialog.plot.samples) == 1
        assert "Ao vivo" in dialog.state.text()
        win._refresh_freshness(now_mono=now+60)
        assert "Leitura antiga" in dialog.state.text()
        win.pause_watching()
        assert "pausado" in dialog.state.text()
        win.resume_watching()
        assert "Aguardando" in dialog.state.text()
        win.apply_snapshot(replace(sample, ts=time.time(), mono=time.monotonic()))
        assert "Ao vivo" in dialog.state.text()
        dialog.reject()
        win.disk.host_health.graph_button.click()
        assert win._diagnostics is dialog and dialog.isVisible()
        dialog.resize(720, 510)
        _wait(lambda: not dialog._loading)
        assert dialog.width() <= 720 and dialog.height() <= 560
        assert not dialog.plot.grab().isNull()
        dialog.reject()
        win.audit._events = [{"boot_id": BOOT, "at": sample.ts_iso, "id": 1, "kind": "incident",
                              "source": "metrics", "data": {}, "subject": "Lentidão"}]
        win.audit.table.setRowCount(1)
        win.audit.table.setCurrentCell(0, 0)
        win.audit.graph_button.click()
        _wait(lambda: not dialog._loading)
        assert dialog.isVisible() and dialog.plot.marker.label == "Registro da auditoria"
        win.hide()
        assert not dialog.isVisible()
    finally:
        win.quit()
        qapp.processEvents()


def test_deck_views_keep_cursor_frozen_data_and_one_history_request(qapp):
    from folego.core.snapshot import BatteryInfo, OK, SourceQuality
    from folego.ui.host_plot import _tracks
    from test_host_timeline import _CHANGED, _deck_sample

    calls = []
    def read(boot, **kwargs):
        calls.append(boot)
        return History(boot, (), (), ())

    dialog = DiagnosticDialog(reader=read)
    try:
        one = _deck_sample(10, pd=_CHANGED)
        one = replace(one, battery=BatteryInfo(87, "Charging", voltage_uv=8_120_000),
                      sources=one.sources + (SourceQuality("battery", OK),))
        dialog.resize(720, 510)
        dialog.display(one, [])
        _wait(lambda: not dialog._loading)
        dialog.observe(_deck_sample(15, khz=400000))
        assert any("5 s antes" in dialog.events.itemText(i) for i in range(dialog.events.count()))
        dialog.back.click()
        QTest.keyClick(dialog.plot, Qt.Key.Key_Home)
        cursor = dialog.plot.cursor
        for mode, expected in (("cooling", ["mhz", "temperature", "rpm"]),
                               ("power", ["mhz", "pd_watts", "battery"])):
            dialog.view.setCurrentIndex(dialog.view.findData(mode))
            dialog.observe(_deck_sample(20))
            qapp.processEvents()
            assert dialog._held and dialog.plot.cursor is cursor and len(dialog.plot.samples) == 2
            assert [item[1] for item in _tracks(dialog.plot.samples, dialog.plot.mode)] == expected
            assert not dialog.plot.grab().isNull()
            assert dialog.height() <= 560 and dialog.width() <= 720
            assert dialog.details.text() == dialog.plot.accessibleDescription()
            if mode == "cooling":
                assert "2800 RPM" in dialog.details.text()
            else:
                assert "45 → 27 W negociados" in dialog.details.text()
                assert "87% carregando 8,12 V" in dialog.details.text()
        QTest.keyClick(dialog.plot, Qt.Key.Key_End)
        assert "sem driver" in dialog.details.text() and "27 W" not in dialog.details.text()
        dialog.back.click()
        assert len(dialog.plot.samples) == 3 and calls == [BOOT]
    finally:
        dialog.stop()


def test_amd_and_kwin_keep_the_same_record_on_deck(qapp):
    from folego.ui.host_plot import _tracks
    from test_host_timeline import _deck_sample
    dialog = DiagnosticDialog()
    try:
        dialog.resize(744, 524)
        gpu = dict(state="measured", core_mhz=[400]*4, core_c=[59, 53, 52, 55], gfx_mhz=200,
                   socket_mw=2810, throttle=1, independent=16, delivery_pct=14.29, delivery_s=5)
        one = live_point(replace(_deck_sample(20), apu=gpu,
                                 desktop={"kwin_status": "ok", "kwin_age_s": 2, "kwin_ms": 30}))
        dialog.show()
        dialog.plot.set_data([one], one.at-60, one.at+60)
        for mode, fields, words in (("apu", ["mhz", "core_peak", "watts"], ("2,81 W", "59,0 °C")),
                                    ("response", ["mhz", "delivered", "kwin_ms"], ("14,3%", "30,0 ms"))):
            dialog.view.setCurrentIndex(dialog.view.findData(mode))
            qapp.processEvents()
            assert dialog.plot.samples == [one] and dialog.height() <= 524
            assert [track[1] for track in _tracks([one], mode)] == fields
            assert "Restrição AMD" in dialog.details.text()
            assert all(word in dialog.details.text() for word in words)
            assert not dialog.plot.grab().isNull()
    finally:
        dialog.stop()


def test_multiline_marker_uses_actual_width_at_deck_scale(qapp):
    from folego.core.diagnostic_graph import Marker
    from test_host_timeline import _CHANGED, _deck_sample
    apply_theme(qapp)
    dialog = DiagnosticDialog()
    try:
        dialog.resize(744, 524)
        dialog.view.setCurrentIndex(dialog.view.findData("power"))
        dialog.state.setText("Registro · 5 min antes e depois · Linha do tempo parcial · Auditoria indisponível")
        row = replace(_deck_sample(100, pd=_CHANGED, rpm=0), temperature_c=93,
                      thermal_passive_c=100, zero_hot=True, recovery_guard={"state": "hold"})
        sample = live_point(row)
        dialog.show()
        dialog.plot.set_data([sample], sample.at - 300, sample.at + 300, Marker(sample.at, "USB-C"))
        qapp.processEvents()
        assert "0 RPM" in dialog.details.text() and "27 W" in dialog.details.text()
        assert dialog.minimumSizeHint().height() <= 524 and dialog.height() <= 524
        for label in (dialog.details, dialog.state, dialog.hint):
            assert label.sizePolicy().hasHeightForWidth()
            assert label.height() >= label.heightForWidth(label.width())
    finally:
        dialog.stop()
