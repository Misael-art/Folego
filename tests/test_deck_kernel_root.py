"""The elevated helper is exercised without root, real packages or boot files."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from folego.adapters import deck_kernel as native
from folego.adapters import deck_kernel_root as root
from folego.core.deck_grub import Unproven
from test_deck_grub import SAVED


def test_only_fixed_programs_and_validated_names():
    assert root.command("install")[-4:] == ["-U", "--needed", "--noconfirm", root.CACHE + "/" + root.FILE]
    assert "--net" in root.command("install")
    assert root.command("select", SAVED) == ["grub-editenv", root.ENV, "set", "saved_entry=" + SAVED]
    assert root.command("initrd", "initramfs-linux-big73.img")[-1] == "/boot/initramfs-linux-big73.img"
    for verb, arg in (("install", "/tmp/x"), ("select", None), ("select", "x"), ("select", SAVED + "\nnext_entry=1"),
                      ("initrd", "../../etc/shadow"), ("initrd", "initramfs-linux-big73.img\n"), ("sh", "id"),
                      ("menu", "/etc/shadow"), ("environment", 1)):
        with pytest.raises(ValueError):
            root.command(verb, arg)


@pytest.fixture
def cache(monkeypatch, tmp_path):
    monkeypatch.setattr(root, "CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(root, "SIZE", 3)
    monkeypatch.setattr(root, "SHA256", hashlib.sha256(b"ABC").hexdigest())
    (tmp_path / "cache").mkdir()
    source = tmp_path / root.FILE
    source.write_bytes(b"ABC")
    Path(str(source) + ".sig").write_bytes(b"s" * 100)
    return source


def test_stage_stores_only_the_pinned_bytes_with_a_signature(cache, tmp_path):
    root.stage(str(cache))
    stored = tmp_path / "cache" / root.FILE
    assert stored.read_bytes() == b"ABC" and stored.stat().st_mode & 0o777 == 0o644
    root.stage(str(stored))  # Already in the package cache.
    assert stored.read_bytes() == b"ABC"
    cache.write_bytes(b"XYZ")
    with pytest.raises(ValueError):
        root.stage(str(cache))
    assert stored.read_bytes() == b"ABC"
    assert sorted(p.name for p in stored.parent.iterdir()) == [root.FILE, root.FILE + ".sig"]


def test_stage_refuses_links_other_names_and_a_missing_signature(cache, tmp_path):
    link = tmp_path / "links" / root.FILE
    link.parent.mkdir()
    link.symlink_to(cache)
    other = tmp_path / "other.pkg.tar.zst"
    other.write_bytes(b"ABC")
    for source in (str(link), str(other), root.FILE, None):
        with pytest.raises((OSError, ValueError)):
            root.stage(source)
    Path(str(cache) + ".sig").unlink()
    with pytest.raises(OSError):
        root.stage(str(cache))
    assert not list((tmp_path / "cache").iterdir())


def test_serve_answers_each_line_and_reports_refusals(monkeypatch):
    calls = []
    monkeypatch.setattr(root, "run", lambda argv, write: calls.append((argv[0], write)) or
                        {"code": 0, "out": "", "err": ""})
    sink = io.BytesIO()
    lines = [{"verb": "check"}, {"verb": "sh", "arg": "id"}, {"verb": "select", "arg": SAVED}]
    root.serve(io.BytesIO(b"".join(json.dumps(x).encode() + b"\n" for x in lines) + b"broken\n"), sink)
    replies = [json.loads(x) for x in sink.getvalue().splitlines()]
    assert replies[0] == {"ready": True} and [r["code"] for r in replies[1:]] == [0, 255, 0, 255]
    assert calls == [("grub-script-check", False), ("grub-editenv", True)]


def test_a_write_has_no_deadline_and_a_failure_returns_its_reason(monkeypatch):
    real, seen = subprocess.run, []
    def run(argv, **kwargs):
        seen.append(kwargs["timeout"])
        return real(argv, **kwargs)
    monkeypatch.setattr(root.subprocess, "run", run)
    reply = root.run(["sh", "-c", "echo progresso; echo error: motivo >&2; exit 3"], write=True)
    assert reply["code"] == 3 and reply["err"].strip().endswith("error: motivo")
    assert root.run(["sh", "-c", "echo $LC_ALL"], write=False)["out"] == "C\n"
    assert seen == [None, 60]


@pytest.fixture
def admin(monkeypatch, tmp_path):
    """Replace only pkexec: it drops its own arguments and runs the real helper as the user."""
    fake = tmp_path / "pkexec"
    monkeypatch.setattr(native, "_trusted", lambda *a, **k: "stamp")
    monkeypatch.setattr(native, "_tool", lambda name: str(fake))
    def script(body):
        fake.write_text("#!/bin/sh\n" + body)
        fake.chmod(0o755)
    script(f'shift 2\nexec {sys.executable} "$@"\n')
    client = native.Admin()
    client.script = script
    yield client
    client.close()


def test_one_authentication_serves_the_whole_conversation(admin):
    admin.open()
    first = admin._proc
    for bad in ("sh", "initrd"):
        with pytest.raises(Unproven):
            admin.read(bad, "/etc/shadow")
    with pytest.raises(Unproven, match="stage"):
        admin.write("stage", "/nonexistent")
    admin.open()
    assert admin._proc is first and first.poll() is None
    admin.close()
    assert first.wait(timeout=5) == 0


def test_cancelled_prompt_and_lost_helper_are_never_a_success(admin):
    admin.script("exit 126\n")
    with pytest.raises(Unproven, match="Polkit"):
        admin.open()
    assert admin._proc is None
    admin.script("echo '{\"ready\": true}'\nread line\nexit 0\n")
    with pytest.raises(Unproven, match="sem resposta"):
        admin.write("install")
    assert admin._proc is None


def test_termination_of_the_caller_does_not_reach_the_helper(admin):
    admin.open()
    os.kill(admin._proc.pid, 15)
    with pytest.raises(Unproven, match="conferir"):
        admin.read("sh", "id")
    assert admin._proc.poll() is None
