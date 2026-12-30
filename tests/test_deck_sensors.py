"""Disposable ECs only. Never read or control the physical Deck."""
from folego.core.collector import MetricsCollector

BOOT = "a41847f8-1d2a-479e-888f-2ad367a88a30"


def _put(folder, **values):
    folder.mkdir(parents=True, exist_ok=True)
    for name, value in values.items():
        (folder / name).write_text(str(value) + "\n")


def _deck(root):
    _put(root / "class/dmi/id", product_name="Jupiter")
    _put(root / "proc/sys/kernel/random", boot_id=BOOT)
    _put(root / "class/power_supply/ACAD", type="Mains", online=1)
    _put(root / "class/hwmon/hwmon0", name="BAT1", in0_input=8200, curr1_input=900)
    _put(root / "class/hwmon/hwmon1", name="dock", fan1_input=5000)
    ec = root / "bus/platform/devices/VLV0100:00"
    (ec / "driver").mkdir(parents=True)
    child = ec / "steamdeck-hwmon"
    child.mkdir()
    board = root / "class/hwmon/hwmon2"
    _put(board, name="steamdeck_hwmon", fan1_input=2345, fan1_fault=0, fan1_target=4500,
         in0_label="PD Contract Voltage", curr1_label="PD Contract Current",
         in0_input=9000, curr1_input=3000)
    (board / "device").symlink_to(child, target_is_directory=True)
    now = 10
    collector = MetricsCollector(proc_root=root / "proc", sys_root=root,
                                 clock=lambda: now, wall_clock=lambda: 1800000000 + now,
                                 tmpfs_fn=lambda _: ())

    def sample(seconds):
        nonlocal now
        now = seconds
        return collector.collect()

    return board, sample


def test_deck_records_negotiated_power_only_after_confirmation(tmp_path):
    board, sample = _deck(tmp_path)
    assert sample(10).usb_pd == {"state": "pending"}
    reading = sample(15)
    assert reading.fan_status == "measured" and reading.fan_rpm == 2345
    assert reading.usb_pd == {"state": "confirmed", "voltage_mv": 9000,
                               "current_ma": 3000, "power_w": 27}
    _put(board, in0_input=15000)
    assert sample(20).usb_pd == {"state": "pending"}
    changed = sample(25).usb_pd
    assert changed["power_w"] == 45
    assert changed["previous"] == {"voltage_mv": 9000, "current_ma": 3000}
    assert "previous" not in sample(30).usb_pd


def test_unknown_power_stale_boot_and_replug_never_replay_watts(tmp_path):
    board, sample = _deck(tmp_path)
    ac = tmp_path / "class/power_supply/ACAD"
    sample(10)
    assert sample(15).usb_pd["power_w"] == 27
    _put(ac, online=0)
    assert sample(20).usb_pd == {"state": "offline"}
    _put(ac, online=1)
    _put(board, in0_input=15000)
    assert sample(25).usb_pd == {"state": "pending"}
    assert "previous" not in sample(30).usb_pd
    assert sample(60).usb_pd == {"state": "pending"}
    assert sample(60).usb_pd == {"state": "pending"}
    _put(ac, online="?")
    assert sample(65).usb_pd == {"state": "unknown"}
    _put(ac, online=1)
    assert sample(70).usb_pd == {"state": "pending"}
    _put(tmp_path / "proc/sys/kernel/random", boot_id="deadbeef" + BOOT[8:])
    assert sample(75).usb_pd == {"state": "pending"}
    assert sample(80).usb_pd["power_w"] == 45


def test_pd_requires_labels_units_and_independent_tachometer(tmp_path):
    board, sample = _deck(tmp_path)
    for i, (name, bad) in enumerate((("in0_label", "Battery"), ("curr1_label", "Adapter"),
                                      ("in0_input", 0), ("in0_input", 9000000),
                                      ("curr1_input", "3_000"), ("curr1_input", -10),
                                      ("curr1_input", 9000))):
        path = board / name
        before = path.read_text()
        assert sample(10 + 10*i).usb_pd == {"state": "pending"}
        path.write_text(str(bad))
        reading = sample(15 + 10*i)
        assert reading.usb_pd == {"state": "unknown"}
        assert reading.fan_rpm == 2345
        path.write_text(before)
    _put(board, fan1_fault=1)
    sample(80)
    bad_fan = sample(85)
    assert bad_fan.fan_status == "fault" and bad_fan.fan_rpm is None
    assert bad_fan.usb_pd["power_w"] == 27
    (board / "curr1_input").unlink()
    assert sample(90).usb_pd == {"state": "unknown"}


