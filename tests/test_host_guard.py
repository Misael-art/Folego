"""Host guards use bounded evidence and never turn a gap into healthy."""
import json
import re
import time

import pytest

from folego.adapters.host_guard import HostObserver, _boots, _ntfs_events, _services
from folego.adapters.host_timeline import HostTimelineRecorder
from folego.core.host_guard import PressureAlertTracker, ThermalTracker
from folego.core.snapshot import ERROR, OK, MemInfo, Pressure, Snapshot, SourceQuality
from folego.core.sysfs import read_thermal_trips

BOOT = "167c36b6-b7ae-4097-877b-3ab2a96d8b88"


def _pressure_sample(mono, *, cpu=30, memory=None, io=None, status=OK, boot_id=BOOT):
    sources = [SourceQuality("pressure_cpu", status)]
    if memory is not None:
        sources.append(SourceQuality("pressure_memory", OK))
    if io is not None:
        sources.append(SourceQuality("pressure_io", OK))
    return Snapshot(ts=1_700_000_000 + mono, mono=mono, boot_id=boot_id,
                    mem=None, swap_used_kb=0, swap_total_kb=0,
                    pressure_memory=Pressure(memory, memory, memory, 0) if memory is not None else None,
                    pressure_io=Pressure(io, io, io, 0) if io is not None else None,
                    pressure_cpu=Pressure(cpu, cpu, cpu, 0), load=None,
                    apps=(), self_rss_kb=0,
                    sources=tuple(sources))


def test_pressure_alert_requires_fresh_continuous_source_and_bounds_repetition():
    tracker = PressureAlertTracker()
    assert tracker.observe(_pressure_sample(100), now_mono=100) is None
    assert tracker.observe(_pressure_sample(110), now_mono=110) is None
    alert = tracker.observe(_pressure_sample(115), now_mono=115)
    assert alert["kind"] == "cpu" and alert["source"] == "pressure_cpu"
    assert alert["value"] == 30 and alert["window_s"] == 60
    assert tracker.observe(_pressure_sample(120), now_mono=120) is None
    assert tracker.observe(_pressure_sample(415), now_mono=415) is None  # gap
    assert tracker.observe(_pressure_sample(430), now_mono=430) is not None


def test_pressure_alert_unknown_and_recovery_never_bypass_repeat_limit():
    tracker = PressureAlertTracker()
    tracker.observe(_pressure_sample(100), now_mono=100)
    assert tracker.observe(_pressure_sample(115), now_mono=115)
    assert tracker.observe(_pressure_sample(130, status=ERROR), now_mono=130) is None
    assert tracker.observe(_pressure_sample(145), now_mono=145) is None
    assert tracker.observe(_pressure_sample(160), now_mono=160) is None
    assert tracker.observe(_pressure_sample(175, cpu=10), now_mono=175) is None
    assert tracker.observe(_pressure_sample(190, cpu=10), now_mono=190) is None
    assert tracker.observe(_pressure_sample(205), now_mono=205) is None
    assert tracker.observe(_pressure_sample(220), now_mono=220) is None
    assert tracker.observe(_pressure_sample(235), now_mono=260) is None  # stale
    other = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    assert tracker.observe(_pressure_sample(240, boot_id=other), now_mono=240) is None
    assert tracker.observe(_pressure_sample(255, boot_id=other), now_mono=255)


def test_pressure_alert_combines_simultaneous_sources_without_popup_burst():
    tracker = PressureAlertTracker()
    tracker.observe(_pressure_sample(100, memory=6, io=12), now_mono=100)
    alert = tracker.observe(_pressure_sample(115, memory=6, io=12), now_mono=115)
    assert alert['kind'] == 'memory'
    assert alert['also'] == [{'kind': 'io', 'value': 12},
                             {'kind': 'cpu', 'value': 30}]
    assert tracker.observe(_pressure_sample(120, memory=6, io=12), now_mono=120) is None


def test_pressure_alert_remains_visible_until_recovery_and_unknown_is_explicit():
    tracker = PressureAlertTracker()
    tracker.observe(_pressure_sample(100), now_mono=100)
    tracker.observe(_pressure_sample(115), now_mono=115)
    assert tracker.visible_status() == [{"kind": "cpu", "state": "high", "value": 30}]
    tracker.observe(_pressure_sample(120, status=ERROR), now_mono=120)
    assert tracker.visible_status() == [{"kind": "cpu", "state": "unknown", "value": None}]
    tracker.observe(_pressure_sample(125, cpu=10), now_mono=125)
    assert tracker.visible_status() == []


