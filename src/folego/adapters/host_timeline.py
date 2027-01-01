"""Small, private host timeline. Called only from the resource worker."""
from __future__ import annotations

import json
import itertools
import math
import os
import re
import stat
from collections import deque
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from .. import paths
from ..actions.accessibility import private_path
from ..core.battery_alerts import voltage_level
from ..core import apu
from ..core.cpu_frequency import FLOOR_KHZ, jupiter_khz, valid_clocks
from ..core.deck_sensors import consecutive, hot_zero, pd_fields, valid_pd
from ..core.host_guard import at_thermal_margin
from ..core.snapshot import ERROR, MISSING, OK, PARTIAL, Snapshot, SourceQuality
from ..safely.atomicfile import fsync_dir, write_atomic
from .thermal_window import ThermalWindow

_BOOT_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\Z")
_PER_BOOT_LIMIT = 4 * 1024 * 1024
_TOTAL_LIMIT = 32 * 1024 * 1024
_MAX_FILES = 64
_CAPACITY_WARNING_PERCENT = 85
_TAIL_ROWS = 6


class _TimelineFull(ValueError):
    """Capacity exhausted, with the original archive preserved."""


def _tail_path(folder):
    return folder.with_name(folder.name + "-recent.json")


def _tail_bytes(folder, budget=65536):
    path = _tail_path(folder)
    private_path(path)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > min(65536, budget)):
            raise ValueError("janela de diagnóstico fora do limite ou não privada")
        return stream.read(info.st_size)


def _decode_tail(raw):
    if raw is None:
        return []
    state = json.loads(raw)
    if not isinstance(state, dict) or type(state.get("schema")) is not int or state["schema"] != 1:
        raise ValueError("schema da janela de diagnóstico desconhecido")
    batches = state.get("boots")
    if (set(state) != {"schema", "boots"} or not isinstance(batches, list)
            or not 1 <= len(batches) <= 2):
        raise ValueError("janela de diagnóstico desconhecida")
    seen = set()
    for batch in batches:
        if not isinstance(batch, list) or not 1 <= len(batch) <= _TAIL_ROWS:
            raise ValueError("janela de diagnóstico inválida")
        previous = 0
        for row in batch:
            if (not _valid_sample(row) or row.get("schema") != 2 or not row.get("mono_ns")
                    or row["mono_ns"] <= previous or row["boot_id"] != batch[0]["boot_id"]
                    or row["boot_id"] in seen):
                raise ValueError("amostra de diagnóstico inválida")
            previous = row["mono_ns"]
        seen.add(batch[0]["boot_id"])
    return batches


def _save_tail(folder, item):
    batches = _decode_tail(_tail_bytes(folder))
    if not batches or batches[-1][0]["boot_id"] != item["boot_id"]:
        batches = [*batches[-1:], []]
    if not _valid_sample(item) or not item.get("mono_ns"):
        raise ValueError("amostra sem identidade temporal")
    if batches[-1] and item["mono_ns"] <= batches[-1][-1]["mono_ns"]:
        raise ValueError("tempo da amostra não avançou")
    batches[-1] = (batches[-1] + [item])[-_TAIL_ROWS:]
    payload = {"schema": 1, "boots": batches}
    raw = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) > 65536:
        raise ValueError("janela de diagnóstico excede 64 KiB")
    path = _tail_path(folder)
    private_path(path, create=True)
    write_atomic(path, raw, mode=0o600)
    return batches[-1]


_SOURCES = ("meminfo", "swaps", "pressure_memory", "pressure_io", "pressure_cpu",
            "temperature", "battery", "external_power", "processes")
POWER_EVENT_LABELS = {
    "battery-voltage-critical": "queda crítica de tensão da bateria",
    "external-power-connected": "alimentação externa conectada",
    "external-power-disconnected": "alimentação externa desconectada",
}


def archive_directory(directory: Path) -> Path:
    return directory.with_name(directory.name + "-archive")


def _private_directory(directory: Path):
    info = directory.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("diretório de histórico não é privado")
    return info


def _entries(directory: Path, limit: int):
    with os.scandir(directory) as entries:
        result = [Path(entry.path) for entry in itertools.islice(entries, limit + 1)]
    if len(result) > limit:
        raise ValueError("inventário excede o limite de arquivos de histórico")
    return result


