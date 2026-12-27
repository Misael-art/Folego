"""Pure function: Snapshot -> window-title text + colored traffic signal.

No Qt here so it is unit-testable and reusable by the tray tooltip. The verdict
itself lives in ``core.health``; this module only renders it and keeps the
legacy stateless entry point for callers that do not own an engine.
"""
from dataclasses import dataclass, replace
import math

from ..core import health
from ..core.battery_alerts import voltage_level, voltage_text
from ..core.snapshot import BatteryInfo, MemInfo, Snapshot
from ..core.tmpfs import TmpfsVolume

EMOJI = {"green": "🟢", "yellow": "🟡", "red": "🔴", "unknown": "⚪"}
VERDICT = {health.GREEN: ("Saudável", 'ok'), health.YELLOW: ("Atenção", 'warning'),
           health.RED: ("Crítico", 'danger'), health.UNKNOWN: ("Desconhecido", 'muted')}
KB = 1024
MB = 1024 * KB
GB = 1024 * MB

Thresholds = health.HealthThresholds


@dataclass(frozen=True)
class TitleSignal:
    level: str
    emoji: str
    text: str
    report: health.HealthReport | None = None
    unavailable_label: str = ""
    notices: tuple[str, ...] = ()
    summary: str = ""

    @property
    def readable(self) -> bool:
        return not (self.unavailable_label or (self.report and self.report.stale))

    @property
    def panel_title(self) -> str:
        if not self.readable or not self.summary:
            return self.text
        return f"Fôlego {self.emoji} · {self.summary}"


def unavailable(label: str, detail: str) -> TitleSignal:
    return TitleSignal(health.UNKNOWN, EMOJI[health.UNKNOWN], f"Fôlego ⚪ · {detail}",
                       unavailable_label=label)


@dataclass(frozen=True)
class Readings:
    """Only confirmed figures for the small surfaces of a live sample."""

    memory: MemInfo | None = None
    cpu: float | None = None
    temperature: float | None = None
    battery: BatteryInfo | None = None

    @property
    def memory_used(self):
        if self.memory is not None:
            return 1 - self.memory.mem_available_kb / self.memory.mem_total_kb
        return None

    def summary(self, sensor: str) -> str:
        memory = self.memory_used
        parts = [f"RAM {memory:.0%}" if memory is not None else "RAM —",
                 f"CPU {self.cpu:.0%}" if self.cpu is not None else "CPU —"]
        if self.temperature is not None:
            label = "ACPI" if sensor == "acpitz" else "Temp."
            parts.append(f"{label} {self.temperature:.0f} °C")
        if self.battery is not None:
            parts.append(f"Bat {self.battery.percent}%")
        return " · ".join(parts)


def readings(snapshot: Snapshot) -> Readings:
    def confirmed(name):
        return not snapshot.sources or snapshot.source(name).status == "ok"

    cpu = snapshot.cpu_busy_frac
    if not confirmed("cpu") or cpu is None or not 0 <= cpu <= 1:
        cpu = None
    temperature = snapshot.temperature_c
    if not confirmed("temperature") or temperature is None or not math.isfinite(temperature):
        temperature = None
    battery = snapshot.battery if snapshot.source("battery").status == "ok" else None
    return Readings(snapshot.measured_memory, cpu, temperature, battery)


def headroom_pct(snapshot: Snapshot) -> int | None:
    """Only compare measured shares; never substitute swap for absent RAM."""
    memory = snapshot.measured_memory
    if memory is None or not snapshot.swap_known:
        return None
    if not snapshot.tmpfs_known:
        return None
    shares = [memory.mem_available_kb / memory.mem_total_kb]
    if snapshot.swap_total_kb:
        shares.append(1 - snapshot.swap_used_kb / snapshot.swap_total_kb)
    measured = [v for v in snapshot.tmpfs if v.quality == "ok" and v.total_bytes]
    if measured:
        shares.append(1 - max(v.used_frac for v in measured))
    return round(max(0.0, min(shares)) * 100) if shares else None