def test_service_inventory_uses_one_bounded_query_and_does_not_alert_disabled_units():
    calls = []
    def run(argv, timeout):
        calls.append((argv, timeout))
        if "show" in argv and "Id" in argv:
            return 0, ("Id=folego-performance.service\nLoadState=loaded\nUnitFileState=enabled\n"
                       "ActiveState=active\nSubState=running\nResult=success\nNRestarts=0\n\n"
                       "Id=codex-quota-panel.service\nLoadState=loaded\nUnitFileState=disabled\n"
                       "ActiveState=inactive\nSubState=dead\nResult=success\nNRestarts=0\n"), ""
        if "list-units" in argv:
            return 0, "", ""
        raise AssertionError(argv)
    result = _services(run, watched=(("folego-performance.service", "Fôlego"),
                                     ("codex-quota-panel.service", "SteamZero (legado)")))
    assert result["quality"] == "ok" and result["items"] == []
    assert [item["quality"] for item in result["inventory"]] == ["ok", "ok"]
    assert result["inventory"][1]["owner"] == "SteamZero (legado)"
    assert len(calls) == 2 and all(timeout <= 3 for _, timeout in calls)


def test_missing_service_inventory_is_partial_not_healthy():
    def run(argv, timeout):
        if "show" in argv and "Id" in argv:
            return 0, "", ""
        if "list-units" in argv:
            return 0, "", ""
        raise AssertionError(argv)
    result = _services(run, watched=(("folego-performance.service", "Fôlego"),))
    assert result["quality"] == "partial"
    assert result["inventory"][0]["quality"] == "unknown"
    assert result["items"] == []


def _host(tmp_path, *, mounts=1):
    proc = tmp_path / "proc"
    sys = tmp_path / "sys"
    (proc / "self").mkdir(parents=True)
    (proc / "sys/kernel/random").mkdir(parents=True)
    (proc / "sys/kernel/random/boot_id").write_text(BOOT + "\n")
    lines = ["36 25 0:28 / / rw - btrfs /dev/nvme0n1p2 rw"]
    lines.extend(f"40 25 0:30 / /mnt/card{i} rw - fuseblk /dev/mmcblk{i}p1 rw"
                 for i in range(mounts))
    (proc / "self/mountinfo").write_text("\n".join(lines) + "\n")
    stats = sys / "fs/btrfs/307f0ecc-3ad9-4619-893d-28454cad339a/devinfo/1/error_stats"
    stats.parent.mkdir(parents=True)
    stats.write_text("write_errs 0\nread_errs 0\nflush_errs 0\ncorruption_errs 6741\ngeneration_errs 0\n")
    return proc, sys, stats


def _run(argv, timeout):
    assert timeout <= 3
    if argv[0] == "journalctl" and "--since=-5min" in argv:
        return 0, "", ""
    if argv[0] == "systemctl" and "list-units" in argv:
        return 0, "codex-quota-panel.service loaded activating auto-restart\n", ""
    if argv[0] == "systemctl":
        return 0, "NRestarts=403\nActiveState=activating\nSubState=auto-restart\nResult=exit-code\n", ""
    if "--list-boots" in argv:
        return 0, ("IDX BOOT ID FIRST LAST\n"
                   " -1 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa Wed yesterday\n"
                   "  0 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb Thu today\n"), ""
    if "journalctl" == argv[0] and "-o" in argv and "json" in argv and "-n" in argv and "1" in argv:
        return 0, json.dumps({"_BOOT_ID": "a" * 32, "__REALTIME_TIMESTAMP": "1700000010000000",
                              "__MONOTONIC_TIMESTAMP": "120000000"}), ""
    if "systemd-logind.service" in argv:
        return 1, "", ""
    if "-k" in argv:
        assert "-g" in argv and "amdgpu" in argv[argv.index("-g") + 1]
        return 1, "", ""
    if "-g" in argv:
        assert "Corrupt index block signature" in argv[argv.index("-g") + 1]
        return 0, "\n".join(json.dumps({"MESSAGE": message,
                                        "__REALTIME_TIMESTAMP": "1000000000"})
                            for message in (
                                "ntfs_mst_post_read_fixup_warn",
                                "Corrupt index block signature: vcn 3 inode 382656")) + "\n", ""
    raise AssertionError(argv)


