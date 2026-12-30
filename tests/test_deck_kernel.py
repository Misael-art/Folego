"""No real boot entries, packages, elevated processes, reservations or network."""
import hashlib
import json
import subprocess
from types import SimpleNamespace

import pytest

from folego import audit_profile, cli, paths
from folego.actions import deck_kernel as action
from folego.adapters import deck_kernel as native
from folego.core.deck_driver import Driver
from folego.core.deck_grub import Unproven
from test_deck_grub import NEW, OLD, SAVED, config

BOOT = "37c4a00f-5c4a-4141-80ad-0dab0a38a222"
NEW_ID = SAVED.replace(OLD, NEW)


class FakeHost:
    def __init__(self):
        self.selected = ""
        self.installed = self.damaged = self.lost_reply = self.download_required = False
        self.writes = []
        self.model, self.release = "Jupiter", OLD

    def detect(self):
        return Driver(self.model, self.release, "active" if self.release == NEW else "missing", "Steam Deck")

    def notes(self):
        return []

    def eligible(self, fallback):
        pass

    def check(self, request):
        assert request.model == self.model

    def prepare(self, fallback):
        op = "restore" if fallback else "select" if self.installed else "install"
        return native.Request(BOOT, self.model, self.release, OLD, op, self.download_required)

    def saved(self):
        return self.selected

    def entries(self, request, *, both):
        if both and (not self.installed or self.damaged):
            raise Unproven("initramfs não confirmado")
        return SAVED, "simple", NEW_ID if both else None, "menu"

    def _writing(self, name):
        state = action._read()
        assert state["offer"] is None
        step = state["receipt"]["steps"][-1]
        assert step["action"] == name and step["result"] == "intent"
        self.writes.append(name)

    def choose(self, request, expected, selection, stamp):
        assert self.selected == expected and stamp == "menu"
        self._writing("restore" if request.operation == "restore" else
                      "select" if selection == NEW_ID else "fallback")
        self.selected = selection
        if self.lost_reply and selection == NEW_ID:
            raise OSError("lost")

    def download(self, request):
        self._writing("download")
        self.download_required = False

    def verify_cache(self):
        assert not self.download_required

    def install(self, request, fallback_selector, menu_stamp):
        self._writing("install")
        assert fallback_selector == SAVED == self.selected and menu_stamp == "menu"
        self.installed = True


@pytest.fixture
def host(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, "state_dir", lambda: tmp_path / "state")
    monkeypatch.setattr(paths, "config_dir", lambda: tmp_path / "config")
    monkeypatch.setattr(action, "read_boot_id", lambda: BOOT)
    monkeypatch.setattr(action, "_capacity", lambda participant=False: None)
    monkeypatch.setattr(native, "_write", lambda *a, **k: pytest.fail("unexpected write"))
    monkeypatch.setattr(native, "_query", lambda *a, **k: pytest.fail("unexpected query"))
    return FakeHost()


def apply(host, key):
    return action._participant(host, "apply", key)


def test_explicit_one_use_request_installs_in_parallel_and_restores_after_boot(host):
    host.download_required = True
    plan = action.propose(host)
    assert plan["download"] and native.SHA256 in plan["message"] and not host.writes
    result = apply(host, plan["id"])
    assert result["ok"] and result["state"] == "done"
    assert host.writes == ["download", "fallback", "install", "select"]
    assert host.selected == NEW_ID and all(s["result"] == "confirmed" for s in result["steps"])
    with pytest.raises(Unproven):
        apply(host, plan["id"])
    host.release = NEW
    assert action.status(host)["can_restore"]
    restore = action.propose(host, restore=True)
    assert apply(host, restore["id"])["ok"]
    assert host.selected == SAVED and host.writes[-1] == "restore"
    assert not action.status(host)["can_restore"]
    assert action._read()["previous"][0]["id"] == plan["id"]


def test_already_installed_without_reinstallation_and_manual_change_preserved(host):
    host.installed = True
    host.selected = SAVED
    plan = action.propose(host)
    assert plan["operation"] == "select"
    assert apply(host, plan["id"])["ok"] and host.writes == ["select"]
    restore = action.propose(host, restore=True)
    host.selected = "another OS"
    refused = apply(host, restore["id"])
    assert not refused["ok"] and refused["state"] == "stopped"
    assert not action.status(host)["pending"]
    assert host.writes == ["select"] and host.selected == "another OS"


