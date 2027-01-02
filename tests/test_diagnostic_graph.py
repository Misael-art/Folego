"""Host graphs use observed samples, even after archive saturation or reboot."""
from dataclasses import replace

from folego.adapters import host_audit, host_timeline
from folego.adapters.diagnostic_graph import live_point, read_graph
from folego.core.diagnostic_graph import Marker, adjacent, markers, point
from folego.core.snapshot import OK, SourceQuality
from test_host_timeline import BOOT, _snapshot

OTHER = "deadbeef" + BOOT[8:]


def test_latency_signals_are_independent_missing_and_stale_are_not_zero():
    data = dict(state="ok", age_s=.2, drm_ms=14.3, gui_age_s=.3, gui_delay_ms=42,
                kwin_status="timeout", kwin_age_s=1, kwin_ms=0)
    sample = replace(_reading(3), desktop=data, system_read_ms=1.2)
    p = live_point(sample)
    assert (p.system_ms, p.drm_ms, p.kwin_ms, p.gui_ms) == (1.2, 14.3, None, 42)
    assert any("KWin" in flag for flag in p.flags)
    p = live_point(replace(sample, desktop=dict(data, age_s=12, kwin_age_s=60, gui_age_s=8)))
    assert p.drm_ms is p.kwin_ms is p.gui_ms is None
    assert not any("KWin" in flag for flag in p.flags)
    assert any("pulso" in flag for flag in p.flags)
    p = live_point(replace(sample, desktop=dict(data, state="timeout", kwin_status="ok", kwin_ms=4.2)))
    assert p.kwin_ms == 4.2 and p.drm_ms is None
    assert any("DRM" in flag for flag in p.flags)
    assert live_point(_reading(3)).system_ms is None


def test_controller_vs_floor_has_comparable_counts_and_measured_power_only():
    from folego.core.diagnostic_graph import correlations, floor_report
    from test_host_timeline import _deck_sample
    frame = dict(state="measured", core_mhz=[400]*4, core_c=[53]*4, socket_mw=3210,
                 gfx_mhz=200, throttle=0, independent=0)
    before = live_point(_deck_sample(5))
    flagged = live_point(replace(_deck_sample(10), fan_flagged=True))
    low = live_point(replace(_deck_sample(15, khz=400000), fan_flagged=True, apu=frame))
    missing = live_point(replace(_deck_sample(20, khz=400000, rpm=None), fan_status="deferred"))
    rows = [before, flagged, low, missing]
    result = floor_report(rows)
    assert result["floor"] == 2 and result["valid"] == 4
    assert result["fan_alerts"] == 1 and result["fan_observed"] == 1
    assert result["apu_w"] == [3.21, 3.21] and result["temperature_c"] == [81, 81]
    assert result["alerts_outside_floor"] == 1
    assert any("ventoinha" in m.label and "5 s antes" in m.label for m in correlations(rows))
    assert not list(correlations([before, replace(low, boot=OTHER)]))
    assert floor_report([before])["apu_w"] is None
    assert floor_report([live_point(_snapshot(10))]) is None


def _reading(t, online=True, mhz=400, temp=69):
    sample = _snapshot(t)
    return replace(sample, jupiter=True, temperature_c=temp, thermal_passive_c=100,
                   cpu_busy_frac=0.45, external_power_online=online,
                   cpu_frequency_khz=(mhz * 1000,) * 7 + (1_702_569,),
                   sources=(*sample.sources, SourceQuality("external_power", OK, mono=t)))


def test_drop_and_heat_and_power_transitions_are_not_counted_per_frame():
    data = [live_point(s) for s in (_reading(1, mhz=2450), _reading(6), _reading(11),
                                   _reading(16, False, temp=93), _reading(21, False, temp=92),
                                   _reading(26, True, mhz=1400))]
    assert data[1].mhz == 400 and data[1].busy == 45
    assert [m.label for m in markers(data)] == ["Frequência baixa da CPU", "Margem térmica atingida",
                                                "Fonte desconectada", "Fonte conectada"]
    assert not list(markers([data[0], replace(data[-1], at=data[-1].at+120, online=False)]))
    assert not adjacent(data[0], replace(data[-1], mono_ns=1))
    assert not list(markers([data[0], replace(data[0], online=None), replace(data[-1], online=False)]))


