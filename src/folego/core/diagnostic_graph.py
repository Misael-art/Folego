"""Small, read-only projections for the host graphs, independent of Qt."""
from dataclasses import dataclass
from datetime import datetime

from . import apu
from .cpu_frequency import FLOOR_KHZ, jupiter_khz, valid_clocks
from .deck_sensors import hot_zero, pd_change, pd_text, valid_pd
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
    boot: str = ""
    floor: bool = False
    pd_watts: float | None = None
    pd_label: str = ""
    renegotiated: bool = False
    fan_status: str = ""
    fan_flag: bool = False
    deck_clocks: bool = False
    zero_hot: bool = False
    battery_status: str = ""
    battery_volts: float | None = None
    battery_amps: float | None = None
    battery_watts: float | None = None
    core_peak: float | None = None
    core_mhz: tuple[int, ...] = ()
    delivered: float | None = None
    delivery_s: float | None = None
    limits: tuple[str, ...] = ()
    apu_state: str = ""
    kwin_ms: float | None = None
    kwin_age: float | None = None
    gui_ms: float | None = None
    system_ms: float | None = None
    drm_ms: float | None = None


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


def _response(row, flags):
    desktop = row.get("desktop")
    data = desktop if isinstance(desktop, dict) else {}
    system = _number(row.get("system_read_ms"), 0, 600_000)
    if "meminfo" in row["source_issues"]:
        system = None
    drm = None
    if data.get("state") == "timeout":
        flags.append("DRM · prazo de leitura excedido")
    elif (data.get("state") in ("ok", "partial")
          and _number(data.get("age_s"), 0, 6) is not None):
        drm = _number(data.get("drm_ms"), 0, 600_000)
    if system is not None and system >= 1000:
        flags.append("Leitura do sistema acima de 1 s")
    gui = _number(row.get("gui_tick_delay_ms"), 0, 600_000)
    if _number(data.get("gui_age_s"), 5.001, 3600) is not None:
        flags.append("Interface do Fôlego sem pulso recente")
    if gui is None and _number(data.get("gui_age_s"), 0, 5) is not None:
        gui = _number(data.get("gui_delay_ms"), 0, 600_000)
    # The auditor's direct reply wins over a cached reply on the same tick.
    if "kwin_status" in row:
        reply = _number(row.get("kwin_reply_ms"), 0, 10_000) if row["kwin_status"] == "ok" else None
        if row["kwin_status"] == "timeout":
            flags.append("KWin · prazo de resposta excedido")
        return reply, 0 if reply is not None else None, gui, system, drm
    age = _number(data.get("kwin_age_s"), 0, 6)
    if data.get("kwin_status") == "ok" and age is not None:
        return _number(data.get("kwin_ms"), 0, 10_000), age, gui, system, drm
    if data.get("kwin_status") == "timeout" and age is not None:
        flags.append("KWin · prazo de resposta excedido")
    return None, None, gui, system, drm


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
    # Keep the direction reported by the battery, and measured magnitudes only.
    # Many packs have current_now but no power_now. Neither is the USB contract.
    battery_status = row.get("battery_status")
    if battery is None or battery_status not in ("Charging", "Discharging", "Full", "Not charging"):
        battery_status = ""

    def measured(key, low, high):
        value = row.get(key)
        if battery_status and type(value) is int and low <= value <= high:
            return value / 1_000_000
        return None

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
    deck = row.get("jupiter") is True
    floor = bool(deck and khz and len(clocks) == 8 and khz <= FLOOR_KHZ)
    pd = row.get("usb_pd") if deck else None
    pd_watts, pd_label, changed = None, "", False
    flags = []
    kwin, reply_age, gui, system_ms, drm_ms = _response(row, flags)
    extra = {}
    if "apu" in row:
        gpu = watts = age = None
        frame = row["apu"]
        if deck and apu.valid(frame):
            extra["apu_state"] = frame["state"]
            if frame["state"] == "measured":
                gpu, watts = frame["gfx_mhz"], frame["socket_mw"] / 1000
                limits = apu.reasons(frame)
                extra.update(core_peak=max(frame["core_c"]), core_mhz=tuple(frame["core_mhz"]),
                             delivered=frame.get("delivery_pct"), delivery_s=frame.get("delivery_s"),
                             limits=limits)
                if limits:
                    flags.append("Restrição AMD · " + ", ".join(limits))
    if pd is not None:
        pd_label = pd_text(pd, online)
        if valid_pd(pd, online):
            pd_watts = pd.get("power_w")
            if "previous" in pd:
                changed = True
                flags.append("USB-C renegociada · " + pd_change(pd))
    zero_hot = (deck and row.get("zero_hot") is True and
                hot_zero(row.get("fan_status"), rpm, row.get("fan_sensor"), sensor, temp,
                         row.get("thermal_passive_c"), row.get("thermal_critical_c")))
    if zero_hot:
        flags.append("0 RPM com calor persistente · verificar refrigeração")
    if row.get("fan_status") == "fault":
        flags.append("Falha indicada pelo sensor de rotação")
    flagged = deck and rpm is not None and row.get("fan_flag") is True
    if flagged:
        flags.append("Alerta da ventoinha · RPM sob ressalva")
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
                 tuple(flags), boot=boot, floor=floor, pd_watts=pd_watts,
                 kwin_ms=kwin, kwin_age=reply_age, gui_ms=gui, **extra,
                 system_ms=system_ms, drm_ms=drm_ms,
                 pd_label=pd_label, renegotiated=changed,
                 fan_status=row.get("fan_status") if isinstance(row.get("fan_status"), str) else "",
                 fan_flag=flagged, deck_clocks=bool(deck and khz and len(clocks) == 8),
                 zero_hot=zero_hot, battery_status=battery_status,
                 battery_volts=measured("battery_voltage_uv", 100_000, 100_000_000),
                 battery_amps=measured("battery_current_ua", 0, 100_000_000),
                 battery_watts=measured("battery_power_uw", 0, 1_000_000_000))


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
    return (left.boot == right.boot and 0 < dt <= 90 and elapsed > 0
            and abs(dt - elapsed) <= 2)


