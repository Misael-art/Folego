"""Private, bounded observations only. Never touch the running kernel or its pstore."""
import json
import os

from folego.adapters import display_health

BOOT = "a" * 32


def _journal(messages, boot=BOOT):
    return "\n".join(json.dumps({"_BOOT_ID": boot, "_TRANSPORT": "kernel",
                                "__MONOTONIC_TIMESTAMP": str(1000 + i), "MESSAGE": m})
                     for i, m in enumerate(messages))


def test_previous_kernel_categories_share_one_query_and_keep_no_payload():
    calls = []
    def run(argv, timeout):
        calls.append(argv)
        return 0, _journal(["NMI watchdog: Enabled", "thermal: registered governor",
                            "amdgpu: GPU reset begin PRIVATE", "BUG: soft lockup - CPU#0",
                            "nvme nvme0: I/O timeout", "Kernel panic - not syncing: PRIVATE"]), ""
    report = display_health.journal_events(run, BOOT)
    assert len(calls) == 1 and "-k" in calls[0] and "PRIVATE" not in str(report)
    assert report["events"] == [{"kind": "reset", "mono_us": 1002}]
    assert [e["kind"] for e in report["kernel"]] == ["gpu", "lockup", "storage", "panic"]
    assert display_health.journal_events(run, "b"*32)["state"] == "unknown"


def test_prior_kernel_is_persisted_even_without_a_timeline(tmp_path):
    from folego.adapters import host_incidents
    folder = tmp_path / "history"
    folder.mkdir(mode=0o700)
    boot = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    events = display_health.journal_events(lambda *_: (0, _journal(["Kernel panic - not syncing"]), ""), BOOT)
    item = {"journal_tail": {"mono_us": 1200}, "end": "inconclusive", "display_events": events}
    assert host_incidents.incident(folder, boot, item, record=True)["state"] == "saved"
    data = host_incidents.load(folder, boot)
    assert not data["samples"] and data["display_events"]["kernel"][0]["kind"] == "panic"
    assert data["quality"] != "ok"
    later = host_incidents.incident(folder, boot, {"display_events": {"state": "unknown"}})
    assert "panic" in later["detail"] and "preservad" in later["detail"]
    assert "panic" not in host_incidents.incident(folder, boot, item)["detail"]


def test_pstore_distinguishes_permission_absence_and_disabled_efi(tmp_path):
    from folego.adapters.kernel_evidence import observe_pstore, pstore_text
    sys = tmp_path / "sys"
    efi = sys / "module/efi_pstore/parameters/pstore_disable"
    efi.parent.mkdir(parents=True)
    efi.write_text("Y\n")
    archive = tmp_path / "archive"
    assert observe_pstore(sys, archive)["archive"]["state"] == "unknown"
    archive.mkdir()
    nested = archive / "12345"
    nested.mkdir()
    entry = nested / "dmesg-efi-123"
    entry.write_text("Kernel panic - not syncing PRIVATE")
    result = observe_pstore(sys, archive, owner=os.getuid())
    assert result["efi"] == "disabled" and "EFI" in pstore_text(result)
    assert result["archive"]["signals"] == ["panic"]
    assert "PRIVATE" not in str(result) and entry.exists()
    assert "boot_id" not in result and result["live"]["state"] == "unknown"
    (archive / "dmesg-efi-4").symlink_to(entry)
    assert observe_pstore(sys, archive, owner=os.getuid())["archive"]["state"] != "ok"
    efi.write_text("?")
    assert observe_pstore(sys, archive, owner=os.getuid())["efi"] == "unknown"


def test_pstore_rejects_unexpected_objects_and_limits_directory(tmp_path):
    from folego.adapters.kernel_evidence import observe_pstore
    root = tmp_path / "pstore"
    root.mkdir()
    os.mkfifo(root / "dmesg-ramoops-0")
    for i in range(40):
        (root / f"console-ramoops-{i}").write_text("cpu: ok")
    result = observe_pstore(tmp_path, root, owner=os.getuid())
    assert result["archive"]["state"] in ("limited", "unknown")
    assert result["archive"].get("records", 0) <= 4