def signal_sample(snapshot: Snapshot) -> dict:
    """Fixed-size projection shared with the live graph. Never scan processes."""
    mem = snapshot.mem if snapshot.source("meminfo").status == OK else None
    pressure_mem = (snapshot.pressure_memory
                    if snapshot.source("pressure_memory").status == OK else None)
    pressure_io = (snapshot.pressure_io
                   if snapshot.source("pressure_io").status == OK else None)
    pressure_cpu = (snapshot.pressure_cpu
                    if snapshot.source("pressure_cpu").status == OK else None)
    battery = snapshot.battery if snapshot.source("battery").status == OK else None
    issues = {}
    for name in _SOURCES:
        status = snapshot.source(name).status
        if status != OK:
            issues[name] = status
    thermal_limits = {}
    if snapshot.source("temperature").status == OK and snapshot.temperature_sensor:
        for key in ("thermal_passive_c", "thermal_critical_c"):
            value = getattr(snapshot, key)
            if value is not None and math.isfinite(value):
                thermal_limits[key] = value
    return {"schema": 2, "boot_id": snapshot.boot_id,
            "at": datetime.fromtimestamp(snapshot.ts).astimezone().isoformat(timespec="milliseconds"),
            "mono_ns": (round(snapshot.mono * 1_000_000_000)
                        if math.isfinite(snapshot.mono) and snapshot.mono > 0 else None),
            "collector_read_ms": (round(snapshot.duration_s * 1000, 2)
                                  if math.isfinite(snapshot.duration_s) and snapshot.duration_s > 0 else None),
            "process_scan_ms": snapshot.process_scan_ms,
            **({"system_read_ms": snapshot.system_read_ms} if snapshot.system_read_ms is not None else {}),
            "cpu_busy_frac": snapshot.cpu_busy_frac,
            "cpu_frequency_state": snapshot.cpu_frequency_state,
            "cpu_frequency_khz": snapshot.cpu_frequency_khz,
            **({"jupiter": snapshot.jupiter, "fan_status": snapshot.fan_status, "fan_rpm": snapshot.fan_rpm,
                "fan_sensor": snapshot.fan_sensor if snapshot.jupiter else ""}
               if snapshot.jupiter or snapshot.fan_rpm is not None else {}),
            **({"fan_flag": True} if snapshot.jupiter and snapshot.fan_flagged
               and snapshot.fan_status == "measured" else {}),
            # Sparse: in schema 2, an unlisted source is OK. Old schema has
            # no quality proof at all. This saves space at the fixed 4 MiB cap.
            "source_issues": issues,
            "mem_available_kb": mem.mem_available_kb if mem else None,
            "swap_used_kb": snapshot.swap_used_kb if snapshot.source("swaps").status == OK else None,
            "psi_mem_avg10": pressure_mem.some_avg10 if pressure_mem else None,
            "psi_mem_avg60": pressure_mem.some_avg60 if pressure_mem else None,
            "psi_io_avg10": pressure_io.some_avg10 if pressure_io else None,
            "psi_io_avg60": pressure_io.some_avg60 if pressure_io else None,
            "psi_cpu_avg10": pressure_cpu.some_avg10 if pressure_cpu else None,
            "psi_cpu_avg60": pressure_cpu.some_avg60 if pressure_cpu else None,
            "temperature_c": (snapshot.temperature_c
                              if snapshot.source("temperature").status == OK else None),
            "temperature_sensor": ((snapshot.temperature_sensor or None)
                                   if snapshot.source("temperature").status == OK else None),
            **thermal_limits,
            "battery_percent": battery.percent if battery else None,
            "battery_status": battery.status if battery else None,
            "battery_voltage_uv": battery.voltage_uv if battery else None,
            "battery_voltage_min_design_uv": battery.voltage_min_design_uv if battery else None,
            "battery_current_ua": battery.current_ua if battery else None,
            "battery_power_uw": battery.power_uw if battery else None,
            "external_power_online": (snapshot.external_power_online
                                      if snapshot.source("external_power").status == OK else None),
            **pd_fields(snapshot), **apu.fields(snapshot),
            **({"recovery_guard": snapshot.recovery_guard} if snapshot.recovery_guard else {}),
            **({"desktop": snapshot.desktop} if snapshot.desktop is not None else {})}


