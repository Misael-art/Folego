"""Incident evidence stays small, private and never invents missing values."""
import json
import os
import stat
from dataclasses import replace

from folego.adapters import host_timeline
from folego.adapters.host_timeline import (HostTimelineRecorder, read_timeline,
                                           record_snapshot, summarize_boot_timeline)
from folego.core.snapshot import BatteryInfo, MemInfo, OK, Pressure, Snapshot, SourceQuality

BOOT = "167c36b6-b7ae-4097-877b-3ab2a96d8b88"


def _snapshot(mono: float, boot_id: str = BOOT) -> Snapshot:
    names = ("meminfo", "swaps", "pressure_memory", "pressure_io",
             "pressure_cpu", "temperature", "processes")
    return Snapshot(ts=1_793_917_000 + mono, mono=mono, boot_id=boot_id,
                    mem=MemInfo(14_000_000, 6_000_000), swap_used_kb=2_000_000,
                    swap_total_kb=7_000_000, load=None, apps=(), self_rss_kb=0,
                    pressure_memory=Pressure(0.2, 0.1, 0.0, 1),
                    pressure_io=Pressure(1.5, 0.5, 0.1, 1),
                    pressure_cpu=Pressure(2.5, 1.0, 0.2, 1),
                    temperature_c=81, temperature_sensor="acpitz",
                    sources=tuple(SourceQuality(name, OK, mono=mono) for name in names))


