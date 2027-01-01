"""Numeric tray indicators use existing observations and no polling of their own."""
from dataclasses import replace

import pytest

from folego.core.policy import HealthThresholds
from folego.core.snapshot import BatteryInfo, MemInfo, Snapshot, SourceQuality


def frame(**changes):
    base = Snapshot(
        ts=1, mono=100, boot_id="a", mem=MemInfo(10_000_000, 4_000_000),
        pressure_memory=None, pressure_io=None, pressure_cpu=None,
        swap_used_kb=0, swap_total_kb=0, load=None, apps=(), self_rss_kb=0,
        temperature_c=65, temperature_sensor="acpitz", thermal_passive_c=100,
        thermal_critical_c=105, cpu_count=8, jupiter=True,
        cpu_frequency_khz=(400_000,) * 3 + (1_400_000,) * 4 + (2_800_000,),
        cpu_frequency_state="idle", battery=BatteryInfo(73, "Discharging"),
        sources=tuple(SourceQuality(k, "ok") for k in ("temperature", "meminfo", "battery")))
    return replace(base, **changes)


def readings(**changes):
    from folego.core.tray_metrics import LABELS, measure
    return measure(frame(**changes), LABELS, HealthThresholds(), now=101)


def test_four_independent_readings_distinguish_cpu_clock_and_used_memory():
    data = readings()
    assert {k: v.number for k, v in data.items()} == {
        "acpi": "65", "cpu": "1,4", "memory": "60", "battery": "73"}
    assert all(v.level == "green" for v in data.values())
    assert "1400 MHz" in data["cpu"].tooltip
    assert "°C" in data["acpi"].tooltip and "60%" in data["memory"].tooltip
    assert "73%" in data["battery"].tooltip


def test_floor_alone_does_not_sound_like_a_sustained_drop():
    clocks = (411_912,) * 7 + (2_800_000,)
    for state in ("floor", "observing", "recovering"):
        cpu = readings(cpu_frequency_khz=clocks, cpu_frequency_state=state)["cpu"]
        assert (cpu.number, cpu.caption, cpu.level) == ("412", "MHz", "yellow")
    assert readings(cpu_frequency_khz=clocks, cpu_frequency_state="low")["cpu"].critical
    assert readings(cpu_frequency_khz=clocks[:7], cpu_frequency_state="low")["cpu"].number == "—"


@pytest.mark.parametrize("temp,level", [(79, "green"), (80, "yellow"), (89, "yellow"), (90, "red")])
def test_acpi_follows_deck_guard(temp, level):
    assert readings(temperature_c=temp)["acpi"].level == level
    assert readings(temperature_c=85, thermal_passive_c=95)["acpi"].critical


def test_missing_source_invalidates_only_its_own_indicator():
    assert readings(temperature_sensor="k10temp")["acpi"].number == "—"
    assert readings(thermal_passive_c=None)["acpi"].level == "unknown"
    assert readings(temperature_c=float("nan"))["acpi"].number == "—"
    assert readings(mem=MemInfo(1, 2))["memory"].number == "—"
    assert readings(battery=BatteryInfo(101, "Discharging"))["battery"].number == "—"
    partial = readings(sources=(SourceQuality("meminfo", "ok"), SourceQuality("battery", "partial")))
    assert partial["memory"].level == "green"
    assert partial["battery"].level == partial["acpi"].level == "unknown"
    for invalid in (0, 10, 105, float("nan")):
        assert all(item.number == "—" and not item.critical for item in readings(mono=invalid).values())


def test_percentages_follow_resource_policy_and_charge_condition():
    from folego.core.tray_metrics import measure
    assert readings(mem=MemInfo(100, 10))["memory"].level == "yellow"
    assert readings(mem=MemInfo(100, 9))["memory"].critical
    custom = HealthThresholds(red_available_frac=.45, yellow_available_frac=.50)
    only = measure(frame(), ["memory"], custom, now=101)
    assert list(only) == ["memory"] and only["memory"].critical
    assert readings(battery=BatteryInfo(10, "Discharging"))["battery"].critical
    assert not readings(battery=BatteryInfo(10, "Charging"))["battery"].critical
    low = BatteryInfo(75, "Discharging", voltage_uv=6_000_000, voltage_min_design_uv=7_000_000)
    assert readings(battery=low)["battery"].critical


def test_alarm_is_opt_in_coalesced_rate_limited_and_rearmed_only_by_real_recovery():
    from folego.core.tray_metrics import AlarmGate
    gate = AlarmGate()
    armed = {"memory", "acpi"}
    red = readings(mem=MemInfo(100, 1), temperature_c=91)
    green, unknown = readings(), readings(mono=0)
    assert not gate.observe(frame(mono=90), red, set())
    assert not gate.observe(frame(), red, armed)
    assert not gate.observe(frame(), red, armed)
    due = gate.observe(frame(mono=105), red, armed)
    assert due == armed
    gate.acknowledged(due)
    for t, data in ((110, red), (115, green), (120, unknown), (125, green),
                    (130, red), (165, red), (170, red)):
        assert not gate.observe(frame(mono=t), data, armed)
    assert not gate.observe(frame(mono=175), green, armed)
    assert not gate.observe(frame(mono=180), green, armed)
    assert not gate.observe(frame(mono=185), red, armed)
    due = gate.observe(frame(mono=190), red, armed)
    assert due == armed
    gate.acknowledged(due)
    for t, data in ((195, green), (200, green), (205, red), (210, red), (239, red)):
        assert not gate.observe(frame(mono=t), data, armed)
    assert gate.observe(frame(mono=250), red, armed)


def test_interrupt_or_change_of_boot_cannot_confirm_a_prior_red():
    from folego.core.tray_metrics import AlarmGate
    gate = AlarmGate()
    hot = readings(temperature_c=93)
    assert not gate.observe(frame(), hot, {"acpi"})
    assert not gate.observe(None, {}, {"acpi"})
    assert not gate.observe(frame(mono=101), hot, {"acpi"})
    assert not gate.observe(frame(mono=107, boot_id="b"), hot, {"acpi"})
    assert not gate.observe(frame(mono=180, boot_id="b"), hot, {"acpi"})
    assert not gate.observe(frame(mono=181, boot_id="b"), hot, {"cpu"})


def test_future_or_invalid_clock_does_not_poison_later_live_observations():
    from folego.core.tray_metrics import AlarmGate
    gate = AlarmGate()
    hot = readings(temperature_c=93)
    assert not gate.observe(frame(mono=12345), readings(mono=12345), {"acpi"})
    assert not gate.observe(frame(mono=100), hot, {"acpi"})
    assert gate.observe(frame(mono=105), hot, {"acpi"}) == {"acpi"}
