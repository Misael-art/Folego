"""Crash evidence drop-ins: exact ownership, reversible effect and honest outcomes."""
import os
import subprocess
from pathlib import Path

import pytest

from folego.actions import crash_evidence as actions
from folego.core import crash_evidence as spec

CMDLINE = ("root=UUID=x rw rootflags=subvol=@ nowatchdog tsc=nowatchdog audit=0 nomce "
           "skew_tick=1 nosoftlockup clearcpuid=514 quiet splash")


def _grub_effective(tmp_path, cmdline, *, with_dropin=True):
    """Source the files the way grub-mkconfig does (POSIX sh, set -e)."""
    base = tmp_path / "grub"
    base.write_text(f"GRUB_CMDLINE_LINUX_DEFAULT='{cmdline}'\n")
    dropin = tmp_path / "90-folego.cfg"
    dropin.write_text(spec.GRUB_TEXT)
    script = f'set -e; . "{base}"; ' + (f'. "{dropin}"; ' if with_dropin else "") + \
        'printf "%s|%s" "$GRUB_CMDLINE_LINUX_DEFAULT" "$-"'
    return subprocess.run(["/bin/sh", "-c", script], capture_output=True, text=True,
                          check=True).stdout.split("|")


def test_grub_dropin_removes_only_the_diagnostic_flags(tmp_path):
    value, shell_flags = _grub_effective(tmp_path, CMDLINE)
    assert value.split() == ["root=UUID=x", "rw", "rootflags=subvol=@", "audit=0",
                             "skew_tick=1", "clearcpuid=514", "quiet", "splash"]
    assert "f" not in shell_flags  # globbing restored for the rest of grub-mkconfig
    assert spec.cmdline_flags(CMDLINE) == list(spec.FLAGS)
    assert spec.cmdline_flags(value) == []
    assert _grub_effective(tmp_path, "quiet * splash")[0] == "quiet * splash"
    assert _grub_effective(tmp_path, "nomce nomce")[0] == ""


def _fake_tools(tmp_path, *, grub_code=0):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls"
    for name, code in (("systemctl", 0), ("grub-mkconfig", grub_code)):
        tool = bin_dir / name
        tool.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\nexit {code}\n')
        tool.chmod(0o755)
    return bin_dir, log


def _run_script(tmp_path, action, op, *, bin_dir, gdir_exists=True):
    argv, _ = spec.command(action, op)
    jdir, gdir = tmp_path / "journald.conf.d", tmp_path / "grub.d"
    if gdir_exists:
        gdir.mkdir(exist_ok=True)
    args = list(argv[1:])
    args[args.index(spec.JOURNALD_DIR)] = str(jdir)
    args[args.index(spec.JOURNALD_DROPIN)] = str(jdir / "60.conf")
    args[args.index(spec.GRUB_DIR)] = str(gdir)
    args[args.index(spec.GRUB_DROPIN)] = str(gdir / "90.cfg")
    args[args.index(spec.GRUB_OUTPUT)] = str(tmp_path / "grub.cfg")
    env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}")
    done = subprocess.run(args, capture_output=True, text=True, env=env)
    receipt = jdir / f"60.conf.result-{op}"
    return done, jdir / "60.conf", gdir / "90.cfg", receipt


def test_privileged_script_is_reversible_and_receipts_each_stage(tmp_path):
    bin_dir, log = _fake_tools(tmp_path)
    done, jfile, gfile, receipt = _run_script(tmp_path, "enable", "a" * 32, bin_dir=bin_dir)
    assert done.returncode == 0, done.stderr
    assert jfile.read_text() == spec.JOURNALD_TEXT and gfile.read_text() == spec.GRUB_TEXT
    assert receipt.read_text().split() == ["a" * 32, "enable", "0", "3"]
    assert "systemctl restart systemd-journald.service" in log.read_text()
    assert "grub-mkconfig -o" in log.read_text()
    done, jfile, gfile, second = _run_script(tmp_path, "disable", "b" * 32, bin_dir=bin_dir)
    assert done.returncode == 0, done.stderr
    assert not jfile.exists() and not gfile.exists()
    assert second.read_text().split() == ["b" * 32, "disable", "0", "3"]
    assert not receipt.exists()  # only the latest receipt is kept


def test_privileged_script_refuses_foreign_content_and_reports_partial(tmp_path):
    bin_dir, _ = _fake_tools(tmp_path, grub_code=1)
    jdir = tmp_path / "journald.conf.d"
    jdir.mkdir()
    (jdir / "60.conf").write_text("[Journal]\nSystemMaxUse=1G\n")
    done, jfile, gfile, receipt = _run_script(tmp_path, "enable", "c" * 32, bin_dir=bin_dir)
    assert done.returncode == 3 and not receipt.exists()
    assert jfile.read_text() == "[Journal]\nSystemMaxUse=1G\n" and not gfile.exists()
    jfile.unlink()
    done, jfile, gfile, receipt = _run_script(tmp_path, "enable", "d" * 32, bin_dir=bin_dir)
    assert done.returncode == 1
    assert receipt.read_text().split() == ["d" * 32, "enable", "1", "2"]