def test_wrong_device_duplicate_board_and_other_hosts(tmp_path):
    board, sample = _deck(tmp_path)
    device = board / "device"
    original = device.readlink()
    device.unlink()
    device.symlink_to(tmp_path / "class/hwmon/hwmon0", target_is_directory=True)
    assert sample(10).usb_pd == {"state": "unknown"}
    assert sample(15).fan_rpm is None
    device.unlink()
    device.symlink_to(original, target_is_directory=True)
    _put(tmp_path / "class/hwmon/hwmon1", name="steamdeck")
    assert sample(20).usb_pd == {"state": "unknown"}
    _put(board, name="other")
    _put(tmp_path / "class/hwmon/hwmon1", name="dock")
    (original.parent / "driver").rmdir()
    unbound = sample(25)
    assert unbound.usb_pd == {"state": "unbound"} and unbound.fan_status == "unbound"
    _put(tmp_path / "class/dmi/id", product_name="Other")
    assert sample(30).usb_pd is None


def test_deck_hot_zero_requires_repeated_tachometer_and_an_identified_limit(tmp_path):
    board, sample = _deck(tmp_path)
    _put(board, fan1_input=0)
    temp = tmp_path / "class/hwmon/hwmon3"
    _put(temp, name="acpitz", temp1_input=93500)
    assert not sample(10).zero_hot
    _put(tmp_path / "class/thermal/thermal_zone0", type="acpitz",
         trip_point_0_type="passive", trip_point_0_temp=100000)
    assert not sample(15).zero_hot and not sample(20).zero_hot
    _put(board, fan1_fault=1)
    assert not sample(25).zero_hot
    _put(board, fan1_fault=0)
    assert not sample(30).zero_hot and not sample(35).zero_hot
    warning = sample(40)
    assert warning.zero_hot and warning.fan_rpm == 0
    from folego.adapters.host_timeline import signal_sample, _valid_sample
    row = signal_sample(warning)
    assert row["zero_hot"] is True and _valid_sample(row)
    for change in ({"temperature_c": 52}, {"fan_rpm": 1}, {"fan_rpm": False}, {"fan_status": "fault"},
                   {"temperature_sensor": ""}, {"zero_hot": 1}, {"thermal_passive_c": None}):
        assert not _valid_sample({**row, **change})
    assert not sample(75).zero_hot
    _put(temp, temp1_input=61000)
    for t in (80, 85, 90):
        assert not sample(t).zero_hot
    _put(temp, temp1_input=95000)
    _put(board, fan1_input=900)
    for t in (95, 100, 105):
        assert not sample(t).zero_hot


def test_slow_controller_never_stalls_a_poll_or_replays_its_answer(tmp_path, monkeypatch):
    from threading import Event
    from folego.core import deck_sensors as ec
    board, sample = _deck(tmp_path)
    original = ec.read_channels
    started, release = Event(), Event()
    calls = []

    def blocked(*args, **kwargs):
        calls.append(1)
        started.set()
        release.wait(3)
        return ec.Channels("measured", 9876, "late", ("old",), (15000, 3000))

    monkeypatch.setattr(ec, "read_channels", blocked)
    try:
        first = sample(10)
        assert first.fan_status == "timeout" and first.usb_pd == {"state": "timeout"}
        assert started.is_set() and first.fan_rpm is None
        for t in (15, 20, 25):
            reading = sample(t)
            assert reading.fan_status == "deferred" and reading.usb_pd == {"state": "deferred"}
            assert reading.external_power_online is True and reading.fan_rpm is None
        assert ec.ControllerProbe().poll(tmp_path, True, boot=BOOT, now=50).fan_status == "deferred"
        assert calls == [1]
    finally:
        release.set()
        assert ec._IN_FLIGHT.acquire(timeout=2)
        ec._IN_FLIGHT.release()
    monkeypatch.setattr(ec, "read_channels", original)
    assert sample(30).fan_rpm is None  # the controller has replied but backoff is active
    assert sample(100).usb_pd == {"state": "pending"}
    fresh = sample(105)
    assert fresh.fan_rpm == 2345 and fresh.usb_pd["power_w"] == 27


