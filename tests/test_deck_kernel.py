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
        self.refused = self.unsigned = False
        self.prompts = 0
        self.writes = []
        self.model, self.release = "Jupiter", OLD

    def detect(self):
        return Driver(self.model, self.release, "active" if self.release == NEW else "missing", "Steam Deck")

    def notes(self):
        return []

    def eligible(self, fallback):
        pass

    def authorize(self):
        # Prompted once, before any step exists.
        assert not action._read()["receipt"]["steps"]
        self.prompts += 1
        if self.refused:
            raise Unproven("Autorização cancelada")

    def package(self, request):
        assert not self.download_required
        if self.unsigned:
            raise Unproven("assinatura")

    def identity(self, request):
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
    monkeypatch.setattr(native, "Admin", lambda: pytest.fail("unexpected elevation"))
    monkeypatch.setattr(native, "_query", lambda *a, **k: pytest.fail("unexpected query"))
    return FakeHost()


def apply(host, key):
    return action._participant(host, "apply", key)


def test_explicit_one_use_request_installs_in_parallel_and_restores_after_boot(host):
    host.download_required = True
    plan = action.propose(host)
    assert plan["download"] and native.SHA256 in plan["message"] and not host.writes
    assert native.MEGABYTES in plan["message"] and "autoriza só esta transferência" in plan["message"]
    result = apply(host, plan["id"])
    assert result["ok"] and result["state"] == "done"
    assert host.writes == ["download", "fallback", "install", "select"]
    assert host.prompts == 1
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


