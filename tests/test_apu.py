"""No real GPU, boot changes or workload are needed for these observations."""
import struct
from threading import Event

from folego.adapters import display_health, host_timeline
from folego.core import apu
from folego.core.workload_history import processor_text
from test_deck_sensors import _deck, _put
from test_display_health import _metrics_v24


def _raw(now=10, raw=0, mapped=0):
    data = _metrics_v24()
    struct.pack_into("<Q", data, 32, now * 10**9)
    struct.pack_into("<I", data, 108, raw)
    struct.pack_into("<Q", data, 120, mapped)
    return data


def _gpu(root):
    _put(root / "class/dmi/id", product_name="Jupiter", sys_vendor="Valve")
    dev = root / "class/drm/card3/device"
    _put(dev, vendor="0x1002", device="0x163f")
    _put(dev / "power", runtime_status="active")
    driver = root / "bus/pci/drivers/amdgpu"
    driver.mkdir(parents=True)
    (dev / "driver").symlink_to(driver)
    (dev / "gpu_metrics").write_bytes(_raw())
    return dev


def _cppc(root, ref, delivered):
    cpu = root / "devices/system/cpu"
    _put(cpu, online="0-7")
    for i in range(8):
        _put(cpu / f"cpu{i}/acpi_cppc", reference_perf=204, nominal_perf=204,
             feedback_ctrs=f"ref:{ref} del:{delivered}")


def test_vangogh_masks_version_sentinels_and_freshness():
    obs = apu.decode(_raw(raw=1+16+128, mapped=16+(1 << 33)+(1 << 19)), 10**10)
    assert apu.reasons(obs) == ("potência", "temperatura", "corrente")
    assert obs["core_c"] == [67.5, 70.25, 70.0, 69.1]
    assert apu.reasons(dict(obs, independent=0)) == ("indeterminada",)
    assert apu.reasons(apu.decode(_raw(), 10**10)) == ()
    assert apu.decode(_raw()[:-1], 10**10)["state"] == "unsupported"
    assert apu.decode(_raw(9), 10**10)["state"] == "invalid"
    assert apu.decode(_raw(11), 10**10)["state"] == "invalid"
    for pos in (8, 40, 76, 88, 108, 120):
        data = _raw()
        data[pos:pos+8] = b"\xff" * 8
        assert apu.decode(data, 10**10)["state"] == "invalid"
    for bad in ([], {}, {"state": "timeout", "socket_mw": 1000}, dict(obs, independent=True),
                dict(obs, core_c=[float("nan")]*4), dict(obs, delivery_pct=0)):
        assert not apu.valid(bad)


def test_one_collector_frame_and_nominal_ratio_reach_the_timeline(tmp_path, monkeypatch):
    _, sample = _deck(tmp_path)
    dev = _gpu(tmp_path)
    now = [10]
    monkeypatch.setattr(apu.time, "clock_gettime_ns", lambda _: now[0]*10**9)
    _cppc(tmp_path, 100, 20)
    first = sample(10)
    assert first.apu["core_mhz"] == [400, 401, 400, 399] and "delivery_pct" not in first.apu
    assert "apu" not in display_health.observe(tmp_path)["cards"]["card3"]
    _cppc(tmp_path, 800, 120)
    now[0] = 15
    (dev / "gpu_metrics").write_bytes(_raw(15))
    row = host_timeline.signal_sample(sample(15))
    assert row["apu"]["delivery_pct"] == 14.29 and row["apu"]["delivery_s"] == 5
    assert host_timeline._valid_sample(row)
    assert "14,3%" in processor_text(row) and "3,35 W" in processor_text(row)
    assert not host_timeline._valid_sample(dict(row, jupiter=False))
    assert not host_timeline._valid_sample(dict(row, schema=1))
    assert not host_timeline._valid_sample(dict(row, apu=dict(row["apu"], core_mhz=[])))
    _put(dev / "power", runtime_status="suspended")
    assert sample(20).apu == {"state": "inactive"}


def test_cppc_break_reset_or_gap_never_implies_zero():
    a = (1, 10**9, ((204, 204, 100, 20),)*8)
    assert apu._delivery(a, None) == {}
    for bad in [(1, 17*10**9, ((204, 204, 200, 50),)*8),
                (2, 6*10**9, ((204, 204, 200, 50),)*8),
                (1, 6*10**9, ((204, 204, 100, 21),)*8),
                (1, 6*10**9, ((204, 200, 200, 30),)*8),
                (1, 6*10**9, ((204, 204, 200, 10),)*8)]:
        assert apu._delivery(a, bad) == {}


def test_unsupported_ambiguous_or_suspended_never_reads_metrics(tmp_path):
    dev = _gpu(tmp_path)
    (dev / "gpu_metrics").unlink()
    _put(dev / "power", runtime_status="suspended")
    assert apu._read(tmp_path, float("inf"))[0]["state"] == "inactive"
    (tmp_path / "class/drm/card0").symlink_to(dev.parent)
    assert apu._device(tmp_path) is None
    (tmp_path / "class/drm/card0").unlink()
    _put(tmp_path / "class/dmi/id", sys_vendor="Other")
    assert apu._device(tmp_path) is None


def test_late_amd_sample_is_discarded_and_reads_do_not_pile_up(tmp_path, monkeypatch):
    started, release, done = Event(), Event(), Event()
    def slow(*args):
        started.set()
        release.wait(2)
        done.set()
        return apu.decode(_raw(), 10**10), None
    monkeypatch.setattr(apu, "_read", slow)
    probe = apu.ApuProbe()
    try:
        assert probe.poll(tmp_path, "boot", 10) == {"state": "timeout"}
        assert started.wait(1)
        assert apu.ApuProbe().poll(tmp_path, "boot", 12) == {"state": "deferred"}
    finally:
        release.set()
        assert done.wait(1)
    assert probe.poll(tmp_path, "boot", 15) == {"state": "deferred"}