def _sample(snapshot: Snapshot) -> dict:
    top = None
    agents = consumers = None
    if snapshot.source("processes").status == OK:
        candidates = [p for p in snapshot.procs if p.cpu_frac is not None]
        if candidates:
            process = max(candidates, key=lambda p: p.cpu_frac)
            top = {"pid": process.pid, "starttime": process.starttime,
                   "name": process.comm[:80], "cpu_core_percent": round(process.cpu_frac, 1)}
        # Per-agent instances and footprint: correlates agent growth with host degradation.
        from ..core.agents import footprint
        identities = set()
        agents = footprint(snapshot.procs, identities=identities)
        owners = {(pid, start): name for name, pid, start in identities}
        leaders = {p.pid: p.starttime for p in snapshot.procs if p.pid == p.session}
        import heapq
        consumers = [
            {"pid": p.pid, "start": p.starttime, "name": p.comm[:32],
             "sid": p.session, "leader_start": leaders.get(p.session), "group": p.pgrp,
             "agent": owners.get((p.pid, p.starttime)), "cpu": round(p.cpu_frac, 1)}
            for p in heapq.nlargest(3, candidates, key=lambda proc: proc.cpu_frac)
            if p.cpu_frac > 0]
    monitor = next((p for p in snapshot.procs if p.pid == os.getpid()), None)
    return {**signal_sample(snapshot),
            "top_cpu": top,
            **({"consumers": consumers} if consumers else {}),
            **({"swap_activity": snapshot.swap_activity} if snapshot.swap_activity else {}),
            # None: process list not observed; {}: observed, no agent running.
            "monitor": {"rss_kb": snapshot.self_rss_kb if snapshot.source("self_rss").status == OK else None,
                        "cpu_pct": monitor.cpu_frac if monitor else None,
                        "io_write_bps": monitor.io_write_bps if monitor else None},
            "agents": agents}


class _DeckWindow:
    """One skipped projection. Extra signal-only frames use the existing pulses."""
    def __init__(self):
        self.last = self.before = None
        self.after = False
        self.active = set()
        self.notified = {}
        self.remaining = 0
        self.compact = False
        self.burst_at = -float("inf")

    def observe(self, snapshot, events, heat_edge):
        fields = pd_fields(snapshot)
        self.compact = False
        # A temperature-only sample has its own cadence and must not consume the
        # next regular checkpoint. Allow clock correlation even with no PD data.
        if (not snapshot.jupiter or not math.isfinite(snapshot.mono) or snapshot.mono <= 0
                or not fields and not valid_clocks(snapshot.cpu_frequency_khz, 8)):
            self.last = self.before = None
            self.after = False
            self.remaining = 0
            self.active.clear()
            return False, None
        now = snapshot.mono
        if not consecutive(self.last, now, snapshot.ts):
            self.before = None
            self.after = False
            self.remaining = 0
            self.active.clear()
        self.last = now, snapshot.ts
        clocks = snapshot.cpu_frequency_khz
        active = set()
        if valid_clocks(clocks, 8) and jupiter_khz(clocks) <= FLOOR_KHZ:
            active.add("floor")
        if snapshot.fan_status == "fault":
            active.add("fault")
        if snapshot.fan_status == "measured" and snapshot.fan_flagged:
            active.add("fan_flag")
        if apu.reasons(snapshot.apu):
            active.add("apu")
        if fields.get("zero_hot"):
            active.add("zero_hot")
        # Debounce extra writes during oscillations. Confirmed changes to the
        # contract or power source retain their own immediate records.
        edge = bool(events or heat_edge or "previous" in fields.get("usb_pd", {}))
        for kind in active - self.active:
            if now - self.notified.get(kind, -float("inf")) >= 60:
                edge = True
                self.notified[kind] = now
        # Two extra lightweight frames after the usual edge and its neighbour.
        # A continuously asserted or oscillating flag cannot sustain this rate.
        together = "floor" in active and bool(active & {"fan_flag", "fault", "apu", "zero_hot"})
        if together and active - self.active and now - self.burst_at >= 120:
            edge = True
            self.burst_at, self.remaining = now, 3
        elif self.remaining and now - self.burst_at <= 20:
            self.remaining -= 1
            self.compact = not edge and not self.after
        else:
            self.remaining = 0
        self.active = active
        force, before = edge or self.after or self.compact, self.before if edge else None
        self.after, self.before = edge, None
        return force, before

    def skip(self, snapshot):
        if self.last is None:
            return
        self.before = (snapshot.mono, self.projection(snapshot))

    @staticmethod
    def projection(snapshot):
        row = signal_sample(snapshot)
        row["source_issues"].setdefault("processes", MISSING)
        return dict(row, agents=None, monitor=None, top_cpu=None)