def test_incomplete_initrd_holds_return_and_blocks_blind_retries(host):
    host.damaged = True
    key = action.propose(host)["id"]
    result = apply(host, key)
    assert not result["ok"] and result["state"] == "unknown"
    assert host.writes == ["fallback", "install"] and host.selected == SAVED
    with pytest.raises(Unproven):
        action.propose(host)
    with pytest.raises(Unproven):
        action._participant(host, "reconcile", key)
    host.damaged = False
    assert action._participant(host, "reconcile", key)["state"] == "stopped"
    assert host.writes == ["fallback", "install"]
    assert action.propose(host)["operation"] == "select"


def test_lost_selection_reply_is_reconciled_without_replay(host):
    host.lost_reply = True
    key = action.propose(host)["id"]
    assert not apply(host, key)["ok"]
    assert action.status(host)["pending"]
    assert action._participant(host, "reconcile", key)["state"] == "done"
    assert host.writes.count("select") == 1 and action.status(host)["can_restore"]


def test_denies_auditor_expired_different_boot_or_request(host, monkeypatch):
    key = action.propose(host)["id"]
    for invalid in (None, "", "wrong", "f"*32):
        with pytest.raises(Unproven):
            apply(host, invalid)
    assert audit_profile.configure(True)["ok"]
    with pytest.raises(Unproven):
        apply(host, key)
    assert audit_profile.configure(False)["ok"]
    with monkeypatch.context() as patch:
        patch.setattr(action, "read_boot_id", lambda: "different")
        with pytest.raises(Unproven):
            apply(host, key)
    with monkeypatch.context() as patch:
        patch.setattr(action, "_time", lambda: 10**12)
        with pytest.raises(Unproven):
            apply(host, key)
    host.download_required = True
    assert not apply(host, key)["ok"]
    assert not host.writes


def test_protect_unrelated_default_unknown_receipt_and_no_capacity(host, monkeypatch):
    host.selected = "Windows"
    assert not apply(host, action.propose(host)["id"])["ok"]
    assert not host.writes
    with monkeypatch.context() as patch:
        def wait():
            raise Unproven("aguarde")
        patch.setattr(action, "_capacity", wait)
        with pytest.raises(Unproven):
            action.propose(host)
    action._state().write_text('{"schema":99}')
    with pytest.raises(ValueError):
        action.propose(host)
    assert not host.writes


