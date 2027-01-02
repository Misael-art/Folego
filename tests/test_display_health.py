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


def test_drm_latency_only_counts_actual_work_and_preserves_cached_age(monkeypatch, tmp_path):
    calls = []
    def observe(root):
        calls.append(root)
        return {"state": "ok", "cards": {"card0": {"state": "ok", "busy": 4}}}
    monkeypatch.setattr(display, "observe", observe)
    probe = display.DisplayProbe(tmp_path)
    first = probe.sample(timeout=1)
    assert first["drm_ms"] >= 0
    second = probe.sample()
    assert calls == [tmp_path] and second["drm_ms"] == first["drm_ms"]
    assert second["age_s"] >= first["age_s"]
    monkeypatch.setattr(display, "observe", lambda _: {"state": "partial", "cards": {"card0": {"state": "suspended"}}})
    assert "drm_ms" not in display.DisplayProbe(tmp_path).sample(timeout=1)


def test_kernel_window_keeps_categories_only():
    def run(args, time):
        assert "-k" in args and time < 2
        return 0, json.dumps({"_BOOT_ID": "a"*32, "__MONOTONIC_TIMESTAMP": "3300000",
                              "MESSAGE": "amdgpu: GPU reset PRIVATE"}), ""
    report = display.journal_events(run, "a"*32)
    assert "PRIVATE" not in str(report)
    assert "3.3 s" in incident_video({"display_events": report})
    assert display.journal_events(run, "b"*32)["state"] == "unknown"


def _metrics_v24():
    import struct
    data = bytearray([255]) * 168
    struct.pack_into("<HBB", data, 0, 168, 2, 4)
    struct.pack_into("<4H", data, 8, 6750, 7025, 7000, 6910)
    struct.pack_into("<H", data, 40, 3354)
    struct.pack_into("<H", data, 76, 200)
    struct.pack_into("<4H", data, 88, 400, 401, 400, 399)
    struct.pack_into("<I", data, 108, 0)
    struct.pack_into("<Q", data, 120, 0)
    return data


def test_apu_clocks_power_and_temperature_share_one_binary_read(tmp_path):
    from folego.core.workload_history import describe
    dev = tmp_path / "class/drm/card1/device"
    for key, text in (("vendor", "0x1002"), ("device", "0x163f"), ("power/runtime_status", "active")):
        path = dev / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    raw = _metrics_v24()
    (dev / "gpu_metrics").write_bytes(raw)
    data = display.observe(tmp_path)
    apu = data["cards"]["card1"]["apu"]
    assert apu["state"] == "ok" and apu["core_mhz"] == [400, 401, 400, 399]
    assert apu["gpu_mhz"] == 200 and apu["socket_mw"] == 3354
    assert apu["core_peak_c"] == 70.25 and apu["throttle_status"] == 0
    human = describe({"desktop": data, "cpu_frequency_khz": [400000] * 8})
    assert "APU 3,35 W" in human and "GPU 200 MHz" in human and "400 MHz" in human
    (dev / "power/runtime_status").write_text("suspended")
    assert display.observe(tmp_path)["cards"]["card1"] == {"state": "suspended"}
    (dev / "power/runtime_status").write_text("active")
    (dev / "device").write_text("0x1234")
    assert "apu" not in display.observe(tmp_path)["cards"]["card1"]


def test_apu_unknown_header_sentinels_and_zero_do_not_claim_normal_operation(tmp_path):
    from folego.adapters.display_health import read_apu
    path = tmp_path / "gpu_metrics"
    assert read_apu(path)["state"] == "missing"
    raw = _metrics_v24()
    for bad in (raw[:-1], raw + b"x", b"\x01\x00" + raw[2:], raw[:3] + b"\x05" + raw[4:]):
        path.write_bytes(bad)
        assert read_apu(path) == {"state": "unsupported"}
    raw[40:42] = b"\0\0"
    raw[76:78] = b"\xff\xff"
    raw[88:90] = b"\xff\xff"
    raw[108:112] = b"\xff"*4
    path.write_bytes(raw)
    report = read_apu(path)
    assert report["state"] == "partial" and report["gpu_mhz"] is None
    assert report["core_mhz"] is report["socket_mw"] is report["throttle_status"] is None
