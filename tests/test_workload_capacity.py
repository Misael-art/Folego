"""Cooperating agents keep their sessions and account for missing measurements."""
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from folego.actions import workload
from folego.core.agents import footprint
from folego.core.sessions import SessionRegistry, SessionError
from folego.core.workload_history import summarize
from test_agent_footprint import proc
from test_host_timeline import BOOT, _snapshot


def test_partial_io_is_never_a_zero_or_a_complete_total():
    a = replace(proc(10, "claude"), io_write_bps=0, io_read_bps=3)
    b = replace(proc(11, "node", ppid=10), io_read_bps=4)
    agents = footprint([a, b])
    assert agents["claude"]["io_read_bps"] == 7
    assert agents["claude"]["io_write_bps"] == 0
    assert agents["claude"]["io_write_measured"] == 1
    report = summarize([{"agents": agents}, {}])["agents"]["claude"]
    assert report["io_write_bps"]["samples"] == 0
    assert report["io_read_bps"]["p95"] == 7


def test_gate_blocks_two_launchers_and_preserves_members(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    with workload._reservation():
        with pytest.raises(SessionError, match="Outra solicitação"):
            with workload._reservation():
                pytest.fail("concurrent admission")
    item = dict(schema=1, pid=10, starttime=22, namespace=81, boot_id=BOOT, session_id=BOOT)
    workload.save_object(workload._state(), item)
    survivor = replace(proc(12, "bash"), session=10)
    snapshot = replace(_snapshot(100), procs=(survivor,))
    assert workload._previous(snapshot, 81)["state"] == "membros após saída do líder"
    assert workload._previous(snapshot, 82)["state"] == "inventário incerto"
    assert workload._previous(replace(snapshot, procs=()), 81)["state"] == "sessão liberada"


def test_recheck_releases_lock_then_holds_it_until_single_start(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    args = SimpleNamespace(ram_mib=100, disk_mib=10, destination=".")
    responses = iter([dict(decision="wait", reasons=["em execução"], retry_after_s=20, concurrent_work=True),
                      dict(decision="ready")])
    monkeypatch.setattr(workload, "capacity", lambda *a: next(responses))
    pauses = []

    def pause(seconds):
        with workload._reservation():
            pauses.append(seconds)

    monkeypatch.setattr(workload.time, "sleep", pause)
    with pytest.raises(SessionError, match="resultado incerto"):
        with workload.admission(args, reserve=True) as result:
            assert result == dict(decision="ready", rechecks_used=1)
            with pytest.raises(SessionError, match="Outra solicitação"):
                with workload._reservation():
                    pytest.fail("admission lost the reservation")
            raise SessionError("resultado incerto")
    assert pauses == [20]


@pytest.mark.parametrize("requested,expected", [(None, 15), (0, 0), (2, 2)])
def test_busy_lock_counts_toward_recheck_limit(tmp_path, monkeypatch, requested, expected):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    pauses = []
    monkeypatch.setattr(workload.time, "sleep", pauses.append)
    with workload._reservation():
        with workload.admission(SimpleNamespace(rechecks=requested), reserve=True) as result:
            assert result["decision"] == "wait" and result["rechecks_used"] == expected
    assert pauses == [20] * expected


def test_automatic_budget_for_settling_is_bounded_across_new_conflicts(monkeypatch):
    pauses = []
    competition = iter([True, False, True, False, False, False])
    monkeypatch.setattr(workload, "capacity", lambda *a: dict(
        decision="wait", concurrent_work=next(competition), retry_after_s=20))
    monkeypatch.setattr(workload.time, "sleep", pauses.append)
    args = SimpleNamespace(ram_mib=100, disk_mib=10, destination=".", json=True)
    with workload.admission(args) as result:
        assert result["decision"] == "wait" and result["rechecks_used"] == 5
    assert pauses == [20] * 5


def test_no_automatic_wait_when_nested_in_the_reserved_session(monkeypatch):
    previous = dict(state="em execução", pid=os.getsid(0))
    monkeypatch.setattr(workload, "capacity", lambda *a: dict(
        decision="wait", concurrent_work=True, previous=previous, retry_after_s=20))
    monkeypatch.setattr(workload.time, "sleep", lambda _: pytest.fail("waiting on own parent"))
    with workload.admission(SimpleNamespace(ram_mib=100, disk_mib=10, destination=".")) as result:
        assert result["decision"] == "wait" and result["retry_after_s"] is None


@pytest.mark.parametrize("requested", [None, 6])
@pytest.mark.parametrize("decision,retry", [("unknown", 20), ("wait", None)])
def test_recheck_stops_for_unknown_or_storage_review(monkeypatch, decision, retry, requested):
    args = SimpleNamespace(ram_mib=100, disk_mib=10, destination=".", rechecks=requested)
    monkeypatch.setattr(workload, "capacity", lambda *a: dict(
        decision=decision, retry_after_s=retry, concurrent_work=True))
    monkeypatch.setattr(workload.time, "sleep", lambda _: pytest.fail("unwarranted retry"))
    with workload.admission(args) as result:
        assert result["decision"] == decision and result["rechecks_used"] == 0


def test_lost_launcher_before_commit_cannot_start_command(tmp_path):
    reader, writer = os.pipe()
    target = tmp_path / "unexpected"
    with subprocess.Popen([sys.executable, "-m", "folego.process.job_child", "--admission-fd", str(reader), "missing.json", "--",
                           "touch", str(target)], pass_fds=(reader,)) as child:
        os.close(reader)
        os.close(writer)
        assert child.wait(timeout=5) != 0
    assert not target.exists()


def test_committed_command_runs_under_registered_identity(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    monkeypatch.setattr(workload, "capacity", lambda *a: {"decision": "ready", "namespace": 123, "observed_mono": time.monotonic()})
    monkeypatch.setenv("FOLEGO_JOB_ROOT", str(tmp_path / "jobs"))
    dest = tmp_path / "pid"
    args = SimpleNamespace(ram_mib=10, disk_mib=1, destination=".", project="", label="QA")
    child, session, manifest = workload.launch(args, [sys.executable, "-c",
        "import os,sys;open(sys.argv[1],'w').write(str(os.getpid()))", str(dest)], SessionRegistry())
    assert child.wait(timeout=5) == 0
    assert int(dest.read_text()) == session.pid == child.pid
    from folego.safely.jobtemp import finish_job
    assert finish_job(manifest, child.pid, certain=True)
    assert session.keep_active and workload.read_object(workload._state())["session_id"] == session.session_id


@pytest.fixture
def measured_host(tmp_path, monkeypatch):
    from folego.core.snapshot import MemInfo
    root = tmp_path / "proc"
    (root / "1").mkdir(parents=True)
    (root / "1/comm").write_text("systemd\n")
    (root / "self/ns").mkdir(parents=True)
    (root / "self/ns/pid").touch()
    (root / "vmstat").write_text("pswpin 0\npswpout 0\n")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    job_root = tmp_path / "jobs"
    monkeypatch.setenv("FOLEGO_JOB_ROOT", str(job_root))
    monkeypatch.setenv("DECKWELLNESS_PROC_ROOT", str(root))
    monkeypatch.setenv("DECKWELLNESS_SYS_ROOT", str(tmp_path / "sys"))
    monkeypatch.setattr(workload.time, "sleep", lambda _: None)
    monkeypatch.setattr(workload, "read_mounts_checked", lambda: ((("/", "btrfs"),), None))
    monkeypatch.setattr(workload, "_free_mib", lambda *args: 15000)
    snap = replace(_snapshot(5), thermal_passive_c=100, mem=MemInfo(16*1024**2, 8*1024**2))
    collector = SimpleNamespace(collect=lambda: snap)
    monkeypatch.setattr(workload, "MetricsCollector", lambda: collector)
    return collector


def test_capacity_checks_estimates_pressure_and_partial_sources(tmp_path, monkeypatch, measured_host):
    job_root = tmp_path / "jobs"
    assert workload.capacity(2048, 256, tmp_path)["decision"] == "ready"
    low = workload.capacity(5000, 256, tmp_path)
    assert low["decision"] == "wait"
    assert (low["ram_available_mib"], low["ram_required_mib"]) == (8192, 9096)
    assert "faltam 904 MiB" in low["reasons"][0]
    assert workload.capacity(10, 5000, tmp_path)["decision"] == "wait"
    assert not job_root.exists()
    from folego.safely import jobtemp
    monkeypatch.setattr(jobtemp, "MAX_RUNS", 2)
    job_root.mkdir(mode=0o700)
    (job_root / "run-one").mkdir()
    (job_root / "run-two").mkdir()
    result = workload.capacity(10, 0, tmp_path)
    assert result["decision"] == "wait"
    assert result["temporary_root"] == str(job_root)
    assert result["retry_after_s"] is None
    assert "limite de execuções retidas" in result["reasons"][0]
    assert sorted(p.name for p in job_root.iterdir()) == ["run-one", "run-two"]
    assert not (tmp_path / "state").exists()
    snap = replace(measured_host.collect(), pressure_memory=None, temperature_c=None)
    measured_host.collect = lambda: snap
    assert workload.capacity(10, 0, tmp_path)["decision"] == "unknown"


@pytest.mark.parametrize("counters, decision", [
    ([(0, 0), (2, 0), (2, 0)], "ready"),
    ([(0, 0), (2, 0), (3, 0)], "wait"),
    ([(0, 0), (2, 0), (2, 1)], "wait"),
    ([(0, 0), (2, 0), (1, 0)], "unknown"),
    ([(0, 0), (1, 1)], "wait"),
    ([(0, 0), (0, 1)], "wait"),
    ([(0, 0), (1025, 0)], "wait"),
])
def test_only_small_swap_reads_get_one_contiguous_recheck(tmp_path, monkeypatch, measured_host,
                                                         counters, decision):
    samples = iter(counters)
    delays = []
    monkeypatch.setattr(workload, "_swap", lambda _: next(samples))
    monkeypatch.setattr(workload.time, "sleep", delays.append)
    result = workload.capacity(2048, 256, tmp_path)
    assert result["decision"] == decision
    if len(counters) == 3:
        assert delays == [1, 2]
        assert result["initial_swap_pages"] == {"in": 2, "out": 0}
        if decision == "ready":
            assert result["swap_pages"] == {"in": 0, "out": 0}
    else:
        assert delays == [1]
        assert "initial_swap_pages" not in result


@pytest.mark.parametrize("leader", [True, False])
def test_default_wait_allows_memory_to_recover_after_registered_job(
        tmp_path, monkeypatch, measured_host, leader):
    snap = measured_host.collect()
    pid = 10 if leader else 11
    member = replace(proc(pid, "bash"), session=10, starttime=22)
    workload.save_object(workload._state(), dict(schema=1, pid=10, starttime=22, boot_id=BOOT,
        namespace=(tmp_path / "proc/self/ns/pid").stat().st_ino, session_id=BOOT))
    low = replace(snap, mem=replace(snap.mem, mem_available_kb=4500 * 1024))
    samples = iter([replace(low, procs=(member,)), low, snap])
    measured_host.collect = lambda: next(samples)
    pauses = []
    monkeypatch.setattr(workload.time, "sleep", pauses.append)
    args = SimpleNamespace(ram_mib=1000, disk_mib=10, destination=tmp_path)
    with workload.admission(args) as result:
        assert result["decision"] == "ready" and result["rechecks_used"] == 2
        assert not result["concurrent_work"]
    assert pauses == [1, 20, 1, 20, 1]


def test_swap_confirmation_revalidates_competition_and_never_retries_other_blockers(
        tmp_path, monkeypatch, measured_host):
    values = iter([(0, 0), (1, 0), (1, 0), (1, 0), (2, 0)])
    monkeypatch.setattr(workload, "_swap", lambda _: next(values))
    snap = measured_host.collect()
    other = proc(77, "python", args=("python", "-m", "pytest", "private"))
    busy = replace(snap, procs=(other,))
    samples = iter([snap, busy, busy])
    measured_host.collect = lambda: next(samples)
    first = workload.capacity(2048, 256, tmp_path)
    assert first["decision"] == "wait" and first["concurrent_work"]
    assert first["reasons"] == ["Outra carga local: python (PID 77)"]
    second = workload.capacity(2048, 256, tmp_path)
    assert second["decision"] == "wait"
    assert "initial_swap_pages" not in second


def test_capacity_waits_after_a_recent_spike_hidden_by_a_cool_reading(tmp_path, monkeypatch):
    from folego.adapters.host_timeline import HostTimelineRecorder
    from folego.core.snapshot import MemInfo
    from folego import paths
    root = tmp_path / "proc"
    (root / "1").mkdir(parents=True)
    (root / "1/comm").write_text("systemd\n")
    (root / "self/ns").mkdir(parents=True)
    (root / "self/ns/pid").touch()
    (root / "vmstat").write_text("pswpin 0\npswpout 0\n")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("FOLEGO_JOB_ROOT", str(tmp_path / "jobs"))
    monkeypatch.setenv("DECKWELLNESS_PROC_ROOT", str(root))
    monkeypatch.setenv("DECKWELLNESS_SYS_ROOT", str(tmp_path / "sys"))
    monkeypatch.setattr(workload.time, "sleep", lambda _: None)
    monkeypatch.setattr(workload, "read_mounts_checked", lambda: ((("/", "btrfs"),), None))
    monkeypatch.setattr(workload, "_free_mib", lambda *args: 15000)
    base = replace(_snapshot(1000), procs=(), thermal_passive_c=100,
                   mem=MemInfo(16 * 1024 ** 2, 8 * 1024 ** 2))
    snap = replace(base, mono=1200, temperature_c=59)
    monkeypatch.setattr(workload, "MetricsCollector", lambda: SimpleNamespace(collect=lambda: snap))
    assert workload.capacity(10, 0, tmp_path)["decision"] == "ready"  # no history: instant reading
    recorder = HostTimelineRecorder(paths.host_timeline_dir())
    recorder.record(replace(base, temperature_c=95))
    recorder.record(replace(base, mono=1020, temperature_c=61))
    result = workload.capacity(10, 0, tmp_path)
    assert result["decision"] == "wait"
    assert any("Pico térmico recente de 95" in reason for reason in result["reasons"])
    snap = replace(base, mono=1000 + workload.THERMAL_RECENT_S + 30, temperature_c=59)
    assert workload.capacity(10, 0, tmp_path)["decision"] == "ready"
    (paths.host_timeline_dir() / f"{base.boot_id}.jsonl").chmod(0o644)
    result = workload.capacity(10, 0, tmp_path)
    assert result["decision"] == "unknown"
    assert "Histórico térmico recente ilegível" in result["reasons"]


def test_scope_cpu_requires_same_cgroup_identity_and_monotonic_window(tmp_path, monkeypatch):
    from folego.adapters.workload_scopes import WorkloadScopes
    monkeypatch.setenv("DECKWELLNESS_SYS_ROOT", str(tmp_path))
    prefix = f"user.slice/user-{os.getuid()}.slice/user@{os.getuid()}.service/app.slice"
    group = tmp_path / "fs/cgroup" / prefix / "folego-accessibility.service"
    group.mkdir(parents=True)
    (group / "memory.current").write_text("4096")
    (group / "cpu.stat").write_text("usage_usec 10000\n")
    scopes = WorkloadScopes()
    assert scopes.sample(_snapshot(50))[0]["cpu_pct"] is None
    (group / "cpu.stat").write_text("usage_usec 6010000\n")
    row, = scopes.sample(_snapshot(110))
    assert row["cpu_pct"] == 10 and row["memory_bytes"] == 4096
    assert scopes.sample(_snapshot(500))[0]["cpu_pct"] is None


def test_multiple_groups_per_provider_survive_missing_first_member(tmp_path, monkeypatch):
    from folego.adapters import workload_scopes
    monkeypatch.setenv("DECKWELLNESS_SYS_ROOT", str(tmp_path))
    groups = {10: None, 11: "/desktop.scope", 12: "/terminal.scope", 13: "/terminal.scope"}
    monkeypatch.setattr(workload_scopes, "_member", lambda p, root: groups[p.pid])
    for name in ("desktop.scope", "terminal.scope"):
        folder = tmp_path / "fs/cgroup" / name
        folder.mkdir(parents=True)
        (folder / "memory.current").write_text("1024")
        (folder / "cpu.stat").write_text("usage_usec 42")
    sample = replace(_snapshot(100), procs=tuple(proc(pid, "codex") for pid in groups))
    tracker = workload_scopes.WorkloadScopes()
    rows = tracker.sample(sample)
    assert tracker.partial
    assert [row["unit"] for row in rows] == ["desktop.scope", "terminal.scope"]
    assert all(row["observed"] == ["codex"] for row in rows)


def test_smsforge_emulation_is_a_heavy_participant():
    args = ("java", "-Dsmsforge.session=e1", "-cp", "bridge.jar", "smsforge.ForgeSMS")
    assert workload._heavy_process(proc(10, "java", args=args))
    assert not workload._heavy_process(proc(10, "java", args=("java", "other")))
    assert not workload._heavy_process(replace(proc(10, "java", args=args), state="Z"))


def test_busy_group_uses_real_ticks_and_same_identity():
    ticks = os.sysconf("SC_CLK_TCK")
    one = replace(proc(1, "python3"), utime=ticks // 2)
    two = replace(proc(2, "ffmpeg"), session=1, pgrp=1, stime=ticks // 2)
    procs = [one, two]
    assert not workload._busy(procs, {(1, 1): 0, (2, 3): 0}, 1)
    assert workload._busy(procs, {(1, 1): 0, (2, 2): 0}, 1)
    assert not workload._busy([one, replace(two, pgrp=2)], {(1, 1): 0, (2, 2): 0}, 1)
    assert workload._heavy_process(proc(3, "java", args=["java", "org.gradle.wrapper.GradleWrapperMain"]))
    assert not workload._heavy_process(proc(4, "java"))


def test_activity_has_owner_and_swap_deltas_but_no_command(tmp_path):
    from folego.adapters.host_timeline import _sample
    from folego.core.collector import MetricsCollector
    collector = MetricsCollector()
    vm = tmp_path / "vmstat"
    vm.write_text("pswpin 10\npswpout 11\n")
    assert collector._swap_activity(tmp_path, BOOT, 1) is None
    vm.write_text("pswpin 14\npswpout 16\n")
    delta = collector._swap_activity(tmp_path, BOOT, 6)
    assert delta == {"in": 4, "out": 5, "seconds": 5}
    assert collector._swap_activity(tmp_path, "other", 7) is None
    vm.write_text("pswpin 0\npswpout 17\n")
    assert collector._swap_activity(tmp_path, "other", 8) is None
    child = replace(proc(21, "ffmpeg", ppid=20, args=["ffmpeg", "PRIVATE"], cpu=123), session=20)
    row = _sample(replace(_snapshot(100), swap_activity=delta,
                          procs=(proc(20, "codex", args=["codex"]), child)))
    top = row["consumers"][0]
    assert top["agent"] == "codex" and top["leader_start"] == 20 and "PRIVATE" not in str(row)


def test_checkpoint_rechecks_leader_pressure_and_two_windows(measured_host, tmp_path, monkeypatch):
    session = 10
    snap = measured_host.collect()
    member = replace(proc(session, "pytest"), session=session, starttime=22)
    workload.save_object(workload._state(), dict(schema=1, pid=session, starttime=22, boot_id=BOOT,
        namespace=(tmp_path / "proc/self/ns/pid").stat().st_ino, session_id=BOOT))
    guard = workload.RunningGuard((BOOT, session), tmp_path, 100, 10)
    now = [100]
    monkeypatch.setattr(workload.time, "monotonic", lambda: now[0])
    def observe(*others):
        now[0] += 20
        measured_host.collect = lambda: replace(snap, mono=now[0], procs=(member, *others))
        return guard.check()["decision"]
    assert observe() == "wait"
    assert observe(proc(55, "cargo")) == "wait"
    assert observe() == "wait"
    assert observe() == "ready"
    member = replace(member, starttime=23)
    assert observe() == "unknown"
    monkeypatch.setattr(os, "getsid", lambda _: 999)
    with pytest.raises(ValueError, match="participante"):
        workload.checkpoint(SimpleNamespace())


def _jupiter(tmp_path, monkeypatch, measured_host, start=400000, end=400000):
    model = tmp_path / "sys/class/dmi/id/product_name"
    model.parent.mkdir(parents=True)
    model.write_text("Jupiter")
    monkeypatch.setattr(workload.os, "cpu_count", lambda: 8)
    for cpu in range(8):
        path = tmp_path / f"sys/devices/system/cpu/cpu{cpu}/cpufreq/scaling_cur_freq"
        path.parent.mkdir(parents=True)
        if start:
            path.write_text(str(start))
    snap = replace(measured_host.collect(), cpu_count=8, temperature_c=66,
                   cpu_frequency_khz=(end,) * 8 if end else None, cpu_busy_frac=None)
    measured_host.collect = lambda: snap
    return snap


@pytest.mark.parametrize("initial,last,decision", [
    (399990, 400000, "wait"), (1399900, 400000, "wait"), (400000, 1400000, "wait"),
    (None, 1400000, "unknown"), (1400000, None, "unknown"), (1400000, 2800000, "ready")
])
def test_jupiter_capacity_checks_actual_clocks_without_gui_or_usage(
        tmp_path, monkeypatch, measured_host, initial, last, decision):
    _jupiter(tmp_path, monkeypatch, measured_host, initial, last)
    result = workload.capacity(100, 10, tmp_path)
    assert result["decision"] == decision
    assert result["job_slots_checked"] is (decision == "ready")
    assert result["frequency_guard"]["max_khz"] == last
    assert result["frequency_guard"]["initial_max_khz"] == initial
    if decision != "ready":
        assert any("Frequência" in reason for reason in result["reasons"])


def test_jupiter_floor_never_starts_or_prepares_a_reserved_job(tmp_path, monkeypatch, measured_host):
    _jupiter(tmp_path, monkeypatch, measured_host)
    monkeypatch.setattr(workload, "prepare_job_environment", lambda **kw: pytest.fail("job prepared"))
    monkeypatch.setattr(workload.subprocess, "Popen", lambda *a, **kw: pytest.fail("child created"))
    args = SimpleNamespace(ram_mib=1, disk_mib=0, destination=tmp_path, rechecks=0)
    with pytest.raises(SessionError, match="Frequência"):
        workload.launch(args, ["unused"], SessionRegistry())


def test_incomplete_coverage_is_unknown_even_with_one_fast_cpu(tmp_path, monkeypatch, measured_host):
    snap = _jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000)
    measured_host.collect = lambda: replace(snap, cpu_frequency_khz=(1400000,) * 7)
    assert workload.capacity(100, 0, tmp_path)["decision"] == "unknown"


def test_jupiter_last_moment_clock_check_and_expensive_work_deferred(
        tmp_path, monkeypatch, measured_host):
    _jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000)
    report = workload.capacity(100, 0, tmp_path)
    assert report["decision"] == "ready"
    workload._confirm_frequency(report)
    monkeypatch.setattr(workload.sysfs, "cpu_frequencies", lambda *a: (400000,) * 8)
    with pytest.raises(SessionError, match="Frequência"):
        workload._confirm_frequency(report)
    monkeypatch.setattr(workload, "check_job_capacity", lambda *a: pytest.fail("manifest scan"))
    assert workload.capacity(100, 0, tmp_path)["decision"] == "wait"


@pytest.mark.parametrize("temp,passive,band,decision", [
    (79.9, 100, "normal", "ready"), (80, 100, "watch", "ready"),
    (84.9, 100, "watch", "ready"), (85, 100, "hold", "wait"),
    (90, 110, "stop", "wait"), (82, 92, "stop", "wait"),
    (75, None, "unknown", "unknown"),
])
def test_jupiter_thermal_bands_keep_lower_sensor_limits(
        tmp_path, monkeypatch, measured_host, temp, passive, band, decision):
    snap = _jupiter(tmp_path, monkeypatch, measured_host, 1500000, 1500000)
    measured_host.collect = lambda: replace(snap, temperature_c=temp, thermal_passive_c=passive)
    report = workload.capacity(30, 10, tmp_path)
    assert report["decision"] == decision
    assert report["thermal_guard"]["band"] == band
    if band == "watch":
        assert "lote" in report["thermal_guard"]["message"]
        assert workload.admission_details(report) == []
    if band == "hold":
        assert not report["job_slots_checked"]


def test_thermal_advice_does_not_change_relief_or_other_hosts(tmp_path, monkeypatch, measured_host):
    from folego.core.host_guard import ThermalTracker
    snap = replace(measured_host.collect(), temperature_c=86, mono=time.monotonic())
    measured_host.collect = lambda: snap
    report = workload.capacity(30, 10, tmp_path)
    assert report["decision"] == "ready" and report["thermal_guard"] is None
    seen = ThermalTracker().observe(replace(snap, jupiter=True))
    assert seen["thermal_guard"]["band"] == "hold" and seen["relief"] is None
    assert ThermalTracker().observe(snap)["thermal_guard"] is None


def test_cold_capacity_remembers_floor_until_three_stable_samples(
        tmp_path, monkeypatch, measured_host):
    snap = _jupiter(tmp_path, monkeypatch, measured_host, 1500000, 400000)
    assert workload.capacity(1, 0, tmp_path)["decision"] == "wait"
    for at, speed, temp, decision in (
            (25, 1400000, 72, "wait"), (45, 1400000, 72, "wait"),
            (65, 1400000, 80, "wait"), (85, 1400000, 79, "wait"),
            (125, 1400000, 77, "wait"), (145, 900000, 77, "wait"),
            (165, 1400000, 79, "wait"), (185, 1400000, 75, "wait"),
            (205, 1400000, 75, "ready")):
        measured_host.collect = lambda: replace(snap, mono=at, temperature_c=temp,
                                               cpu_frequency_khz=(speed,) * 8)
        report = workload.capacity(1, 0, tmp_path)
        assert report["decision"] == decision
        assert report["recovery_guard"]["state"] == ("clear" if decision == "ready" else "recovering")


def test_gui_and_cli_share_recovery_without_relying_on_archive(
        tmp_path, monkeypatch, measured_host):
    from folego.adapters.host_timeline import HostTimelineRecorder, record_snapshot
    from folego import paths
    snap = replace(_jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000), jupiter=True)
    recorder = HostTimelineRecorder(paths.host_timeline_dir())
    hot = record_snapshot(recorder, replace(snap, temperature_c=86))
    assert hot.recovery_guard["state"] == "hold"
    measured_host.collect = lambda: replace(snap, mono=15)
    assert workload.capacity(1, 0, tmp_path)["decision"] == "wait"
    assert record_snapshot(recorder, replace(snap, mono=35)).recovery_guard["state"] == "recovering"
    measured_host.collect = lambda: replace(snap, mono=55)
    assert workload.capacity(1, 0, tmp_path)["decision"] == "ready"


def test_broken_recovery_proof_blocks_and_remains_intact(tmp_path, monkeypatch, measured_host):
    from folego import paths
    _jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000)
    path = paths.state_dir() / "jupiter-recovery.json"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    for text in ('{"schema":99}', '{"schema":1}', '{'):
        path.write_text(text)
        path.chmod(0o600)
        report = workload.capacity(1, 0, tmp_path)
        assert report["decision"] == "unknown"
        assert not report["job_slots_checked"] and path.read_text() == text


def test_last_second_heat_or_frequency_drop_prevents_release_and_latches(
        tmp_path, monkeypatch, measured_host):
    snap = _jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000)
    report = workload.capacity(1, 0, tmp_path)
    monkeypatch.setattr(workload.sysfs, "read_temperature", lambda root: (86, "acpitz"))
    monkeypatch.setattr(workload.sysfs, "read_thermal_trips", lambda *args: (100, 105))
    monkeypatch.setattr(workload.time, "monotonic", lambda: 6)
    with pytest.raises(SessionError, match="Margem térmica"):
        workload._confirm_start(report)
    measured_host.collect = lambda: replace(snap, mono=20)
    assert workload.capacity(1, 0, tmp_path)["decision"] == "wait"
    monkeypatch.setattr(workload.sysfs, "read_temperature", lambda root: (65, "acpitz"))
    monkeypatch.setattr(workload.time, "monotonic", lambda: 30)
    with pytest.raises(SessionError, match="Recuperação"):
        workload._confirm_start(report)
    monkeypatch.setattr(workload.sysfs, "cpu_frequencies", lambda *a: (400000,) * 8)
    with pytest.raises(SessionError, match="Frequência"):
        workload._confirm_start(report)
    measured_host.collect = lambda: replace(snap, mono=41)
    assert workload.capacity(1, 0, tmp_path)["recovery_guard"]["stable_s"] == 0


