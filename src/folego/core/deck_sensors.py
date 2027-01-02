"""Read-only Steam Deck EC telemetry. A PD contract is not a power meter."""
from dataclasses import dataclass, replace
import math
from pathlib import Path
import threading
import time

from . import sysfs
from .snapshot import OK


MAX_GAP_S = 15
# The EC's fan check has no documented criterion. On the physical LCD Deck it was
# set with the cool fan at rest, while it accelerated, and near 2400 RPM with the
# CPU at its 400 MHz floor. Keep the speed and record the flag. Only sustained
# heat, or no evidence of speed or temperature, makes it a fault.
FLAG_HOT_C = 60
FLAG_HOLD_S = 60
SLOW_S = .060
_BUDGET_S = .120
_IN_FLIGHT = threading.Lock()
UNAVAILABLE = {
    "unbound": "controlador sem driver",
    "missing": "sensor ausente",
    "unknown": "leitura inconclusiva",
    "offline": "sem alimentação externa",
    "pending": "aguardando confirmação",
    "unstable": "leituras divergentes",
    "ambiguous": "fonte sem identificação única",
    "timeout": "controlador demorou a responder",
    "deferred": "consulta adiada para proteger o host",
}


@dataclass(frozen=True, slots=True)
class Channels:
    fan_status: str
    rpm: int | None = None
    sensor: str = ""
    identity: tuple | None = None
    pair: tuple[int, int] | None = None
    flagged_rpm: int | None = None  # Speed read while the controller flags the fan.


def _valid_pair(mv, ma):
    # Reject zeros, implausible scales and micro-units from power_supply.
    return (type(mv) is int and 3300 <= mv <= 48000
            and type(ma) is int and 0 < ma <= 5000)


def valid_pd(pd, online):
    """Strict schema for the optional extension to timeline and audit samples."""
    if not isinstance(pd, dict) or not isinstance(state := pd.get("state"), str):
        return False
    if state != "confirmed":
        return (state in UNAVAILABLE and len(pd) == 1
                and (state != "offline" or online is False)
                and (state not in ("pending", "unstable", "ambiguous") or online is True))
    mv, ma = pd.get("voltage_mv"), pd.get("current_ma")
    if (online is not True or not _valid_pair(mv, ma)
            or type(pd.get("power_w")) not in (int, float)
            or pd["power_w"] != mv * ma / 1_000_000):
        return False
    if "previous" not in pd:
        return len(pd) == 4
    before = pd["previous"]
    return (len(pd) == 5 and isinstance(before, dict) and len(before) == 2
            and _valid_pair(before.get("voltage_mv"), before.get("current_ma"))
            and (mv, ma) != (before["voltage_mv"], before["current_ma"]))


def pd_fields(snapshot):
    """Do not put a contract in the live view or history without a valid source."""
    if snapshot.jupiter is not True or snapshot.usb_pd is None:
        return {}
    online = (snapshot.external_power_online
              if snapshot.source("external_power").status == OK else None)
    if not snapshot.boot_id or not math.isfinite(snapshot.mono) or snapshot.mono <= 0:
        return {}
    pd = snapshot.usb_pd if valid_pd(snapshot.usb_pd, online) else {"state": "unknown"}
    result = {"usb_pd": pd, "external_power_online": online}
    if (snapshot.zero_hot is True and snapshot.source("temperature").status == OK
            and hot_zero(snapshot.fan_status, snapshot.fan_rpm, snapshot.fan_sensor,
                         snapshot.temperature_sensor, snapshot.temperature_c,
                         snapshot.thermal_passive_c, snapshot.thermal_critical_c)):
        result["zero_hot"] = True
    return result


def hot_zero(status, rpm, fan, sensor, temperature, passive, critical):
    from .host_guard import at_thermal_margin
    return (status == "measured" and type(rpm) is int and rpm == 0
            and isinstance(fan, str) and bool(fan.strip())
            and isinstance(sensor, str) and bool(sensor.strip())
            and at_thermal_margin(temperature, passive, critical, jupiter=True) is True)


def consecutive(last, now, wall):
    if last is None:
        return False
    dt, elapsed = now - last[0], wall - last[1]
    return 0 < dt <= MAX_GAP_S and 0 < elapsed <= MAX_GAP_S and abs(elapsed - dt) <= 1


def _pair_text(pair):
    return f"{pair['voltage_mv'] / 1000:g} V × {pair['current_ma'] / 1000:g} A".replace(".", ",")