def test_unknown_sources_and_cached_apu_are_not_new_measurements():
    sample = _reading(12)
    apu = {"state": "ok", "gpu_mhz": 200, "socket_mw": 3020}
    desktop = {"cards": {"card1": {"apu": apu}}, "age_s": 0}
    good = live_point(replace(sample, desktop=desktop, fan_rpm=0, fan_status="measured"))
    assert good.gpu_mhz == 200 and good.watts == 3.02 and good.rpm == 0
    old = live_point(replace(sample, desktop=dict(desktop, age_s=10), fan_status="unbound",
                             fan_rpm=0, sources=()))
    assert old.apu_age == 10 and old.watts is old.gpu_mhz is old.rpm is None
    assert old.temperature is old.online is None
    row = host_timeline.signal_sample(sample)
    for changes in ({"schema": 1}, {"schema": 3}, {"mono_ns": 0}, {"boot_id": OTHER}, {"at": "bad"},
                    {"source_issues": None}, {"at": "2026-12-01T12:00"}):
        assert point({**row, **changes}, BOOT) is None
    bad = point(dict(row, cpu_frequency_khz=[True, 1000], cpu_busy_frac=float("nan"),
                     temperature_c=float("inf"), external_power_online=1), BOOT)
    assert bad.busy is bad.temperature is bad.online is bad.mhz is None


def test_amd_and_response_tracks_need_current_agreeing_evidence():
    from folego.core.diagnostic_graph import correlations
    gpu = dict(state="measured", core_mhz=[400]*4, core_c=[51, 52, 54, 53], socket_mw=2810,
               gfx_mhz=200, throttle=16, independent=1 << 33, delivery_pct=14.29, delivery_s=5)
    sample = replace(_reading(15), apu=gpu, desktop=dict(kwin_status="ok", kwin_age_s=4,
                                                        kwin_ms=30, gui_delay_ms=13, gui_age_s=.4))
    p = live_point(sample)
    assert p.watts == 2.81 and p.core_peak == 54 and p.delivered == 14.29
    assert p.kwin_ms == 30 and p.gui_ms == 13 and p.limits == ("temperatura",)
    assert any("Restrição AMD" in m.label for m in correlations([live_point(_reading(10, mhz=1600)), p]))
    old = live_point(replace(sample, apu={"state": "timeout"},
                             desktop=dict(sample.desktop, kwin_age_s=17, gui_age_s=10)))
    assert old.kwin_ms is old.gui_ms is old.core_peak is old.watts is old.delivered is None
    assert not old.limits


def test_audit_reply_joins_the_timeline_only_on_the_same_observation(monkeypatch):
    row = host_timeline.signal_sample(_reading(15))
    monkeypatch.setattr(host_timeline, "read_timeline", lambda **_: {"samples": [row]})
    audit = dict(row, kwin_reply_ms=26, kwin_status="ok")
    monkeypatch.setattr(host_audit, "history", lambda **_: {"events": [
        dict(boot_id=BOOT, source="metrics", kind="sample", data=audit)]})
    points = read_graph(BOOT, active=BOOT).points
    assert len(points) == 1 and points[0].kwin_ms == 26
    audit["at"] = host_timeline.signal_sample(_reading(30))["at"]
    assert read_graph(BOOT, active=BOOT).points[0].kwin_ms is None


def test_release_highlight_needs_guard_and_compatible_evidence():
    def observed(t, guard, **kw):
        return live_point(replace(_reading(t, **kw), recovery_guard={"state": guard}))

    one = observed(10, "hold")
    two = observed(25, "clear", mhz=1400)
    assert two.guard == "clear"
    assert Marker(two.at, "Fim da espera por estabilidade") in markers([one, two])
    assert not observed(30, "clear").guard
    assert not observed(40, "clear", mhz=1400, temp=93).guard
    assert not live_point(replace(_reading(50, mhz=1400), sources=(),
                                  recovery_guard={"state": "clear"})).guard


