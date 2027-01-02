"""One bounded, read-only load per graph request, outside the GUI thread."""
from dataclasses import dataclass, replace
from datetime import datetime

from . import host_audit, host_timeline
from ..core.battery_alerts import voltage_level
from ..core.diagnostic_graph import Marker, Point, point
from ..core.sessions import read_boot_id
from ..core.snapshot import OK


@dataclass(frozen=True)
class History:
    boot: str
    points: tuple[Point, ...]
    incidents: tuple[Marker, ...]
    notes: tuple[str, ...]


def live_point(snapshot):
    row = host_timeline.signal_sample(snapshot)
    if snapshot.source("battery").status == OK and voltage_level(snapshot.battery) == "critical":
        row["power_events"] = ["battery-voltage-critical"]
    return point(row, snapshot.boot_id)


def audit_marker(event):
    """Summarise a known event without copying private journal text or commands."""
    source, data = event.get("source"), event.get("data")
    if event.get("kind") != "incident" or not isinstance(data, dict):
        return None
    if source == "metrics":
        title = "Lentidão percebida"
    elif source == "crash":
        title = "Falha de aplicativo"
    elif source == "journal":
        category = data.get("category")
        if isinstance(category, str) and category in host_audit.KERNEL_INCIDENTS:
            title = "Kernel · " + category
        elif data.get("PRIORITY") in ("0", "1", "2", "3"):
            title = "Erro do sistema"
        else:
            return None
    else:
        return None
    stamp = datetime.fromisoformat(event["at"])
    if stamp.tzinfo is None:
        raise ValueError("Registro sem fuso")
    return Marker(stamp.timestamp(), title)


def read_graph(boot=None, *, active=None, anchor=None):
    """Use the journal's selected boot even if the current boot has no samples."""
    active = active or read_boot_id()
    boot = boot or active
    if not isinstance(boot, str) or not host_timeline._BOOT_ID.fullmatch(boot):
        raise ValueError("Inicialização não identificada")
    samples, notes, incidents = {}, [], set()
    invalid = False

    def add(row):
        nonlocal invalid
        if not host_timeline._valid_sample(row) or (p := point(row, boot)) is None:
            invalid = True
            return
        if anchor is None or abs(p.at - anchor) <= 300:
            old = samples.setdefault(p.mono_ns, p)
            if (old is not p and old.at == p.at and old.mhz == p.mhz
                    and old.temperature == p.temperature and "kwin_status" in row):
                flags = tuple(f for f in old.flags if not f.startswith("KWin ·"))
                flags += tuple(f for f in p.flags if f.startswith("KWin ·"))
                samples[p.mono_ns] = replace(old, kwin_ms=p.kwin_ms, kwin_age=p.kwin_age,
                                             flags=flags,
                                             gui_ms=p.gui_ms if p.gui_ms is not None else old.gui_ms)

    timeline = host_timeline.read_timeline(boot_id=boot, active_boot_id=active or None,
                                           limit=576, include_rolling=True)
    if (timeline.get("quality") != "ok" or timeline.get("window_limited")
            or len(timeline.get("samples", ())) >= 576):
        notes.append("Linha do tempo parcial" if timeline.get("samples") else "Linha do tempo indisponível")
    for row in timeline.get("samples", ()):
        add(row)
    if timeline.get("incident") and samples and anchor is None:
        incidents.add(Marker(max(p.at for p in samples.values()), "Última amostra do incidente preservado"))

    # A persisted marker can be older than the rotating tail. The indexed
    # audit window supplies independent minute samples from the very same boot.
    interval = {} if anchor is None else {"since": anchor - 300, "until": anchor + 300.001}
    try:
        report = host_audit.history(boot=boot, diagnostics_only=True, limit=360, **interval)
        if report.get("quality") != "ok" or report.get("limited"):
            notes.append("Auditoria parcial" if report.get("events") else "Auditoria indisponível")
        for event in report.get("events", ()):
            if event.get("boot_id") != boot:
                invalid = True
            elif event.get("source") == "metrics" and event.get("kind") == "sample":
                # Audit emits null for unknown trips. The JSONL format omits them.
                row = event["data"]
                if isinstance(row, dict):
                    row = {k: v for k, v in row.items()
                           if v is not None or k not in ("thermal_passive_c", "thermal_critical_c")}
                add(row)
            elif marker := audit_marker(event):
                incidents.add(marker)
    except (KeyError, ValueError, TypeError, OSError, OverflowError, RecursionError):
        notes.append("Auditoria ilegível")
    ordered = tuple(sorted(samples.values(), key=lambda p: (p.at, p.mono_ns)))
    if invalid:
        notes.append("Leituras sem confirmação omitidas")
    if any(b.mono_ns <= a.mono_ns for a, b in zip(ordered, ordered[1:])):
        notes.append("Relógio inconsistente")
    return History(boot, ordered, tuple(sorted(incidents)), tuple(notes))