def _warnings(battery, pressure_status):
    """Overlay already observed risks without changing the engine or authorizing effects."""
    if battery and battery.status == "Discharging":
        voltage = voltage_level(battery)
        if voltage == "critical":
            yield (health.RED,
                   f"Voltagem crítica: {voltage_text(battery)} com {battery.percent}% indicados. "
                   "Conecte o carregador e reduza a carga.")
        elif battery.percent <= 10:
            yield health.RED, f"Bateria em {battery.percent}%, descarregando. Conecte o carregador."
        elif voltage == "attention":
            yield (health.YELLOW,
                   f"Voltagem em atenção: {voltage_text(battery)} "
                   f"com {battery.percent}% indicados. Conecte o carregador e reduza a carga.")
    names = {"cpu": "CPU", "memory": "memória", "io": "disco/I/O"}
    for item in pressure_status:
        name = names.get(item.get("kind"), "recurso")
        if item.get("state") == "high":
            yield health.YELLOW, (f"Espera sustentada de {name}: PSI 60 s em {item['value']}%. "
                                  "Revise as tarefas em Desempenho.")
        elif item.get("state") == "unknown":
            yield health.UNKNOWN, (f"PSI de {name} indisponível após alerta; "
                                   "o risco ainda não foi reavaliado.")


def worst_tmpfs(snapshot: Snapshot, thresholds: Thresholds) -> TmpfsVolume | None:
    """O volume em watch que merece aparecer no título, ou None enquanto todos folgam."""
    flagged = [v for v in snapshot.tmpfs if v.quality == "ok"
               and v.used_frac >= thresholds.tmpfs_yellow_frac]
    return max(flagged, key=lambda v: v.used_frac) if flagged else None


def compute(snapshot: Snapshot, thresholds: Thresholds = Thresholds(), *,
            engine: health.HealthEngine | None = None,
            now_mono: float | None = None, pressure_status=()) -> TitleSignal:
    if engine is None:
        # Chamada avulsa não tem histórico: um único juízo, sem histerese.
        engine = health.HealthEngine(
            thresholds=replace(thresholds, recovery_samples=1))
    report = engine.evaluate(snapshot, now_mono)
    level = report.level
    if report.stale:
        label = "Leitura antiga" if report.age_s is not None else "Coleta indisponível"
        return replace(unavailable(label, report.reasons[0].message), report=report)

    values = readings(snapshot)
    notices = []
    for severity, message in _warnings(values.battery, pressure_status):
        notices.append(message)
        if (severity == health.RED or level == health.GREEN
                or severity == health.YELLOW and level == health.UNKNOWN):
            level = severity
    summary = values.summary(snapshot.temperature_sensor)
    if values.memory is None or report.unknown:
        detail = ("meminfo indisponível" if values.memory is None
                  else "inventário de swap indisponível" if not snapshot.swap_known
                  else "inventário de temporários incompleto")
        if level == health.GREEN:
            level = health.UNKNOWN
        emoji = EMOJI[level]
        return TitleSignal(level, emoji, f"Fôlego {emoji} · {detail}", report,
                           notices=tuple(notices), summary=summary)

    total = values.memory.mem_total_kb
    avail = values.memory.mem_available_kb
    used = total - avail
    emoji = EMOJI[level]
    rss = snapshot.measured_self_rss_kb
    application = f"{rss // KB} MB" if rss is not None else "—"
    # values are in kB: kB->MB = /KB, kB->GB = /MB
    text = (f"Fôlego {emoji} · {fmt1(used / MB)}/{fmt1(total / MB)} GB "
            f"livre {fmt1(avail / MB)} · app {application}")
    worst = worst_tmpfs(snapshot, thresholds)
    runtime_alert = next((r for r in report.reasons if r.code == "runtime_critical"), None)
    if runtime_alert:
        text += " · " + runtime_alert.message
    elif "tmpfs_inodes_exhausted" in report.codes():
        text += " · inodes esgotados — aplicativos podem não abrir"
    if worst is not None:
        text += f" · {worst.path} {round(worst.used_frac * 100)}%"
    return TitleSignal(level, emoji, text, report, notices=tuple(notices), summary=summary)


def fmt1(value_gb: float) -> str:
    return f"{value_gb:.1f}".replace(".", ",")
