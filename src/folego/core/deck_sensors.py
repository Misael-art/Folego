"""Read-only Steam Deck EC telemetry. A PD contract is not a power meter."""
from dataclasses import dataclass
import math
from pathlib import Path

from . import sysfs
from .snapshot import OK


MAX_GAP_S = 15
UNAVAILABLE = {
    "unbound": "controlador sem driver",
    "missing": "sensor ausente",
    "unknown": "leitura inconclusiva",
    "offline": "sem alimentação externa",
    "pending": "aguardando confirmação",
}


@dataclass(frozen=True, slots=True)
class Channels:
    fan_status: str
    rpm: int | None = None
    sensor: str = ""
    identity: tuple | None = None
    pair: tuple[int, int] | None = None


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
                and (state != "pending" or online is True))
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
    return {"usb_pd": pd, "external_power_online": online}


def pd_text(pd, online):
    if not valid_pd(pd, online):
        return "USB-C · leitura inconclusiva"
    if pd["state"] != "confirmed":
        return "USB-C · " + UNAVAILABLE[pd["state"]]
    pair = f"{pd['voltage_mv'] / 1000:g} V × {pd['current_ma'] / 1000:g} A"
    change = ""
    if before := pd.get("previous"):
        old = before["voltage_mv"] * before["current_ma"] / 1_000_000
        change = f"{old:g} → "
    return f"USB-C · {pair} · {change}{pd['power_w']:g} W negociados"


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


def read_channels(root: Path, online: bool | None) -> Channels:
    """One bounded discovery for both channels. Check origin across hotplug."""
    board, name, status = sysfs.deck_board(root)
    if board is None:
        return Channels(status)
    try:
        identity = _identity(root, board)
        rpm, sensor, status = sysfs.deck_fan(board, name)
        pair = None
        if online is True:
            try:
                pair = _contract(board)
            except (ValueError, OSError):
                pass  # A missing PD channel must not erase a valid tachometer.
        if _identity(root, board) == identity:
            return Channels(status, rpm, sensor, identity, pair)
    except (OSError, ValueError, RuntimeError):
        pass
    return Channels("unknown")


class DeckSensors:
    """Require equal pairs on two successive polls of the same controller."""
    def __init__(self):
        self._context = self._candidate = self._confirmed = None
        self._last = 0.0

    def observe(self, root, *, boot, now, online):
        sample = read_channels(root, online)
        context = boot, sample.identity
        valid = (bool(boot) and math.isfinite(now) and now > 0 and online is True
                 and sample.identity is not None and sample.pair is not None)
        if not valid or context != self._context or not 0 < now - self._last <= MAX_GAP_S:
            self._confirmed = self._candidate = None
        self._context, self._last = context, now
        if not valid:
            state = sample.fan_status if sample.fan_status in ("unbound", "missing") else "unknown"
            return sample, {"state": "offline" if online is False else state}
        if sample.pair != self._candidate:
            self._candidate = sample.pair
            return sample, {"state": "pending"}
        mv, ma = sample.pair
        result = {"state": "confirmed", "voltage_mv": mv, "current_ma": ma,
                  "power_w": mv * ma / 1_000_000}
        if self._confirmed and self._confirmed != sample.pair:
            result["previous"] = {"voltage_mv": self._confirmed[0],
                                  "current_ma": self._confirmed[1]}
        self._confirmed = sample.pair
        return sample, result
