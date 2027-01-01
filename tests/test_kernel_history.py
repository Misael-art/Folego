"""Explicit comparison is read-only, boot-bound and excludes the active session."""
import json
import subprocess

from folego.adapters import kernel_history as history

OLD, NEW, CURRENT = (c * 32 for c in "abc")


def _fake(monkeypatch, *, error="", first=OLD, boot=NEW, extra=()):
    monkeypatch.setattr(history, "read_boot_id", lambda: CURRENT)
    calls = []
    inventory = [dict(index=i-2, boot_id=b, first_entry=i+1, last_entry=i+5)
                 for i, b in enumerate([first, NEW, CURRENT])]
    rows = [{"_BOOT_ID": first, "_TRANSPORT": "kernel", "MESSAGE": "Linux version 6.18-old (PRIVATE)"},
            {"_BOOT_ID": first, "_SYSTEMD_UNIT": "systemd-logind.service", "MESSAGE": "System is rebooting."},
            {"_BOOT_ID": boot, "_TRANSPORT": "kernel", "MESSAGE": "Linux version 7.3-new (PRIVATE)"}, *extra]
    def run(argv, **kw):
        calls.append(argv)
        assert argv[0] == "journalctl" and kw["timeout"] <= 3 and kw["max_bytes"] <= 65536
        listing = "--list-boots" in argv
        out = json.dumps(inventory) if listing else "\n".join(map(json.dumps, rows))
        return subprocess.CompletedProcess(argv, 0, out, "" if listing else error)
    monkeypatch.setattr(history, "bounded_command", run)
    return calls


def test_two_bounded_queries_exclude_active_and_do_not_claim_cause(monkeypatch):
    calls = _fake(monkeypatch)
    report = history.compare()
    assert len(calls) == 2 and CURRENT not in str(calls[1])
    assert "PRIVATE" not in str(report)
    assert report["quality"] == "ok"
    assert report["boots"][0]["boot_id"] == "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    assert [row["end"] for row in report["boots"]] == ["shutdown_recorded", "inconclusive"]
    assert report["kernels"]["7.3-new"]["without_record"] == 1
    assert report["kernels"]["6.18-old"]["requested"] == 1
    assert "7.3-new" in report["detail"] and "6.18-old" in report["detail"]


def test_duplicate_or_foreign_boot_and_partial_access_never_become_a_crash(monkeypatch):
    for options in ({"first": NEW}, {"boot": CURRENT}, {"error": "permission denied"},
                    {"extra": [{"_BOOT_ID": NEW, "_TRANSPORT": "kernel", "MESSAGE": "Linux version 5.1-other"}]}):
        _fake(monkeypatch, **options)
        result = history.compare()
        assert result["quality"] != "ok" and not result["kernels"]
    _fake(monkeypatch, extra=[{"_BOOT_ID": NEW, "_SYSTEMD_UNIT": "fake.service",
                               "MESSAGE": "System is rebooting."}])
    assert history.compare()["quality"] == "unknown"


def test_missing_boot_header_is_partial_even_when_logind_record_exists(monkeypatch):
    _fake(monkeypatch)
    original = history.bounded_command
    def missing(argv, **kwargs):
        result = original(argv, **kwargs)
        if "--list-boots" not in argv:
            result.stdout = "\n".join(result.stdout.splitlines()[1:])
        return result
    monkeypatch.setattr(history, "bounded_command", missing)
    data = history.compare()
    assert data["quality"] == "partial" and len(data["kernels"]) == 1
    assert data["boots"][0]["kernel"] is None


def test_cli_on_demand_and_no_query_if_current_boot_is_unknown(monkeypatch, capsys):
    from folego import cli
    calls = _fake(monkeypatch)
    assert cli.main(["disk", "kernels", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["effect"] == "none" and report["quality"] == "ok"
    assert len(calls) == 2
    monkeypatch.setattr(history, "read_boot_id", lambda: "")
    assert cli.main(["disk", "kernels", "--json"]) == cli.EXIT_UNKNOWN
    assert json.loads(capsys.readouterr().out)["quality"] == "unknown"
    assert len(calls) == 2
