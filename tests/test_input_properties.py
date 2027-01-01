"""Typed, bounded KWin device reads for the resident monitor."""
import json
import os
from types import SimpleNamespace

import pytest

from folego.adapters.accessibility import DEVICE_IFACE, DEVICE_ROOT, NativeInput, PROPERTIES


def reply():
    data = {key: {"type": "b", "data": key in ("enabled", "keyboard", "alphaNumericKeyboard",
                                                "supportsDisableEvents")}
            for key in ("enabled", "keyboard", "pointer", "touch", "touchpad", "isVirtual",
                        "alphaNumericKeyboard", "supportsDisableEvents")}
    data.update(name={"type": "s", "data": "USB Keyboard"},
                sysName={"type": "s", "data": "event3"})
    return {"type": "a{sv}", "data": [data]}


def collect(tmp_path, monkeypatch, payload):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    proc = tmp_path / "proc"
    path = proc / "bus/input/devices"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('I: Bus=0003 Vendor=1234 Product=5678 Version=0001\nN: Name="USB Keyboard"\n'
                    'P: Phys=usb-port/input0\nH: Handlers=kbd event3\nB: KEY=200100040000000\n')
    calls = []

    def run(argv, **kwargs):
        calls.append(argv)
        assert 0 < kwargs["timeout"] <= 1
        if argv[0] == "busctl":
            assert argv[1:] == ["--user", "--auto-start=no", "--json=short", "call", ":1.42",
                                DEVICE_ROOT + "/event3", PROPERTIES, "GetAll", "s", DEVICE_IFACE]
            text = payload
        elif "GetNameOwner" in argv[-2]:
            text = ":1.42\n"
        elif "GetConnectionUnixUser" in argv[-2]:
            text = str(os.getuid())
        elif argv[-1] == "devicesSysNames":
            text = "event3\n"
        elif argv[2].endswith("event3"):
            assert payload is None, "no retry after an unverifiable answer"
            text = ("name: USB Keyboard\nsysName: event3\nenabled: true\nkeyboard: true\n"
                    "alphaNumericKeyboard: true\nisVirtual: false\nsupportsDisableEvents: true\n")
        else:
            text = ""
        return SimpleNamespace(stdout=text, returncode=0)

    tools = {"qdbus6", "busctl"} if payload is not None else {"qdbus6"}
    native = NativeInput(runner=run, which=lambda name: name if name in tools else None,
                         proc_root=proc, sys_root=tmp_path / "sys")
    return native.collect(), calls


def test_same_device_authority_with_or_without_busctl(tmp_path, monkeypatch):
    typed, calls = collect(tmp_path, monkeypatch, json.dumps(reply()))
    compatible, _ = collect(tmp_path, monkeypatch, None)
    assert sum(line[0] == "busctl" for line in calls) == 1
    assert typed["backend"] == compatible["backend"] == "kwin"
    assert typed["devices"] == compatible["devices"]
    assert typed["devices"][0]["repairable"]


@pytest.mark.parametrize("fault", ["malformed", "duplicate", "signature", "boolean", "name", "missing"])
def test_unknown_or_foreign_values_never_authorize_input(tmp_path, monkeypatch, fault):
    result = reply()
    props = result["data"][0]
    if fault == "signature":
        result["type"] = "s"
    if fault == "boolean":
        props["enabled"]["data"] = 1
    if fault == "name":
        props["sysName"]["data"] = "event9"
    if fault == "missing":
        del props["enabled"]
    raw = json.dumps(result)
    if fault == "duplicate":
        raw = raw.replace('"enabled":', '"enabled": {}, "enabled":')
    report, _ = collect(tmp_path, monkeypatch, "{" if fault == "malformed" else raw)
    assert report["backend"] == "observe-only"
    assert report["errors"] and not report["devices"][0]["repairable"]