def test_backoff_is_capped_and_never_queries_an_unbound_ec(tmp_path, monkeypatch):
    from folego.core import deck_sensors as ec
    board, sample = _deck(tmp_path)
    calls = []

    def read(*args, **kwargs):
        calls.append(1)
        return ec.Channels("measured", 3100, "fan", ("ok",), (9000, 3000))

    monkeypatch.setattr(ec, "read_channels", read)
    monkeypatch.setattr(ec, "SLOW_S", 0)
    for t in (10, 20, 40, 80, 140, 200):
        assert sample(t).fan_rpm == 3100
        reading = sample(t + 5)
        assert reading.usb_pd == {"state": "deferred"} and reading.fan_rpm is None
    assert len(calls) == 6
    (board.joinpath("device").resolve().parent / "driver").rmdir()
    assert sample(270).fan_status == "unbound" and len(calls) == 6


def test_unstable_contract_malformed_rpm_and_wall_jump_break_evidence(tmp_path):
    from folego.core.deck_sensors import DeckSensors, Channels
    board, sample = _deck(tmp_path)
    _put(board, fan1_input="3_100")
    assert sample(10).fan_status == "unknown"
    assert sample(15).usb_pd["power_w"] == 27
    for t, v in ((20, 15000), (25, 9000), (30, 15000)):
        _put(board, in0_input=v)
        s = sample(t)
    assert s.usb_pd == {"state": "unstable"}
    assert sample(35).usb_pd["power_w"] == 45
    tracker = DeckSensors()
    ch = Channels("measured", 0, "fan1", ("ec",), (9000, 3000))
    for mono, wall in ((10, 1000), (15, 1005), (20, 1050)):
        pd, hot = tracker.observe(ch, now=mono, wall=wall, online=True, boot=BOOT, sensor="acpitz",
                                  supply=("ac",),
                                  temperature=94, passive=100, critical=105)
    assert not hot and pd == {"state": "pending"}


def test_repeated_controller_failures_back_off_independently_of_fan_fault(tmp_path):
    board, sample = _deck(tmp_path)
    _put(board, fan1_input="?", curr1_input="?")
    for t in (10, 15, 20):
        assert sample(t).usb_pd == {"state": "unknown"}
    assert sample(25).fan_status == "deferred"
    _put(board, fan1_fault=1)
    for t in (30, 35, 40, 45, 50):
        assert sample(t).fan_status == "fault"


def test_deck_forgets_the_contract_on_supply_replacement_or_ambiguity(tmp_path):
    board, sample = _deck(tmp_path)
    supplies = tmp_path / "class/power_supply"
    sample(10)
    assert sample(15).usb_pd["power_w"] == 27
    (supplies / "ACAD").rename(supplies / "charger")
    _put(board, in0_input=15000)
    assert sample(20).usb_pd == {"state": "pending"}
    assert "previous" not in sample(25).usb_pd
    _put(supplies / "usb", type="USB_PD", online=0)
    ambiguous = sample(30)
    assert ambiguous.usb_pd == {"state": "ambiguous"}
    assert ambiguous.external_power_online is True and ambiguous.fan_rpm == 2345
    _put(supplies / "usb", online=1)
    assert sample(35).usb_pd == {"state": "ambiguous"}
    _put(supplies / "usb", scope="Device")
    assert sample(40).usb_pd == {"state": "pending"}
    assert sample(45).usb_pd["power_w"] == 45
    (supplies / "charger").rename(tmp_path / "old")
    _put(supplies / "charger", type="Mains", online=1)
    assert sample(50).usb_pd == {"state": "pending"}


def test_fresh_fan_fault_does_not_require_thermal_data_or_survive_staleness(tmp_path, monkeypatch):
    from folego.core.host_guard import ThermalTracker
    board, sample = _deck(tmp_path)
    _put(board, fan1_fault=1)
    reading = sample(10)
    tracker = ThermalTracker()
    monkeypatch.setattr("folego.core.host_guard.time.monotonic", lambda: 11)
    fresh = tracker.observe(reading)
    assert fresh["current_c"] is None and "falha" in fresh["cooling_notice"]
    _put(board, fan1_fault=0)
    measured = sample(15)
    monkeypatch.setattr("folego.core.host_guard.time.monotonic", lambda: 31)
    for stale in (measured, reading):
        data = tracker.observe(stale)
        assert data["fan_rpm"] is None and "usb_pd" not in data and "cooling_notice" not in data