def test_btrfs_baseline_preserves_history_and_reports_new_errors(tmp_path):
    proc, sys, stats = _host(tmp_path)
    state = tmp_path / "state/host-guard.json"
    observer = HostObserver(proc_root=proc, sys_root=sys, state_path=state,
                            run=_run, record=True, clock=lambda: 1000)
    first = observer.observe()
    assert first["btrfs"][0]["trend"] == "unknown"
    assert state.exists()
    stats.write_text(stats.read_text().replace("corruption_errs 6741", "corruption_errs 6742"))
    second = observer.observe()
    assert second["btrfs"][0]["delta"]["corruption_errs"] == 1
    assert second["btrfs"][0]["recent_delta"]["corruption_errs"] == 1
    third = observer.observe()
    assert third["btrfs"][0]["trend"] == "stable"
    assert third["btrfs"][0]["recent_delta"]["corruption_errs"] == 1
    assert third["ntfs"]["count_10m"] == 2
    assert third["ntfs"]["index_inodes_10m"] == 1
    assert third["ntfs"]["index_blocks_10m"] == 1
    assert third["ntfs"]["mount"]["mount"] == "/mnt/card0"
    assert third["services"]["items"][0]["restarts"] == 403
    assert third["boots"]["previous_end"] == "inconclusive"
    assert third["boots"]["items"][0]["end"] == "inconclusive"


def test_corrupt_baseline_is_preserved_and_ambiguous_ntfs_is_not_attributed(tmp_path):
    proc, sys, _ = _host(tmp_path, mounts=2)
    state = tmp_path / "host-guard.json"
    state.write_text("{broken")
    before = state.read_bytes()
    result = HostObserver(proc_root=proc, sys_root=sys, state_path=state,
                          run=_run, record=True, clock=lambda: 1000).observe()
    assert result["baseline_quality"] == "unknown"
    assert result["btrfs"][0]["delta"] is None
    assert result["ntfs"]["mount"] is None
    assert state.read_bytes() == before


def test_stale_timeline_keeps_capacity_and_reports_missing_interval(tmp_path):
    proc, sys, _ = _host(tmp_path)
    folder = tmp_path / 'timeline'
    HostTimelineRecorder(folder).record(Snapshot(
        ts=1_700_000_000, mono=100, boot_id=BOOT, mem=None, swap_used_kb=0,
        swap_total_kb=0, pressure_memory=None, pressure_io=None,
        pressure_cpu=None, load=None, apps=(), self_rss_kb=0))
    result = HostObserver(proc_root=proc, sys_root=sys, timeline_dir=folder,
                          state_path=tmp_path / 'state.json', run=_run,
                          clock=lambda: 1_700_000_300).observe()
    assert result['timeline']['quality'] == 'stale'
    assert result['timeline']['last_boot_id'] == BOOT
    assert result['timeline']['capacity']['active_boot_bytes'] > 0


def test_boot_history_includes_bounded_local_evidence_and_missing_boot(tmp_path):
    proc, sys, _ = _host(tmp_path)
    folder = tmp_path / 'timeline'
    previous = 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'
    HostTimelineRecorder(folder).record(Snapshot(
        ts=1_700_000_000, mono=100, boot_id=previous, mem=None, swap_used_kb=0,
        swap_total_kb=0, pressure_memory=None, pressure_io=None,
        pressure_cpu=None, load=None, apps=(), self_rss_kb=0))
    observer = HostObserver(proc_root=proc, sys_root=sys, timeline_dir=folder,
                            state_path=tmp_path / 'state.json', run=_run,
                            clock=lambda: 1_700_000_300)
    report = observer.observe()
    assert report['boots']['items'][0]['timeline']['quality'] == 'ok'
    assert report['boots']['items'][0]['timeline']['last']['at']
    assert report['boots']['items'][0]['sample_to_journal_s'] == 20
    assert report['boots']['items'][0]['gap_clock'] == 'monotonic'
    assert report['boots']['items'][0]['journal_tail']['quality'] == 'ok'
    assert report['timeline']['quality'] == 'missing'  # current boot has no file
    assert report['observer_duration_ms'] >= 0

    (folder / f'{previous}.jsonl').unlink()  # disposable fixture only
    refreshed = HostObserver(proc_root=proc, sys_root=sys, timeline_dir=folder,
                             state_path=tmp_path / 'state.json', run=_run,
                             clock=lambda: 1_700_000_300).observe()
    assert refreshed['boots']['items'][0]['timeline']['quality'] == 'missing'
    assert refreshed['boots']['items'][0]['timeline']['last'] is None