@pytest.mark.parametrize("already_installed", [False, True])
def test_status_after_boot_does_not_repeat_an_old_reboot_instruction(
        host, monkeypatch, capsys, already_installed):
    host.installed = already_installed
    assert apply(host, action.propose(host)["id"])["ok"]
    original = action._state().read_bytes()
    assert "reinicie manualmente" in action.status(host)["message"]
    host.release = NEW
    monkeypatch.setattr(action, "read_boot_id", lambda: "04920212-57ad-4bd0-afa2-bd3ff077d8c6")
    monkeypatch.setattr(action, "BigLinux", lambda: host)
    assert cli.main(["deck-kernel", "status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["driver"]["state"] == "active"
    assert "já está em uso" in data["message"]
    assert "reinicie" not in data["message"] and "não mudou" not in data["message"]
    assert data["receipt"]["message"] == action.DONE
    assert not data["pending"] and not data["can_plan"] and data["can_restore"]
    assert action._state().read_bytes() == original and host.prompts == 1


@pytest.mark.parametrize("running,driver_state", [(OLD, "missing"), (NEW, "unbound")])
def test_boot_after_selection_keeps_kernel_and_driver_evidence_separate(
        host, monkeypatch, running, driver_state):
    assert apply(host, action.propose(host)["id"])["ok"]
    monkeypatch.setattr(action, "read_boot_id", lambda: "04920212-57ad-4bd0-afa2-bd3ff077d8c6")
    host.detect = lambda: Driver("Jupiter", running, driver_state, "Verifique o controlador.")
    data = action.status(host)
    assert data["driver"]["state"] == driver_state
    assert "Verifique o controlador." in data["message"]
    assert "reinicie" not in data["message"] and "não mudou" not in data["message"]
    assert ("já está em uso" in data["message"]) == (running == NEW)
    assert "GRUB" in data["message"]
    assert not data["can_plan"] and host.prompts == 1


def test_unknown_boot_does_not_repeat_advice_or_hide_pending_operation(host, monkeypatch):
    assert apply(host, action.propose(host)["id"])["ok"]
    monkeypatch.setattr(action, "read_boot_id", lambda: "")
    assert "reinicie" not in action.status(host)["message"]
    state = action._read()
    state["receipt"]["state"] = "unknown"
    action._save(state)
    host.release = NEW
    data = action.status(host)
    assert action.WARNING in data["message"] and data["pending"]
    assert not data["can_restore"] and not data["can_plan"]


def test_status_tracks_a_confirmed_return_after_another_boot(host, monkeypatch):
    assert apply(host, action.propose(host)["id"])["ok"]
    host.release = NEW
    assert apply(host, action.propose(host, restore=True)["id"])["ok"]
    assert action.RETURNED in action.status(host)["message"]
    monkeypatch.setattr(action, "read_boot_id", lambda: "04920212-57ad-4bd0-afa2-bd3ff077d8c6")
    assert "outro kernel" in action.status(host)["message"]
    host.release = OLD
    data = action.status(host)
    assert f"O kernel {OLD} já está em uso" in data["message"]
    assert "driver está ativo" not in data["message"]
    assert data["receipt"]["message"] == action.RETURNED and not data["can_restore"]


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


@pytest.mark.parametrize("flag", ["refused", "unsigned"])
def test_refusal_before_the_first_write_leaves_nothing_to_reconcile(host, flag):
    setattr(host, flag, True)
    result = apply(host, action.propose(host)["id"])
    assert not result["ok"] and result["state"] == "stopped" and not host.writes
    assert not action.status(host)["pending"]


def test_only_the_signed_local_file_is_resolved_and_pending_upgrades_do_not_matter(monkeypatch):
    calls = []
    def query(name, op, *args, **kwargs):
        calls.append((name, op))
        assert name == "pacman" and op == "-Up" and args[-1] == "/file"
        return subprocess.CompletedProcess([], code, output, problem)
    monkeypatch.setattr(native, "_query", query)
    line = f"{native.PACKAGE}|{native.VERSION}|x86_64"
    code, output, problem = 0, line, ""
    native._transaction("/file")
    for code, output, problem in ((0, line + "\nglibc|1|x86_64", ""), (0, "", ""), (1, "", ""),
                                  (0, line, "error: invalid or corrupted package (PGP signature)"),
                                  (0, line.replace(native.VERSION, "7.3.9-1"), "")):
        with pytest.raises(Unproven):
            native._transaction("/file")
    assert set(calls) == {("pacman", "-Up")}


@pytest.mark.parametrize("missing,conflict,allowed", [(0, 127, True), (127, 127, False), (0, 0, False)])
def test_kernel_requirements_and_conflict(monkeypatch, missing, conflict, allowed):
    def command(argv, **kwargs):
        code = conflict if argv[-1].startswith("big-secureboot") else missing
        return subprocess.CompletedProcess(argv, code, argv[-1] + "\n" if code else "", "")
    monkeypatch.setattr(native, "_tool", lambda name: name)
    monkeypatch.setattr(native, "bounded_command", command)
    if allowed:
        native._requirements()
    else:
        with pytest.raises(Unproven):
            native._requirements()


def test_install_hands_the_verified_file_to_root_only_while_the_return_is_selected(monkeypatch, tmp_path):
    host = native.BigLinux()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    staging = tmp_path / "folego/deck-kernel"
    staging.mkdir(parents=True)
    (staging / native.FILE).write_bytes(b"own download")
    (staging / "other").write_bytes(b"kept")
    req = native.Request(BOOT, "Jupiter", OLD, OLD, "install", False)
    calls = []
    host.admin = SimpleNamespace(write=lambda *args: calls.append(args))
    monkeypatch.setattr(host, "preinstall", lambda r: None)
    monkeypatch.setattr(host, "saved", lambda: SAVED)
    monkeypatch.setattr(native, "_trusted", lambda *a, **k: "stamp")
    monkeypatch.setattr(native, "_verified", lambda: "/home/user/Downloads/" + native.FILE)
    host.install(req, SAVED, "stamp")
    assert calls == [("stage", "/home/user/Downloads/" + native.FILE), ("install",)]
    assert [p.name for p in staging.iterdir()] == ["other"]
    for selector, stamp in (("other", "stamp"), (SAVED, "changed")):
        with pytest.raises(Unproven):
            host.install(req, selector, stamp)
    assert len(calls) == 2


def test_file_is_found_in_downloads_and_requires_expected_bytes(tmp_path, monkeypatch):
    downloads = tmp_path / "Baixados"
    downloads.mkdir()
    (tmp_path / "config").mkdir()
    (tmp_path / "config/user-dirs.dirs").write_text(f'XDG_DOWNLOAD_DIR="{downloads}"\n')
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setattr(native, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(native, "SIZE", 3)
    monkeypatch.setattr(native, "SHA256", hashlib.sha256(b"ABC").hexdigest())
    assert native._verified() is None
    path = downloads / native.FILE
    path.write_bytes(b"AB")
    assert native._verified() is None
    path.write_bytes(b"ABC")
    assert native._verified() == path
    path.write_bytes(b"XYZ")
    with pytest.raises(Unproven):
        native._verified()


def test_partial_download_never_gets_the_final_name(tmp_path, monkeypatch):
    target = tmp_path / native.FILE
    monkeypatch.setattr(native, "_tool", lambda name: name)
    def run(argv, **kwargs):
        assert argv[0] == "curl" and argv[-1] == native.URL and "=https" in argv and not kwargs.get("shell")
        (tmp_path / (native.FILE + ".part")).write_bytes(b"AB")
        return SimpleNamespace(returncode=code)
    monkeypatch.setattr(native.subprocess, "run", run)
    for code, size in ((22, 2), (0, 3)):
        with pytest.raises(Unproven):
            native._fetch(native.URL, target, size, size)
        assert not target.exists()
    code = 0
    native._fetch(native.URL, target, 2, 2)
    assert target.read_bytes() == b"AB"


class Listing:
    def __init__(self, storage="nvme"):
        self.storage, self.asked = storage, []

    def read(self, verb, arg=None):
        self.asked.append(verb)
        if verb != "initrd":
            return {"code": 0, "out": config() if verb == "menu" else "", "err": ""}
        release = NEW if "linux-big73" in arg else OLD
        return {"code": 0, "err": "",
                "out": f"init\nusr/lib/modules/{release}/kernel/drivers/{self.storage}.ko.zst\n"}


def test_menu_bound_to_image_module_tree_root_and_disk_driver(monkeypatch, tmp_path):
    monkeypatch.setattr(native, "_trusted", lambda *a, **kw: "stamp")
    monkeypatch.setattr(native, "_image", lambda r: "vmlinuz-6.18-x86_64" if r == OLD else native.IMAGE)
    monkeypatch.setattr(native, "_drivers", lambda: None)
    monkeypatch.setattr(native, "MODULES", tmp_path)
    for release in (OLD, NEW):
        (tmp_path / release).mkdir()
        (tmp_path / release / "modules.builtin").write_text("kernel/fs/btrfs/btrfs.ko\n")
    host = native.BigLinux()
    monkeypatch.setattr(host, "identity", lambda r: None)
    source = "/dev/nvme0n1p2"
    monkeypatch.setattr(native, "_query", lambda name, *a, **k:
                        SimpleNamespace(stdout=source if "SOURCE" in a else "111-222 /@"))
    request = native.Request(BOOT, "Jupiter", OLD, OLD, "install", False)
    host.admin = Listing()
    assert host.entries(request, both=True) == (SAVED, "", NEW_ID, "stamp")
    assert host.admin.asked == ["check", "menu", "initrd", "initrd"]
    # An initramfs for the right kernel still cannot boot without the disk driver.
    host.admin = Listing("core")
    with pytest.raises(Unproven, match="nvme"):
        host.entries(request, both=True)
    for release in (OLD, NEW):
        (tmp_path / release / "modules.builtin").write_text("kernel/drivers/nvme/host/nvme.ko\n")
    assert host.entries(request, both=True)[2] == NEW_ID
    host.admin = Listing()
    source = "/dev/mapper/root"
    with pytest.raises(Unproven):
        host.entries(request, both=True)


def test_selection_is_confirmed_after_a_single_write(monkeypatch):
    host = native.BigLinux()
    calls = []
    host.admin = SimpleNamespace(write=lambda *args: calls.append(args))
    state = iter((SAVED, NEW_ID, "other"))
    monkeypatch.setattr(host, "saved", lambda: next(state))
    monkeypatch.setattr(host, "check", lambda _: None)
    monkeypatch.setattr(native, "_trusted", lambda *a, **k: "stamp")
    host.choose(None, SAVED, NEW_ID, "stamp")
    assert calls == [("select", NEW_ID)]
    with pytest.raises(Unproven):
        host.choose(None, SAVED, NEW_ID, "stamp")
    assert len(calls) == 1


def test_unreadable_external_grub_block_is_not_an_empty_default(monkeypatch):
    monkeypatch.setattr(native, "_trusted", lambda *a, **kw: "stamp")
    host = native.BigLinux()
    host.admin = SimpleNamespace(read=lambda verb: {"code": 0, "out": "menu_auto_hide=1\n",
                                                    "err": "cannot open device"})
    with pytest.raises(Unproven):
        host.saved()


def test_consent_covers_only_the_reviewed_transfer(monkeypatch, tmp_path):
    host = native.BigLinux()
    fetched = []
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(host, "preinstall", lambda r: None)
    monkeypatch.setattr(native, "_located", lambda: None)
    monkeypatch.setattr(native, "_fetch", lambda *a: fetched.append(a))
    with pytest.raises(Unproven):
        host.download(native.Request(BOOT, "Jupiter", OLD, OLD, "install", False))
    assert not fetched
    host.download(native.Request(BOOT, "Jupiter", OLD, OLD, "install", True))
    folder = tmp_path / "folego/deck-kernel"
    assert fetched == [(native.URL, folder / native.FILE, native.SIZE, native.SIZE)]
    assert folder.stat().st_mode & 0o777 == 0o700


def test_power_and_clock_require_evidence(monkeypatch):
    ok = SimpleNamespace(status=native.OK)
    pack = SimpleNamespace(percent=60, status="Charging")
    monkeypatch.setattr(native.sysfs, "read_external_power", lambda _: (True, ok))
    monkeypatch.setattr(native.sysfs, "read_battery", lambda _: (pack, ok))
    native._power()
    pack.status = "Discharging"
    with pytest.raises(Unproven):
        native._power()
    monkeypatch.setattr(native.time, "sleep", lambda _: None)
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