class HostTimelineRecorder:
    """Sync each sample, including bounded early evidence of host incidents."""

    def __init__(self, directory: Path | None = None, *, interval_s: float = 15.0):
        self.directory = Path(directory) if directory else paths.host_timeline_dir()
        self.interval_s = interval_s
        self._boot_id = None
        self._last_mono = -float("inf")
        self._last_fallback = -float("inf")
        self._fallback_directory = None
        self._written = 0
        self._last_load_evidence = -float("inf")
        self._last_heat_evidence = -float("inf")
        self._hot = False
        self._last_external_power = None
        self._voltage_critical = False
        self.last_error = ""
        self._deck = _DeckWindow()
        self._thermal = ThermalWindow(self.directory.parent / "thermal-window.json")
        from .timeline_window import PageWriter
        self._pages = PageWriter(self.directory)

    def record(self, snapshot: Snapshot) -> None:
        try:
            self._record(snapshot)
        except (ValueError, OSError, OverflowError) as exc:
            self.last_error = str(exc)
            self._deck = _DeckWindow()

    def _record(self, snapshot):
        if not _BOOT_ID.fullmatch(snapshot.boot_id or ""):
            self.last_error = "boot ID ausente ou inválido"
            self._deck = _DeckWindow()
            return
        if snapshot.boot_id != self._boot_id:
            self._boot_id = snapshot.boot_id
            self._last_mono = -float("inf")
            self._last_fallback = -float("inf")
            self._written = 0
            self._last_load_evidence = -float("inf")
            self._last_heat_evidence = -float("inf")
            self._hot = False
            self._last_external_power = None
            self._voltage_critical = False
            self._deck = _DeckWindow()
        self._thermal.record(snapshot)
        battery = snapshot.battery if snapshot.source("battery").status == OK else None
        level = voltage_level(battery)
        online = (snapshot.external_power_online
                  if snapshot.source("external_power").status == OK else None)
        events = []
        critical = self._voltage_critical
        if level == "critical":
            if not critical:
                events.append("battery-voltage-critical")
            critical = True
        elif (level in ("acceptable", "stable")
              or (online is True and battery and battery.status in ("Charging", "Full"))):
            critical = False
        if online is not None and self._last_external_power is not None and online != self._last_external_power:
            events.append("external-power-connected" if online else "external-power-disconnected")
        load_evidence = (snapshot.cpu_frequency_state == "low"
                         or (snapshot.cpu_busy_frac or 0) >= .85
                         and (snapshot.process_scan_ms or 0) >= 1000)
        urgent = load_evidence and snapshot.mono - self._last_load_evidence >= 60
        # A short peak can otherwise disappear when the four-minute thermal
        # window rotates. Reuse this sample and both existing storage budgets.
        heat_edge = False
        if snapshot.temperature_sensor and snapshot.source("temperature").status == OK:
            hot = at_thermal_margin(snapshot.temperature_c, snapshot.thermal_passive_c,
                                    snapshot.thermal_critical_c, jupiter=snapshot.jupiter)
            if hot is not None:
                heat_edge = hot and not self._hot and snapshot.mono - self._last_heat_evidence >= 60
                self._hot = hot
                if heat_edge:
                    self._last_heat_evidence = snapshot.mono
        force, before = self._deck.observe(snapshot, events, heat_edge)
        if not (events or urgent or heat_edge or force):
            if snapshot.mono - self._last_mono < self.interval_s:
                self._deck.skip(snapshot)
                self._remember_power(online, critical)
                return
            if snapshot.mono - self._last_fallback < self.interval_s:
                # A manual archive can restore capacity between pulses.
                try:
                    if self.directory.lstat().st_mtime_ns == self._fallback_directory:
                        self._deck.skip(snapshot)
                        self._remember_power(online, critical)
                        return
                except OSError:
                    pass
        load_event = ("sustained_frequency_drop" if snapshot.cpu_frequency_state == "low"
                      else "expensive_inventory_under_load")
        if urgent:
            self._last_load_evidence = snapshot.mono
        prior_error = ""
        if before is not None and not self._persist(*before):
            prior_error = "Amostra anterior indisponível · " + self.last_error
        item = (self._deck.projection(snapshot) if self._deck.compact and not urgent
                else _sample(snapshot))
        if events:
            item["power_events"] = events
        if urgent:
            item["load_event"] = load_event
        if self._persist(snapshot.mono, item):
            self._remember_power(online, critical)
        if prior_error:
            self.last_error = " · ".join(filter(None, (prior_error, self.last_error)))

    def _persist(self, mono, item):
        try:
            if self.directory.is_symlink():
                raise ValueError("diretório de histórico é link simbólico")
            self.directory.mkdir(parents=True, mode=0o700, exist_ok=True)
            _private_directory(self.directory)
            entries = _entries(self.directory, _MAX_FILES)
            path = self.directory / f"{item['boot_id']}.jsonl"
            if len(entries) == _MAX_FILES and path not in entries:
                raise _TimelineFull("limite de 64 boots atingido; use disk timeline-archive")
            size = 0
            for entry in entries:
                if entry.is_symlink() or not entry.is_file():
                    raise ValueError("entrada de histórico inesperada")
                size += entry.stat().st_size
            raw = (json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
            if size + len(raw) > _TOTAL_LIMIT:
                raise _TimelineFull("limite de 32 MiB de histórico alcançado")
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
            fd = os.open(path, flags, 0o600)
            try:
                info = os.fstat(fd)
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                        or stat.S_IMODE(info.st_mode) != 0o600):
                    raise ValueError("arquivo de histórico não é privado")
                if info.st_size + len(raw) > _PER_BOOT_LIMIT:
                    raise _TimelineFull("arquivo de histórico cheio")
                with os.fdopen(fd, "ab", closefd=False) as stream:
                    stream.write(raw)
                    stream.flush()
                # Low-pressure samples also precede abrupt resets. Do not report
                # them as recorded while up to a minute still lives in page cache.
                os.fsync(fd)
                if self._written == 0:
                    fsync_dir(self.directory)
            finally:
                os.close(fd)
        except _TimelineFull as exc:
            self.last_error = str(exc)
            try:
                batch = _save_tail(self.directory, item)
                self._fallback_directory = self.directory.lstat().st_mtime_ns
                self._last_fallback = mono
                self.last_error += " · últimas amostras preservadas em janela limitada"
                self._pages.record(batch)
                if self._pages.error:
                    self.last_error += " · " + self._pages.error
                elif self._pages.last and self._pages.last[0] == item["boot_id"]:
                    self.last_error += " · janela rotativa ativa"
                return True
            except (OSError, ValueError) as error:
                self.last_error += f" · janela indisponível: {error}"
            return False
        except (OSError, ValueError) as exc:
            self.last_error = str(exc)
            return False
        self._last_mono = mono
        self._written += 1
        self.last_error = ""
        return True

    def _remember_power(self, online: bool | None, critical: bool) -> None:
        if online is not None:
            self._last_external_power = online
        self._voltage_critical = critical


