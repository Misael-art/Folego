"""Read-only Van Gogh telemetry. Linux gpu_metrics v2.4 and ACPI CPPC."""
import math
import re
import struct
import threading
import time
from statistics import median

# Van Gogh v2.4 sets only four of the eight core slots. The two bitmaps
# describe the same observation in ASIC-specific and ASIC-independent order.
# See vangogh_ppt.c, smu11_driver_if_vangogh.h and amdgpu_smu.h in Linux.
_BITS = (4, 5, 6, 7, 33, 32, 37, 19, 17, 16, 20)
_STATES = ("missing", "inactive", "unsupported", "invalid", "timeout", "deferred")
_SLOT = threading.Lock()
_BUDGET = .090
_SLOW = .050


def reasons(apu):
    """Only attribute agreed bits. Zero means no flag in this frame."""
    if not valid(apu) or apu["state"] != "measured":
        return ()
    raw, mapped = apu["throttle"], apu["independent"]
    expected = sum(1 << bit for n, bit in enumerate(_BITS) if raw & (1 << n))
    if raw >> len(_BITS) or expected != mapped:
        return ("indeterminada",)
    return tuple(label for mask, label in ((15, "potência"), (112, "temperatura"),
                                           (1920, "corrente")) if raw & mask)


def describe_apu(item):
    if not valid(item) or item["state"] != "measured":
        status = item.get("state") if isinstance(item, dict) else None
        reason = {"deferred": "consulta adiada", "timeout": "tempo esgotado",
                  "inactive": "GPU inativa", "unsupported": "formato desconhecido",
                  "missing": "sensor ausente"}.get(status if isinstance(status, str) else "")
        return "APU · " + (reason or "leitura inconclusiva")
    cores = item["core_mhz"]
    status = ", ".join(reasons(item)) or "sem sinal no quadro"
    parts = [f"APU {item['socket_mw']/1000:.2f} W", f"GPU {item['gfx_mhz']} MHz",
             f"núcleos {min(cores)}–{max(cores)} MHz", f"máx. {max(item['core_c']):g} °C",
             f"restrição AMD · {status}"]
    if "delivery_pct" in item:
        parts.append(f"CPPC {item['delivery_pct']:.1f}% do nominal em {item['delivery_s']:g} s")
    return " · ".join(parts).replace(".", ",").replace("máx,", "máx.")


def _integer(x, low, high):
    return type(x) is int and low <= x <= high


def _number(x, low, high):
    return type(x) in (float, int) and low <= x <= high


def valid(item):
    if not isinstance(item, dict):
        return False
    if item.get("state") in _STATES:
        return set(item) == {"state"}
    if item.get("state") != "measured":
        return False
    required = {"state", "core_mhz", "core_c", "gfx_mhz", "socket_mw", "throttle", "independent"}
    if set(item) not in (required, required | {"delivery_pct", "delivery_s"}):
        return False
    if "delivery_pct" in item and (not _number(item["delivery_pct"], 0, 200)
                                   or not _number(item["delivery_s"], .1, 15)):
        return False
    return (all(isinstance(item[k], (tuple, list)) and len(item[k]) == 4
                for k in ("core_mhz", "core_c"))
            and all(_integer(x, 1, 5000) for x in item["core_mhz"])
            and all(_number(x, 0.01, 130) for x in item["core_c"])
            and _integer(item["gfx_mhz"], 1, 3000)
            and _integer(item["socket_mw"], 1, 60000)
            and _integer(item["throttle"], 0, 2**32-2)
            and _integer(item["independent"], 0, 2**64-2))


def fields(snapshot):
    if snapshot.jupiter and snapshot.boot_id and snapshot.mono > 0 and valid(snapshot.apu):
        return {"apu": snapshot.apu}
    return {}


def frame(raw):
    """Common decoder for the DRM observer and the strict Deck measurement."""
    if len(raw) != 168 or struct.unpack_from("<HBB", raw) != (168, 2, 4):
        return {"state": "unsupported"}

    def word(offset, maximum=10_000):
        value = struct.unpack_from("<H", raw, offset)[0]
        return value if 0 < value <= maximum else None

    def flag(offset, fmt):
        value = struct.unpack_from("<" + fmt, raw, offset)[0]
        return value if value != (1 << (struct.calcsize("<" + fmt) * 8)) - 1 else None

    # The Van Gogh driver populates four of eight slots on this hardware.
    cores = [word(88 + i * 2) for i in range(4)]
    temps = [word(8 + i * 2, 15_000) for i in range(4)]
    result = {"socket_mw": word(40, 60_000), "gpu_mhz": word(76),
              "core_mhz": cores if None not in cores else None,
              "core_c": [c / 100 for c in temps] if None not in temps else None,
              "core_peak_c": max(temps) / 100 if None not in temps else None,
              "throttle_status": flag(108, "I"), "indep_throttle_status": flag(120, "Q")}
    return dict(result, state="ok" if None not in result.values() else "partial")


