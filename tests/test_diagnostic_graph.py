"""Host graphs use observed samples, even after archive saturation or reboot."""
from dataclasses import replace

from folego.adapters import host_audit, host_timeline
from folego.adapters.diagnostic_graph import live_point, read_graph
from folego.core.diagnostic_graph import Marker, adjacent, markers, point
from folego.core.snapshot import OK, SourceQuality
from test_host_timeline import BOOT, _snapshot

OTHER = "deadbeef" + BOOT[8:]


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