def _warm_deck(root):
    board, sample = _deck(root)
    temp = root / "class/hwmon/hwmon3"
    _put(temp, name="acpitz", temp1_input=36000)
    _put(root / "class/thermal/thermal_zone0", type="acpitz",
         trip_point_0_type="passive", trip_point_0_temp=100000)
    _put(board, fan1_fault=1, fan1_input=0)
    return board, sample, lambda celsius: _put(temp, temp1_input=celsius * 1000)


def _fan(reading):
    return reading.fan_status, reading.fan_rpm


def test_controller_flag_on_a_resting_or_slow_fan_keeps_the_measured_speed(tmp_path):
    """The EC flags any fan below its normal speed, also when the Deck is cool."""
    from folego.adapters.host_timeline import signal_sample, _valid_sample
    from folego.core.workload_history import fan_text
    board, sample, heat = _warm_deck(tmp_path)
    rest = sample(10)
    assert _fan(rest) == ("measured", 0) and rest.fan_sensor == "steamdeck_hwmon · fan1"
    row = signal_sample(rest)
    assert rest.fan_flagged and row["fan_flag"] is True and _valid_sample(row)
    assert "0 RPM · sinal do controlador ativo" in fan_text(row) and "falha" not in fan_text(row)
    for change in ({"fan_flag": 1}, {"fan_flag": False}, {"fan_status": "fault", "fan_rpm": None},
                   {"jupiter": False}, {"fan_rpm": None}):
        assert not _valid_sample({**row, **change})
    # A short burst while the fan accelerates, as seen on the physical Deck.
    for t, celsius, rpm in ((15, 64, 0), (20, 61, 80), (35, 60, 718), (40, 48, 1284)):
        heat(celsius)
        _put(board, fan1_input=rpm)
        assert _fan(sample(t)) == ("measured", rpm)
    _put(board, fan1_input=2401)  # Also seen at full stride with the CPU at its floor.
    assert _fan(sample(45)) == ("measured", 2401)
    _put(board, fan1_fault=0, fan1_input=2198)
    clear = sample(50)
    assert _fan(clear) == ("measured", 2198) and not clear.fan_flagged
    assert "fan_flag" not in signal_sample(clear) and "sinal" not in fan_text(signal_sample(clear))


def test_controller_flag_under_sustained_heat_is_a_fault_until_it_cools_or_clears(tmp_path):
    board, sample, heat = _warm_deck(tmp_path)
    heat(65)
    for t in (10, 25, 50, 69):
        assert _fan(sample(t)) == ("measured", 0)
    fault = sample(70)
    assert _fan(fault) == ("fault", None) and not fault.fan_flagged
    assert _fan(sample(75)) == ("fault", None)
    heat(59)
    assert _fan(sample(80)) == ("measured", 0)
    heat(65)
    assert _fan(sample(85)) == ("measured", 0)  # A new window starts after cooling.
    # The window must not survive a long gap, a cleared flag or another boot.
    assert _fan(sample(150)) == ("measured", 0)
    assert _fan(sample(205)) == ("measured", 0)
    _put(board, fan1_fault=0, fan1_input=2100)
    assert _fan(sample(208)) == ("measured", 2100)
    _put(board, fan1_fault=1, fan1_input=900)
    assert _fan(sample(212)) == ("measured", 900)
    _put(tmp_path / "proc/sys/kernel/random", boot_id="b" + BOOT[1:])
    assert _fan(sample(272)) == ("measured", 900)
    assert _fan(sample(332)) == ("fault", None)


def test_controller_flag_is_a_fault_at_once_without_margin_or_evidence(tmp_path):
    from folego.core.host_guard import JUPITER_HOLD_C
    board, sample, heat = _warm_deck(tmp_path)
    heat(JUPITER_HOLD_C)
    assert _fan(sample(10)) == ("fault", None)
    heat(65)
    assert _fan(sample(15)) == ("fault", None)  # Still hot: a small drop is no recovery.
    heat(40)
    assert _fan(sample(20)) == ("measured", 0)
    for bad in ("?", "-1", "100001"):
        _put(board, fan1_input=bad)
        assert _fan(sample(25)) == ("fault", None)
    _put(board, fan1_input=0)
    (tmp_path / "class/hwmon/hwmon3/temp1_input").unlink()
    assert _fan(sample(30)) == ("fault", None)