def _edges(previous, current):
    if current.fan_flag and (not previous or not previous.fan_flag):
        yield "Alerta da ventoinha"
    if current.limits and (not previous or previous.limits != current.limits):
        yield "Restrição AMD · " + ", ".join(current.limits)
    if current.renegotiated:
        yield "Renegociação USB-C"
    if current.fan_status == "fault" and (not previous or previous.fan_status != "fault"):
        yield "Falha no sensor de rotação"
    if current.zero_hot and (not previous or not previous.zero_hot):
        yield "Calor com 0 RPM"
    if current.online is not None:
        label = "Fonte conectada" if current.online else "Fonte desconectada"
        if (label in current.flags or
                (previous and previous.online is not None and previous.online != current.online)):
            yield label


def correlations(points):
    """A temporal association only. Never bridge missing clocks or minute audit gaps."""
    recent = {}
    previous = drop = None
    for p in points:
        if (not previous or not adjacent(previous, p) or p.at - previous.at > 20
                or p.mhz is None or previous.mhz is None):
            recent.clear()
            previous = drop = None
        if p.mhz is None:
            continue
        if drop and p.mono_ns - drop.mono_ns > 30_000_000_000:
            drop = None
        # A window which starts at the floor cannot date the beginning of a drop.
        if p.floor and previous and not previous.floor and previous.mhz > FLOOR_KHZ / 1000:
            drop = p
        for label in _edges(previous, p):
            recent[label] = p
        if drop:
            for label, event in recent.items():
                dt = (event.mono_ns - drop.mono_ns) / 1e9
                if abs(dt) > 30:
                    continue
                timing = "na mesma leitura" if dt == 0 else (
                    f"{abs(dt):.1f}".removesuffix(".0").replace(".", ",")
                    + (" s antes" if dt < 0 else " s depois"))
                context = []
                if drop.temperature is not None:
                    context.append(f"{drop.temperature:g} °C")
                if drop.apu_state == "measured" and drop.watts is not None:
                    context.append(f"APU {drop.watts:.2f} W".replace(".", ","))
                text = f"CPU na faixa de 400 MHz · {label} {timing}"
                yield Marker(drop.at, " · ".join((text, *context)))
            recent.clear()
        previous = p


def floor_report(points):
    """Same-frame observations only, never elapsed time or attributed cause."""
    rows = [p for p in points if p is not None and p.deck_clocks]
    if not rows or len({p.boot for p in rows}) != 1:
        return None
    low = [p for p in rows if p.floor]
    observed = [p for p in low if p.rpm is not None or p.fan_status == "fault"]

    def alert(p):
        return p.fan_flag or p.fan_status == "fault"

    def bounds(values):
        return [min(values), max(values)] if values else None

    sensors = {p.sensor for p in low if p.temperature is not None}
    return {"valid": len(rows), "floor": len(low), "fan_observed": len(observed),
            "fan_alerts": sum(map(alert, observed)),
            "alerts_outside_floor": sum(alert(p) for p in rows if not p.floor),
            "temperature_c": (bounds([p.temperature for p in low if p.temperature is not None])
                              if len(sensors) == 1 else None),
            "apu_w": bounds([p.watts for p in low if p.apu_state == "measured" and p.watts is not None])}


def floor_text(data):
    if not data:
        return ""
    text = f"Piso de 400 MHz em {data['floor']}/{data['valid']} leituras"
    if data["floor"]:
        text += (f" · alerta da ventoinha em {data['fan_alerts']}/{data['fan_observed']} verificáveis"
                 if data["fan_observed"] else " · ventoinha sem leitura no piso")
        for field, unit in (("temperature_c", "°C"), ("apu_w", "W da APU")):
            if limits := data[field]:
                text += " · " + "–".join(dict.fromkeys(f"{n:g}".replace(".", ",") for n in limits)) + " " + unit
    return text