def test_malformed_ntfs_journal_does_not_create_a_safe_count():
    mounts = [{"mount": "/mnt/card", "source": "/dev/mmcblk0p1", "type": "fuseblk"}]
    for payload in ("[]\n", '{"MESSAGE":"Corrupt index block signature: vcn 0 inode 1"}\n'):
        result = _ntfs_events(lambda argv, timeout: (0, payload, ""), mounts)
        assert result["quality"] == "unknown"
        assert result["count_10m"] is None


def test_boot_history_finds_logind_poweroff_beyond_noisy_tail():
    def run(argv, timeout):
        assert timeout <= 3
        if "--list-boots" in argv:
            return 0, (" -2 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa Wed earlier\n"
                       " -1 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb Thu previous\n"
                       "  0 cccccccccccccccccccccccccccccccc Thu current\n"), ""
        assert "systemd-logind.service" in argv and "-g" in argv
        assert "40" not in argv
        if "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb" in argv:
            return 0, "System is powering down.\n", ""
        return 1, "", ""

    result = _boots(run)
    assert result["quality"] == "ok"
    assert [item["end"] for item in result["items"][:-1]] == [
        "inconclusive", "shutdown_recorded"]
    assert result["previous_end"] == "shutdown_recorded"
    assert "1 boot anterior" in result["reason"]


@pytest.mark.parametrize(("message", "kind"), [
    ("System is powering down.", "poweroff"),
    ("System is rebooting.", "reboot"),
    ("System is halting.", "halt"),
    ("System is rebooting with kexec.", "kexec"),
    ("System userspace is rebooting.", "soft-reboot"),
])
def test_boot_history_recognizes_logind_end_requests_without_certifying_completion(message, kind):
    calls = []

    def run(argv, timeout):
        calls.append(argv)
        if "--list-boots" in argv:
            return 0, (" -1 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa Wed previous\n"
                       "  0 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb Wed current\n"), ""
        assert "systemd-logind.service" in argv and timeout <= 2
        assert argv[argv.index("-n") + 1] == "1"
        pattern = argv[argv.index("-g") + 1]
        return (0, message + "\n", "") if re.search(pattern, message) else (1, "", "")

    report = _boots(run)
    assert report["previous_end"] == "shutdown_recorded"
    assert report["items"][0]["end_kind"] == kind
    assert report["items"][0]["end_source"] == "systemd-logind.service"
    assert "conclusão não comprovada" in report["reason"]
    assert len(calls) == 2  # no extra polling to recognize a reboot


def test_boot_history_never_claims_recorded_shutdown_when_all_queries_failed():
    def run(argv, timeout):
        if "--list-boots" in argv:
            return 0, (" -1 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa Wed previous\n"
                       "  0 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb Wed current\n"), ""
        return -1, "", "journal indisponível"

    report = _boots(run)
    assert report["quality"] == "partial"
    assert report["previous_end"] == "unknown"
    assert "desligamento registrado" not in report["reason"]
    assert "causa desconhecida" in report["reason"]


def test_boot_history_does_not_accept_a_shutdown_phrase_inside_unrelated_output():
    def run(argv, timeout):
        if "--list-boots" in argv:
            return 0, (" -1 aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa Wed previous\n"
                       "  0 bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb Wed current\n"), ""
        return 0, "Unrelated: System is powering down.\n", ""

    report = _boots(run)
    assert report["quality"] == "partial"
    assert report["previous_end"] == "unknown"


