"""Suggestion rules for the dashboard: fixed heuristics over one Snapshot.

No Qt, no filesystem, no /proc: the collector already did the reading, and the
UI must not decide anything by itself. Each suggestion names the tab that can
act on it, because a warning without a lever is noise.
"""
from dataclasses import dataclass

from .snapshot import Snapshot

MB_KB = 1024           # one megabyte, counted in kB like every Snapshot field
GB_KB = 1024 * MB_KB

CRITICO = "critico"
ALTO = "alto"
MEDIO = "medio"
_SEVERITY = {CRITICO: 0, ALTO: 1, MEDIO: 2}


@dataclass(frozen=True)
class SuggestionThresholds:
    zram_frac: float = 0.80
    available_frac: float = 0.10
    psi_memory_some_avg10: float = 10.0
    edge_kb: int = 2 * GB_KB
    self_rss_kb: int = 300_000
    thumbnails_kb: int = GB_KB
    tmpfs_yellow_frac: float = .75
    tmpfs_red_frac: float = .90


@dataclass(frozen=True)
class Suggestion:
    id: str
    level: str
    text: str
    why: str
    target: str


def fmt_gb(kb: float) -> str:
    return f"{kb / GB_KB:.1f}".replace(".", ",")


def suggest(snapshot: Snapshot, *, orphan_count: int = 0,
            thumbnails_kb: int | None = None,
            thresholds: SuggestionThresholds = SuggestionThresholds()
            ) -> tuple[Suggestion, ...]:
    out = []
    for volume in snapshot.tmpfs:
        if volume.quality != "ok":
            continue
        no_inodes = volume.inodes_total > 0 and volume.inodes_avail == 0
        if volume.used_frac >= thresholds.tmpfs_yellow_frac or no_inodes:
            critical = volume.used_frac >= thresholds.tmpfs_red_frac or no_inodes
            out.append(Suggestion(
                "tmpfs:" + volume.path, CRITICO if critical else ALTO,
                f"{volume.path}: " + ("inodes esgotados" if no_inodes else
                                      f"{volume.used_frac * 100:.0f}% ocupado"),
                "Revise o diagnóstico e os donos na aba de temporários antes de escolher uma ação.",
                "tmpfs"))
    pressure = snapshot.measured_memory_pressure
    if pressure is not None and pressure.some_avg10 > thresholds.psi_memory_some_avg10:
        out.append(Suggestion(
            "pressao", CRITICO,
            f"Pressão de memória {pressure.some_avg10:.1f} — o kernel está esperando páginas",
            "psi/memory some avg10 acima de "
            f"{thresholds.psi_memory_some_avg10:g}: inspecione os consumidores no "
            "Modo Desempenho e revise um alvo específico antes de fechar.",
            "memoria"))

    thermal_limits = (snapshot.thermal_passive_c, snapshot.thermal_critical_c)
    thermal_limit = min((value for value in thermal_limits if value is not None),
                        default=None)
    if (snapshot.temperature_c is not None and thermal_limit is not None
            and snapshot.temperature_c >= thermal_limit - 5
            and (not snapshot.sources or snapshot.source("temperature").status == "ok")):
        label = "ACPI" if snapshot.temperature_sensor == "acpitz" else snapshot.temperature_sensor
        out.append(Suggestion(
            "thermal", CRITICO if snapshot.temperature_c >= thermal_limit else ALTO,
            f"{label} {snapshot.temperature_c:g} °C perto do limite térmico",
            "Revise os consumidores em Desempenho e reduza pelo aplicativo responsável "
            "uma tarefa pesada, se necessário. A leitura não prova a causa do calor.",
            "memoria"))

    memory = snapshot.measured_memory
    if memory:
        avail = memory.mem_available_kb
        if avail / memory.mem_total_kb < thresholds.available_frac:
            out.append(Suggestion(
                "memoria", ALTO,
                f"Sobrou {fmt_gb(avail)} GB livre de "
                f"{fmt_gb(memory.mem_total_kb)} GB",
                "Menos de "
                f"{thresholds.available_frac * 100:g}% disponível: confira quem usa "
                "a memória e a pressão antes de escolher uma ação.",
                "memoria"))

    if (snapshot.swap_known and snapshot.swap_total_kb and
            snapshot.swap_used_kb / snapshot.swap_total_kb > thresholds.zram_frac):
        pct = snapshot.swap_used_kb * 100 // snapshot.swap_total_kb
        out.append(Suggestion(
            "zram", ALTO,
            f"zram/swap em {pct}% dos {fmt_gb(snapshot.swap_total_kb)} GB",
            "Uso de swap/zram exige correlação com PSI e consumidores antes de "
            "atribuir lentidão ou prometer alívio.",
            "memoria"))

    rss = snapshot.measured_self_rss_kb
    if rss is not None and rss > thresholds.self_rss_kb:
        out.append(Suggestion(
            "app", MEDIO,
            f"O próprio Fôlego está em {fmt_gb(rss)} GB",
            "Acima do orçamento medido no M1: acompanhe a tendência e compare "
            "com outros consumidores antes de agir.",
            "memoria"))

    edge = next((a for a in snapshot.apps if a.group == "edge"), None)
    if snapshot.processes_known and edge and edge.rss_kb > thresholds.edge_kb:
        out.append(Suggestion(
            "edge", MEDIO,
            f"Microsoft Edge segura {fmt_gb(edge.rss_kb)} GB em {edge.procs} processo(s)",
            "Startup boost e aplicativos em segundo plano mantêm o Edge vivo sem "
            "janela aberta; desligar é reversível.",
            "ajustes"))

    if snapshot.processes_known and orphan_count:
        out.append(Suggestion(
            "orfaos", MEDIO,
            f"{orphan_count} processo(s) possivelmente abandonado(s)",
            "Adotados pelo supervisor da sessão ou PID 1, sem filhos vivos e "
            "sem avanço de CPU: isso não prova desuso; encerrar exige confirmação, e a próxima "
            "leitura confirma (ou não) o efeito.",
            "orfaos"))

    if thumbnails_kb and thumbnails_kb > thresholds.thumbnails_kb:
        out.append(Suggestion(
            "thumbnails", MEDIO,
            f"Cache de miniaturas com {fmt_gb(thumbnails_kb)} GB",
            "Regenera sozinho; mover para quarentena é reversível até a purga.",
            "disco"))

    return tuple(sorted(out, key=lambda s: _SEVERITY[s.level]))