def test_graph_merges_same_boot_only_and_retains_trigger(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    rec = host_timeline.HostTimelineRecorder()
    a, b = _reading(20, mhz=2100), _reading(40, False)
    rec.record(a)
    rec.record(b)
    with host_audit._connect(write=True) as db:
        for t in (20, 40, 105, 710):
            sample = _reading(t, t == 20)
            host_audit._event(db, sample.ts, BOOT, "metrics", "sample", "", host_timeline._sample(sample))
        host_audit._event(db, b.ts, OTHER, "metrics", "sample", "", host_timeline._sample(_reading(900)))
        host_audit._event(db, b.ts, BOOT, "metrics", "incident", "", {})
        host_audit._event(db, b.ts, BOOT, "crash", "incident", "sensitive", {})
        host_audit._event(db, b.ts, BOOT, "journal", "incident", "", {"PRIORITY": "4"})
        host_audit._event(db, b.ts, BOOT, "journal", "incident", "", {"category": "GPU"})
        db.commit()
    history = read_graph(BOOT, active=OTHER, anchor=b.ts)
    assert [p.mono_ns // 1_000_000_000 for p in history.points] == [20, 40, 105]
    assert "Fonte desconectada" in history.points[1].flags
    assert {m.label for m in history.incidents} == {"Falha de aplicativo", "Lentidão percebida", "Kernel · GPU"}
    assert "sensitive" not in repr(history)
    assert len(read_graph(BOOT, active=OTHER).points) == 4


def test_partial_coverage_and_missing_audit_keep_valid_evidence(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    rec = host_timeline.HostTimelineRecorder()
    for k in range(10):
        rec.record(_reading(10 + 15*k))
    result = read_graph(BOOT, active=BOOT)
    assert len(result.points) == 10
    assert "Linha do tempo parcial" in result.notes and "Auditoria indisponível" in result.notes
    assert list(markers(result.points)) == [Marker(result.points[0].at, "Frequência baixa da CPU")]
    assert not read_graph(OTHER, active=BOOT).points


def test_deck_markers_link_nearby_events_in_both_directions():
    from folego.core.diagnostic_graph import correlations
    from test_host_timeline import _CHANGED, _deck_sample
    change = live_point(_deck_sample(20, pd=_CHANGED))
    low = live_point(_deck_sample(25, khz=400000))
    lost = live_point(_deck_sample(30, online=False, khz=400000))
    fault = live_point(_deck_sample(35, online=False, khz=400000, rpm=None))
    points = [change, low, lost, fault]
    assert change.pd_watts == 27 and "9 V" in change.pd_label and "3 A" in change.pd_label
    assert "45 → 27 W" in next(markers(points)).label
    assert low.pd_watts is None and "sem driver" in low.pd_label
    notes = list(correlations(points))
    assert len(notes) == 3
    assert not list(correlations([low, lost, fault]))  # onset already outside the window
    assert all("400 MHz" in m.label and m.at == low.at for m in notes)
    assert "USB-C" in notes[0].label and "5 s antes" in notes[0].label
    assert "Fonte desconectada" in notes[1].label and "5 s depois" in notes[1].label
    assert "rotação" in notes[2].label and "10 s depois" in notes[2].label
    assert not list(correlations([change, replace(low, boot=OTHER)]))
    assert not list(correlations([change, replace(low, at=low.at+3)]))
    assert not list(correlations([change, live_point(_deck_sample(55, khz=400000))]))
    assert not list(correlations([change, replace(low, mhz=None, floor=False),
                                  live_point(_deck_sample(30, khz=400000))]))


def test_deck_marks_fault_and_repeated_heat_once_and_ignores_bad_contract():
    from test_host_timeline import _CHANGED, _deck_sample
    def hot(t):
        return live_point(replace(_deck_sample(t, rpm=0), temperature_c=93, thermal_passive_c=100,
                                  zero_hot=True))
    assert len([m for m in markers([hot(15), hot(20)]) if "0 RPM" in m.label]) == 1
    assert not hot(15).pd_watts
    row = host_timeline.signal_sample(_deck_sample(30, pd=_CHANGED))
    invalid = point({**row, "source_issues": {"external_power": "error"}}, BOOT)
    assert invalid.pd_watts is None and not invalid.flags
    equal = live_point(_deck_sample(40, pd={**_CHANGED, "voltage_mv": 18000,
                                           "current_ma": 2500, "power_w": 45}))
    assert "15 V" in equal.flags[0] and "18 V" in equal.flags[0]


def test_graph_keeps_battery_magnitudes_separate_from_the_supply():
    from folego.core.snapshot import BatteryInfo
    from test_host_timeline import _CHANGED, _deck_sample
    sample = _deck_sample(100, pd=_CHANGED)
    battery = BatteryInfo(88, "Discharging", voltage_uv=8_100_000, current_ua=1_000_000)
    measured = replace(sample, battery=battery, sources=sample.sources + (SourceQuality("battery", OK),))
    p = live_point(measured)
    assert p.battery_status == "Discharging" and p.online and p.battery == 88
    assert p.battery_amps == 1 and p.battery_volts == 8.1
    assert p.battery_watts is None and p.pd_watts == 27
    p = live_point(replace(measured, battery=replace(battery, power_uw=8_200_000)))
    assert p.battery_watts == 8.2 and p.pd_watts == 27
    p = live_point(replace(sample, battery=battery))
    assert p.battery is p.battery_amps is p.battery_volts is p.battery_watts is None
    assert not p.battery_status and p.pd_watts == 27