def test_thermal_guard_uses_only_matching_acpi_limits_and_fresh_samples(tmp_path):
    zone = tmp_path / "class/thermal/thermal_zone0"
    zone.mkdir(parents=True)
    (zone / "type").write_text("acpitz")
    (zone / "trip_point_0_type").write_text("critical")
    (zone / "trip_point_0_temp").write_text("105000")
    (zone / "trip_point_1_type").write_text("passive")
    (zone / "trip_point_1_temp").write_text("100000")
    assert read_thermal_trips(tmp_path, "acpitz") == (100, 105)
    assert read_thermal_trips(tmp_path, "k10temp") == (None, None)
    base = dict(ts=1000, mem=MemInfo(1000, 500), swap_used_kb=0,
                swap_total_kb=0, pressure_memory=None, pressure_io=None,
                pressure_cpu=None, load=None, apps=(), self_rss_kb=0,
                boot_id="boot-1", temperature_sensor="acpitz",
                thermal_passive_c=100, thermal_critical_c=105)
    tracker = ThermalTracker()
    now = time.monotonic()
    hot = tracker.observe(Snapshot(**base, mono=now, temperature_c=97))
    cool = tracker.observe(Snapshot(**base, mono=now + 30, temperature_c=81))
    assert hot["state"] == "high"
    assert cool["peak_c"] == 97 and cool["current_c"] == 81
    assert cool["state"] == "recent_high"
    assert tracker.observe(Snapshot(**base, mono=now + 32, temperature_c=100))["state"] == "danger"
    assert tracker.observe(Snapshot(**base, mono=now + 33, temperature_c=105))["state"] == "critical"
    missing = tracker.observe(Snapshot(**base, mono=now + 34, temperature_c=None))
    assert missing["state"] == "unknown" and missing["current_c"] is None
    failed = tracker.observe(Snapshot(**base, mono=now + 35, temperature_c=105,
                                      sources=(SourceQuality("temperature", ERROR),)))
    assert failed["state"] == "unknown"


def test_cooperative_relief_holds_the_recent_peak_that_preceded_cuts():
    """26/11/2026: 88–92 °C spikes, a cool 59 °C reading, then 95 °C and a cut."""
    base = dict(ts=1000, mem=MemInfo(1000, 500), swap_used_kb=0,
                swap_total_kb=0, pressure_memory=None, pressure_io=None,
                pressure_cpu=None, load=None, apps=(), self_rss_kb=0,
                boot_id="boot-1", temperature_sensor="acpitz",
                thermal_passive_c=100, thermal_critical_c=105)
    tracker = ThermalTracker()
    now = time.monotonic()
    assert tracker.observe(Snapshot(**base, mono=now, temperature_c=85))["relief"] is None
    spike = tracker.observe(Snapshot(**base, mono=now + 15, temperature_c=92))
    assert spike["state"] == "observed" and spike["relief"] == "danger"
    cool = tracker.observe(Snapshot(**base, mono=now + 30, temperature_c=59))
    assert cool["relief"] == "danger"  # one cool reading does not clear the request
    gap = tracker.observe(Snapshot(**base, mono=now + 35, temperature_c=None))
    assert gap["state"] == "unknown" and gap["relief"] == "danger"
    assert tracker.observe(Snapshot(**base, mono=now + 45, temperature_c=95))["relief"] == "critical"
    assert tracker.observe(Snapshot(**base, mono=now + 200, temperature_c=60))["relief"] == "critical"
    assert tracker.observe(Snapshot(**base, mono=now + 230, temperature_c=60))["relief"] is None
    unknown = tracker.observe(Snapshot(**base, mono=now + 231, temperature_c=None))
    assert "relief" not in unknown or unknown["relief"] is None
    no_limit = ThermalTracker().observe(Snapshot(**dict(base, thermal_passive_c=None,
                                                        thermal_critical_c=None),
                                                 mono=now, temperature_c=99))
    assert no_limit["relief"] is None


def test_health_cli_reports_power_and_protection_without_writing_receipts(
        fake_home, fake_proc, tmp_path, monkeypatch, capsys):
    from folego.cli import main
    from fixtures_proc import build_proc
    from folego.actions.power_profile_guard import PowerProfileGuard
    from folego.safely.persist import write_json_atomic
    from folego import paths

    build_proc(fake_proc, pids=[])
    battery = tmp_path / 'sys/class/power_supply/BAT0'
    battery.mkdir(parents=True)
    for name, value in {'type': 'Battery', 'capacity': '75', 'status': 'Discharging',
                        'voltage_now': '7000000', 'voltage_min_design': '7700000'}.items():
        (battery / name).write_text(value)
    adapter = battery.parent / 'ACAD'
    adapter.mkdir()
    (adapter / 'type').write_text('Mains')
    (adapter / 'online').write_text('0')
    monkeypatch.setenv('DECKWELLNESS_SYS_ROOT', str(tmp_path / 'sys'))
    state = paths.state_dir() / 'power-profile-guard.json'
    write_json_atomic(state, {'schema': 1, 'enabled': False, 'receipt': None})
    before = state.read_bytes()
    monkeypatch.setattr('folego.adapters.host_guard._command',
                        lambda argv, timeout: (1, '', 'indisponível'))
    assert main(['disk', 'health', '--json']) == 0
    result = json.loads(capsys.readouterr().out)
    assert result['power']['state'] == 'attention'
    assert '7,00 V' in result['power']['message']
    assert result['power_guard']['unavailable'] and result['power_guard']['enabled'] is False
    assert state.read_bytes() == before
    assert not PowerProfileGuard(path=state).status(reconcile=False)['enabled']
    result['boots'] = {'quality': 'ok', 'reason': 'registro do logind',
                       'previous_end': 'shutdown_recorded', 'items': [
                           {'end': 'shutdown_recorded', 'end_kind': 'reboot',
                            'end_source': 'systemd-logind.service'}, {}]}
    monkeypatch.setattr(HostObserver, 'observe', lambda self: result)
    assert main(['disk', 'health']) == 0
    output = capsys.readouterr().out
    assert 'reinício registrado pelo logind' in output
    assert 'conclusão não comprovada' in output
    assert state.read_bytes() == before