def test_no_privilege_on_default_cli_or_missing_confirmation(host, monkeypatch, capsys):
    monkeypatch.setattr(action, "BigLinux", lambda: host)
    assert cli.main(["deck-kernel", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["driver"]["state"] == "missing"
    assert cli.main(["deck-kernel", "plan", "--json"]) == 0
    key = json.loads(capsys.readouterr().out)["id"]
    assert cli.main(["deck-kernel", "apply", "--json"]) != 0
    assert not json.loads(capsys.readouterr().out)["ok"]
    def run(argv, **kwargs):
        assert argv[4:6] == ["session", "run"]
        assert argv[argv.index("--ram-mib")+1] == str(action.RAM)
        assert argv[-3:] == ["folego.actions.deck_kernel", "apply", key]
        assert kwargs["start_new_session"] and "timeout" not in kwargs
        assert apply(host, key)["ok"]
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(action.subprocess, "run", run)
    assert cli.main(["deck-kernel", "apply", "--confirmar", key, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["state"] == "done"


def test_deadline_or_write_failure_never_runs_unjournaled_effects(host, monkeypatch):
    key = action.propose(host)["id"]
    save = action.save_object
    def fail(path, value):
        if value["receipt"] and value["receipt"]["steps"]:
            raise OSError("storage")
        save(path, value)
    monkeypatch.setattr(action, "save_object", fail)
    with pytest.raises(Unproven):
        apply(host, key)
    assert not host.writes and action.status(host)["pending"]


@pytest.mark.parametrize("result,ok,exempt,allowed", [
    (0, True, True, True), (0, True, 1, False), (1, True, True, False), (0, False, True, False),
    (0, True, False, False),
])
def test_manual_download_only_unless_success_and_true_flags(monkeypatch, result, ok, exempt, allowed):
    def reply(argv, **kw):
        assert argv[-3:] == ["downloads", "check", "--json"]
        return subprocess.CompletedProcess(argv, result, json.dumps({"ok": ok, "exempt": exempt}))
    monkeypatch.setattr(native, "bounded_command", reply)
    if allowed:
        native._network()
    else:
        with pytest.raises(Unproven):
            native._network()


def test_pinned_single_package_only_and_no_partial_upgrade(monkeypatch):
    line = "|".join([native.REPO, native.PACKAGE, native.VERSION, "x86_64", native.SHA256, native.FILE,
                     "big-secureboot<1.3.0", ""])
    def query(name, op, *args, **kwargs):
        assert name == "pacman"
        if op == "-Sp":
            assert args[-1] == native.TARGET
            return subprocess.CompletedProcess([], 0, output, "")
        if op == "-T":
            return subprocess.CompletedProcess([], 127, args[0], "")
        assert op == "-Qu"
        return subprocess.CompletedProcess([], 0 if pending else 1, pending, "")
    monkeypatch.setattr(native, "_query", query)
    output, pending = line, ""
    native._transaction()
    for output, pending in ((line + "\nextra", ""), (line + "linux618", ""),
                            (line.replace(native.SHA256, "bad"), ""), (line, "update"),
                            (line.replace("big-secureboot", "linux618"), "")):
        with pytest.raises(Unproven):
            native._transaction()


def test_pacman_uses_pinned_package_in_isolated_network_without_untrusted_paths(monkeypatch):
    host = native.BigLinux()
    req = native.Request(BOOT, "Jupiter", OLD, OLD, "install", True)
    calls = []
    for name in ("preinstall", "check"):
        monkeypatch.setattr(host, name, lambda r: None)
    monkeypatch.setattr(host, "saved", lambda: SAVED)
    for name in ("_power", "_margin"):
        monkeypatch.setattr(native, name, lambda: None)
    monkeypatch.setattr(native, "_tool", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(native, "_trusted", lambda *a, **k: "stamp")
    monkeypatch.setattr(native, "_cached", lambda: bool(calls))
    monkeypatch.setattr(native, "_network", lambda: calls.append("checked"))
    monkeypatch.setattr(native, "_write", lambda *args: calls.append(args))
    host.download(req)
    host.install(req, SAVED, "stamp")
    assert calls == ["checked", ("pacman", "-Sw", "--needed", "--noconfirm", native.TARGET),
                     ("unshare", "--net", "--", "/usr/bin/pacman", "-S", "--needed", "--noconfirm", native.TARGET)]
    with pytest.raises(Unproven):
        host.install(req, "other", "stamp")
    assert len(calls) == 3


def test_cache_requires_expected_bytes_and_digest(tmp_path, monkeypatch):
    path = tmp_path / native.FILE
    path.write_bytes(b"ABC")
    (tmp_path / (native.FILE + ".sig")).write_bytes(b"sig")
    monkeypatch.setattr(native, "CACHE", tmp_path)
    monkeypatch.setattr(native, "_trusted", lambda *a, **kw: "same")
    monkeypatch.setattr(native, "SHA256", hashlib.sha256(b"ABC").hexdigest())
    assert native._cached()
    path.write_bytes(b"XYZ")
    with pytest.raises(Unproven):
        native._cached()


def test_menu_bound_to_image_module_tree_and_root(monkeypatch):
    monkeypatch.setattr(native, "_trusted", lambda *a, **kw: "stamp")
    monkeypatch.setattr(native, "_image", lambda r: "vmlinuz-6.18-x86_64" if r == OLD else native.IMAGE)
    monkeypatch.setattr(native, "_drivers", lambda: None)
    monkeypatch.setattr(native, "_menu", lambda: config())
    host = native.BigLinux()
    monkeypatch.setattr(host, "check", lambda r: None)
    def query(name, *args, **kwargs):
        release = NEW if "linux-big73" in str(args[-1]) else OLD
        text = "111-222 /@" if name == "findmnt" else f"init\nusr/lib/modules/{release}/kernel/core.ko.zst"
        return SimpleNamespace(stdout=text)
    monkeypatch.setattr(native, "_query", query)
    request = native.Request(BOOT, "Jupiter", OLD, OLD, "install", False)
    assert host.entries(request, both=True) == (SAVED, "", NEW_ID, "stamp")
    monkeypatch.setattr(native, "_query", lambda *a, **k: SimpleNamespace(stdout="init"))
    with pytest.raises(Unproven):
        host.entries(request, both=True)


def test_root_programs_use_fixed_argv_and_never_timeout_a_write(monkeypatch):
    calls = []
    monkeypatch.setattr(native, "_tool", lambda name: "/usr/bin/" + name)
    def run(argv, **kw):
        assert "timeout" not in kw and not kw.get("shell") and kw["env"] == native.SAFE_ENV
        assert kw["cwd"] == "/" and kw["stdin"] == subprocess.DEVNULL and kw["start_new_session"]
        calls.append(argv)
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(native.subprocess, "run", run)
    host = native.BigLinux()
    state = iter((SAVED, NEW_ID))
    monkeypatch.setattr(host, "saved", lambda: next(state))
    monkeypatch.setattr(host, "check", lambda _: None)
    monkeypatch.setattr(native, "_trusted", lambda *a, **k: "stamp")
    for name in ("_power", "_margin"):
        monkeypatch.setattr(native, name, lambda: None)
    host.choose(None, SAVED, NEW_ID, "stamp")
    assert calls == [["/usr/bin/pkexec", "--disable-internal-agent", "/usr/bin/grub-editenv",
                      "/boot/grub/grubenv", "set", "saved_entry=" + NEW_ID]]


def test_unreadable_external_grub_block_is_not_an_empty_default(monkeypatch):
    monkeypatch.setattr(native, "_trusted", lambda *a, **kw: "stamp")
    def query(name, *args, **kw):
        assert name == "grub-editenv" and kw["admin"] and args[-1] == "list"
        return SimpleNamespace(stdout="menu_auto_hide=1\n", stderr="cannot open device")
    monkeypatch.setattr(native, "_query", query)
    with pytest.raises(Unproven):
        native.BigLinux().saved()


def test_revoke_exemption_before_transfer_and_preserve_caller(monkeypatch):
    host = native.BigLinux()
    request = native.Request(BOOT, "Jupiter", OLD, OLD, "install", True)
    monkeypatch.setattr(host, "preinstall", lambda r: None)
    monkeypatch.setattr(native, "_cached", lambda: False)
    monkeypatch.setattr(native, "bounded_command", lambda *a, **kw:
                        SimpleNamespace(returncode=0, stdout='{"ok":true,"exempt":false}'))
    monkeypatch.setattr(native, "_write", lambda *a: pytest.fail("download"))
    with pytest.raises(Unproven):
        host.download(request)


def test_power_and_clock_require_evidence(monkeypatch):
    ok = SimpleNamespace(status=native.OK)
    pack = SimpleNamespace(percent=60, status="Charging")
    monkeypatch.setattr(native.sysfs, "read_external_power", lambda _: (True, ok))
    monkeypatch.setattr(native.sysfs, "read_battery", lambda _: (pack, ok))
    native._power()
    pack.status = "Discharging"
    with pytest.raises(Unproven):
        native._power()
    monkeypatch.setattr(native.sysfs, "cpu_frequencies", lambda *_: (400000,)*8)
    with pytest.raises(Unproven):
        native._margin()
    monkeypatch.setattr(native.sysfs, "cpu_frequencies", lambda *_: (1400000,)*8)
    monkeypatch.setattr(native.sysfs, "read_temperature", lambda *_: (56, "acpitz"))
    monkeypatch.setattr(native.sysfs, "read_thermal_trips", lambda *_: (None, None))
    with pytest.raises(Unproven):
        native._margin()
    monkeypatch.setattr(native.sysfs, "read_thermal_trips", lambda *_: (100, 105))
    native._margin()


def test_rejected_reservation_never_becomes_an_install(monkeypatch):
    monkeypatch.setattr(action.workload, "capacity", lambda *a:
                        {"decision": "wait", "reasons": ["aguarde"]})
    with pytest.raises(Unproven, match="aguarde"):
        action._capacity()
    monkeypatch.setattr(action.workload, "checkpoint", lambda _: {"decision": "unknown", "reasons": ["?"]})
    with pytest.raises(Unproven):
        action._capacity(participant=True)
