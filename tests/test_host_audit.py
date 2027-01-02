"""Auditor records evidence without inferring removals from failed reads."""
from contextlib import closing
from dataclasses import replace
import json
import os
import sqlite3
from types import SimpleNamespace

import pytest

from folego import audit_profile, cli
from folego.actions.accessibility_recovery import Recovery
from folego.actions.performance import auto
from folego.adapters import host_audit as audit
from folego.core.instance import InstanceLock
from folego.core.perf_rules import ConditionTracker
from folego.core.snapshot import BatteryInfo, SourceQuality
from test_host_timeline import BOOT, _snapshot


@pytest.fixture(autouse=True)
def audit_home(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))


def test_admission_keeps_both_swap_windows_without_paths_or_command_lines(monkeypatch):
    monkeypatch.setattr(audit_profile, "records", lambda: True)
    audit.record_admission(dict(boot_id=BOOT, decision="wait", temporary_root="/private",
                                temporary_root_reused=True, ram_required_mib=6900, ram_available_mib=6500,
                                reasons=["RAM insuficiente (faltam 400 MiB)", "Outra carga local: private"],
                                swap_pages={"in": 0, "out": 0}, initial_swap_pages={"in": 1, "out": 0}))
    data = audit.history(source="metrics")["events"][0]["data"]
    assert data["blockers"] == ["memory", "concurrency"]
    assert data["initial_swap_pages"]["in"] == 1 and data["swap_pages"]["in"] == 0
    assert data["ram_required_mib"] - data["ram_available_mib"] == 400
    assert data["temporary_root_reused"] and "private" not in str(data)


