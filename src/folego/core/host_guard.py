"""Small, read-only host signals and guidance. No Qt or host effects."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import math
import time

from . import apu
from .deck_sensors import pd_fields
from .snapshot import OK, Snapshot

WINDOW_S = 240.0
# Cooperative relief follows the recent peak, not one reading. On the Jupiter
# (ACPI passive 100 °C) the abrupt cuts of 26/11/2026 came at most 17 s after
# a 95–98 °C sample, with 85–92 °C spikes minutes earlier, while the next
# sample often read 60 °C. A request that is cleared by the next cool reading
# never reaches an agent in time.
RELIEF_HOLD_S = 180.0
RELIEF_MARGINS_C = (("critical", 5.0), ("danger", 10.0))
_PRESSURE_LIMITS = (("memory", "pressure_memory", 5.0),
                    ("io", "pressure_io", 10.0),
                    ("cpu", "pressure_cpu", 25.0))


def boot_end_text(boot: dict) -> str | None:
    """A logind request is evidence of initiation, never of completed shutdown."""
    labels = {"poweroff": "desligamento", "reboot": "reinício", "halt": "encerramento",
              "kexec": "reinício via kexec", "soft-reboot": "reinício do espaço de usuário"}
    label = labels.get(boot.get("end_kind"))
    if (label is None or boot.get("end") != "shutdown_recorded"
            or boot.get("end_source") != "systemd-logind.service"):
        return None
    if boot.get("end_kind") == "poweroff" and boot.get("request_origin") == "sddm-greeter":
        return "a tela de login do SDDM solicitou o desligamento e o logind iniciou o encerramento"
    return f"{label} registrado pelo logind; conclusão não comprovada"


def gap_text(boot: dict) -> str:
    gap = boot.get("gap")
    if not gap:
        return ""
    seconds = f"{gap['seconds']:.1f}".replace(".", ",")
    if gap["last"] == "sample":
        text = f"O Fôlego registrou atividade {seconds} s após o último evento do sistema"
    elif gap["last"] == "journal":
        text = f"O sistema registrou atividade {seconds} s após a última amostra do Fôlego"
    else:
        text = "Os dois últimos registros têm o mesmo horário"
    if gap["clock"] == "wall":
        text += " (relógio civil sujeito a ajuste)"
    return text + ". A duração de uma eventual parada é desconhecida."


def last_discharge_text(boot: dict) -> str:
    change = boot.get("timeline", {}).get("last_discharge_change")
    if not change:
        return ""
    return (f"Últimas leituras na bateria: {change['from_uv'] / 1_000_000:.3f} → "
            f"{change['to_uv'] / 1_000_000:.3f} V em {change['interval_s']:g} s")


def storage_lines(report: dict) -> list[str]:
    lines = []
    levels = {"critical": "espaço crítico", "high": "espaço em atenção"}
    for volume in report.get("volumes", ()):
        filesystem = volume["type"] + (" em NVMe" if volume["nvme"] else "")
        roles = " e ".join(volume["roles"])
        available = volume["available_bytes"] / 1024 ** 3
        trend = volume.get("trend")
        history = "formando histórico" if not trend else (
            f"{trend['available_delta_bytes'] / 1024 ** 3:+.1f} GiB livres "
            f"em {trend['elapsed_s'] / 3600:.1f} h")
        if report.get("history_reason") or not volume.get("trend_available", True):
            history = "histórico indisponível"
        level = levels.get(volume["level"])
        lines.append(f"{roles} · {filesystem} · {available:.1f} GiB disponíveis · "
                     f"{volume['used_pct']:g}% usado · {history}" + (f" · {level}" if level else ""))
    if report.get("quality") != "ok":
        lines.append(report.get("reason") or "Espaço disponível desconhecido")
    return lines


@dataclass
class PressureAlertTracker:
    """Warn on sustained kernel PSI already present in resource snapshots."""

    boot_id: str = ""
    pending: dict[str, tuple[float, float]] = field(default_factory=dict)
    last_notice: dict[str, float] = field(default_factory=dict)
    visible: dict[str, tuple[str, float | None]] = field(default_factory=dict)

    def visible_status(self) -> list[dict]:
        """Current sustained risk, or an unknown reading after that risk."""
        return [{"kind": name, "state": state, "value": value}
                for name, (state, value) in self.visible.items()]

    def observe(self, snapshot: Snapshot, *, now_mono: float | None = None) -> dict | None:
        now = time.monotonic() if now_mono is None else now_mono
        if snapshot.boot_id != self.boot_id:
            self.boot_id = snapshot.boot_id
            self.pending.clear()
            self.last_notice.clear()
            self.visible.clear()
        if snapshot.is_stale(15, now):
            self.pending.clear()
            self.visible = {name: ("unknown", None) for name in self.visible}
            return None
        alerts = []
        for name, source, limit in _PRESSURE_LIMITS:
            pressure = getattr(snapshot, source)
            value = pressure.some_avg60 if pressure is not None else None
            if (snapshot.source(source).status != OK or value is None
                    or not math.isfinite(value) or not 0 <= value <= 100):
                self.pending.pop(name, None)
                if name in self.visible:
                    self.visible[name] = ("unknown", None)
                continue  # missing data cannot prove recovery or sustained pressure
            if value < limit:
                self.pending.pop(name, None)
                self.visible.pop(name, None)
                continue
            first, previous = self.pending.get(name, (snapshot.mono, snapshot.mono))
            if snapshot.mono < previous or snapshot.mono - previous > 20:
                first = snapshot.mono  # a gap does not prove continuous pressure
            self.pending[name] = (first, snapshot.mono)
            if snapshot.mono - first < 15:
                continue
            self.visible[name] = ("high", round(value, 1))
            previous_notice = self.last_notice.get(name)
            if previous_notice is None or now - previous_notice >= 300:
                alerts.append({"kind": name, "source": source,
                               "value": round(value, 1), "window_s": 60,
                               "sample_at": snapshot.ts_iso,
                               "age_s": round(snapshot.age_s(now), 1)})
                self.last_notice[name] = now
        # One notification carries every newly due signal; none is hidden by
        # the shared rate limit or emitted as a burst of separate popups.
        if not alerts:
            return None
        alerts[0]["also"] = [{"kind": item["kind"], "value": item["value"]}
                             for item in alerts[1:]]
        return alerts[0]


JUPITER_WATCH_C = 80
JUPITER_HOLD_C = 85


def at_thermal_margin(celsius, passive, critical, *, jupiter):
    """Observational marker for the timeline. Unknown is not a cooldown."""
    if type(celsius) not in (float, int) or not -20 <= celsius <= 150:
        return None
    if type(critical) in (float, int) and 10 < critical <= 150 and celsius >= critical:
        return True
    if type(passive) not in (float, int) or not 10 < passive <= 150:
        return None
    return celsius >= (min(90, passive - 10) if jupiter else passive - 10)


def thermal_guard(celsius, passive, *, jupiter):
    """Admission advice only. Never change a fan, power profile or relief grant."""
    if not jupiter:
        return None
    if (type(celsius) not in (int, float) or not -20 <= celsius <= 150
            or type(passive) not in (int, float) or not 10 < passive <= 150):
        return {"band": "unknown", "message": "Margem térmica sem leitura ou limite confiável"}
    stop = min(90, passive - 10)
    if at_thermal_margin(celsius, passive, None, jupiter=True):
        band, message = "stop", "Margem térmica insuficiente"
    elif celsius >= JUPITER_HOLD_C:
        band, message = "hold", "Margem térmica reduzida. Adie o próximo lote pesado."
    elif celsius >= JUPITER_WATCH_C:
        band, message = "watch", "Reduza o próximo lote, use um único job e acompanhe a temperatura."
    else:
        band, message = "normal", ""
    return {"band": band, "temperature_c": celsius, "stop_c": stop, "message": message}


@dataclass
class ThermalTracker:
    """Keep four minutes of fresh samples; never call ACPI a CPU thermometer."""

    samples: deque = field(default_factory=lambda: deque(maxlen=150))
    identity: tuple[str, str] | None = None
    last_limit: float | None = None

    def _held_relief(self, now):
        if self.last_limit is None:
            return None
        held = max((item[1] for item in self.samples if 0 <= now - item[0] <= RELIEF_HOLD_S),
                   default=-float("inf"))
        return next((level for level, margin in RELIEF_MARGINS_C if held >= self.last_limit - margin), None)

    def observe(self, snapshot: Snapshot) -> dict:
        result = self._temperature(snapshot)
        result["thermal_guard"] = thermal_guard(
            snapshot.temperature_c if result["current_c"] is not None else None,
            snapshot.thermal_passive_c, jupiter=snapshot.jupiter)
        if snapshot.mono > 0 and 0 <= time.monotonic() - snapshot.mono <= 15:
            if snapshot.jupiter and snapshot.fan_flagged and snapshot.fan_status == "measured":
                result["fan_flag"] = True
            result.update(fan_status=snapshot.fan_status, fan_sensor=snapshot.fan_sensor,
                          recovery_guard=snapshot.recovery_guard,
                          cpu_frequency_khz=snapshot.cpu_frequency_khz,
                          cpu_frequency_state=snapshot.cpu_frequency_state,
                          desktop=snapshot.desktop, **pd_fields(snapshot), **apu.fields(snapshot))
            if (snapshot.jupiter and snapshot.fan_status == "fault"
                    and snapshot.fan_sensor and snapshot.fan_rpm is None):
                result["cooling_notice"] = "O sensor da ventoinha indicou falha."
            elif result.get("zero_hot"):
                result["cooling_notice"] = "O sensor registrou 0 RPM com calor persistente."
        else:
            result["fan_rpm"] = None
        return result

    def _temperature(self, snapshot: Snapshot) -> dict:
        now = snapshot.mono
        identity = (snapshot.boot_id, snapshot.temperature_sensor)
        if self.identity != identity:
            self.samples.clear()
            self.identity = identity
            self.last_limit = None
        while self.samples and now - self.samples[0][0] > WINDOW_S:
            self.samples.popleft()
        value = snapshot.temperature_c
        if (now <= 0 or snapshot.is_stale(15) or value is None
                or not -20 <= value <= 150 or not snapshot.temperature_sensor
                or (snapshot.sources and snapshot.source("temperature").status != OK)):
            return {"state": "unknown", "reason": "temperatura ausente ou antiga",
                    "relief": self._held_relief(max(now, time.monotonic())) if now > 0 else None,
                    "current_c": None, "peak_c": None, "sensor": snapshot.temperature_sensor,
                    "fan_rpm": snapshot.fan_rpm, "passive_c": None,
                    "critical_c": None, "top_process": None,
                    "pressure_io_avg60": (snapshot.pressure_io.some_avg60
                                          if snapshot.pressure_io else None),
                    "pressure_cpu_avg60": (snapshot.pressure_cpu.some_avg60
                                           if snapshot.pressure_cpu else None)}
        top = None
        if snapshot.source("processes").status == OK:
            observed = [p for p in snapshot.procs if p.cpu_frac is not None]
            if observed:
                proc = max(observed, key=lambda p: p.cpu_frac)
                if proc.cpu_frac >= 20:
                    top = {"name": proc.comm[:80], "pid": proc.pid,
                           "starttime": proc.starttime, "cpu_percent_of_core": round(proc.cpu_frac, 1)}
        self.samples.append((now, value, top))
        peak = max(self.samples, key=lambda item: item[1])
        passive = snapshot.thermal_passive_c
        critical = snapshot.thermal_critical_c
        limit = passive if passive is not None else critical
        self.last_limit = limit
        state = "observed"
        if critical is not None and value >= critical:
            state = "critical"
        elif limit is not None and value >= limit:
            state = "danger"
        elif limit is not None and value >= limit - 5:
            state = "high"
        elif limit is not None and peak[1] >= limit - 5:
            state = "recent_high"
        relief = self._held_relief(now)
        return {"state": state, "current_c": round(value, 1), "relief": relief,
                "peak_c": round(peak[1], 1), "sensor": snapshot.temperature_sensor,
                "fan_rpm": snapshot.fan_rpm, "passive_c": passive,
                "critical_c": critical, "top_process": peak[2],
                "pressure_io_avg60": (snapshot.pressure_io.some_avg60
                                      if snapshot.pressure_io else None),
                "pressure_cpu_avg60": (snapshot.pressure_cpu.some_avg60
                                       if snapshot.pressure_cpu else None)}


GUIDES = {
    "storage": (
        "Espaço em disco", "A capacidade é a informada pelo sistema de arquivos para o usuário. "
        "Subvolumes Btrfs que compartilham a capacidade são exibidos juntos. "
        "Atenção começa em 90% usado ou abaixo de 20 GiB disponíveis. "
        "Crítico começa em 95% ou abaixo de 10 GiB. "
        "Use Medir pasta para identificar onde está o espaço observado e revise arquivos pelo "
        "aplicativo responsável. No Btrfs, snapshots e cópias com blocos compartilhados "
        "podem manter espaço reservado. Mover para a quarentena no mesmo volume mantém "
        "os dados e o espaço ocupado."),
    "power": (
        "Alimentação e proteção", "Confira energia externa, tensão e corrente junto do percentual. "
        "Uma descarga com carregador conectado pede revisão do carregador, cabo e dock. "
        "Com tensão em atenção ou crítica, salve o trabalho e reduza tarefas pelo aplicativo "
        "responsável. Confira em Opções se a proteção de perfil está disponível. "
        "Essas leituras não determinam a causa de um reinício."),
    "thermal": (
        "Calor e carga", "Confira a leitura e sua origem (ACPI pode medir uma zona do sistema, não a CPU). "
        "Observe as tarefas com CPU alta; se a temperatura continuar próxima do limite, "
        "salve o trabalho e reduza a tarefa pelo aplicativo responsável. Sem tacômetro, "
        "a rotação da ventoinha continua desconhecida. O Fôlego não altera a ventoinha "
        "nem encerra agentes por este aviso."),
    "ntfs": (
        "Avisos NTFS", "Identifique o volume e preserve primeiro os dados insubstituíveis "
        "em outro destino persistente e verificado. Evite novas escritas e varreduras "
        "desnecessárias. Pelo Linux, planeje uma imagem recuperável do volume desmontado, "
        "investigue uma cópia e extraia os arquivos com verificação. ntfsfix só corrige "
        "alguns problemas fundamentais; não garante reparar índices NTFS. Recrie o volume "
        "e restaure apenas depois de preservar uma cópia certificada. Sem destino suficiente, "
        "não tente reparar o cartão original."),
    "btrfs": (
        "Contadores Btrfs", "O número acumulado não mostra sozinho quando ocorreu o erro. "
        "Priorize backup verificado se a contagem crescer. Um scrub planejado pode verificar "
        "os dados, mas consome I/O e só corrige blocos quando existe cópia íntegra. "
        "Não execute btrfs check --repair automaticamente ou no filesystem montado."),
    "service": (
        "Serviço em falha", "Confira a unit exata e o projeto que a instalou. "
        "Corrija o alvo e limite os reinícios no responsável pelo serviço. "
        "O Fôlego não para, desabilita ou substitui units alheias automaticamente."),
    "reboot": (
        "Reinícios anteriores", "O fim de um diário sem registro de desligamento "
        "não prova a causa do reinício. Preserve horários, boot IDs e mensagens "
        "anteriores; compare com as amostras locais de RAM, swap, pressão e calor, "
        "quando disponíveis. Investigue energia, kernel e armazenamento com "
        "evidências próprias. O Fôlego não reinicia o host para testar."),
    "pressure": (
        "Pressão de CPU e I/O", "PSI mede a espera observada pelo kernel em uma janela "
        "de 60 segundos. Um valor alto pede correlação com tarefas e dispositivos; "
        "sozinho não prova qual aplicação causou o atraso. Revise o Modo Desempenho "
        "e os consumidores antes de reduzir uma tarefa pelo próprio aplicativo. "
        "O Fôlego não encerra processos por este indicador."),
}