def record_snapshot(recorder: HostTimelineRecorder, snapshot: Snapshot) -> Snapshot:
    """Expose recorder failure to the normal resource UI without hiding metrics."""
    if snapshot.jupiter:
        from .jupiter_recovery import from_snapshot
        snapshot = replace(snapshot, recovery_guard=from_snapshot(snapshot, recorder.directory.parent))
    recorder.record(snapshot)
    quality = SourceQuality("host_timeline", ERROR if recorder.last_error else OK,
                            recorder.last_error, snapshot.mono)
    return replace(snapshot, sources=snapshot.sources + (quality,))


def _valid_sample(row: object) -> bool:
    if not isinstance(row, dict):
        return False
    boot_id, at = row.get("boot_id"), row.get("at")
    if not isinstance(boot_id, str) or not _BOOT_ID.fullmatch(boot_id):
        return False
    if not isinstance(at, str):
        return False
    try:
        stamp = datetime.fromisoformat(at)
    except ValueError:
        return False
    if stamp.tzinfo is None:
        return False
    schema = row.get("schema", 1)
    if type(schema) is not int:
        return False
    if schema == 1:
        return "apu" not in row and "usb_pd" not in row and "zero_hot" not in row  # legacy records lack source quality
    if schema != 2:
        return False
    statuses = row.get("source_issues")
    if (not isinstance(statuses, dict) or not set(statuses) <= set(_SOURCES)
            or any(value not in (PARTIAL, MISSING, ERROR)
                   for value in statuses.values())):
        return False
    if "fan_flag" in row and (row["fan_flag"] is not True or row.get("jupiter") is not True
                              or row.get("fan_status") != "measured" or type(row.get("fan_rpm")) is not int):
        return False
    if "zero_hot" in row:
        if ("usb_pd" not in row or row["zero_hot"] is not True or "temperature" in statuses
                or not hot_zero(row.get("fan_status"), row.get("fan_rpm"), row.get("fan_sensor"),
                                row.get("temperature_sensor"), row.get("temperature_c"),
                                row.get("thermal_passive_c"), row.get("thermal_critical_c"))):
            return False
    if "apu" in row and (row.get("jupiter") is not True or not row.get("mono_ns")
                         or not apu.valid(row["apu"])):
        return False
    if "usb_pd" in row:
        online = row.get("external_power_online") if "external_power" not in statuses else None
        if (row.get("jupiter") is not True or not valid_pd(row["usb_pd"], online)
                or not row.get("mono_ns")):
            return False
    mono_ns = row.get("mono_ns")
    if mono_ns is not None and (type(mono_ns) is not int or mono_ns <= 0):
        return False
    for name in ("battery_voltage_uv", "battery_voltage_min_design_uv",
                 "battery_current_ua", "battery_power_uw"):
        value = row.get(name)
        if value is not None and (type(value) is not int or value < 0):
            return False
    if statuses.get("battery", OK) != OK and any(row.get(name) is not None for name in
            ("battery_percent", "battery_status", "battery_voltage_uv",
             "battery_voltage_min_design_uv", "battery_current_ua", "battery_power_uw")):
        return False
    for name in ("thermal_passive_c", "thermal_critical_c"):
        if name in row and (statuses.get("temperature", OK) != OK or not row.get("temperature_sensor")
                            or type(row[name]) not in (int, float)
                            or type(row[name]) is float and not math.isfinite(row[name])):
            return False
    events = row.get("power_events", [])
    if (not isinstance(events, list)
            or any(not isinstance(event, str) or event not in POWER_EVENT_LABELS for event in events)
            or len(set(events)) != len(events)):
        return False
    for event, online in (("external-power-connected", True), ("external-power-disconnected", False)):
        if event in events and (statuses.get("external_power", OK) != OK
                                or row.get("external_power_online") is not online):
            return False
    if "battery-voltage-critical" in events and (
            statuses.get("battery", OK) != OK or row.get("battery_status") != "Discharging"
            or not row.get("battery_voltage_uv") or not row.get("battery_voltage_min_design_uv")):
        return False
    return True