class _Paths:
    def __init__(self, tmp_path):
        self.journald = tmp_path / "60.conf"
        self.grub = tmp_path / "90.cfg"
        self.cmdline = tmp_path / "cmdline"
        self.cmdline.write_text(CMDLINE + "\n")


def _backend(tmp_path, monkeypatch, run, receipt_fn):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    files = _Paths(tmp_path)
    audit = []
    backend = actions.CrashEvidence(
        run=run, receipt_fn=receipt_fn, journald=str(files.journald), grub=str(files.grub),
        cmdline_path=str(files.cmdline), owner_uid=os.getuid(),
        audit=type("A", (), {"append": lambda self, **kw: audit.append(kw)})())
    return backend, files, audit


def test_backend_records_intent_confirms_files_and_reverts(tmp_path, monkeypatch):
    receipts = {}

    def run(argv, **kwargs):
        op, action = argv[5], argv[6]
        assert actions.CrashEvidence(path=tmp_path / "state/folego/crash-evidence.json")._last()[
            "state"] == "intended"  # intention is durable before the effect
        files = _Paths(tmp_path)
        if action == "enable":
            files.journald.write_text(spec.JOURNALD_TEXT)
            files.grub.write_text(spec.GRUB_TEXT)
        else:
            files.journald.unlink()
            files.grub.unlink()
        receipts[op] = (action, 0, 3)
        return subprocess.CompletedProcess(argv, 0, "files\n", "")

    backend, files, audit = _backend(tmp_path, monkeypatch, run, lambda op: receipts.get(op))
    assert backend.status()["state"] == "disabled"
    result = backend.set_enabled(True)
    assert result["state"] == "enabled" and not result.get("failed")
    assert "vale após reiniciar" in result["message"]
    assert audit[-1]["outcome"] == "ok"
    assert backend.set_enabled(True)["state"] == "enabled" and len(audit) == 1  # no repeat
    result = backend.set_enabled(False)
    assert result["state"] == "disabled" and audit[-1]["outcome"] == "ok"


def test_backend_never_reads_missing_receipt_as_success_or_touches_foreign(tmp_path, monkeypatch):
    calls = []

    def cancelled(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 126, "", "")

    backend, files, audit = _backend(tmp_path, monkeypatch, cancelled, lambda op: None)
    result = backend.set_enabled(True)
    assert result["failed"] and result["last"]["state"] == "refused"
    assert "cancelada" in result["message"]

    def lost(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 300)

    backend, files, audit = _backend(tmp_path, monkeypatch, lost, lambda op: None)
    result = backend.set_enabled(True)
    assert result["failed"] and result["last"]["state"] == "unknown"
    backend.run = cancelled
    assert backend.set_enabled(True)["outcome"] == "unknown"
    assert backend.set_enabled(False)["outcome"] == "unknown"
    assert len(calls) == 1  # neither direction may overwrite the unresolved intent
    files.grub.write_text("GRUB_CMDLINE_LINUX_DEFAULT=custom\n")
    calls.clear()
    result = backend.set_enabled(True)
    assert result["state"] == "foreign" and result["failed"] and calls == []
    assert str(files.grub) in result["message"]


def test_receipt_requires_root_ownership(tmp_path):
    op = "e" * 32
    dropin = tmp_path / "60.conf"
    Path(f"{dropin}.result-{op}").write_text(f"{op} enable 0 3\n")
    if os.getuid() != 0:
        with pytest.raises(actions.CrashEvidenceError, match="não comprovado"):
            actions.receipt(op, dropin=str(dropin))
    else:
        Path(f"{dropin}.result-{op}").chmod(0o666)
        with pytest.raises(actions.CrashEvidenceError, match="não comprovado"):
            actions.receipt(op, dropin=str(dropin))
    assert actions.receipt("f" * 32, dropin=str(dropin)) is None


def test_status_does_not_overwrite_intent_and_parallel_effect_is_refused(tmp_path, monkeypatch):
    def run(argv, **kwargs):
        before = backend.path.read_bytes()
        assert backend.status()["last"]["state"] == "unknown"
        assert backend.path.read_bytes() == before
        with pytest.raises(actions.CrashEvidenceError, match="em andamento"):
            backend.set_enabled(False)
        return subprocess.CompletedProcess(argv, 126, "", "")

    backend, _, _ = _backend(tmp_path, monkeypatch, run, lambda op: None)
    assert backend.set_enabled(True)["outcome"] == "refused"
