"""Small, read-only projections for the host graphs, independent of Qt."""
from dataclasses import dataclass
from datetime import datetime

from .cpu_frequency import FLOOR_KHZ, jupiter_khz, valid_clocks
from .host_guard import at_thermal_margin


@dataclass(frozen=True, slots=True)
class Point:
    at: float
    mono_ns: int
    mhz: float | None
    busy: float | None
    temperature: float | None
    sensor: str
    online: bool | None
    battery: float | None
    rpm: int | None
    gpu_mhz: int | None
    watts: float | None
    apu_age: float | None
    low: bool
    hot: bool
    guard: str
    flags: tuple[str, ...]


@dataclass(frozen=True, order=True, slots=True)
class Marker:
    at: float
    label: str


def _number(value, lower, upper):
    if type(value) in (int, float) and lower <= value <= upper:
        return value
    return None


def _apu(desktop):
    if isinstance(desktop, dict) and isinstance(cards := desktop.get("cards"), dict):
        for card in list(cards.values())[:2]:
            apu = card.get("apu") if isinstance(card, dict) else None
            if not isinstance(apu, dict) or apu.get("state") not in ("ok", "partial"):
                continue
            age = _number(desktop.get("age_s"), 0, 3600)
            # The desktop cache can still show the pre-incident clocks.
            if age != 0:
                return None, None, age
            mw = _number(apu.get("socket_mw"), 1, 60_000)
            gpu = _number(apu.get("gpu_mhz"), 1, 10_000)
            return gpu, mw / 1000 if mw else None, age
    return None, None, None


def point(row, boot):
    """Only schema 2 has source quality and monotonic sample identity."""
    if (not boot or not isinstance(row, dict) or row.get("boot_id") != boot
            or type(row.get("schema")) is not int or row["schema"] != 2
            or not isinstance(issues := row.get("source_issues"), dict)
            or type(mono := row.get("mono_ns")) is not int or mono <= 0):
        return None
    try:
        stamp = datetime.fromisoformat(row.get("at"))
        if stamp.tzinfo is None:
            return None
        at = stamp.astimezone().timestamp()
    except (TypeError, ValueError, OSError, OverflowError):
        return None
    clocks = row.get("cpu_frequency_khz")
    khz = jupiter_khz(clocks) if valid_clocks(clocks) else None
    load = _number(row.get("cpu_busy_frac"), 0, 1)
    sensor = row.get("temperature_sensor")
    if "temperature" in issues or not isinstance(sensor, str) or not sensor.strip():
        sensor = ""
    temp = _number(row.get("temperature_c"), -20, 150) if sensor else None
    hot = at_thermal_margin(temp, row.get("thermal_passive_c"), row.get("thermal_critical_c"),
                            jupiter=row.get("jupiter") is True)
    online = row.get("external_power_online")
    if "external_power" in issues or type(online) is not bool:
        online = None
    battery = None if "battery" in issues else _number(row.get("battery_percent"), 0, 100)
    rpm = row.get("fan_rpm")
    if row.get("fan_status") != "measured" or type(rpm) is not int or not 0 <= rpm <= 100_000:
        rpm = None
    gpu, watts, age = _apu(row.get("desktop"))
    guard = row.get("recovery_guard")
    state = guard.get("state") if isinstance(guard, dict) else None
    low = bool(khz and (row.get("cpu_frequency_state") == "low"
                        or len(clocks) == 8 and khz <= FLOOR_KHZ))
    if state == "clear" and (not khz or low or hot is not False or temp is None):
        state = None
    flags = []
    if row.get("fan_status") == "fault":
        flags.append("Falha indicada pelo sensor de rotação")
    if row.get("load_event") == "expensive_inventory_under_load":
        flags.append("Coleta demorada sob carga")
    events = row.get("power_events")
    if isinstance(events, list):
        if "battery-voltage-critical" in events and "battery" not in issues:
            flags.append("Tensão crítica da bateria")
        if online is True and "external-power-connected" in events:
            flags.append("Fonte conectada")
        if online is False and "external-power-disconnected" in events:
            flags.append("Fonte desconectada")
    return Point(at, mono, khz / 1000 if khz else None, load * 100 if load is not None else None,
                 temp, sensor[:40], online, battery, rpm, gpu, watts, age,
                 low, hot is True, state if state in ("clear", "hold", "recovering") else "",
                 tuple(flags))


def markers(points):
    """Group adjacent evidence, without inferring transitions through a gap."""
    previous = None
    for p in points:
        if previous and not adjacent(previous, p):
            previous = None
        flags = list(p.flags)
        if p.low and (not previous or not previous.low):
            flags.append("Frequência baixa da CPU")
        if p.hot and (not previous or not previous.hot or previous.sensor != p.sensor):
            flags.append("Margem térmica atingida")
        if previous:
            if previous.online is not None and p.online is not None and previous.online != p.online:
                flags.append("Fonte conectada" if p.online else "Fonte desconectada")
            if previous.guard in ("hold", "recovering") and p.guard == "clear":
                flags.append("Fim da espera por estabilidade")
            if previous.guard == "clear" and p.guard == "hold" and not p.low:
                flags.append("Retomada da proteção")
        for label in dict.fromkeys(flags):
            if not previous or label not in previous.flags:
                yield Marker(p.at, label)
        previous = p


def adjacent(left, right):
    # Audit samples are ~60 s apart. Longer gaps and wall-clock adjustments
    # cannot support a claim that power changed between neighboring readings.
    dt = right.at - left.at
    elapsed = (right.mono_ns - left.mono_ns) / 1e9
    return 0 < dt <= 90 and elapsed > 0 and abs(dt - elapsed) <= 2
