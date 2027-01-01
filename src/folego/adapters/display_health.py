"""Bounded, optional DRM observations. Never open the display or wake a suspended GPU."""
from itertools import islice
import json
from pathlib import Path
import re
import threading
import time

from ..core.apu import frame
from ..core.sysfs import is_jupiter


def _read(path):
    try:
        with path.open("rb") as stream:
            raw = stream.read(65)
        if len(raw) <= 64:
            return raw.decode("ascii").strip()
    except (OSError, UnicodeError):
        pass
    return None


def _number(path, maximum=2**60):
    value = _read(path)
    if value and value.isdecimal() and int(value) <= maximum:
        return int(value)
    return None


def read_apu(path):
    """Linux amdgpu gpu_metrics_v2_4, Van Gogh only (kgd_pp_interface.h).

    Read one bounded coherent frame. No sysfs writes or inference of a cause
    from a zero status. 0xffff padding is not a measurement.
    """
    try:
        with path.open("rb") as stream:
            raw = stream.read(169)
    except FileNotFoundError:
        return {"state": "missing"}
    except OSError:
        return {"state": "unknown"}
    return frame(raw)


def observe(root):
    entries = list(islice((root / "class/drm").iterdir(), 65))
    if len(entries) > 64:
        return {"state": "partial"}
    connectors, cards = {}, {}
    for entry in entries:
        if re.fullmatch(r"card[0-9]+-[A-Za-z0-9-]{1,32}", entry.name):
            status, enabled = _read(entry / "status"), _read(entry / "enabled")
            connectors[entry.name] = [status if status in ("connected", "disconnected") else None,
                                      enabled if enabled in ("enabled", "disabled") else None]
        elif re.fullmatch(r"card[0-9]+", entry.name):
            dev = entry / "device"
            if _read(dev / "vendor") != "0x1002":
                continue
            runtime = _read(dev / "power/runtime_status")
            if runtime == "suspended":
                cards[entry.name] = {"state": "suspended"}
                continue
            temp = None
            for sensor in islice((dev / "hwmon").glob("hwmon*"), 4):
                if _read(sensor / "name") == "amdgpu":
                    temp = _number(sensor / "temp1_input", 150000)
                    break
            values = {"busy": _number(dev / "gpu_busy_percent", 100),
                      "vram": _number(dev / "mem_info_vram_used"),
                      "gtt": _number(dev / "mem_info_gtt_used"),
                      "temperature_c": None if temp is None else temp / 1000}
            values["state"] = "partial" if None in values.values() else "ok"
            # MetricsCollector owns the fresh frame on Jupiter. Don't poll the same
            # firmware twice or let a cached display sample replace a missing frame.
            if _read(dev / "device") == "0x163f" and not is_jupiter(root):
                values["apu"] = (read_apu(dev / "gpu_metrics") if runtime == "active"
                                 else {"state": "unknown"})
            cards[entry.name] = values
    complete = (0 < len(cards) <= 2 and 0 < len(connectors) <= 8 and all(c["state"] == "ok" for c in cards.values())
                and all(None not in v for v in connectors.values()))
    return {"state": "ok" if complete else "partial" if cards or connectors else "unknown",
            "cards": dict(sorted(cards.items())[:2]), "connectors": dict(sorted(connectors.items())[:8])}


class DisplayProbe:
    """One outstanding read at most, including a permanently blocked sysfs read."""
    def __init__(self, root):
        self.root = Path(root)
        self.last = None
        self.worker = None
        self.started = -float("inf")
        self.previous = None

    def _read(self):
        started = time.perf_counter_ns()
        try:
            result = observe(self.root)
        except (OSError, ValueError):
            result = {"state": "unknown"}
        if any(card.get("state") == "ok" for card in result.get("cards", {}).values()):
            result["drm_ms"] = round((time.perf_counter_ns() - started) / 1e6, 3)
        current = result.get("connectors")
        if current and self.previous is not None:
            result["changed"] = current != self.previous
        self.previous = current
        self.last = time.monotonic(), result

    def sample(self, *, timeout=.05):
        now = time.monotonic()
        if self.worker is None or (not self.worker.is_alive() and now - self.started >= 15):
            self.started = now
            self.worker = threading.Thread(target=self._read, daemon=True, name="folego-drm")
            self.worker.start()
            self.worker.join(timeout)
        if self.worker.is_alive():
            return {"state": "timeout"}
        if self.last is None:
            return {"state": "unknown"}
        stamp, value = self.last
        result = dict(value, age_s=round(time.monotonic() - stamp, 2))
        return result


def journal_events(run, boot):
    """Share the filtered kernel window with the previous-boot investigation."""
    from .kernel_evidence import KERNEL_PATTERN, signal
    video = r"amdgpu|\[drm\]|gpu (reset|hang|fault)|ring .*timeout|flip_done"
    code, out, err = run(["journalctl", "-b", boot, "-k", "-n", "24", "-o", "json",
                          "--output-fields=MESSAGE,_TRANSPORT", "--no-pager", "--case-sensitive=no",
                          "-g", video + "|" + KERNEL_PATTERN], 1.5)
    if code not in (0, 1) or err.strip():
        return {"state": "unknown"}
    events, kernel = [], []
    try:
        for line in out.splitlines()[-24:]:
            row = json.loads(line)
            if (row["_BOOT_ID"] != boot or not row["__MONOTONIC_TIMESTAMP"].isdecimal()
                    or row.get("_TRANSPORT", "kernel") != "kernel"):
                raise ValueError
            message = row["MESSAGE"].lower()
            if row.get("_TRANSPORT") == "kernel" and (code_name := signal(message)):
                kernel.append({"mono_us": int(row["__MONOTONIC_TIMESTAMP"]), "kind": code_name})
            if not re.search(video, message):
                continue
            kind = next((k for k, pattern in (
                ("timeout", "timeout|timed out"), ("reset", "gpu reset"), ("hang", "gpu hang"),
                ("topology", "display topology"), ("link", "link training|hotplug|disconnect"),
                ("fault", "page fault|gpu fault")) if re.search(pattern, message)), None)
            if kind:
                events.append({"mono_us": int(row["__MONOTONIC_TIMESTAMP"]), "kind": kind})
    except (ValueError, TypeError, AttributeError, KeyError):
        return {"state": "unknown"}
    return {"state": "limited", "events": events[:12], "kernel": kernel}
