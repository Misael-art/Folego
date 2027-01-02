"""Small, independent projections of an existing snapshot. No sensor or audio I/O."""
from dataclasses import dataclass
import time

from .battery_alerts import voltage_level
from .cpu_frequency import FLOOR_KHZ, MAX_GAP_S, jupiter_khz, valid_clocks
from .host_guard import at_thermal_margin, thermal_guard
from .policy import HealthThresholds, battery_band
from .snapshot import OK, Snapshot


LABELS = {"acpi": "Temperatura ACPI", "cpu": "Frequência da CPU",
          "memory": "Memória em uso", "battery": "Bateria"}
CAPTIONS = {"acpi": "°C", "cpu": "GHz", "memory": "RAM", "battery": "BAT"}
LEVELS = {"green": "Normal", "yellow": "Atenção", "red": "Crítico", "unknown": "Sem avaliação"}


@dataclass(frozen=True, slots=True)
class Reading:
    caption: str
    number: str
    level: str
    tooltip: str

    @property
    def critical(self):
        return self.level == "red"


def unavailable(key, reason="Leitura indisponível"):
    return Reading(CAPTIONS[key], "—", "unknown", f"{LABELS[key]} · {reason}")


def _acpi(snapshot, _thresholds):
    value = snapshot.temperature_c
    if (snapshot.temperature_sensor != "acpitz" or type(value) not in (int, float)
            or not -20 <= value <= 150 or snapshot.source("temperature").status != OK):
        return unavailable("acpi", "Sem leitura ACPI confirmada")
    passive, critical = snapshot.thermal_passive_c, snapshot.thermal_critical_c
    hot = at_thermal_margin(value, passive, critical, jupiter=snapshot.jupiter)
    guard = thermal_guard(value, passive, jupiter=snapshot.jupiter)
    if hot is True:
        level, detail = "red", "Margem térmica insuficiente"
    elif hot is None:
        level, detail = "unknown", "Limite térmico desconhecido"
    elif guard and guard["band"] in ("watch", "hold"):
        level, detail = "yellow", guard["message"]
    else:
        level, detail = "green", "Dentro da margem térmica"
    return Reading("°C", f"{value:.0f}", level, f"Temperatura ACPI · {value:g} °C\n{detail}")


_CLOCK_STATES = {
    "floor": ("yellow", "Faixa de 400 MHz sem queda sustentada confirmada"),
    "observing": ("yellow", "Possível queda em observação"),
    "recovering": ("yellow", "Frequência em recuperação"),
    "low": ("red", "Queda sustentada de frequência"),
    "idle": ("green", "Carga leve"),
    "normal": ("green", "Frequência normal"),
    "learning": ("unknown", "Aprendendo a referência"),
}


def _cpu(snapshot, _thresholds):
    clocks = snapshot.cpu_frequency_khz
    if (not valid_clocks(clocks, snapshot.cpu_count)
            or (snapshot.jupiter and len(clocks) != 8)):
        return unavailable("cpu")
    khz = jupiter_khz(clocks) if snapshot.jupiter else max(clocks)
    state = snapshot.cpu_frequency_state
    if snapshot.jupiter and khz <= FLOOR_KHZ and state not in ("low", "observing"):
        state = "floor"
    level, detail = _CLOCK_STATES.get(state, ("unknown", "Sem referência de carga"))
    label = "Segunda maior leitura" if snapshot.jupiter else "Maior leitura"
    if khz >= 1_000_000:
        caption, number = "GHz", f"{khz / 1_000_000:.1f}".replace(".", ",")
    else:
        caption, number = "MHz", f"{khz / 1_000:.0f}"
    return Reading(caption, number, level, f"CPU · {khz / 1000:.0f} MHz · {detail}\n"
                   f"{label} de {len(clocks)} CPUs lógicas")


def _memory(snapshot, thresholds):
    mem = snapshot.measured_memory
    if mem is None:
        return unavailable("memory")
    free = mem.mem_available_kb / mem.mem_total_kb
    used = f"{(1 - free) * 100:.0f}"
    gib = f"{mem.mem_available_kb / 1048576:.1f}".replace(".", ",")
    return Reading("RAM", used, thresholds.memory_band(free),
                   f"Memória em uso · {used}%\n{gib} GiB disponíveis")


_BATTERY = {"Charging": "Carregando", "Full": "Completa", "Not charging": "Sem recarga",
            "Discharging": "Descarregando"}


def _battery(snapshot, _thresholds):
    pack = snapshot.battery
    if (snapshot.source("battery").status != OK or pack is None or type(pack.percent) is not int
            or not 0 <= pack.percent <= 100 or pack.status not in _BATTERY):
        return unavailable("battery")
    level = battery_band(pack.percent)
    detail = _BATTERY[pack.status]
    voltage = voltage_level(pack)
    if voltage == "critical":
        level, detail = "red", "Tensão crítica durante a descarga"
    elif level == "red" and pack.status != "Discharging":
        level = "yellow"
    elif level != "red" and voltage == "attention":
        level, detail = "yellow", "Tensão reduzida durante a descarga"
    if level == "orange":
        level = "yellow"
    return Reading("BAT", str(pack.percent), level, f"Bateria · {pack.percent}%\n{detail}")


_READERS = {"acpi": _acpi, "cpu": _cpu, "memory": _memory, "battery": _battery}


def measure(snapshot: Snapshot | None, keys, thresholds: HealthThresholds, *, now=None,
            reason="Aguardando leitura"):
    if snapshot is None:
        return {key: unavailable(key, reason) for key in keys}
    now = time.monotonic() if now is None else now
    if not (0 < snapshot.mono <= now and now - snapshot.mono <= thresholds.stale_after_s):
        return {key: unavailable(key, "Leitura desatualizada") for key in keys}
    return {key: _READERS[key](snapshot, thresholds) for key in keys}


class AlarmGate:
    """One cue per episode, two real frames to enter or clear, one global budget."""

    def __init__(self):
        self.boot = None
        self.last = 0
        self.last_cue = -float("inf")
        self.latched = set()
        self.hot = set()
        self.cool = set()

    def interrupt(self, armed=None):
        # A gap never proves that the host has recovered.
        self.hot.clear()
        self.cool.clear()
        if armed is not None:
            self.latched.intersection_update(armed)

    def observe(self, snapshot, readings, armed) -> set[str]:
        self.latched.intersection_update(armed)
        if (not snapshot or not snapshot.boot_id or not armed
                or not any(readings[k].level != "unknown" for k in armed)):
            self.interrupt()
            return set()
        if snapshot.boot_id != self.boot:
            self.interrupt()
            self.latched.clear()
            self.last, self.last_cue = 0, -float("inf")
            self.boot = snapshot.boot_id
        if not 0 < snapshot.mono or snapshot.mono <= self.last:
            return set()
        if snapshot.mono - self.last > MAX_GAP_S:
            self.interrupt()
        self.last = snapshot.mono
        hot = {k for k in armed if readings[k].critical}
        cool = {k for k in armed if readings[k].level in ("green", "yellow")}
        self.latched.difference_update(cool & self.cool)
        due = (hot & self.hot) - self.latched
        self.hot, self.cool = hot, cool
        if not due or self.last - self.last_cue < 60:
            return set()
        return due

    def acknowledged(self, due):
        """Consume even an uncertain dispatch. Busy before dispatch can be reassessed."""
        self.latched.update(due)
        self.last_cue = self.last