def test_cli_only_stop_holds_four_minutes_and_never_carries_across_boot(tmp_path):
    from folego.adapters import jupiter_recovery
    import uuid
    def seen(at, band, clock=1500000, boot=BOOT):
        return jupiter_recovery.observe(boot, at, "acpitz", {"band": band}, clock,
                                        directory=tmp_path)["state"]
    assert seen(100, "stop") == "hold"
    for now in range(120, 340, 20):
        assert seen(now, "normal") == "recovering"
    assert seen(340, "normal") == "clear"
    assert seen(350, "normal", 400000) == "hold"
    assert seen(360, "normal", None) == "unknown"
    assert seen(359, "normal") == "unknown"
    assert seen(1, "normal", boot=str(uuid.uuid4())) == "clear"


def test_one_fast_thread_does_not_admit_a_batch_or_complete_recovery(tmp_path, monkeypatch, measured_host):
    snap = _jupiter(tmp_path, monkeypatch, measured_host, 1400000, 1400000)
    spike = (400000,)*7 + (1702569,)
    for at in (5, 25, 45, 65):
        measured_host.collect = lambda: replace(snap, mono=at, cpu_frequency_khz=spike)
        report = workload.capacity(1, 0, tmp_path)
        assert report["decision"] == "wait" and not report["job_slots_checked"]
        assert report["frequency_guard"]["max_khz"] == 1702569
        assert report["frequency_guard"]["evidence_khz"] == 400000
        assert report["recovery_guard"]["state"] == "hold"
    monkeypatch.setattr(workload.sysfs, "cpu_frequencies", lambda *args: spike)
    with pytest.raises(SessionError, match="Frequência"):
        workload._confirm_frequency(report)