def read_timeline(directory: Path | None = None, *, limit: int = 80,
                  boot_id: str | None = None,
                  active_boot_id: str | None = None,
                  tail_bytes: int | None = None, include_rolling: bool = False) -> dict:
    """Read private samples; the slow observer can bound reads to a file tail."""
    folder = Path(directory) if directory else paths.host_timeline_dir()
    try:
        if boot_id is not None and not _BOOT_ID.fullmatch(boot_id):
            raise ValueError("boot ID inválido")
        if active_boot_id is not None and not _BOOT_ID.fullmatch(active_boot_id):
            raise ValueError("boot ID atual inválido")
        if tail_bytes is not None and not 1024 <= tail_bytes <= _PER_BOOT_LIMIT:
            raise ValueError("janela de leitura inválida")
        if folder.is_symlink() or not folder.is_dir():
            return {"quality": "missing", "reason": "histórico ausente", "samples": [],
                    "capacity": None}
        _private_directory(folder)
        # The old recorder could leave exactly one extra file. Reading a
        # validated boot remains available for review; writing keeps its cap.
        entries = _entries(folder, _MAX_FILES + 1)
        if any(p.is_symlink() or not p.is_file() for p in entries):
            raise ValueError("inventário de histórico inválido")
        sizes = {p.name: p.stat().st_size for p in entries}
        total_bytes = sum(sizes.values())
        active_bytes = (sizes.get(f"{active_boot_id}.jsonl")
                        if active_boot_id is not None else None)
        capacity = {"total_bytes": total_bytes, "total_limit_bytes": _TOTAL_LIMIT,
                    "active_boot_bytes": active_bytes,
                    "per_boot_limit_bytes": _PER_BOOT_LIMIT,
                    "boot_files": len(entries), "boot_files_limit": _MAX_FILES,
                    "at_limit": (total_bytes >= _TOTAL_LIMIT or
                                 (len(entries) >= _MAX_FILES and active_bytes is None) or
                                 len(entries) > _MAX_FILES or
                                 active_bytes is not None and active_bytes >= _PER_BOOT_LIMIT),
                    "near_limit": (total_bytes * 100 >= _TOTAL_LIMIT * _CAPACITY_WARNING_PERCENT or
                                   len(entries) * 100 >= _MAX_FILES * _CAPACITY_WARNING_PERCENT or
                                   active_bytes is not None and active_bytes * 100 >=
                                   _PER_BOOT_LIMIT * _CAPACITY_WARNING_PERCENT)}
        files = [p for p in entries if p.name.endswith(".jsonl")]
        if boot_id is not None:
            files = [p for p in files if p.name == f"{boot_id}.jsonl"]
            if not files:
                archive = archive_directory(folder)
                archived = archive / f"{boot_id}.jsonl"
                if archive.exists() or archive.is_symlink():
                    _private_directory(archive)
                    if archived.exists() or archived.is_symlink():
                        files = [archived]
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        expanded = include_rolling and tail_bytes is None
        recent = deque(maxlen=max(1, min(limit, 576 if expanded else 200)))
        malformed = 0
        limited = False
        no_complete_line = False
        try:
            extra = _tail_bytes(folder, tail_bytes or 65536)
            if tail_bytes is not None and extra:
                tail_bytes -= len(extra)
            batches = _decode_tail(extra)
        except (OSError, ValueError):
            malformed += 1
            batches = []
        for path in reversed(files[:2] if boot_id is None else files):
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if (not stat.S_ISREG(info.st_mode) or info.st_size > _PER_BOOT_LIMIT
                        or info.st_uid != os.getuid()
                        or stat.S_IMODE(info.st_mode) != 0o600):
                    raise ValueError("arquivo de histórico fora do limite ou não privado")
                if tail_bytes is None:
                    raw = stream.read(_PER_BOOT_LIMIT + 1)
                else:
                    offset = max(0, info.st_size - tail_bytes)
                    stream.seek(offset)
                    raw = stream.read(tail_bytes)
            if tail_bytes is not None and offset:
                limited = True
                first_end = raw.find(b"\n")
                raw = raw[first_end + 1:] if first_end >= 0 else b""
                if not raw:
                    no_complete_line = True
            for line in raw.splitlines():
                try:
                    row = json.loads(line)
                except (ValueError, UnicodeError):
                    malformed += 1
                    continue
                if not _valid_sample(row) or row["boot_id"] != path.stem:
                    malformed += 1
                    continue
                recent.append(row)
        # Monotonic ordering applies within a boot only. A resumed full archive
        # can contain newer rows than the temporary diagnostic window.
        tail_boot = boot_id or active_boot_id or (recent[-1]["boot_id"] if recent else None)
        fallback = []
        if batches:
            tail_boot = tail_boot or batches[-1][0]["boot_id"]
            fallback = next((b for b in batches if b[0]["boot_id"] == tail_boot), [])
        if fallback:
            latest = max((row.get("mono_ns") or 0 for row in recent
                          if row["boot_id"] == tail_boot), default=0)
            fallback = [row for row in fallback if row["mono_ns"] > latest]
            recent.extend(fallback)
        # A positive byte balance may already have rejected a complete row.
        # Only charge a per-boot limit to the boot being recorded.
        remaining = _TOTAL_LIMIT - total_bytes
        if active_bytes is not None:
            remaining = min(remaining, _PER_BOOT_LIMIT - active_bytes)
        capacity["remaining_bytes"] = max(0, remaining)
        if fallback:
            needed = len((json.dumps(fallback[-1], ensure_ascii=False,
                                     separators=(",", ":")) + "\n").encode())
            capacity["last_row_bytes"] = needed
            if needed > _TOTAL_LIMIT - total_bytes or (
                    active_bytes is not None and tail_boot == active_boot_id
                    and needed > _PER_BOOT_LIMIT - active_bytes):
                capacity.update(at_limit=True, near_limit=True)
        samples = list(recent)
        quality = ("partial" if malformed or len(entries) > _MAX_FILES and samples else "ok" if samples else "unknown"
                   if no_complete_line else "missing")
        reason = (f"{malformed} amostra(s) ilegível(is) preservada(s) na janela" if malformed
                  else "" if samples else "janela sem linha completa"
                  if no_complete_line else "sem amostras locais para o boot"
                  if boot_id is not None else "histórico vazio")
        if len(entries) > _MAX_FILES:
            reason = (reason + " · " if reason else "") + "limite de boots excedido; gravação bloqueada"
        if fallback:
            quality = "partial"
            limited = True
            reason = (reason + " · " if reason else "") + "janela limitada por saturação do histórico"
        saved = None
        if boot_id and boot_id != active_boot_id:
            from .host_incidents import load
            try:
                saved = load(folder, boot_id)
            except (KeyError, RecursionError) as exc:
                raise ValueError("incidente inválido") from exc
            if saved:
                # A saturated JSONL can predate its saved tail. Once two more
                # boots roll over, a nonempty file must not hide the last rows.
                latest = max((row.get("mono_ns") or 0 for row in samples), default=0)
                extra_rows = [row for row in saved["samples"] if row["mono_ns"] > latest]
                if extra_rows:
                    samples = (samples + extra_rows)[-recent.maxlen:]
                    quality, limited = "partial", True
                    reason = (" · ".join(filter(None, [reason if malformed else "",
                                                       "janela preservada do incidente"])))
        report = {"quality": quality, "reason": reason, "samples": samples,
                  **({"incident": {k: v for k, v in saved.items() if k != "samples"}} if saved else {}),
                  "capacity": capacity, "window_limited": limited}
        if expanded:
            from .timeline_window import extend
            extend(folder, report, tail_boot, recent.maxlen, batches)
            if boot_id and boot_id != active_boot_id:
                from .host_incidents import extend_context
                extend_context(folder, boot_id, report, recent.maxlen)
        return report
    except (OSError, ValueError, UnicodeError, TypeError) as exc:
        return {"quality": "unknown", "reason": str(exc), "samples": [],
                "capacity": None}