def test_profile_cli_switches_persistently_and_unknown_protects(tmp_path, capsys):
    assert cli.main(["audit", "status", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["enabled"] is False
    assert cli.main(["audit", "enable", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["enabled"] is True
    with audit_profile.normal_effects() as allowed:
        assert not allowed
    assert cli.main(["audit", "disable"]) == 0
    with audit_profile.normal_effects() as allowed:
        assert allowed
    path = tmp_path / "config/folego/audit-profile.json"
    path.write_text('{"schema":99,"enabled":false}')
    assert cli.main(["audit", "enable"]) != 0
    assert '"schema":99' in path.read_text()
    assert not audit_profile.normal()


def test_auditor_preserves_input_and_pauses_performance():
    assert audit_profile.configure(True)["ok"]
    collector = SimpleNamespace(collect=lambda: pytest.fail("performance should not run"))
    report = auto.cycle(collector=collector, tracker=ConditionTracker(), store=None, rules_path=None)
    assert report["trigger"] == "audit"
    recovery = Recovery(SimpleNamespace(), backend=object())
    with pytest.raises(ValueError, match="Modo Auditor"):
        recovery.prepare("microphone")
    with pytest.raises(ValueError, match="Modo Auditor"):
        recovery.prepare("all", save=True)
    class InputSeen(Exception):
        pass

    def observe_input():
        raise InputSeen

    recovery.supervisor.native = SimpleNamespace(collect=observe_input)
    with pytest.raises(InputSeen):
        recovery.prepare("virtual-keyboard")
    with pytest.raises(InputSeen):
        recovery.prepare("gamepad")


def test_inventory_keeps_good_baseline_over_failures_and_boots():
    def unavailable(_):
        raise OSError("temporarily unreadable")

    other_boot = "00000000-0000-0000-0000-000000000001"
    with audit._connect(write=True) as db:
        audit._record_source(db, BOOT, 1000, "packages", lambda _: {"mesa": "1", "tools": "2"})
        audit._record_source(db, BOOT, 1300, "packages", unavailable)
        audit._record_source(db, other_boot, 1600, "packages",
                             lambda _: {"mesa": "3", "new-tool": "1"})
    results = audit.history(source="packages", boot=other_boot)
    changes = {e["subject"]: e for e in results["events"] if e["kind"] != "source"}
    assert changes["mesa"]["kind"] == "changed"
    assert changes["mesa"]["data"]["before"] == "1"
    assert changes["mesa"]["data"]["after"] == "3"
    assert changes["tools"]["kind"] == "removed"
    assert changes["new-tool"]["kind"] == "added"
    assert changes["tools"]["data"]["last_observed_boot"] == BOOT
    assert changes["tools"]["data"]["last_observed_at"] == audit._iso(1000)
    first = audit.history(boot=BOOT)["events"]
    assert [e["kind"] for e in first] == ["baseline", "source"]
    assert first[1]["data"]["quality"] == "unknown"
    assert os.stat(audit._database()).st_mode & 0o777 == 0o600
    latest = audit.history(limit=2)
    page = audit.history(limit=5, before_id=latest["events"][0]["id"])
    assert latest["limited"]
    assert len(page["events"]) == 4
    assert {e["id"] for e in page["events"]}.isdisjoint(e["id"] for e in latest["events"])


def test_journal_deduplicates_and_drops_message_body(monkeypatch):
    row = {"__CURSOR": "cursor", "__REALTIME_TIMESTAMP": "1000000000",
           "_BOOT_ID": BOOT.replace("-", ""), "_TRANSPORT": "kernel",
           "PRIORITY": "3", "MESSAGE": "Out of memory: sensitive host data"}
    monkeypatch.setattr(audit, "_query",
                        lambda *args: SimpleNamespace(stdout=json.dumps(row) + "\n", stderr=""))
    with audit._connect(write=True) as db:
        for ts in (1000, 1001):
            audit._record_source(db, BOOT, ts, "journal",
                                 lambda since: audit._journal(BOOT, ts, since, crash=False), journal=True)
    events = audit.history()["events"]
    assert len(events) == 1
    assert events[0]["data"]["category"] == "memória esgotada"
    assert "sensitive" not in json.dumps(events)


def test_audit_continues_in_new_segment_with_stable_episode_ids(monkeypatch):
    with audit._connect(write=True) as db:
        audit._event(db, 1000, BOOT, "metrics", "incident", "", {})
        audit._event(db, 1010, BOOT, "metrics", "sample", "", {"payload": "x" * 64000})
        audit._record_source(db, BOOT, 1011, "packages", lambda _: {"mesa": "1"})
    original = audit._database().read_bytes()
    monkeypatch.setattr(audit, "MAX_BYTES", len(original))
    with audit._connect(write=True) as db:
        audit._event(db, 1020, BOOT, "metrics", "sample", "", {"temperature_c": 72})
        audit._record_source(db, BOOT, 1021, "packages", lambda _: {"mesa": "2"})
    assert audit._database().read_bytes() == original
    report = audit.history(source="metrics", limit=1)
    assert report["segments"] == 2 and report["last_sample_at"] == audit._iso(1020)
    older = audit.history(source="metrics", before_id=report["events"][0]["id"])
    assert [event["id"] for event in older["events"]] == [1, 2]
    assert audit.episode(1)["after"]["samples"] == 2
    assert audit.history(source="packages")["events"][-1]["kind"] == "changed"


def test_recorder_keeps_voltage_and_metrics_at_a_bounded_cadence(monkeypatch):
    for name in ("_mounts", "_disks", "_disk_capacity", "_packages", "_flatpak", "_services"):
        monkeypatch.setattr(audit, name, lambda *args, **kwargs: {})
    monkeypatch.setattr(audit, "_journal", lambda *args, **kwargs: ([], ""))
    monkeypatch.setattr(audit, "_boot_times", lambda boot: (1000, {
        "total_s": 30, "system_s": 20, "firmware_s": 8, "loader_s": 2,
    }))
    recorder = audit.HostAuditRecorder()
    recorder.record(_snapshot(100))
    assert audit.history()["quality"] == "missing"
    assert audit_profile.configure(True)["ok"]
    for mono in (100, 115, 160):
        snapshot = _snapshot(mono)
        recorder.record(replace(snapshot, battery=BatteryInfo(55, "Discharging", voltage_uv=7200000),
                                sources=(*snapshot.sources, SourceQuality("battery", "ok"))))
    report = audit.history(source="metrics")
    assert not recorder.error
    assert [event["data"]["mono_ns"] for event in report["events"]] == [100 * 10**9, 160 * 10**9]
    assert report["events"][-1]["data"]["battery_voltage_uv"] == 7200000
    assert report["events"][-1]["data"]["temperature_c"] == 81
    assert len(audit.history(source="boot")["events"]) == 1
    with closing(sqlite3.connect(audit._database())) as db:
        db.execute("PRAGMA user_version=2")
    assert audit.history()["quality"] == "unknown"


@pytest.mark.parametrize("firmware, loader, initrd, total", [(13000000, 3000000, 2000000, 33000000),
                                                           (0, 0, 0, None)])
def test_boot_durations_come_from_systemd_markers(monkeypatch, firmware, loader, initrd, total):
    raw = {
        "FirmwareTimestampMonotonic": firmware, "LoaderTimestampMonotonic": loader,
        "InitRDTimestampMonotonic": initrd, "UserspaceTimestampMonotonic": 5000000,
        "FinishTimestampMonotonic": 20000000, "SecurityStartTimestampMonotonic": 5100000,
        "FinishTimestamp": "@1000", "SoftRebootsCount": 0,
    }

    def query(*argv, **_):
        result = "18000000\n" if "graphical.target" in argv else "".join(f"{key}={val}\n" for key, val in raw.items())
        return SimpleNamespace(stdout=result)

    monkeypatch.setattr(audit, "_query", query)
    monkeypatch.setattr(audit, "read_boot_id", lambda: BOOT)
    monkeypatch.setattr(audit, "time", SimpleNamespace(monotonic=lambda: 30))
    stamp, times = audit._boot_times(BOOT)
    assert stamp == 1000
    assert times["system_s"] == 20
    assert times["total_s"] == (None if total is None else total / 1e6)
    assert times["kernel_s"] == (2 if initrd else 5)
    assert times["initrd_s"] == (3 if initrd else None)
    assert times["userspace_s"] == 15
    assert times["graphical_target_s"] == 18
    raw["FinishTimestampMonotonic"] = 0
    with pytest.raises(ValueError, match="ainda está inicializando"):
        audit._boot_times(BOOT)


def test_boot_source_recovers_from_incomplete_startup_and_registers_once_per_boot(monkeypatch, capsys):
    def pending(boot):
        raise ValueError("O systemd ainda está inicializando")

    with audit._connect(write=True) as db:
        monkeypatch.setattr(audit, "_boot_times", pending)
        audit._record_boot(db, BOOT)
        audit._record_boot(db, BOOT)
    assert audit.history(source="boot")["sources"]["boot"]["quality"] == "unknown"
    other_boot = "00000000-0000-0000-0000-000000000001"
    timing = {"total_s": None, "system_s": 20, "firmware_s": None}
    monkeypatch.setattr(audit, "_boot_times", lambda boot: (1000, timing))
    with audit._connect(write=True) as db:
        audit._record_boot(db, BOOT)
        audit._record_boot(db, BOOT)
        audit._record_boot(db, other_boot)
        audit._record_boot(db, BOOT)
    assert cli.main(["audit", "history", "--source", "boot", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert len(report["events"]) == 3
    assert {e["boot_id"] for e in report["events"] if e["kind"] == "startup"} == {BOOT, other_boot}
    assert report["sources"]["boot"]["quality"] == "partial"


def test_cli_watcher_refuses_a_second_writer(capsys):
    assert audit_profile.configure(True)["ok"]
    with InstanceLock():
        assert cli.main(["audit", "watch", "--json"]) != 0
    assert "instância do Fôlego" in capsys.readouterr().out
    assert audit.history()["quality"] == "missing"


def test_continuous_history_records_outside_the_auditor_without_allowing_auditor_only_gaps(monkeypatch, capsys):
    for name in ("_mounts", "_disks", "_disk_capacity", "_packages", "_flatpak", "_services"):
        monkeypatch.setattr(audit, name, lambda *args, **kwargs: {})
    monkeypatch.setattr(audit, "_journal", lambda *args, **kwargs: ([], ""))
    monkeypatch.setattr(audit, "_boot_times", lambda boot: (1000, {
        "total_s": 30, "system_s": 20, "firmware_s": 8, "loader_s": 2,
    }))
    assert audit_profile.history_status() == {"ok": True, "enabled": False}  # default keeps the old rule
    recorder = audit.HostAuditRecorder()
    recorder.record(_snapshot(100))
    assert audit.history()["quality"] == "missing"
    assert cli.main(["audit", "history-enable", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["enabled"] is True
    assert audit_profile.normal() and audit_profile.records()  # effects stay allowed: only recording changed
    recorder.record(_snapshot(200))
    events = audit.history(source="metrics")["events"]
    assert len(events) == 1 and events[0]["data"]["agents"] == {}
    assert cli.main(["audit", "history-disable"]) == 0
    assert not audit_profile.records()
    recorder.record(_snapshot(400))
    assert len(audit.history(source="metrics")["events"]) == 1
    path = audit_profile.paths.config_dir() / audit_profile.HISTORY_FILE
    path.write_text('{"schema":1,"enabled":"sim"}')
    assert audit_profile.history_status()["ok"] is False and not audit_profile.records()


def test_deck_defers_costly_inventories_but_keeps_samples_incidents_and_baselines(monkeypatch):
    assert audit_profile.configure_history(True)["ok"]
    calls, journal = [], []
    def inventory(*args, **kwargs):
        calls.append(1)
        return {"state": str(len(calls))}
    for name in ("_mounts", "_disks", "_disk_capacity", "_packages", "_flatpak", "_services", "_system"):
        monkeypatch.setattr(audit, name, inventory)
    def observe(*a, **kw):
        journal.append(kw["crash"])
        return [], ""
    monkeypatch.setattr(audit, "_journal", observe)
    monkeypatch.setattr(audit, "_record_boot", lambda *_: None)
    recorder = audit.HostAuditRecorder()
    recorder.record(_snapshot(100))
    count = len(calls)
    assert count > 5
    for i, state in enumerate(("hold", "recovering", "hold")):
        recorder.record(replace(_snapshot(160+i*60), jupiter=True, recovery_guard={"state": state}))
    assert len(calls) == count and journal == [True, False] * 4
    report = audit.history(source="metrics")
    assert len(report["events"]) == 4
    assert report["quality"] == "partial" and report["sources"]["packages"]["confirmed"]
    assert report["events"][-1]["data"]["agent_scopes_partial"]
    assert "enabled-system" in report["events"][-1]["data"]["deferred_inventories"]
    recorder.record(replace(_snapshot(340), jupiter=True, recovery_guard={"state": "clear"}))
    assert not recorder.error and len(calls) == count * 2
    events = audit.history(source="packages")["events"]
    assert [e["kind"] for e in events] == ["baseline", "source", "changed", "source"]
    assert events[1]["data"]["quality"] == "partial" and events[3]["data"]["quality"] == "ok"
    assert events[2]["data"]["before"] != events[2]["data"]["after"]


def test_marker_episode_and_hourly_keep_boot_and_window(monkeypatch):
    assert audit_profile.configure_history(True)["ok"]
    monkeypatch.setattr(audit, "read_boot_id", lambda: BOOT)
    monkeypatch.setattr(audit.time, "time", lambda: 10000)
    marker = audit.mark_slow()
    assert audit.mark_slow() == marker
    with audit._connect(write=True) as db:
        for stamp in (9000, 9800, 10060, 10400):
            audit._event(db, stamp, BOOT, "metrics", "sample", "", {"collector_read_ms": 10})
        audit._event(db, 9999, "00000000-0000-0000-0000-000000000001",
                     "metrics", "sample", "", {"collector_read_ms": 100})
    result = audit.episode(marker)
    assert result["before"]["samples"] == result["after"]["samples"] == 1
    assert result["before"]["collector_read_ms"]["max"] == 10
    assert sum(h["samples"] for h in audit.hourly(1, now=10500)["hours"]) == 5