def pd_change(pd):
    """For an already validated contract. A new pair can give equal watts."""
    before = pd["previous"]
    old = before["voltage_mv"] * before["current_ma"] / 1_000_000
    if old == pd["power_w"]:
        return f"{_pair_text(before)} → {_pair_text(pd)}"
    return f"{old:g} → {pd['power_w']:g} W".replace(".", ",")


def pd_text(pd, online):
    if not valid_pd(pd, online):
        return "USB-C · leitura inconclusiva"
    if pd["state"] != "confirmed":
        return "USB-C · " + UNAVAILABLE[pd["state"]]
    power = f"{pd['power_w']:g} W".replace(".", ",")
    pair = _pair_text(pd)
    if "previous" in pd:
        change = pd_change(pd)
        if change.endswith(" W"):
            power = change
        else:
            pair = change
    return f"USB-C · {pair} · {power} negociados"


def supply_identity(inputs):
    """In-memory continuity only. No system device path is logged."""
    if len(inputs) != 1:
        return None
    path, kind = inputs[0]
    try:
        info = path.stat()
    except OSError:
        return None
    return path.name, kind, info.st_dev, info.st_ino


def _identity(root, board):
    controller = (root / "bus/platform/devices/VLV0100:00").resolve(strict=True)
    device = (board / "device").resolve(strict=True)
    if (device.parent != controller or device.name != "steamdeck-hwmon"
            or not (controller / "driver").is_dir()):
        raise ValueError("unexpected EC")
    info = board.stat()
    return controller, info.st_dev, info.st_ino


def _contract(board):
    if ((board / "in0_label").read_text().strip() != "PD Contract Voltage"
            or (board / "curr1_label").read_text().strip() != "PD Contract Current"):
        return None
    readings = []
    for key in ("in0_input", "curr1_input"):
        raw = (board / key).read_text().strip()
        if not raw.isascii() or not raw.isdigit() or len(raw) > 5:
            return None
        readings.append(int(raw))
    return tuple(readings) if _valid_pair(*readings) else None


def read_channels(root: Path, online: bool | None, *, deadline: float) -> Channels:
    """One bounded discovery for both channels. Check origin across hotplug."""
    board, name, status = sysfs.deck_board(root)
    if board is None:
        return Channels(status)
    try:
        identity = _identity(root, board)
        if time.monotonic() >= deadline:
            return Channels("timeout")
        rpm, sensor, status = sysfs.deck_fan(board, name)
        pair = flagged_rpm = None
        if status == "fault" and time.monotonic() < deadline:
            try:
                flagged_rpm = sysfs.deck_rpm(board)
            except (ValueError, OSError):
                pass  # Without a speed the flag stays a fault.
        if online is True and time.monotonic() < deadline:
            try:
                pair = _contract(board)
            except (ValueError, OSError):
                pass  # A missing PD channel must not erase a valid tachometer.
        if _identity(root, board) == identity:
            return Channels(status, rpm, sensor, identity, pair, flagged_rpm)
    except (OSError, ValueError, RuntimeError):
        pass
    return Channels("unknown")


class ControllerProbe:
    """No autonomous polling. At most one optional EC read in this process.

    A timed-out sysfs read may still be in the kernel. Only its own thread can
    release the slot. No cancellation, queued work or replay on the next poll.
    """
    def __init__(self):
        self._boot = None
        self._failed = 0
        self._delay = self._retry = 0

    def _backoff(self, now):
        self._delay = min(60, self._delay * 2 or 10)
        self._retry = now + self._delay

    def poll(self, root, online, *, boot, now):
        if boot != self._boot:
            self._boot = boot
            self._failed = 0
            self._delay = self._retry = 0
        ec = root / "bus/platform/devices/VLV0100:00"
        try:
            ec.stat()
        except FileNotFoundError:
            return Channels("missing")
        except OSError:
            return Channels("unknown")
        try:
            (ec / "driver").lstat()
        except FileNotFoundError:
            return Channels("unbound")
        except OSError:
            return Channels("unknown")
        if now < self._retry:
            return Channels("deferred")
        if not _IN_FLIGHT.acquire(blocking=False):
            self._backoff(now)
            return Channels("deferred")

        result = []
        deadline = time.monotonic() + _BUDGET_S

        def read():
            try:
                started = time.monotonic()
                if started < deadline:
                    item = read_channels(root, online, deadline=deadline)
                    finished = time.monotonic()
                    if finished <= deadline:
                        result.append((item, finished - started))
            except (OSError, ValueError, RuntimeError):
                pass
            finally:
                _IN_FLIGHT.release()

        try:
            worker = threading.Thread(target=read, name="folego-ec", daemon=True)
            worker.start()
        except (RuntimeError, OSError):
            _IN_FLIGHT.release()
            self._backoff(now)
            return Channels("unknown")
        worker.join(max(0, deadline - time.monotonic()))
        if worker.is_alive() or not result:
            self._backoff(now)
            return Channels("timeout")
        sample, duration = result[0]
        # A good fan or contract still deserves normal service when only the
        # other channel is unavailable. A driver-reported fault is evidence.
        useful = sample.fan_status in ("measured", "fault") or sample.pair is not None
        self._failed = 0 if useful else min(3, self._failed + 1)
        if duration >= SLOW_S or self._failed >= 3:
            self._backoff(now)
        else:
            self._delay = self._retry = 0
        return sample