def test_timeline_throttles_and_preserves_private_boot_history(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    recorder.record(_snapshot(102))
    recorder.record(_snapshot(115))
    previous = folder / f"{BOOT}.jsonl"
    assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert stat.S_IMODE(previous.stat().st_mode) == 0o600
    assert len(previous.read_text().splitlines()) == 2
    recorder.record(_snapshot(130, "bad-boot-id"))
    assert "inválido" in recorder.last_error
    assert len(list(folder.iterdir())) == 1
    result = read_timeline(folder)
    assert result["quality"] == "ok"
    assert [row["psi_io_avg10"] for row in result["samples"]] == [1.5, 1.5]
    assert result["samples"][-1]["psi_io_avg60"] == 0.5
    assert result["samples"][-1]["psi_cpu_avg60"] == 1.0
    assert result["samples"][-1]["mem_available_kb"] == 6_000_000
    assert len(read_timeline(folder, boot_id=BOOT)["samples"]) == 2
    assert read_timeline(folder, boot_id="../other")["quality"] == "unknown"


def test_timeline_syncs_each_normal_sample_before_reporting_success(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    durable_rows = []
    real_fsync = os.fsync

    def sync(fd):
        real_fsync(fd)
        timeline = folder / f"{BOOT}.jsonl"
        if timeline.exists() and os.path.samestat(timeline.stat(), os.fstat(fd)):
            durable_rows[:] = (folder / f"{BOOT}.jsonl").read_text().splitlines()

    monkeypatch.setattr(host_timeline.os, "fsync", sync)
    assert record_snapshot(recorder, _snapshot(100)).source("host_timeline").status == OK
    assert record_snapshot(recorder, _snapshot(115)).source("host_timeline").status == OK
    # A cut immediately after the second low-pressure sample must retain it too.
    assert [json.loads(row)["mono_ns"] for row in durable_rows] == [100 * 10**9, 115 * 10**9]


def test_timeline_exposes_sync_failure_on_a_normal_sample(tmp_path, monkeypatch):
    recorder = HostTimelineRecorder(tmp_path / "timeline")
    recorder.record(_snapshot(100))

    def fail_sync(fd):
        raise OSError("sync unavailable")

    monkeypatch.setattr(host_timeline.os, "fsync", fail_sync)
    observed = record_snapshot(recorder, _snapshot(115))
    assert observed.source("host_timeline").status == "error"
    assert "sync unavailable" in observed.source("host_timeline").detail


def test_timeline_marks_corruption_unknown_and_keeps_existing_bytes(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    path = folder / f"{BOOT}.jsonl"
    before = path.read_bytes() + b"{broken\n"
    path.write_bytes(before)
    result = read_timeline(folder)
    assert result["quality"] == "partial" and len(result["samples"]) == 1
    assert "ilegível" in result["reason"]
    assert path.read_bytes() == before
    missing = replace(_snapshot(120), sources=())
    recorder.record(missing)
    latest = json.loads(path.read_text().splitlines()[-1])
    assert latest["mem_available_kb"] is None


def test_timeline_energy_requires_valid_sources_and_preserves_old_schema(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    sample = replace(_snapshot(100), battery=BatteryInfo(
                         90, 'Discharging', voltage_uv=7_694_000,
                         current_ua=1_628_000), duration_s=.042,
                     external_power_online=False,
                     sources=_snapshot(100).sources +
                     (SourceQuality('battery', OK), SourceQuality('external_power', OK)))
    observed = record_snapshot(recorder, sample)
    assert observed.source('host_timeline').status == 'ok'
    row = read_timeline(folder)['samples'][-1]
    assert row['battery_percent'] == 90
    assert row['battery_status'] == 'Discharging'
    assert row['battery_voltage_uv'] == 7_694_000
    assert row['battery_current_ua'] == 1_628_000
    assert row['battery_power_uw'] is None
    assert row['external_power_online'] is False
    assert row['schema'] == 2 and row['mono_ns'] == 100_000_000_000
    assert row['collector_read_ms'] == 42
    assert 'battery' not in row['source_issues']
    assert 'external_power' not in row['source_issues']
    unknown = replace(sample, mono=115, sources=_snapshot(115).sources)
    record_snapshot(recorder, unknown)
    row = read_timeline(folder)['samples'][-1]
    assert row['battery_percent'] is None
    assert row['battery_voltage_uv'] is None
    assert row['external_power_online'] is None
    assert row['source_issues']['battery'] == 'missing'
    assert row['source_issues']['external_power'] == 'missing'
    old = {'boot_id': BOOT, 'at': row['at']}
    assert host_timeline._valid_sample(old)
    with (folder / f'{BOOT}.jsonl').open('a') as stream:
        stream.write(json.dumps(old) + '\n')
    historical = read_timeline(folder)['samples'][-1]
    assert historical == old  # no electrical or source-quality proof invented


def test_timeline_syncs_the_first_critical_reading_and_power_edges(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    timeline = folder / f"{BOOT}.jsonl"
    synced = []
    real_fsync = os.fsync

    def sync(fd):
        if timeline.exists() and os.path.samestat(timeline.stat(), os.fstat(fd)):
            synced.append(fd)
        real_fsync(fd)

    monkeypatch.setattr(host_timeline.os, "fsync", sync)

    def observe(mono, online, voltage, *, valid=True):
        snapshot = _snapshot(mono)
        status = "Charging" if online else "Discharging"
        extra_sources = (SourceQuality("battery", OK), SourceQuality("external_power", OK))
        recorder.record(replace(snapshot,
                                sources=snapshot.sources + (extra_sources if valid else ()),
                                external_power_online=online,
                                battery=BatteryInfo(54, status, voltage_uv=voltage,
                                                    voltage_min_design_uv=7_700_000)))

    observe(100, True, 8_500_000)
    observe(102, False, 6_500_000, valid=False)
    observe(105, False, 6_560_000)
    observe(106, False, 6_510_000)
    observe(107, False, 7_050_000)  # still in attention, so the episode stays open
    observe(108, False, 6_560_000)
    observe(109, False, 7_500_000)  # valid recovery rearms even between writes
    observe(110, False, 6_620_000)
    observe(111, True, 8_500_000)
    observe(126, True, 8_500_000)

    report = read_timeline(folder)
    assert report["quality"] == "ok"
    assert [row["mono_ns"] // 10**9 for row in report["samples"]] == [100, 105, 110, 111, 126]
    assert [row.get("power_events", []) for row in report["samples"]] == [
        [], ["battery-voltage-critical", "external-power-disconnected"],
        ["battery-voltage-critical"], ["external-power-connected"], [],
    ]
    assert len(synced) == 5  # every recorded sample, including the three power events
    critical = report["samples"][1]
    assert critical["battery_voltage_uv"] == 6_560_000
    assert critical["battery_voltage_min_design_uv"] == 7_700_000
    summary = summarize_boot_timeline(folder, BOOT)
    assert summary["last_power_event"]["power_events"] == ["external-power-connected"]
    assert summary["last"]["power_events"] is None


def test_timeline_rejects_new_schema_with_wrong_boot_or_electrical_quality(tmp_path):
    folder = tmp_path / 'timeline'
    HostTimelineRecorder(folder).record(_snapshot(100))
    path = folder / f'{BOOT}.jsonl'
    original = json.loads(path.read_text())
    mismatched = dict(original, boot_id='c325bc6f-a6f8-4093-8b2d-5c10008de2e5')
    bad_power = dict(original, battery_voltage_uv=8_000_000)
    unsupported_event = dict(original, power_events=["external-power-disconnected"])
    unknown_schema = dict(original, schema=99)
    path.write_text('\n'.join(json.dumps(row) for row in
                      (original, mismatched, bad_power, unsupported_event, unknown_schema)) + '\n')
    report = read_timeline(folder)
    assert report['quality'] == 'partial'
    assert len(report['samples']) == 1
    assert '4 amostra(s) ilegível(is)' in report['reason']


def test_timeline_limit_is_visible_and_write_failure_reaches_snapshot(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    path = folder / f"{BOOT}.jsonl"
    original = path.read_bytes()
    monkeypatch.setattr(host_timeline, '_PER_BOOT_LIMIT', len(original))
    report = read_timeline(folder, active_boot_id=BOOT)
    assert report['quality'] == 'ok'
    assert report['capacity']['at_limit'] is True
    assert report['capacity']['near_limit'] is True
    observed = record_snapshot(recorder, _snapshot(115))
    assert observed.source('host_timeline').status == 'error'
    assert 'cheio' in observed.source('host_timeline').detail
    assert path.read_bytes() == original


def test_capacity_warns_before_history_stops_without_rotating_any_bytes(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    path = folder / f"{BOOT}.jsonl"
    original = path.read_bytes()
    monkeypatch.setattr(host_timeline, '_PER_BOOT_LIMIT', len(original) * 100 // 90)
    report = read_timeline(folder, active_boot_id=BOOT)
    assert report['capacity']['near_limit'] is True
    assert report['capacity']['at_limit'] is False
    assert path.read_bytes() == original


def test_short_thermal_spike_reaches_history_between_pulses(tmp_path, monkeypatch):
    for saturated in (False, True):
        folder = tmp_path / str(saturated) / "timeline"
        recorder = HostTimelineRecorder(folder)

        def pulse(mono, celsius):
            recorder.record(replace(_snapshot(mono), jupiter=True,
                                    temperature_c=celsius, thermal_passive_c=100))

        pulse(100, 69)
        with monkeypatch.context() as patch:
            if saturated:
                patch.setattr(host_timeline, "_TOTAL_LIMIT", (folder / f"{BOOT}.jsonl").stat().st_size)
            pulse(105, 93)
            pulse(110, 94)
            pulse(111, 74)
            pulse(112, 90)  # No extra sync for a bouncing signal.
            pulse(120, 70)
            pulse(165, 68)
            pulse(170, 90)
        report = read_timeline(folder, boot_id=BOOT, include_rolling=True)
        assert [row["temperature_c"] for row in report["samples"]] == [69, 93, 70, 68, 90]
        assert report["quality"] == ("partial" if saturated else "ok")


def test_heat_trigger_requires_the_sensor_and_a_proven_limit(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    hot = replace(_snapshot(105), temperature_c=94, jupiter=True)
    recorder.record(hot)
    recorder.record(replace(hot, mono=106, thermal_passive_c=100, temperature_sensor=""))
    recorder.record(replace(hot, mono=107, thermal_passive_c=100, sources=()))
    recorder.record(replace(hot, mono=108, thermal_passive_c=95, temperature_c=85))
    assert [r["temperature_c"] for r in read_timeline(folder)["samples"]] == [81, 85]


def test_thermal_window_retains_peak_when_full_timeline_cannot_record(tmp_path, monkeypatch):
    from folego.adapters import thermal_window

    folder = tmp_path / "timeline"
    monkeypatch.setattr(thermal_window, "_path", lambda: tmp_path / "thermal-window.json")
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    path = folder / f"{BOOT}.jsonl"
    original = path.read_bytes()
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", len(original))
    recorder.record(replace(_snapshot(115), temperature_c=95))
    HostTimelineRecorder(folder).record(_snapshot(130))
    assert recorder.last_error and path.read_bytes() == original
    assert thermal_window.recent(_snapshot(135)) == {"quality": "ok", "peak_c": 95, "age_s": 5}
    assert thermal_window.recent(_snapshot(240))["quality"] == "stale"
    assert thermal_window.recent(_snapshot(400))["quality"] == "missing"


def test_old_overflow_stays_readable_and_archive_resumes_collection(tmp_path, monkeypatch):
    from folego.actions.disk import timeline_archive
    from folego.orchestration import Coordinator, Outcome
    from folego.orchestration.journal import Journal

    boot_two = "c325bc6f-a6f8-4093-8b2d-5c10008de2e5"
    boot_three = "1bb584fe-e43b-4598-8323-6f1133dd9b75"
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100, BOOT))
    recorder.record(_snapshot(110, boot_two))
    source = folder / f"{BOOT}.jsonl"
    before = source.read_bytes()
    monkeypatch.setattr(host_timeline, "_MAX_FILES", 1)
    monkeypatch.setattr(timeline_archive, "_MAX_FILES", 1)
    assert read_timeline(folder, boot_id=BOOT)["quality"] == "partial"
    recorder.record(_snapshot(130, boot_three))
    assert recorder.last_error

    monkeypatch.setattr(timeline_archive, "read_boot_id", lambda: boot_two)
    monkeypatch.setattr(timeline_archive, "read_mountinfo", lambda _root: [
        {"mount": str(tmp_path), "source": "/dev/test", "type": "ext4", "mount_id": "1"},
    ])
    coordinator = Coordinator(journal=Journal(tmp_path / "operations.jsonl"),
                              lock_path=tmp_path / "coordinator.lock")
    plan = timeline_archive.review(folder, BOOT)
    result = timeline_archive.archive(folder, plan, coordinator)
    assert result.outcome == Outcome.OK
    assert not source.exists()
    target = host_timeline.archive_directory(folder) / source.name
    assert target.read_bytes() == before
    assert read_timeline(folder, boot_id=BOOT)["samples"][0]["boot_id"] == BOOT
    assert timeline_archive.archive(folder, plan, coordinator) == result
    recorder.record(_snapshot(145, boot_three))
    assert recorder.last_error
    assert not (folder / f"{boot_three}.jsonl").exists()

    monkeypatch.setattr(timeline_archive, "read_boot_id", lambda: boot_three)
    plan = timeline_archive.review(folder, boot_two)
    assert timeline_archive.archive(folder, plan, coordinator).outcome == Outcome.OK
    recorder.record(_snapshot(150, boot_three))
    assert not recorder.last_error
    assert read_timeline(folder, boot_id=boot_three)["quality"] == "ok"


def test_boot_summary_bounds_read_and_marks_absent_boot_unknown(tmp_path):
    folder = tmp_path / 'timeline'
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    recorder.record(_snapshot(115))
    path = folder / f'{BOOT}.jsonl'
    # Enough valid rows to cross the 64 KiB window without writing to the host.
    original = path.read_bytes().splitlines()
    path.write_bytes((original[0] + b'\n') * 170 + original[1] + b'\n')
    summary = summarize_boot_timeline(folder, BOOT)
    assert summary['quality'] == 'ok'
    assert summary['window_limited'] is True
    assert summary['last']['mono_ns'] == 115_000_000_000
    assert summary['last']['psi_mem_avg60'] == 0.1
    assert summary['recent_max_interval_s'] == 15
    assert summary['recent_samples'] == 80
    assert summarize_boot_timeline(folder, 'c325bc6f-a6f8-4093-8b2d-5c10008de2e5')[
        'quality'] == 'missing'


def test_boot_summary_keeps_invalid_last_line_visible(tmp_path):
    folder = tmp_path / 'timeline'
    HostTimelineRecorder(folder).record(_snapshot(100))
    path = folder / f'{BOOT}.jsonl'
    with path.open('ab') as stream:
        stream.write(b'{interrupted\n')
    summary = summarize_boot_timeline(folder, BOOT)
    assert summary['quality'] == 'partial'
    assert summary['last']['mono_ns'] == 100_000_000_000
    assert 'ilegível' in summary['reason']


def test_boot_summary_never_calls_an_incomplete_tail_empty(tmp_path):
    folder = tmp_path / 'timeline'
    HostTimelineRecorder(folder).record(_snapshot(100))
    path = folder / f'{BOOT}.jsonl'
    path.write_bytes(b'x' * 70000 + b'\n')
    summary = summarize_boot_timeline(folder, BOOT)
    assert summary['quality'] == 'unknown'
    assert summary['last'] is None
    assert 'sem linha completa' in summary['reason']


def test_boot_summary_compares_only_adjacent_final_discharge_readings(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    for mono, voltage in [(100, 8_056_000), (119.542, 7_736_000)]:
        s = _snapshot(mono)
        recorder.record(replace(s, external_power_online=False,
                                sources=s.sources + (SourceQuality("external_power", OK),
                                                     SourceQuality("battery", OK)),
                                battery=BatteryInfo(94, "Discharging", voltage_uv=voltage)))
    path = folder / f"{BOOT}.jsonl"
    first, last = map(json.loads, path.read_text().splitlines())

    def change():
        return summarize_boot_timeline(folder, BOOT)["last_discharge_change"]

    assert change() == {"from_uv": 8_056_000, "to_uv": 7_736_000, "interval_s": 19.542,
                        "from_at": first["at"], "to_at": last["at"]}
    for patch in ({"external_power_online": None}, {"external_power_online": True},
                  {"source_issues": {"external_power": "partial"}},
                  {"battery_status": "Charging"}, {"battery_voltage_uv": None},
                  {"power_events": ["external-power-disconnected"]},
                  {"mono_ns": first["mono_ns"]}, {"mono_ns": first["mono_ns"] + 31 * 10**9},
                  {"at": first["at"]}, {"schema": 1}):
        path.write_text(json.dumps(first) + "\n" + json.dumps(last | patch) + "\n")
        assert change() is None
    path.write_text(json.dumps(first) + "\n{incompleta\n" + json.dumps(last) + "\n")
    assert change() is None


def test_temperature_trips_in_boot_summary_require_an_identified_healthy_sensor(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    sample = replace(_snapshot(100), thermal_passive_c=100, thermal_critical_c=105)
    recorder.record(sample)
    last = summarize_boot_timeline(folder, BOOT)["last"]
    assert (last["temperature_sensor"], last["thermal_passive_c"], last["thermal_critical_c"]) == (
        "acpitz", 100, 105)
    recorder.record(replace(sample, mono=115, temperature_sensor=None))
    assert summarize_boot_timeline(folder, BOOT)["last"]["thermal_passive_c"] is None


def test_fallback_only_encodes_once_and_commits_the_measured_bytes(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    sample = host_timeline._sample(_snapshot(100))
    written = []
    encode = json.dumps

    def counted(data, **kwargs):
        value = encode(data, **kwargs)
        written.append(value.encode())
        return value

    monkeypatch.setattr(host_timeline.json, "dumps", counted)
    assert host_timeline._save_tail(folder, sample) == [sample]
    assert written == [host_timeline._tail_path(folder).read_bytes()]
    assert len(written[0]) < len(encode(json.loads(written[0]), ensure_ascii=False).encode())


def test_saturated_archive_has_a_bounded_private_tail_across_reboots(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    for mono in range(100, 300, 15):
        recorder.record(_snapshot(mono))
    assert recorder.last_error and not list(folder.iterdir())
    tail = host_timeline._tail_path(folder)
    assert tail.stat().st_mode & 0o777 == 0o600
    next_boot = "c325bc6f-a6f8-4093-8b2d-5c10008de2e5"
    HostTimelineRecorder(folder).record(_snapshot(20, next_boot))
    report = read_timeline(folder, boot_id=BOOT)
    assert report["quality"] == "partial" and len(report["samples"]) == 6
    assert summarize_boot_timeline(folder, BOOT)["last"]["mono_ns"] == 295 * 10**9
    assert read_timeline(folder, active_boot_id=next_boot)["samples"][-1]["boot_id"] == next_boot
    tail.write_text('{"schema": 500}')
    recorder.record(_snapshot(340))
    assert "indisponível" in recorder.last_error and tail.read_text() == '{"schema": 500}'


def test_cpu_frequency_coverage_is_explicit(tmp_path):
    from folego.core.sysfs import cpu_frequencies
    folder = tmp_path / "devices/system/cpu/cpu0/cpufreq"
    folder.mkdir(parents=True)
    (folder / "scaling_cur_freq").write_text("1400000")
    assert cpu_frequencies(tmp_path, 1) == (1400000,)
    assert cpu_frequencies(tmp_path, 2) is None
    (folder / "scaling_cur_freq").write_text("0")
    assert cpu_frequencies(tmp_path, 1) is None


def test_priority_load_sample_is_synced_between_periodic_samples(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    for now in (105, 110):
        recorder.record(replace(_snapshot(now), cpu_busy_frac=.97, process_scan_ms=2155))
    rows = read_timeline(folder, boot_id=BOOT)["samples"]
    assert len(rows) == 2
    assert rows[-1]["load_event"] == "expensive_inventory_under_load"
    assert rows[-1]["mono_ns"] == 105 * 10**9


def test_remaining_bytes_and_cadence_after_fallback(tmp_path, monkeypatch):
    folder = tmp_path / "timeline"
    rec = HostTimelineRecorder(folder)
    rec.record(_snapshot(80))
    actual = (folder / f"{BOOT}.jsonl").stat().st_size
    calls = []
    original = host_timeline._entries
    with monkeypatch.context() as m:
        m.setattr(host_timeline, "_TOTAL_LIMIT", actual + 47)
        m.setattr(host_timeline, "_entries", lambda *a: calls.append(1) or original(*a))
        for mono in range(100, 156, 5):
            rec.record(_snapshot(mono))
        assert len(calls) == 4
        report = read_timeline(folder, active_boot_id=BOOT)
        cap = report["capacity"]
        assert cap["at_limit"] and cap["remaining_bytes"] == 47 < cap["last_row_bytes"]
        assert [r["mono_ns"] // 10**9 for r in report["samples"]] == [80, 100, 115, 130, 145]
    rec.record(_snapshot(160))
    assert not rec.last_error
    report = read_timeline(folder, active_boot_id=BOOT)
    assert not report["capacity"]["at_limit"]
    assert report["samples"][-1]["mono_ns"] == 160 * 10**9


def test_incident_is_private_immutable_and_survives_tail_rollover(tmp_path, monkeypatch):
    from folego.adapters import host_incidents as incidents
    folder = tmp_path / "timeline"
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    item = {"end": "inconclusive", "journal_tail": {"mono_us": 9}}
    assert incidents.incident(folder, BOOT, item)["state"] == "missing"
    assert incidents.incident(folder, BOOT, item | {"end": "unknown"}, record=True)["state"] == "missing"
    assert incidents.incident(folder, BOOT, item, record=True)["state"] == "saved"
    path = incidents._path(folder, BOOT)
    inode = path.stat().st_ino
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert incidents.incident(folder, BOOT, item, record=True)["state"] == "saved"
    assert path.stat().st_ino == inode
    monkeypatch.setattr(incidents, "MAX_REPORTS", 1)
    for boot in ["a" * 8 + BOOT[8:], "b" * 8 + BOOT[8:]]:
        recorder.record(_snapshot(125, boot))
        assert incidents.incident(folder, boot, item, record=True)["state"] == "unknown"
    report = read_timeline(folder, boot_id=BOOT)
    assert report["quality"] == "partial" and report["samples"][0]["boot_id"] == BOOT
    raw = path.read_bytes().replace(b'"mono_us":9', b'"mono_us":8')
    path.write_bytes(raw)
    assert incidents.incident(folder, BOOT, item, record=True)["state"] == "unknown"
    assert read_timeline(folder, boot_id=BOOT)["quality"] == "unknown"
    assert path.read_bytes() == raw


def test_saved_tail_outlives_two_boot_rollover_even_with_an_older_jsonl(tmp_path, monkeypatch):
    from folego.adapters.host_incidents import incident
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder)
    recorder.record(_snapshot(100))
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", (folder / f"{BOOT}.jsonl").stat().st_size + 47)
    recorder.record(_snapshot(115))
    item = {"end": "inconclusive", "journal_tail": {"mono_us": 100000000}}
    assert incident(folder, BOOT, item, record=True)["state"] == "saved"
    for prefix in "ab":
        recorder.record(_snapshot(50, prefix * 8 + BOOT[8:]))
    result = read_timeline(folder, boot_id=BOOT)
    assert result["quality"] == "partial"
    assert result["incident"]["journal_tail"] == item["journal_tail"]
    assert [r["mono_ns"] // 10**9 for r in result["samples"]] == [100, 115]


def test_preserve_quarter_hour_after_both_rotations_without_expanding_safety_reads(tmp_path, monkeypatch):
    from folego.adapters import host_incidents as incidents, timeline_window as pages
    folder = tmp_path / "timeline"
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    monkeypatch.setattr(pages, "PAGES", 12)
    recorder = HostTimelineRecorder(folder)
    for index in range(66):
        recorder.record(_snapshot(100 + 15*index))
    item = {"end": "inconclusive", "journal_tail": {"mono_us": 1100000000}}
    saved = incidents.incident(folder, BOOT, item, record=True)
    assert saved["context"]["count"] == 61 and saved["context"]["span_s"] == 900
    path = incidents._path(folder, BOOT, context=True)
    initial = path.read_bytes()
    assert len(initial) <= incidents.CONTEXT_BYTES and stat.S_IMODE(path.stat().st_mode) == 0o600
    assert incidents.incident(folder, BOOT, item, record=True) == saved
    assert path.read_bytes() == initial
    for prefix in "bc":
        for i in range(37):
            recorder.record(_snapshot(100 + 15*i, prefix * 8 + BOOT[8:]))
    basic = read_timeline(folder, boot_id=BOOT, tail_bytes=65536)
    assert len(basic["samples"]) == 6
    report = read_timeline(folder, boot_id=BOOT, include_rolling=True)
    assert [r["mono_ns"] // 10**9 for r in report["samples"]] == list(range(175, 1076, 15))
    assert report["quality"] == "partial"
    assert len(read_timeline(folder, boot_id=BOOT, limit=3, include_rolling=True)["samples"]) == 3
    bad = initial.replace(b'"temperature_c":81', b'"temperature_c":66')
    assert bad != initial
    path.write_bytes(bad)
    assert incidents.incident(folder, BOOT, item, record=True)["context"]["state"] == "unknown"
    report = read_timeline(folder, boot_id=BOOT, include_rolling=True)
    assert report["context"]["state"] == "unknown" and len(report["samples"]) == 6
    assert path.read_bytes() == bad


def test_late_upgrade_recovers_previous_boot_behind_over_an_hour_of_current_pages(
        tmp_path, monkeypatch):
    from folego.adapters import host_incidents as incidents, timeline_window as pages
    folder = tmp_path / "timeline"
    folder.mkdir(mode=0o700)
    next_boot = "b" * 8 + BOOT[8:]
    item = {"end": "inconclusive", "journal_tail": {}}
    writer = pages.PageWriter(folder)
    # Six readings per page. A previous version already kept the short tail.
    for i in range(14):
        batch = [host_timeline._sample(_snapshot(100 + 15*(6*i+j))) for j in range(6)]
        writer.record(batch)
    path = incidents._path(folder, BOOT)
    incidents._store(folder, BOOT, {"boot_id": BOOT, "samples": batch})
    before = path.read_bytes()
    for i in range(42):
        writer.record([host_timeline._sample(_snapshot(30 + 15*(6*i+j), next_boot))
                       for j in range(6)])
    assert not writer.error
    seen = []
    load = pages._load

    def observe(sequence, path):
        seen.append(sequence)
        return load(sequence, path)

    monkeypatch.setattr(pages, "_load", observe)
    result = incidents.incident(folder, BOOT, item, record=True)
    assert result["context"] == {"state": "saved", "count": 61, "span_s": 900, "gaps": 0}
    assert len(seen) <= 42 + 11, "stop once the preceding quarter hour has been verified"
    data = incidents.load(folder, BOOT, context=True)
    assert {r["boot_id"] for r in data["samples"]} == {BOOT}
    assert data["samples"][-1] == batch[-1] and path.read_bytes() == before
    seen.clear()
    assert incidents.incident(folder, BOOT, item, record=True) == result
    assert not seen


def test_context_respects_read_only_missing_and_fully_populated_timeline(tmp_path):
    from folego.adapters import host_incidents as incidents
    folder = tmp_path / "timeline"
    rec = HostTimelineRecorder(folder)
    for i in range(10):
        rec.record(_snapshot(100 + 15*i))
    item = {"end": "inconclusive", "journal_tail": {}}
    path = incidents._path(folder, BOOT, context=True)
    assert incidents.incident(folder, BOOT, item)["state"] == "missing" and not path.exists()
    assert incidents.incident(folder, BOOT, item, record=True)["context"]["count"] == 10
    assert path.exists()
    path.unlink()
    outside = tmp_path / "unrelated"
    outside.write_bytes(b"untouched")
    path.symlink_to(outside)
    result = incidents.incident(folder, BOOT, item, record=True)
    assert result["state"] == "saved" and result["context"]["state"] == "unknown"
    assert outside.read_bytes() == b"untouched"


def test_rolling_pages_recover_after_restart_and_wrap_without_touching_archive(tmp_path, monkeypatch):
    from folego.adapters import timeline_window as window
    folder = tmp_path / "timeline"
    rec = HostTimelineRecorder(folder)
    rec.record(_snapshot(80))
    path = folder / f"{BOOT}.jsonl"
    original = path.read_bytes()
    monkeypatch.setattr(window, "PAGES", 3)
    with monkeypatch.context() as patch:
        patch.setattr(host_timeline, "_TOTAL_LIMIT", len(original))
        for index in range(26):
            if index == 13:
                rec = HostTimelineRecorder(folder)
            rec.record(_snapshot(100 + 15 * index))
        assert path.read_bytes() == original
        pages = list(window.directory(folder).iterdir())
        assert len(pages) == 3
        assert all(p.stat().st_size <= 65536 and stat.S_IMODE(p.stat().st_mode) == 0o600 for p in pages)
        result = read_timeline(folder, active_boot_id=BOOT, include_rolling=True)
        assert result["quality"] == "partial" and result["capacity"]["at_limit"]
        assert result["capacity"]["rolling"]["pages"] == 3
        assert [r["mono_ns"] // 10**9 for r in result["samples"]] == (
            [80] + [100 + 15*i for i in range(6, 26)])
        assert len(read_timeline(folder, boot_id=BOOT, limit=4, include_rolling=True)["samples"]) == 4
        # Incident capture and agent decisions still have their original read budgets.
        assert len(read_timeline(folder, boot_id=BOOT, tail_bytes=65536)["samples"]) == 7
    rec.record(_snapshot(500))
    report = read_timeline(folder, active_boot_id=BOOT, include_rolling=True)
    assert not report["capacity"]["at_limit"]
    assert report["samples"][-1]["mono_ns"] == 500 * 10**9
    assert len({r["mono_ns"] for r in report["samples"]}) == 22


def test_rolling_corruption_is_preserved_with_independent_emergency_tail(tmp_path, monkeypatch):
    from folego.adapters import timeline_window as window
    folder = tmp_path / "timeline"
    monkeypatch.setattr(window, "PAGES", 1)
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    rec = HostTimelineRecorder(folder)
    for i in range(6):
        rec.record(_snapshot(100 + i*15))
    page, = window.directory(folder).iterdir()
    bad = page.read_bytes().replace(b'"temperature_c":81', b'"temperature_c":77')
    assert bad != page.read_bytes()
    page.write_bytes(bad)
    for i in range(6, 12):
        rec.record(_snapshot(100 + i*15))
    assert page.read_bytes() == bad and "rotativa indisponível" in rec.last_error
    report = read_timeline(folder, boot_id=BOOT, include_rolling=True)
    assert report["quality"] == "partial" and report["capacity"]["rolling"]["state"] == "unknown"
    assert report["samples"][-1]["mono_ns"] == 265 * 10**9
    assert all(row["temperature_c"] == 81 for row in report["samples"])


def test_rolling_pages_keep_boot_ids_separate_and_reject_links(tmp_path, monkeypatch):
    from folego.adapters import timeline_window as window
    folder = tmp_path / "timeline"
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    rec = HostTimelineRecorder(folder)
    for boot in (BOOT, "a"*8 + BOOT[8:], "b"*8 + BOOT[8:]):
        for i in range(6):
            rec.record(_snapshot(100 + i*15, boot))
    report = read_timeline(folder, boot_id=BOOT, include_rolling=True)
    assert len(report["samples"]) == 6 and all(row["boot_id"] == BOOT for row in report["samples"])
    target = tmp_path / "unrelated"
    target.write_text("personal")
    (window.directory(folder) / "unknown").symlink_to(target)
    for i in range(6, 12):
        rec.record(_snapshot(100 + i*15, boot))
    assert "rotativa indisponível" in rec.last_error and target.read_text() == "personal"


def test_cli_timeline_reads_rolling_pages_with_a_bounded_limit(tmp_path, monkeypatch, capsys):
    import pytest
    from folego import cli, paths
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    recorder = HostTimelineRecorder(paths.host_timeline_dir())
    for index in range(13):
        recorder.record(_snapshot(100 + index * 15))
    parser = cli.build_parser()
    args = parser.parse_args(["disk", "timeline", "--boot-id", BOOT, "--samples", "10", "--json"])
    cli._cmd_host_timeline(args)
    report = json.loads(capsys.readouterr().out)
    assert report["quality"] == "partial" and report["effect"] == "none"
    assert len(report["samples"]) == 10 and report["capacity"]["rolling"]["pages"] == 2
    for count in ("0", "577"):
        with pytest.raises(SystemExit):
            parser.parse_args(["disk", "timeline", "--samples", count])


def _deck_sample(mono, *, online=True, pd=None, rpm=2800, khz=1400000):
    original = _snapshot(mono)
    if pd is None:
        pd = {"state": "unbound" if online else "offline"}
    return replace(original, jupiter=True, usb_pd=pd, external_power_online=online,
                   fan_rpm=rpm, fan_sensor="steamdeck_hwmon · fan1",
                   fan_status="measured" if rpm is not None else "fault",
                   cpu_frequency_khz=(khz,) * 7 + (1400000,),
                   sources=original.sources + (SourceQuality("external_power", OK),))


_CHANGED = {"state": "confirmed", "voltage_mv": 9000, "current_ma": 3000, "power_w": 27,
            "previous": {"voltage_mv": 15000, "current_ma": 3000}}


def test_deck_history_preserves_neighbours_even_in_fallback(tmp_path, monkeypatch):
    for saturated in (False, True):
        for kind, edge in enumerate(({"pd": _CHANGED}, {"rpm": None}, {"khz": 400000}, {"online": False})):
            directory = tmp_path / f"{saturated}-{kind}" / "timeline"
            recorder = HostTimelineRecorder(directory, interval_s=60)
            with monkeypatch.context() as patch:
                if saturated:
                    patch.setattr(host_timeline, "_TOTAL_LIMIT", 0)
                recorder.record(_deck_sample(100))
                recorder.record(_deck_sample(105, rpm=3210))
                recorder.record(_deck_sample(110, **edge))
                recorder.record(_deck_sample(115, **({"online": False} if kind == 3 else {})))
                recorder.record(_deck_sample(120, **({"online": False} if kind == 3 else {})))
            report = read_timeline(directory, boot_id=BOOT, include_rolling=True)
            assert report["quality"] == ("partial" if saturated else "ok")
            rows = report["samples"]
            assert [r["mono_ns"] // 10**9 for r in rows] == [100, 105, 110, 115]
            assert rows[1]["fan_rpm"] == 3210 and rows[1]["source_issues"]["processes"] != OK
            if kind == 0:
                assert rows[2]["usb_pd"] == _CHANGED
                assert summarize_boot_timeline(directory, BOOT)["last_power_event"]["usb_pd"] == _CHANGED
            if kind == 3:
                assert rows[2]["power_events"] == ["external-power-disconnected"]


def test_deck_does_not_link_across_pauses_or_sync_each_floor_sample(tmp_path):
    folder = tmp_path / "timeline"
    recorder = HostTimelineRecorder(folder, interval_s=90)
    recorder.record(_deck_sample(100))
    recorder.record(_deck_sample(105))
    for t in range(127, 170, 5):
        recorder.record(_deck_sample(t, khz=400000 if t % 3 else 1200000))
    assert [r["mono_ns"] // 10**9 for r in read_timeline(folder)["samples"]] == [100, 127, 132]


def test_deck_fan_and_floor_use_short_bounded_burst_in_saturated_history(tmp_path, monkeypatch):
    monkeypatch.setattr(host_timeline, "_TOTAL_LIMIT", 1)
    folder = tmp_path / "timeline"
    rec = HostTimelineRecorder(folder, interval_s=90)
    rec.record(_deck_sample(100))
    rec.record(_deck_sample(105))
    for t in range(110, 170, 5):
        rec.record(replace(_deck_sample(t, khz=400000), fan_flagged=True))
    rows = read_timeline(folder, boot_id=BOOT, include_rolling=True)["samples"]
    assert [r["mono_ns"] // 10**9 for r in rows] == [100, 105, 110, 115, 120, 125]
    assert all(r["fan_flag"] for r in rows[2:])
    assert rows[-1]["source_issues"]["processes"] == "missing"
    assert "consumers" not in rows[-1] and rows[-1]["agents"] is None


def test_deck_fan_flag_standalone_honours_pause_and_avoids_a_write_storm(tmp_path):
    folder = tmp_path / "timeline"
    rec = HostTimelineRecorder(folder, interval_s=90)
    for t in range(100, 160, 5):
        rec.record(replace(_deck_sample(t), fan_flagged=bool(t%10)))
    rows = read_timeline(folder)["samples"]
    assert [r["mono_ns"] // 10**9 for r in rows] == [100, 105, 110]
    rec.record(replace(_deck_sample(175, khz=400000), fan_flagged=True))
    rec.record(_deck_sample(204))
    assert read_timeline(folder)["samples"][-1]["mono_ns"] == 175 * 10**9


def test_untrusted_deck_readings_never_become_negotiated_watts():
    from folego.core.workload_history import fan_text
    row = host_timeline.signal_sample(_deck_sample(100, pd=_CHANGED))
    assert host_timeline._valid_sample(row)
    assert "9 V" in fan_text(row) and "3 A" in fan_text(row) and "45 → 27 W" in fan_text(row)
    for broken in ({"usb_pd": None}, {"usb_pd": {**_CHANGED, "power_w": 45}},
                   {"usb_pd": {**_CHANGED, "current_ma": True}},
                   {"usb_pd": {"state": "pending", "power_w": 27}},
                   {"usb_pd": {**_CHANGED, "previous": {"voltage_mv": 0, "current_ma": 100}}},
                   {"external_power_online": False}, {"source_issues": {"external_power": "error"}},
                   {"jupiter": False}):
        assert not host_timeline._valid_sample({**row, **broken})
    assert host_timeline._valid_sample({k: v for k, v in row.items() if k != "usb_pd"})
    assert host_timeline.signal_sample(_deck_sample(115, pd={"state": "bad"}))["usb_pd"] == {
        "state": "unknown"}
