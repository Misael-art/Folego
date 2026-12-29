import json
import subprocess
from threading import Event

from folego.adapters import display_health as display, host_audit
from folego.core.workload_history import desktop_text, incident_video


def test_display_minimizes_data_and_marks_unknown(tmp_path):
    drm = tmp_path / "class/drm"
    for key, value in {"card1-DP-1/status": "connected", "card1-DP-1/enabled": "enabled",
                       "card1-DP-1/edid": "PRIVATE", "card1/device/vendor": "0x1002",
                       "card1/device/gpu_busy_percent": "59", "card1/device/mem_info_vram_used": "1048576",
                       "card1/device/hwmon/hwmon0/name": "amdgpu",
                       "card1/device/hwmon/hwmon0/temp1_input": "55000",
                       "card1/device/mem_info_gtt_used": "2048"}.items():
        target = drm / key
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value)
    r = display.observe(tmp_path)
    assert r["state"] == "ok" and "PRIVATE" not in str(r)
    text = desktop_text({"desktop": r})
    assert "card1-DP-1" in text and "55.0 °C" in text and "1.0 MiB" in text
    (drm / "card1/device/gpu_busy_percent").write_text("101")
    assert display.observe(tmp_path)["state"] == "partial"


def test_timeouts_do_not_multiply_readers_or_report_success(monkeypatch, tmp_path):
    release = Event()
    monkeypatch.setattr(display, "observe", lambda root: release.wait(2) and {"state": "ok"})
    probe = display.DisplayProbe(tmp_path)
    try:
        assert probe.sample()["state"] == "timeout"
        worker = probe.worker
        assert probe.sample()["state"] == "timeout" and probe.worker is worker
    finally:
        release.set()
        probe.worker.join(1)
    def timeout(*a, **kw):
        raise subprocess.TimeoutExpired("busctl", .5)
    monkeypatch.setattr(host_audit, "bounded_command", timeout)
    assert host_audit._kwin_response() == ("timeout", None)


def test_kernel_window_keeps_categories_only():
    def run(args, time):
        assert "-k" in args and time < 2
        return 0, json.dumps({"_BOOT_ID": "a"*32, "__MONOTONIC_TIMESTAMP": "3300000",
                              "MESSAGE": "amdgpu: GPU reset PRIVATE"}), ""
    report = display.journal_events(run, "a"*32)
    assert "PRIVATE" not in str(report)
    assert "3.3 s" in incident_video({"display_events": report})
    assert display.journal_events(run, "b"*32)["state"] == "unknown"