def test_poweroff_origin_requires_matching_trusted_services_pid_boot_and_time():
    from folego.adapters.host_guard import _sddm_poweroff
    from folego.core.host_guard import boot_end_text

    boot = BOOT.replace("-", "")
    first = {"_BOOT_ID": boot, "_UID": "0", "_COMM": "sddm", "_PID": "1232",
             "_SYSTEMD_UNIT": "sddm.service", "__MONOTONIC_TIMESTAMP": "1234500",
             "MESSAGE": "Message received from greeter: PowerOff"}
    request = first | {"_COMM": "systemd-logind", "_SYSTEMD_UNIT": "systemd-logind.service",
                       "_PID": "1001", "__MONOTONIC_TIMESTAMP": "1234600",
                       "MESSAGE": "poweroff requested from client PID 1232 ('sddm') (unit sddm.service)..."}
    end = request | {"MESSAGE": "System is powering down.", "__MONOTONIC_TIMESTAMP": "1234700"}

    def observed(rows):
        return _sddm_poweroff(lambda *_: (0, "\n".join(map(json.dumps, rows)), ""), boot)

    assert observed([end, request, first])
    for key, wrong in (("_UID", "1000"), ("_PID", "321"), ("_BOOT_ID", "b" * 32),
                       ("_SYSTEMD_UNIT", "other.service"), ("MESSAGE", "PowerOff")):
        assert not observed([first | {key: wrong}, request, end])
    assert not observed([first, end])
    assert not observed([first, request, end | {"__MONOTONIC_TIMESTAMP": "4000000"}])
    assert not observed([first, request, end | {"__MONOTONIC_TIMESTAMP": "1234550"}])
    assert "tela de login" in boot_end_text({"end_kind": "poweroff", "end": "shutdown_recorded",
                                            "end_source": "systemd-logind.service",
                                            "request_origin": "sddm-greeter"})


@pytest.mark.parametrize("mono,identity,last,seconds,clock", [
    ("93457144", "a" * 32, "sample", 6.543, "monotonic"),
    ("100000000", "a" * 32, "tie", 0, "monotonic"),
    (None, "a" * 32, "journal", 10.125, "wall"),
    ("100000001", "b" * 32, None, None, None),
    ("100000001", None, None, None, None),
])
def test_last_source_and_gap(tmp_path, mono, identity, last, seconds, clock):
    from folego.core.host_guard import gap_text
    proc, sys, _ = _host(tmp_path)
    folder = tmp_path / "timeline"
    snap = _pressure_sample(100, boot_id="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
    HostTimelineRecorder(folder).record(snap)

    def run(args, timeout):
        if "-n" in args and "1" in args and "json" in args:
            return 0, json.dumps({"_BOOT_ID": identity, "__REALTIME_TIMESTAMP": "1700000110125000",
                                  "__MONOTONIC_TIMESTAMP": mono}), ""
        return _run(args, timeout)

    item = HostObserver(proc_root=proc, sys_root=sys, timeline_dir=folder,
                        state_path=tmp_path / "state.json", run=run).observe()["boots"]["items"][0]
    if last is None:
        assert item["gap"] is None and not gap_text(item)
    else:
        assert item["gap"] == {"last": last, "seconds": seconds, "clock": clock}
        if last == "sample":
            assert "6,5 s após" in gap_text(item) and item["sample_to_journal_s"] is None
        assert ("relógio civil" in gap_text(item)) == (clock == "wall")