class DeckSensors:
    """Observe, never control. A break invalidates both windows independently."""
    def __init__(self):
        self.probe = ControllerProbe()
        self._supply = None
        self._changes = 0
        self._context = self._candidate = self._confirmed = self._last = None
        self._confirmed_at = self._zero_since = 0.0
        self._thermal = None
        self._zeros = 0
        self._flag = None  # context, first hot sample, last hot sample

    def settle_fan(self, sample, *, boot, now, temperature):
        """Read the controller's flag together with heat. Missing evidence keeps the fault."""
        from .host_guard import JUPITER_HOLD_C
        if sample.fan_status != "fault":
            if sample.fan_status == "measured":
                self._flag = None
            return sample
        if sample.flagged_rpm is None or temperature is None:
            return sample
        measured = replace(sample, fan_status="measured", rpm=sample.flagged_rpm)
        if temperature < FLAG_HOT_C:
            self._flag = None
            return measured
        context = boot, sample.identity
        since = now
        if self._flag and self._flag[0] == context and 0 <= now - self._flag[2] <= FLAG_HOLD_S:
            since = self._flag[1]
        if temperature >= JUPITER_HOLD_C:
            since = min(since, now - FLAG_HOLD_S)
        self._flag = context, since, now
        return sample if now - since >= FLAG_HOLD_S else measured

    def observe(self, sample, *, boot, now, wall, online, supply, sensor, temperature, passive, critical):
        context = boot, sample.identity
        known = (bool(boot) and math.isfinite(now) and now > 0 and math.isfinite(wall)
                 and sample.identity is not None)
        if not known or context != self._context or not consecutive(self._last, now, wall):
            self._confirmed = self._candidate = self._thermal = None
            self._changes = 0
        self._context, self._last = context, (now, wall)
        thermal = sample.sensor, sensor, passive, critical
        if (known and hot_zero(sample.fan_status, sample.rpm, sample.sensor, sensor,
                               temperature, passive, critical)):
            if thermal != self._thermal:
                self._zero_since, self._zeros = now, 0
            self._thermal = thermal
            self._zeros += 1
        else:
            self._thermal = None
            self._zeros = 0
        zero_hot = self._zeros >= 3 and now - self._zero_since >= 10
        if self._supply != supply:
            self._confirmed = self._candidate = None
            self._changes = 0
        self._supply = supply
        if online is True and supply is None:
            return {"state": "ambiguous"}, zero_hot
        return self._power(sample, known, now, online), zero_hot

    def _power(self, sample, known, now, online):
        if not known or online is not True or sample.pair is None:
            self._confirmed = self._candidate = None
            self._changes = 0
            shared = ("unbound", "missing", "timeout", "deferred")
            state = sample.fan_status if sample.fan_status in shared else "unknown"
            return {"state": "offline" if online is False else state}
        if sample.pair != self._candidate:
            self._changes = min(self._changes + 1, 3)
            self._candidate = sample.pair
            return {"state": "unstable" if self._changes >= 3 else "pending"}
        self._changes = 0
        mv, ma = sample.pair
        result = {"state": "confirmed", "voltage_mv": mv, "current_ma": ma,
                  "power_w": mv * ma / 1_000_000}
        if (self._confirmed and self._confirmed != sample.pair
                and now - self._confirmed_at <= 2 * MAX_GAP_S):
            result["previous"] = {"voltage_mv": self._confirmed[0],
                                  "current_ma": self._confirmed[1]}
        self._confirmed, self._confirmed_at = sample.pair, now
        return result