def decode(data, now_ns):
    values = frame(data)
    if values["state"] == "unsupported":
        return values
    stamp, = struct.unpack_from("<Q", data, 32)
    if not stamp or not 0 <= now_ns - stamp <= 250_000_000:
        return {"state": "invalid"}
    result = dict(state="measured", core_mhz=values["core_mhz"], core_c=values["core_c"],
                  socket_mw=values["socket_mw"], gfx_mhz=values["gpu_mhz"],
                  throttle=values["throttle_status"], independent=values["indep_throttle_status"])
    return result if valid(result) else {"state": "invalid"}


def _text(file):
    with file.open("rb", buffering=0) as f:
        return f.read(96).decode("ascii").strip()


def _device(root):
    if (_text(root / "class/dmi/id/sys_vendor") != "Valve"
            or _text(root / "class/dmi/id/product_name") != "Jupiter"):
        return None
    candidates = []
    for index in range(8):
        device = root / f"class/drm/card{index}/device"
        try:
            if (_text(device / "vendor") == "0x1002" and _text(device / "device") == "0x163f"
                    and (device / "driver").resolve(strict=True) == (root / "bus/pci/drivers/amdgpu").resolve()):
                candidates.append(device)
        except FileNotFoundError:
            continue
    return candidates[0] if len(candidates) == 1 else None


def _counters(root):
    """An entire eight-CPU reference set or no estimate. No MSR access."""
    cpu = root / "devices/system/cpu"
    if _text(cpu / "online") != "0-7":
        return None
    values = []
    for i in range(8):
        base = cpu / f"cpu{i}/acpi_cppc"
        match = re.fullmatch(r"ref:(\d{1,20}) del:(\d{1,20})", _text(base / "feedback_ctrs"))
        ref, nom = int(_text(base / "reference_perf")), int(_text(base / "nominal_perf"))
        if not match or not 0 < ref <= 65535 or not 0 < nom <= 65535:
            return None
        values.append((ref, nom, *map(int, match.groups())))
    return tuple(values) if _text(cpu / "online") == "0-7" else None


def _read(root, deadline):
    device = _device(root)
    if device is None:
        return {"state": "missing"}, None
    identity = device.resolve(strict=True)
    if _text(device / "power/runtime_status") != "active":
        return {"state": "inactive"}, None
    if time.monotonic() >= deadline:
        return {"state": "timeout"}, None
    with (device / "gpu_metrics").open("rb", buffering=0) as f:
        data = f.read(4096)
    at = time.clock_gettime_ns(time.CLOCK_BOOTTIME)
    item = decode(data, at)
    if item["state"] != "measured":
        return item, None
    try:
        counters = _counters(root) if time.monotonic() < deadline else None
    except (ValueError, OSError):
        counters = None
    if device.resolve(strict=True) != identity or _text(device / "power/runtime_status") != "active":
        return {"state": "invalid"}, None
    return item, (identity, at, counters) if counters else None


def _delivery(prev, current):
    if not prev or not current or prev[0] != current[0]:
        return {}
    gap = (current[1] - prev[1]) / 1e9
    if not .1 <= gap <= 15:
        return {}
    ratios = []
    for old, new in zip(prev[2], current[2], strict=True):
        delta_ref, delta_perf = new[2]-old[2], new[3]-old[3]
        if old[:2] != new[:2] or delta_ref <= 0 or delta_perf < 0:
            return {}
        pct = 100 * new[0] * delta_perf / (new[1] * delta_ref)
        if not 0 <= pct <= 200:
            return {}
        ratios.append(pct)
    return {"delivery_pct": round(median(ratios), 2), "delivery_s": round(gap, 3)}


class ApuProbe:
    """One bounded optional transaction per process. Discard late results."""
    def __init__(self):
        self.boot = self.previous = None
        self.retry = self.delay = 0

    def poll(self, root, boot, now):
        if not boot or not math.isfinite(now):
            self.previous = None
            return {"state": "invalid"}
        if boot != self.boot:
            self.boot, self.previous, self.retry, self.delay = boot, None, 0, 0
        if now < self.retry:
            self.previous = None
            return {"state": "deferred"}
        started = time.monotonic()
        deadline = started + _BUDGET
        result = []

        def read():
            try:
                result.append(_read(root, deadline))
            except FileNotFoundError:
                result.append(({"state": "missing"}, None))
            except (ValueError, RuntimeError, OSError, AttributeError):
                result.append(({"state": "invalid"}, None))
            finally:
                _SLOT.release()

        item, current = {"state": "deferred"}, None
        if _SLOT.acquire(blocking=False):
            try:
                thread = threading.Thread(target=read, daemon=True, name="folego-apu")
                thread.start()
            except (RuntimeError, OSError):
                _SLOT.release()
            else:
                thread.join(max(0., deadline-time.monotonic()))
                if thread.is_alive() or time.monotonic() > deadline or not result:
                    item = {"state": "timeout"}
                else:
                    item, current = result[0]
        if item["state"] != "measured" or time.monotonic()-started >= _SLOW:
            self.delay = min(60, self.delay*2 or 10)
            self.retry = now + self.delay
        else:
            self.retry = self.delay = 0
        item.update(_delivery(self.previous, current))
        self.previous = current
        return item