def _last_discharge_change(rows: list[dict]) -> dict | None:
    """Compare the final adjacent readings only, within two normal write intervals."""
    if len(rows) < 2:
        return None
    before, after = rows[-2:]
    for row in (before, after):
        if (row.get("schema") != 2 or row.get("battery_status") != "Discharging"
                or row.get("external_power_online") is not False
                or "external_power" in row["source_issues"] or "battery" in row["source_issues"]
                or not row.get("battery_voltage_uv") or not row.get("mono_ns")):
            return None
    if "external-power-disconnected" in after.get("power_events", []):
        return None
    seconds = (after["mono_ns"] - before["mono_ns"]) / 1_000_000_000
    wall_seconds = (datetime.fromisoformat(after["at"]).timestamp()
                    - datetime.fromisoformat(before["at"]).timestamp())
    # CLOCK_MONOTONIC excludes suspend. Reject a discontinuity on either clock.
    if not 0 < seconds <= 30 or not 0 < wall_seconds <= 30 or abs(wall_seconds - seconds) > 1:
        return None
    return {"from_uv": before["battery_voltage_uv"], "to_uv": after["battery_voltage_uv"],
            "interval_s": round(seconds, 3), "from_at": before["at"], "to_at": after["at"]}


def summarize_boot_timeline(directory: Path, boot_id: str) -> dict:
    """A 64 KiB tail only: evidence near a boot end, never a full-boot claim."""
    report = read_timeline(directory, boot_id=boot_id, limit=80, tail_bytes=65536)
    rows = report["samples"]
    last = rows[-1] if rows else None
    legacy = any(row.get("schema", 1) == 1 for row in rows)
    quality = ("partial" if legacy and report["quality"] == "ok"
               else report["quality"])
    reason = (report["reason"] + "; " if report["reason"] else "")
    if legacy:
        reason += "schema antigo sem qualidade das fontes ou relógio monotônico"
    else:
        reason = report["reason"]
    gaps = []
    for previous, current in zip(rows, rows[1:]):
        a, b = previous.get("mono_ns"), current.get("mono_ns")
        if type(a) is int and type(b) is int and b > a:
            gaps.append(round((b - a) / 1_000_000_000, 2))
    fields = ("at", "mono_ns", "collector_read_ms", "process_scan_ms", "cpu_busy_frac",
              "cpu_frequency_khz", "cpu_frequency_state", "source_issues",
              "fan_status", "fan_rpm", "fan_sensor", "fan_flag", "recovery_guard", "usb_pd", "zero_hot", "apu",
              "mem_available_kb", "swap_used_kb", "psi_mem_avg10", "psi_mem_avg60",
              "psi_io_avg10", "psi_io_avg60", "psi_cpu_avg10", "psi_cpu_avg60",
              "temperature_c", "temperature_sensor", "thermal_passive_c", "thermal_critical_c",
              "battery_percent", "battery_status", "battery_voltage_uv",
              "battery_voltage_min_design_uv", "battery_current_ua", "battery_power_uw",
              "external_power_online", "power_events", "load_event", "top_cpu", "agents", "monitor", "desktop",
              "consumers", "swap_activity")
    power_event = next((row for row in reversed(rows)
                        if row.get("schema") == 2 and (row.get("power_events")
                            or "previous" in row.get("usb_pd", {}))), None)
    return {"quality": quality, "reason": reason,
            "last": {key: last.get(key) for key in fields} if last else None,
            "last_power_event": ({key: power_event.get(key) for key in fields}
                                 if power_event else None),
            "last_discharge_change": _last_discharge_change(rows) if quality == "ok" else None,
            "recent_samples": len(rows), "recent_max_interval_s": max(gaps, default=None),
            "last_interval_s": gaps[-1] if gaps else None,
            "window_limited": report.get("window_limited", False),
            "scope": "últimas 80 amostras válidas em até 64 KiB; não cobre o boot inteiro"}
