"""Fôlego command line.

`disk`, `orphans`, `groups` and `tune` run headless (no display, no Qt import) so
the toolbox still works when the desktop session is the thing that is broken.
`tune` never writes in this process: each mutation is handed to a child that can
be killed if the disk stalls.
"""
import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

from . import doctor as doctor_mod
from . import paths
from .actions.disk import coordinated as disk_coordinated
from .actions.disk import planner, tmpclean
from .actions.disk.measure import measure_tree
from .actions.disk.quarantine import Quarantine
from .actions.orphans import scan
from .actions.tmpfs import coordinated as tmpfs_coordinated
from .actions.tmpfs import inventory, plan as tmpfs_plan, policy as tmpfs_policy_mod
from .actions.tmpfs import release as tmpfs_release
from .actions.tmpfs.ledger import MAX_RETAINED_BYTES, RETENTION_DAYS, Ledger
from .actions.tunings.registry import TUNINGS
from .adapters.inventory import EcosystemInventory, default_adapters
from .core.exclusions import KINDS as EXCLUSION_KINDS
from .core.exclusions import ExclusionError, ExclusionList
from .core.migrate import MigrationError, apply_plan, build_plan
from .core.orphans import GROUP_LABELS, KILLABLE_GROUPS, OrphanTracker, group_targets
from .core.sessions import SessionError, SessionRegistry
from .core.tmpfs import WATCHED, watched_volumes
from .core import runtime_size
from .actions.tmpfs import diagnosis as tmpfs_diagnosis
from .actions.tmpfs import runtime_size as runtime_actions
from .orchestration import Coordinator, Outcome
from .orchestration.automation import FIRST_AUTOMATION_ACTIONS, MODES, PRESETS
from .orchestration.decisions import DecisionLog
from .orchestration.config import ConfigError, ConfigStore
from .orchestration.grants import GrantError, GrantStore
from .process.runner import run_isolated
from .safely.audit import AuditLog

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_NEEDS_CONFIRM = 2
EXIT_PARTIAL = 3
EXIT_FAILED = 4
EXIT_UNKNOWN = 5
# reservado: nenhuma rota da CLI cancela uma operação hoje. Ctrl-C vira
# `desconhecido` (5), porque interromper não prova ausência de efeitos.
EXIT_CANCELLED = 6

# O protocolo de saída (F2/entrega 7): um código por desfecho estruturado, o
# mesmo que o `outcome` do diário; com --json, o código e o desfecho viajam no
# objeto do stdout. `EXIT_NEEDS_CONFIRM` coincide com o 2 do argparse para
# invocação inválida — nos dois casos nada mutou.
EXIT_BY_OUTCOME = {
    Outcome.OK: EXIT_OK,
    Outcome.REFUSED: EXIT_REFUSED,
    Outcome.PARTIAL: EXIT_PARTIAL,
    Outcome.FAILED: EXIT_FAILED,
    Outcome.UNKNOWN: EXIT_UNKNOWN,
    Outcome.CANCELLED: EXIT_CANCELLED,
}

WORKER_MODULE = "folego.actions.tunings.worker"
TUNE_TIMEOUT_S = 15.0

_sleep = time.sleep

_tmpfs_volumes = watched_volumes
_tmpfs_now = time.time


def _tmpfs_ledger() -> Ledger:
    return Ledger()


def _tmpfs_audit() -> AuditLog:
    return AuditLog()


def _tmpfs_dest() -> Path:
    return paths.tmp_quarantine_dir()


def _tmpfs_guard_roots() -> list:
    return tmpfs_release.default_allowed_roots()


def _tmpfs_coordinator() -> Coordinator:
    """O único portão de mutação: trava entre processos + diário de intenção.

    `wait=None` de propósito: duas mutações concorrentes **serializam** (a segunda
    espera a primeira), que é o que "uma por vez" quer dizer no terminal; recusar
    por trava ocupada fica para quem tem fila limitada (a GUI, se precisar).
    """
    return Coordinator()


def run_gui(argv=None) -> int:
    from .app import main as gui_main
    return gui_main()


# ------------------------------------------------------- protocolo de desfecho


def _outcome_of(run) -> Outcome | None:
    """O desfecho do veredito, quando a operação foi coordenada; senão None."""
    return run.verdict.outcome if run.verdict is not None else None


# prefixo do stderr por desfecho; recusa mantém o "refused: " histórico
_STDERR_PREFIX = {Outcome.PARTIAL: "parcial: ", Outcome.FAILED: "falha: ",
                  Outcome.UNKNOWN: "desconhecido: ",
                  Outcome.CANCELLED: "cancelado: "}


def _door_refused(run) -> int:
    """Porta fechada antes do ato: stderr como sempre, código do desfecho real.

    Recusa (trava ocupada, diário corrompido, plano expirado) continua
    `refused:` + 1; falha/desconhecido vindos da porta falam a própria voz e
    devolvem o próprio código — a mesma verdade que o objeto --json carrega.
    """
    outcome = run.verdict.outcome
    sys.stderr.write(f"{_STDERR_PREFIX.get(outcome, 'refused: ')}"
                     f"{run.verdict.reason}\n")
    return EXIT_BY_OUTCOME.get(outcome, EXIT_REFUSED)


def _cmd_crash_evidence(args) -> int:
    from .actions.crash_evidence import CrashEvidence, CrashEvidenceError, to_json
    backend = CrashEvidence()
    try:
        if args.evidence_action == "status":
            report = backend.status()
        elif not args.confirmar:
            return _emit_gate_refusal(
                args, "crash-evidence",
                f"Use --confirmar para {('ativar' if args.evidence_action == 'enable' else 'desativar')}: "
                "grava ou remove dois drop-ins, reinicia o journald e regenera o GRUB",
                EXIT_NEEDS_CONFIRM)
        else:
            report = backend.set_enabled(args.evidence_action == "enable")
    except (OSError, ValueError, CrashEvidenceError) as exc:
        return _emit_gate_refusal(args, "crash-evidence", str(exc), EXIT_UNKNOWN)
    print(to_json(report) if args.json else report["message"])
    if report.get("failed"):
        return {"refused": EXIT_REFUSED, "partial": EXIT_PARTIAL}.get(report["outcome"], EXIT_UNKNOWN)
    if report["unavailable"]:
        return EXIT_REFUSED if report["state"] == "foreign" else EXIT_UNKNOWN
    return EXIT_OK if report["state"] in ("enabled", "disabled") else EXIT_PARTIAL


def _emit_gate_refusal(args, acao: str, reason: str,
                       code: int = EXIT_REFUSED) -> int:
    """Recusa antes de plano/porta (alvo fora do plano, nenhum volume).

    O stderr continua sendo a voz humana de sempre; com --json, o mesmo motivo
    sai como objeto único no stdout — o consumidor de máquina não depende do
    stderr nem de inferir pelo código.
    """
    sys.stderr.write(f"{reason}\n")
    if getattr(args, "json", False):
        print(json.dumps({"acao": acao, "ok": False, "exit": code,
                          "outcome": str(Outcome.REFUSED), "reason": reason},
                         ensure_ascii=False))
    return code


def _emit_failure(args, acao: str, run, code: int) -> None:
    """Com --json, todo desfecho não-sucesso vira um objeto no stdout.

    O consumidor recebe `outcome` (o vocabulário do diário), o `exit` do processo
    e o motivo no mesmo lugar; campos do domínio (resultados com ``to_dict``) e
    os ``effects``/``errors`` do veredito viajam junto — a falha não esconde o
    que foi observado. Sem veredito (dry-run/flag sem confirmação), o desfecho é
    a recusa do próprio domínio e `ok` fica False mesmo quando o resultado do
    domínio se diz ok: parcial não é sucesso pleno.
    """
    if not getattr(args, "json", False):
        return
    result, verdict = run.result, run.verdict
    payload: dict = {"acao": acao, "ok": False, "exit": code,
                     "outcome": str(verdict.outcome) if verdict is not None
                     else str(Outcome.REFUSED)}
    to_dict = getattr(result, "to_dict", None)
    if callable(to_dict):
        payload.update(to_dict())
    reason = (verdict.reason if verdict is not None else None) or payload.get("reason") or getattr(result, "reason", "")
    payload["reason"] = reason
    payload["ok"] = False
    if verdict is not None:
        payload["operation_id"] = verdict.operation_id
        if verdict.effects:
            payload["effects"] = dict(verdict.effects)
        if verdict.errors:
            payload["errors"] = list(verdict.errors)
    print(json.dumps(payload, ensure_ascii=False))


def _emit_uncertain(args, action, run):
    if run.verdict is None or run.verdict.outcome not in (Outcome.UNKNOWN, Outcome.FAILED):
        return None
    code = EXIT_BY_OUTCOME[run.verdict.outcome]
    sys.stderr.write(f"{run.verdict.reason}\n")
    _emit_failure(args, action, run, code)
    return code


def _emit_success(args, acao: str, payload: dict) -> bool:
    """Com --json, o sucesso sai no mesmo envelope dos outros desfechos."""
    if not getattr(args, "json", False):
        return False
    print(json.dumps({"acao": acao, "ok": True, "exit": EXIT_OK,
                      "outcome": str(Outcome.OK), **payload}, ensure_ascii=False))
    return True


def _failed(ns, exc: Exception) -> int:
    """Erro inesperado vira desfecho de protocolo, nunca traceback cru sem código."""
    detail = f"{type(exc).__name__}: {exc}"
    sys.stderr.write(f"falha: {detail}\n")
    if os.environ.get("FOLEGO_TRACEBACK"):
        traceback.print_exc()
    else:
        sys.stderr.write("       (FOLEGO_TRACEBACK=1 mostra o traceback)\n")
    if getattr(ns, "json", False):
        print(json.dumps({"acao": getattr(ns, "sub", None) or ns.command or "",
                          "ok": False, "exit": EXIT_FAILED,
                          "outcome": str(Outcome.FAILED), "reason": detail},
                         ensure_ascii=False))
    return EXIT_FAILED


def _interrupted(ns) -> int:
    """Ctrl-C não prova ausência de efeitos: desconhecido, não cancelamento."""
    sys.stderr.write("desconhecido: interrompido no meio; o diário mostra o que "
                     "tinha começado — consulte antes de repetir\n")
    if getattr(ns, "json", False):
        print(json.dumps({"acao": getattr(ns, "sub", None) or ns.command or "",
                          "ok": False, "exit": EXIT_UNKNOWN,
                          "outcome": str(Outcome.UNKNOWN),
                          "reason": "interrompido pelo usuário; efeitos não "
                                    "verificados"},
                         ensure_ascii=False))
    return EXIT_UNKNOWN


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="folego",
        description="Bem-estar do Steam Deck: diagnóstico e higiene com confirmação.")
    commands = parser.add_subparsers(dest="command")
    audit = commands.add_parser("audit", help="Modo Auditor: coleta do host e histórico local")
    audit_sub = audit.add_subparsers(dest="sub", required=True)
    for name, description in (
            ("enable", "ativar o perfil"), ("disable", "voltar ao perfil normal"),
            ("status", "ver o perfil salvo"), ("watch", "coletar em primeiro plano sem a interface"),
            ("history-enable", "manter o histórico do host também fora do Modo Auditor"),
            ("history-disable", "gravar o histórico só no Modo Auditor (padrão)"),
            ("history-status", "ver se o histórico contínuo está ligado")):
        command = audit_sub.add_parser(name, help=description)
        command.add_argument("--json", action="store_true")
    summary = audit_sub.add_parser("summary", help="resumo por hora e boot das últimas 1–24 horas")
    summary.add_argument("--hours", type=int, default=8)
    summary.add_argument("--json", action="store_true")
    mark = audit_sub.add_parser("mark", help="marcar lentidão percebida neste boot")
    mark.add_argument("--json", action="store_true")
    episode = audit_sub.add_parser("episode", help="comparar cinco minutos antes e depois de um marcador")
    episode.add_argument("marker", type=int)
    episode.add_argument("--json", action="store_true")
    history = audit_sub.add_parser("history", help="consultar mudanças, falhas e amostras")
    from .adapters.host_audit import LABELS as audit_sources
    history.add_argument("--source", choices=audit_sources)
    history.add_argument("--boot")
    history.add_argument("--since", help="início inclusivo em ISO 8601")
    history.add_argument("--until", help="fim exclusivo em ISO 8601")
    history.add_argument("--before-id", type=int, help="paginar a partir do primeiro ID da página anterior")
    history.add_argument("--limit", type=int, default=100)
    history.add_argument("--changes", action="store_true", help="focar mudanças e incidentes")
    history.add_argument("--json", action="store_true")

    kernel = commands.add_parser("deck-kernel", help="driver da Valve e manutenção manual no BigLinux")
    kernel.add_argument("sub", nargs="?", default="status",
                        choices=("status", "plan", "plan-restore", "apply", "reconcile"))
    kernel.add_argument("--confirmar", metavar="ID", help="código da operação revisada")
    kernel.add_argument("--json", action="store_true")

    downloads = commands.add_parser("downloads", help="exceções de download dos agentes por perfil de rede")
    downloads.add_argument("sub", choices=("status", "check", "exempt", "restrict"))
    downloads.add_argument("profile", nargs="?", help="UUID do perfil do NetworkManager")
    downloads.add_argument("--confirmar", action="store_true")
    downloads.add_argument("--json", action="store_true")

    ai = commands.add_parser("ai", help="cotas, diagnóstico e recuperação pelo responsável Web")
    ai.add_argument("sub", choices=["status", "recover-web", "reset-note", "limit-note",
                                    "render-status", "render-software", "render-restore", "care-status", "care-enable", "care-disable",
                                    "care-sync", "care-reconcile", "state-status", "state-recover"])
    ai.add_argument("--adopt-legacy", help="com care-enable: manifesto privado da orientação manual anterior")
    ai.add_argument("--account", help="com recover-web/reset-note: identidade da conta (account_id de status --json)")
    ai.add_argument("--expires", help="com reset-note/limit-note: validade ou retorno do limite Web 'DD/MM/AAAA HH:MM' (hora local)")
    ai.add_argument("--count", type=int, default=1, help="com reset-note: resets disponíveis")
    ai.add_argument("--clear", action="store_true", help="com reset-note/limit-note: remove o lembrete")
    ai.add_argument("--confirmar", action="store_true")
    ai.add_argument("--json", action="store_true")

    perf = commands.add_parser("performance", help="modo desempenho: observação por app; somente leitura")
    perf.add_argument("sub", choices=["status", "plan", "rules", "set", "close", "auto", "watch",
                                      "resume", "snooze", "protect", "install", "uninstall",
                                      "auto-off", "auto-on", "bridges", "bridge-stop"])
    perf.add_argument("rule", nargs="?", help="com set/close: id da regra")
    perf.add_argument("mode", nargs="?", choices=["off", "suggest", "assisted", "automatic"],
                      help="com set: modo")
    perf.add_argument("--intervalo", type=float, default=10.0, help="com watch: segundos por ciclo")
    perf.add_argument("--ciclos", type=int, default=None, help="com watch: para após N ciclos")
    perf.add_argument("--unit", help="com close: unit revisada do grupo")
    perf.add_argument("--pid", type=int, help="com bridge-stop: pid do npm da ponte MCP")
    perf.add_argument("--confirmar", action="store_true", help="com close: pede o fechamento")
    perf.add_argument("--json", action="store_true")

    review = commands.add_parser("review", help="revisão durável, execução e reconciliação pelo mesmo ID")
    review_sub = review.add_subparsers(dest="sub", required=True)
    for name in ("plan", "execute", "pending", "reconcile", "cancel"):
        command = review_sub.add_parser(name)
        command.add_argument("--json", action="store_true")
        command.add_argument("--confirmar", action="store_true")
        command.add_argument("--irreversivel", action="store_true")
        if name == "plan": command.add_argument("--command", dest="review_command", required=True)
        if name == "execute": command.add_argument("--plan", required=True)
        if name in ("reconcile", "cancel"): command.add_argument("operation_id")

    jobs = commands.add_parser("jobs", help="retenção de temporários próprios; nunca adota diretórios legados")
    jobs_sub = jobs.add_subparsers(dest="sub", required=True)
    for name in ("status", "retain", "recover", "migrate"):
        command = jobs_sub.add_parser(name)
        command.add_argument("--root", required=name == "migrate", default=None)
        command.add_argument("--json", action="store_true")
        command.add_argument("--confirmar", action="store_true")
        if name == "recover": command.add_argument("run_id")

    startup = commands.add_parser("startup", help="início automático com a sessão, ligado por padrão")
    startup_sub = startup.add_subparsers(dest="sub", required=True)
    for name in ("status", "enable", "disable", "sync", "basic-status", "basic-enable",
                 "basic-disable", "basic-sync", "basic-reconcile", "basic-widgets-prepare",
                 "basic-keep", "basic-release"):
        command = startup_sub.add_parser(name)
        command.add_argument("--json", action="store_true")
        command.add_argument("--confirmar", action="store_true")
        if name in ("basic-keep", "basic-release"):
            command.add_argument("--item", required=True,
                                 help="unit ou .desktop do catálogo que a sessão básica não deve adiar")

    access = commands.add_parser("accessibility", help="supervisão de entrada independente de projetos externos")
    access_sub = access.add_subparsers(dest="sub", required=True)
    from .core.accessibility import LABELS as INPUT_LABELS
    for name in ("activation-plan", "activate", "save-profile", "activation-reconcile"):
        command = access_sub.add_parser(name)
        command.add_argument("--json", action="store_true")
        command.add_argument("--confirmar", action="store_true")
        if name == "activation-plan":
            command.add_argument("capability", choices=(*INPUT_LABELS, "all"))
            command.add_argument("--save-profile", action="store_true")
        elif name == "activation-reconcile":
            command.add_argument("operation_id")
        else:
            command.add_argument("--plan", required=True)
    mapping = access_sub.add_parser("deck-map", help="consulta ou escolhe o perfil de desktop do Deck")
    mapping.add_argument("choice", choices=("steam", "phasezero"), nargs="?")
    mapping.add_argument("--json", action="store_true")
    games = access_sub.add_parser("deck-games", help="catálogo de emuladores e front-ends")
    edit = games.add_mutually_exclusive_group()
    edit.add_argument("--add", metavar="EXECUTÁVEL_OU_ID")
    edit.add_argument("--remove", metavar="EXECUTÁVEL_OU_ID")
    games.add_argument("--json", action="store_true")
    lease_run = access_sub.add_parser("lease-run", help="inicia aplicação cooperante sob propriedade durável de entrada")
    lease_run.add_argument("--provider", required=True)
    lease_run.add_argument("argv", nargs=argparse.REMAINDER)
    for name in ("status", "plan", "trackpad-test", "transitions", "enable", "disable", "audio-reprobe-enable", "audio-reprobe-disable", "capture", "rearm", "install", "repair", "reconcile", "watch", "lease", "lease-reconcile", "profile-reconcile", "profile-rearm", "profile-capture"):
        command = access_sub.add_parser(name)
        command.add_argument("--json", action="store_true")
        if name in ("enable", "disable", "audio-reprobe-enable", "audio-reprobe-disable", "capture", "rearm", "install", "repair", "lease", "lease-reconcile", "profile-reconcile", "profile-rearm", "profile-capture"):
            command.add_argument("--confirmar", action="store_true")
        if name == "repair":
            command.add_argument("--plan", required=True, help="plano imutável devolvido por plan --json")
        if name in ("reconcile", "profile-reconcile"):
            command.add_argument("operation_id")
        if name in ("profile-rearm", "profile-capture"):
            command.add_argument("profile", choices=("touchpad", "microphone"))
        if name == "lease-reconcile":
            command.add_argument("lease_id")
        if name == "watch":
            command.add_argument("--interval", type=float, default=10)
            command.add_argument("--cycles", type=int)
        if name == "lease":
            command.add_argument("--provider", required=True)
            command.add_argument("--pid", type=int, required=True)
            command.add_argument("--state", choices=("using", "repairing", "released"), required=True)
            command.add_argument("--child-pid", type=int, action="append", default=[])

    disk = commands.add_parser("disk", help="higiene de disco (dry-run primeiro)")
    disk_sub = disk.add_subparsers(dest="sub", required=True)

    health = disk_sub.add_parser("health", help="integridade e riscos do host (somente leitura)")
    health.add_argument("--json", action="store_true", help="saída para máquinas")
    kernels = disk_sub.add_parser("kernels", help="comparar encerramentos por kernel no journal")
    kernels.add_argument("--json", action="store_true", help="saída para máquinas")
    guide = disk_sub.add_parser("guide", help="orientação manual para um risco; não repara")
    guide.add_argument("issue", choices=("storage", "thermal", "pressure", "power", "ntfs",
                                         "btrfs", "service", "reboot"))
    guide.add_argument("--json", action="store_true", help="saída para máquinas")
    recovery = disk_sub.add_parser("recovery", help="pré-checagem NTFS para cópia de resgate; não repara")
    recovery.add_argument("source", help="dispositivo NTFS, por exemplo /dev/mmcblk0p1")
    recovery.add_argument("--destination", help="diretório persistente para a imagem integral")
    recovery.add_argument("--json", action="store_true", help="saída para máquinas")
    timeline = disk_sub.add_parser("timeline", help="amostras locais antes de incidentes (somente leitura)")
    timeline.add_argument("--json", action="store_true", help="saída para máquinas")
    timeline.add_argument("--boot-id", help="consultar um boot específico preservado")
    timeline.add_argument("--samples", metavar="N", type=_timeline_sample_count,
                          help="ler de 1 a 576 amostras, incluindo a janela rotativa")

    archive = disk_sub.add_parser("timeline-archive", help="preserva um boot anterior fora da coleta ativa")
    archive.add_argument("boot_id", nargs="?", help="sem ID lista os boots anteriores candidatos")
    archive.add_argument("--plan", help="JSON da revisão de arquivamento")
    archive.add_argument("--confirmar", action="store_true", help="executa o plano revisado")
    archive.add_argument("--json", action="store_true", help="saída para máquinas")

    evidence = disk_sub.add_parser(
        "crash-evidence", help="evidência de cortes: journal maior e kernel sem nomce/nowatchdog; reversível")
    evidence.add_argument("evidence_action", choices=["status", "enable", "disable"])
    evidence.add_argument("--confirmar", action="store_true",
                          help="com enable/disable: pede a senha de administrador (pkexec)")
    evidence.add_argument("--json", action="store_true", help="saída para máquinas")

    usage = disk_sub.add_parser("usage", help="medição limitada de uma pasta no disco local")
    usage.add_argument("directory", nargs="?", help="pasta dentro da HOME (padrão: HOME)")
    usage.add_argument("--json", action="store_true", help="saída para máquinas")

    plan = disk_sub.add_parser("plan", help="dry-run: o que poderia ser liberado (nada muda)")
    plan.add_argument("--json", action="store_true", help="saída para máquinas")
    plan.add_argument("--prazo", type=float, default=30.0,
                      help="segundos máximos de leitura por diretório")

    for name, help_text in (
        ("quarantine", "mover um diretório para quarentena reversível"),
        ("restore", "devolver um item quarentenado ao lugar original"),
        ("purge", "apagar de vez um item já quarentenado"),
    ):
        sub = disk_sub.add_parser(name, help=help_text)
        sub.add_argument("target", help="caminho (quarantine) ou id de quarentena")
        sub.add_argument("--confirmar", action="store_true", help="aceita esta mutação")
        sub.add_argument("--json", action="store_true", help="saída para máquinas")
        if name == "purge":
            sub.add_argument("--irreversivel", action="store_true",
                             help="aceita que o conteúdo não voltará nunca mais")
        if name == "quarantine":
            sub.add_argument("--reviewed-plan", help="ActionPlan JSON apresentado na revisão")

    list_q = disk_sub.add_parser("list", help="itens em quarentena")
    list_q.add_argument("--json", action="store_true",
                        help="uma linha de saída para máquinas")

    tmp = disk_sub.add_parser(
        "tmp", help="itens vencidos em /tmp (lista; mutação desativada — use "
                    "tmpfs plan/release)")
    tmp.add_argument("--dias", type=float, default=3.0, help="idade mínima em dias")
    tmp.add_argument("--raiz", default="/tmp",
                     help="diretório temporário a analisar (só raízes suportadas)")
    tmp.add_argument("--confirmar", action="store_true",
                     help="(desativado) apontava para a rota legada de exclusão")
    tmp.add_argument("--irreversivel", action="store_true",
                     help="(desativado) aceitava a exclusão sem retenção")

    orphans = commands.add_parser(
        "orphans", help="processos abandonados pelo PID 1, parados há um tempo")
    orphans.add_argument("--janela", type=float, default=10.0,
                         help="segundos observados para provar a ociosidade")
    orphans.add_argument("--amostras", type=int, default=2,
                         help="número de leituras dentro da janela")
    orphans.add_argument("--ocioso", type=float, default=None,
                         help="ociosidade mínima exigida (padrão: a própria janela)")
    orphans.add_argument("--confirmar", action="store_true",
                         help="envia SIGTERM aos listados")
    orphans.add_argument("--forcar", action="store_true",
                         help="SIGKILL em vez de SIGTERM (com --confirmar)")

    groups = commands.add_parser(
        "groups", help="família inteira de navegador, para rendimento alto")
    groups.add_argument("--grupo", choices=KILLABLE_GROUPS, default=None,
                        help="restringe a edge ou chrome (padrão: ambos)")
    groups.add_argument("--confirmar", action="store_true",
                        help="envia SIGTERM à família listada")
    groups.add_argument("--forcar", action="store_true",
                        help="SIGKILL em vez de SIGTERM (com --confirmar)"),

    process = commands.add_parser("process", help="executa um plano manual de sinais por identidade")
    process.add_argument("--plan", required=True, help="ActionPlan JSON")
    process.add_argument("--confirmar", action="store_true")
    process.add_argument("--forcar", action="store_true", help="confirma SIGKILL separadamente")
    process.add_argument("--json", action="store_true")

    session = commands.add_parser(
        "session", help="sessões opt-in: UUID, heartbeat, artefatos e manter ativo")
    session_sub = session.add_subparsers(dest="sub", required=True)
    start = session_sub.add_parser(
        "start", help="registra um processo vivo como sessão (cria o registro)")
    start.add_argument("--pid", type=int, required=True,
                       help="processo que a sessão representa")
    start.add_argument("--project", default="", help="projeto dono da sessão")
    start.add_argument("--label", default="", help="rótulo humano")
    start.add_argument("--manter-ativo", action="store_true", dest="keep_active",
                       help="protege o processo de qualquer encerramento heurístico")
    start.add_argument("--json", action="store_true", help="saída para máquinas")
    run = session_sub.add_parser(
        "run", help="inicia um comando sob uma sessão (launcher local)")
    run.add_argument("--project", default="", help="projeto dono da sessão")
    run.add_argument("--label", default="", help="rótulo humano")
    run.add_argument("--manter-ativo", action="store_true", dest="keep_active",
                     help="protege o comando de encerramento heurístico")
    run.add_argument("--heartbeat", type=float, default=None,
                     help="intervalo de sinal de vida em segundos (padrão: política)")
    capacity = session_sub.add_parser("capacity", help="avaliar a margem para uma carga local")
    capacity.add_argument("--json", action="store_true")
    checkpoint = session_sub.add_parser("checkpoint", help="aguardar margem antes do próximo lote participante")
    checkpoint.add_argument("--json", action="store_true")
    for target in (capacity, run, checkpoint):
        target.add_argument("--ram-mib", type=int, required=target is not run,
                            help="pico adicional de RAM; em run ativa a reserva compartilhada")
        target.add_argument("--disk-mib", type=int, required=target is not run,
                            help="saída total estimada, incluindo staging e temporários")
        target.add_argument("--destination", default=".", help="diretório de saída da carga")
        target.add_argument("--rechecks", type=int, choices=range(7),
                            help="padrão: até 15 pausas de 20 s por concorrência. Use 0 para não esperar "
                                 "ou 1 a 6 para reavaliar também outros impedimentos transitórios")
    checkpoint.set_defaults(rechecks=3)
    run.add_argument("argv", nargs=argparse.REMAINDER,
                     help="comando e argumentos, após --")
    for name, help_text in (
        ("heartbeat", "renova o sinal de vida de uma sessão"),
        ("disconnect", "marca que o cliente saiu, sem encerrar o processo"),
        ("end", "encerra explicitamente a sessão (o processo não é sinalizado)"),
    ):
        sub = session_sub.add_parser(name, help=help_text)
        sub.add_argument("session_id", help="UUID devolvido por session start")
        sub.add_argument("--json", action="store_true", help="saída para máquinas")
    listing = session_sub.add_parser("list", help="sessões, estados e artefatos")
    listing.add_argument("--json", action="store_true", help="saída para máquinas")
    listing.add_argument("--todas", action="store_true",
                         help="inclui encerradas (padrão: todas, por transparência)")
    artifact = session_sub.add_parser("artifact", help="registra um artefato da sessão")
    artifact.add_argument("session_id")
    artifact.add_argument("path", help="caminho absoluto do artefato")
    artifact.add_argument("--kind", default="file", help="tipo lógico do artefato")
    artifact.add_argument("--bytes", type=int, default=None, dest="size_bytes",
                          help="tamanho observado, se já conhecido")
    artifact.add_argument("--dias", type=float, default=None,
                          help="vida útil em dias (padrão da política)")
    artifact.add_argument("--json", action="store_true", help="saída para máquinas")
    expired = session_sub.add_parser(
        "expired", help="artefatos vencidos (só lista; nunca apaga)")
    expired.add_argument("--json", action="store_true", help="saída para máquinas")

    exclusions = commands.add_parser(
        "exclusions", help="exclusões por app/projeto/comando e manter ativo")
    exclusions_sub = exclusions.add_subparsers(dest="sub", required=True)
    ex_list = exclusions_sub.add_parser("list", help="exclusões registradas")
    ex_list.add_argument("--json", action="store_true", help="saída para máquinas")
    ex_add = exclusions_sub.add_parser("add", help="adiciona uma exclusão")
    ex_add.add_argument("kind", choices=EXCLUSION_KINDS)
    ex_add.add_argument("value")
    ex_add.add_argument("--manter-ativo", action="store_true", dest="keep_active",
                        help="também protege no ato, não só filtra a lista")
    ex_add.add_argument("--json", action="store_true", help="saída para máquinas")
    ex_remove = exclusions_sub.add_parser("remove", help="remove pelo id")
    ex_remove.add_argument("exclusion_id")
    ex_remove.add_argument("--json", action="store_true", help="saída para máquinas")

    tune = commands.add_parser(
        "tune", help="ajustes de economia na config do navegador (dry-run primeiro)")
    tune_sub = tune.add_subparsers(dest="sub", required=True)
    status = tune_sub.add_parser("status", help="estado atual de cada ajuste (não escreve)")
    status.add_argument("--json", action="store_true", help="saída para máquinas")
    for name, help_text in (
        ("apply", "aplica um ajuste, com backup reversível"),
        ("revert", "devolve o arquivo ao último backup"),
    ):
        sub = tune_sub.add_parser(name, help=help_text)
        sub.add_argument("tuning", help="id do ajuste, ex. edge.startup_boost")
        sub.add_argument("--confirmar", action="store_true", help="aceita esta mutação")

    wrule = commands.add_parser(
        "widget-rule", help="regra do KWin do widget flutuante: estado ou remoção (criação pela GUI)")
    wrule.add_argument("--remover", action="store_true", help="remove somente a regra criada pelo Fôlego")

    shortcut = commands.add_parser(
        "shortcuts", help="atalhos do Fôlego no menu e na Área de trabalho (nunca autostart)")
    shortcut.add_argument("--json", action="store_true", help="saída para máquinas")

    tmpfs = commands.add_parser(
        "tmpfs", help="espaços em RAM (/tmp, /run/user, /dev/shm): ver e liberar com confirmação")
    tmpfs_sub = tmpfs.add_subparsers(dest="sub")

    status = tmpfs_sub.add_parser("status", help="capacidade e pressão dos volumes (não escreve)")
    status.add_argument("--json", action="store_true", help="saída para máquinas")
    status.add_argument("--raiz", action="append", default=None,
                        help="restringe a um volume da watch-list (repetível)")

    plan = tmpfs_sub.add_parser("plan", help="dry-run: elegíveis e protegidos (nada muda)")
    plan.add_argument("--json", action="store_true", help="saída para máquinas")
    plan.add_argument("--raiz", action="append", default=None,
                      help="restringe a um volume da watch-list (repetível)")
    plan.add_argument("--dias", type=float, default=None,
                      help=f"idade mínima em dias (padrão {tmpfs_policy_mod.MIN_AGE_DAYS:g})")
    plan.add_argument("--permitir", action="append", default=[], dest="permitir",
                      help="padrão extra de allow-list, item por item")
    plan.add_argument("--prazo", type=float, default=10.0,
                      help="segundos máximos de varredura por volume")

    diagnose = tmpfs_sub.add_parser(
        "diagnose", help="por que encheu: maiores itens, quem os segura e o comando oficial (não escreve)")
    diagnose.add_argument("--json", action="store_true", help="saída para máquinas")
    diagnose.add_argument("--raiz", action="append", default=None,
                          help="volume a diagnosticar (padrão: o mais cheio)")
    diagnose.add_argument("--prazo", type=float, default=10.0,
                          help="segundos máximos de varredura por volume")

    rsize = tmpfs_sub.add_parser(
        "runtime-size", help="opções de tamanho do runtime (/run/user/<uid>); aplicar pede senha")
    rsize.add_argument("--vezes", type=int, choices=runtime_size.MULTIPLIERS,
                       help="múltiplo do tamanho atual a aplicar")
    rsize.add_argument("--confirmar", action="store_true",
                       help="executa via pkexec: drop-in do logind + remount imediato")
    rsize.add_argument("--json", action="store_true", help="saída para máquinas")
    rsize.add_argument("--reviewed-plan", help="plano imutável devolvido pela consulta --json")
    rsize.add_argument("--reconciliar", metavar="ID", help="verifica uma operação incerta sem reaplicá-la")

    release = tmpfs_sub.add_parser(
        "release", help="liberar um item para a SSD: copy → verify → unlink, com ledger")
    release.add_argument("target", help="caminho do item, tal como o plano o mostrou")
    release.add_argument("--confirmar", action="store_true", help="aceita esta mutação")
    release.add_argument("--prazo", type=float, default=10.0,
                         help="segundos máximos de varredura por volume")
    release.add_argument("--json", action="store_true",
                         help="uma linha de saída para máquinas (a recusa segue no stderr)")

    restore = tmpfs_sub.add_parser("restore",
                                   help="devolver um item do ledger ao lugar original")
    restore.add_argument("target", help="id do ledger (sai na saída do release)")
    restore.add_argument("--confirmar", action="store_true", help="aceita esta mutação")
    restore.add_argument("--json", action="store_true",
                         help="uma linha de saída para máquinas (a recusa segue no stderr)")

    ledger = tmpfs_sub.add_parser("ledger", help="o que está retido e o orçamento")
    ledger.add_argument("--json", action="store_true", help="saída para máquinas")

    expire = tmpfs_sub.add_parser("expire", help="seca a retenção que estourou o orçamento")
    expire.add_argument("--dias", type=float, default=RETENTION_DAYS,
                        help="idade acima da qual a retenção vence")
    expire.add_argument("--max-bytes", type=int, default=MAX_RETAINED_BYTES,
                        help="teto de bytes retidos na SSD")
    expire.add_argument("--confirmar", action="store_true", help="apaga em vez de listar")
    expire.add_argument("--irreversivel", action="store_true",
                        help="aceita que o conteúdo retido não voltará")
    expire.add_argument("--json", action="store_true",
                        help="uma linha de saída para máquinas (a recusa segue no stderr)")

    recover = tmpfs_sub.add_parser(
        "recover", help="fecha liberações inacabadas (staging) e devolve o caminho")
    recover.add_argument("--confirmar", action="store_true",
                         help="descarta os clones inacabados em vez de listar")
    recover.add_argument("--json", action="store_true",
                         help="uma linha de saída para máquinas (a recusa segue no stderr)")

    grant = commands.add_parser(
        "grant", help="autorizações persistidas e revogáveis da automação")
    grant_sub = grant.add_subparsers(dest="sub", required=True)
    operation = commands.add_parser("operation", help="consulta uma operação pelo ID, sem reaplicar")
    operation.add_argument("operation_id")
    operation.add_argument("--json", action="store_true")
    g_list = grant_sub.add_parser("list", help="grants registrados (inclusive revogados)")
    g_list.add_argument("--json", action="store_true", help="saída para máquinas")
    g_add = grant_sub.add_parser("add", help="cria um grant limitado para uma ação")
    g_add.add_argument("action", help="ação coberta, ex. tmpfs.release")
    g_add.add_argument("--limit", action="append", default=[],
                       metavar="CHAVE=JSON",
                       help="teto/igualdade por parâmetro do plano (repetível)")
    g_add.add_argument("--ttl", type=float, default=3600,
                       help="validade em segundos (padrão: 3600)")
    g_add.add_argument("--resource", action="append", default=[], metavar="JSON",
                       help="identidade ResourceIdentity serializada (repetível)")
    g_add.add_argument("--json", action="store_true", help="saída para máquinas")
    g_revoke = grant_sub.add_parser("revoke", help="revoga sem apagar o registro")
    g_revoke.add_argument("grant_id")
    g_revoke.add_argument("--json", action="store_true", help="saída para máquinas")

    automation = commands.add_parser(
        "automation", help="modo, preset e pausa da automação (sem executar nada)")
    automation_sub = automation.add_subparsers(dest="sub", required=True)
    a_status = automation_sub.add_parser("status", help="estado atual (não escreve)")
    a_status.add_argument("--json", action="store_true", help="saída para máquinas")
    a_mode = automation_sub.add_parser("mode", help="troca o modo; automático exige grant")
    a_mode.add_argument("mode", choices=MODES)
    a_mode.add_argument("--confirmar", action="store_true",
                        help="necessário para entrar no modo automático")
    a_mode.add_argument("--json", action="store_true", help="saída para máquinas")
    a_preset = automation_sub.add_parser("preset", help="troca só a paciência, nunca o grant")
    a_preset.add_argument("preset", choices=tuple(PRESETS))
    a_preset.add_argument("--json", action="store_true", help="saída para máquinas")
    a_pause = automation_sub.add_parser("pause", help="pausa sem sair nem revogar")
    a_pause.add_argument("--json", action="store_true", help="saída para máquinas")
    a_resume = automation_sub.add_parser("resume", help="retoma no mesmo modo/grant")
    a_resume.add_argument("--json", action="store_true", help="saída para máquinas")
    a_decisions = automation_sub.add_parser(
        "decisions", help="simulações registradas para revisão humana (sem efeito)")
    a_decisions.add_argument("--limit", type=int, default=20,
                              help="máximo de registros recentes (1–500)")
    a_decisions.add_argument("--json", action="store_true", help="saída para máquinas")

    ecosystem = commands.add_parser(
        "ecosystem", help="inventário somente leitura de projetos, caches, "
                          "containers, VMs e montagens (F7)")
    ecosystem.add_argument("--adapter", action="append", default=None,
                           choices=("projects", "caches", "docker", "podman",
                                    "libvirt", "mounts", "pytest-fixtures"),
                           help="restringe o inventário (repetível)")
    ecosystem.add_argument("--json", action="store_true", help="saída para máquinas")

    doctor = commands.add_parser(
        "doctor", help="diagnóstico somente leitura: capacidades, schema e ferramentas")
    doctor.add_argument("--json", action="store_true", help="saída para máquinas")

    migrate = commands.add_parser(
        "migrate", help="copia estado legado DeckWellness sem apagar nem sobrescrever")
    migrate.add_argument("--confirmar", action="store_true",
                         help="executa a cópia (sem isso é dry-run)")
    migrate.add_argument("--json", action="store_true", help="saída para máquinas")

    logs = commands.add_parser(
        "logs", help="orçamento e rotação do diário de auditoria (nunca apaga)")
    logs_sub = logs.add_subparsers(dest="sub", required=True)
    l_status = logs_sub.add_parser("status", help="tamanho ativo/arquivado e orçamento")
    l_status.add_argument("--json", action="store_true", help="saída para máquinas")
    l_rotate = logs_sub.add_parser(
        "rotate", help="compacta o ativo em .jsonl.gz e começa outro")
    l_rotate.add_argument("--confirmar", action="store_true",
                          help="executa a rotação (sem isso só mostra)")
    l_rotate.add_argument("--json", action="store_true", help="saída para máquinas")
    l_archives = logs_sub.add_parser("archives", help="lista arquivos preservados")
    l_archives.add_argument("--json", action="store_true", help="saída para máquinas")
    return parser


def _quarantine(fake_home=None) -> Quarantine:
    home = Path(fake_home) if fake_home else Path.home()
    return Quarantine(allowed_roots=planner.default_allowed_roots(home),
                      audit=AuditLog())


def _disk_coordinator() -> Coordinator:
    """A mesma porta do `_tmpfs_coordinator`: uma trava e um diário por usuário.

    O estado é compartilhado entre os domínios de propósito — trocar de
    subsistema não pode afrouxar a serialização entre processos.
    """
    return Coordinator()


def _cmd_plan(args) -> int:
    home = Path.home()
    plan = planner.build_plan(planner.default_targets(), home=home,
                              deadline_s=args.prazo)
    payload = json.loads(plan.to_json())
    from .actions.disk.review import plan_quarantine
    book = _quarantine()
    for item in payload["items"]:
        if item["reclaimable"]:
            try:
                item["action_plan"] = plan_quarantine(item["path"], book).to_dict()
            except (OSError, ValueError) as exc:
                item["review_error"] = str(exc)
                item["reclaimable"] = False
                item["reason"] = f"refused: revisão incompleta/protegida: {exc}"
    payload["total_bytes"] = sum(item["bytes"] for item in payload["items"] if item["reclaimable"])
    if args.json:
        payload["volumes"] = [v.to_dict() for v in planner.volume_report(home=home)]
        print(json.dumps(payload, ensure_ascii=False))
        return EXIT_OK
    from dataclasses import replace
    plan = replace(plan, items=tuple(replace(original, reclaimable=row["reclaimable"],
                                            reason=row["reason"])
                                     for original, row in zip(plan.items, payload["items"])),
                   total_bytes=payload["total_bytes"])
    volumes = planner.volume_report(home=home)
    print("Volume:")
    print(planner.format_volumes(volumes))
    print("")
    print("Candidatos à quarentena (somente leitura):")
    print(planner.format_report(plan))
    print("")
    print("Quarentena mantém o espaço ocupado no volume até a remoção definitiva.")
    print("Para mover de forma reversível: folego disk quarantine <caminho> --confirmar")
    return EXIT_OK


def _cmd_disk_usage(args) -> int:
    from .actions.disk.usage import inventory
    result = inventory(args.directory)
    known = result["quality"] != "unknown"
    if args.json:
        _emit_machine({"ok": known, "effect": "none", **result})
    else:
        print(f"Pasta: {result['directory']}")
        if known:
            print(f"Espaço observado: {planner.fmt_bytes(result['allocated_bytes'])} · "
                  f"{result['scanned_entries']} entradas lidas")
            for item in result["items"]:
                print(f"  {item['name']!r} · {planner.fmt_bytes(item['allocated_bytes'])}"
                      + (" · leitura parcial" if item["partial"] else ""))
            if result["total_items"] > len(result["items"]):
                print(f"Exibindo {len(result['items'])} de {result['total_items']} itens medidos.")
            print("Blocos compartilhados podem aparecer mais de uma vez.")
        if result["reason"]:
            print(f"Leitura {'parcial' if known else 'indisponível'} · {result['reason']}")
    return EXIT_OK if known else EXIT_REFUSED


def _cmd_quarantine(args) -> int:
    # toda mutação confirmada passa pelo coordenador (intenção antes do
    # rename); a recusa de flag mora na ponte, uma porta só para CLI e GUI
    reviewed_plan = None
    if getattr(args, "reviewed_plan", None):
        from .orchestration.models import ActionPlan, ValidationError
        try:
            reviewed_plan = ActionPlan.from_dict(json.loads(args.reviewed_plan))
        except (ValueError, TypeError, ValidationError) as exc:
            return _emit_gate_refusal(args, "quarantine", f"plano revisado inválido: {exc}")
    run = disk_coordinated.quarantine(
        coordinator=_disk_coordinator(), confirm=args.confirmar,
        book=_quarantine(), path=args.target, reviewed_plan=reviewed_plan)
    if run.result is None:
        if run.verdict is not None and run.verdict.ok:
            if not _emit_success(args, "quarantine", {
                    **dict(run.verdict.effects), "operation_id": run.verdict.operation_id,
                    "queried": True}):
                print(f"resultado já registrado: {run.verdict.operation_id}")
            return EXIT_OK
        # porta fechada (trava entre processos, diário corrompido): nada rodou
        # e o diário não ganhou operação
        code = _door_refused(run)
        _emit_failure(args, "quarantine", run, code)
        return code
    uncertain = _emit_uncertain(args, 'quarantine', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        code = EXIT_NEEDS_CONFIRM if not args.confirmar else \
            EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED, EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "quarantine", run, code)
        return code
    entry = result.entry
    if _emit_success(args, "quarantine", {"entry_id": entry.entry_id,
                                          "operation_id": run.verdict.operation_id,
                                          "bytes": entry.bytes,
                                          "original": entry.original,
                                          "stored": entry.stored}):
        return EXIT_OK
    print(f"quarentena: {entry.entry_id}")
    print(f"   de:   {entry.original}")
    print(f"   para: {entry.stored}")
    print(f"   {planner.fmt_bytes(entry.bytes)} recuperáveis · reverta com "
          f"folego disk restore {entry.entry_id} --confirmar")
    return EXIT_OK


def _cmd_restore(args) -> int:
    run = disk_coordinated.restore(
        coordinator=_disk_coordinator(), confirm=args.confirmar,
        book=_quarantine(), entry_id=args.target)
    if run.result is None:
        code = _door_refused(run)
        _emit_failure(args, "restore", run, code)
        return code
    uncertain = _emit_uncertain(args, 'restore', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        code = EXIT_NEEDS_CONFIRM if not args.confirmar else \
            EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED, EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "restore", run, code)
        return code
    entry = result.entry
    if _emit_success(args, "restore", {
            "entry_id": str(args.target),
            "bytes": entry.bytes if entry is not None else 0,
            "restored_to": entry.original if entry is not None else ""}):
        return EXIT_OK
    print(f"restaurado: {args.target}")
    return EXIT_OK


def _cmd_purge(args) -> int:
    run = disk_coordinated.purge(
        coordinator=_disk_coordinator(), confirm=args.confirmar,
        irreversible=args.irreversivel, book=_quarantine(), entry_id=args.target)
    if run.result is None:
        code = _door_refused(run)
        _emit_failure(args, "purge", run, code)
        return code
    uncertain = _emit_uncertain(args, 'purge', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        code = (EXIT_NEEDS_CONFIRM if not (args.confirmar and args.irreversivel)
                else EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED,
                                         EXIT_REFUSED))
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "purge", run, code)
        return code
    entry = result.entry
    if _emit_success(args, "purge", {
            "entry_id": str(args.target),
            "bytes": entry.bytes if entry is not None else 0,
            "purged": entry.stored if entry is not None else ""}):
        return EXIT_OK
    print(f"purgado: {args.target}")
    return EXIT_OK


def _cmd_list(args) -> int:
    q = _quarantine()
    # o reparo de uma queda passa pela porta única (intenção no diário quando há
    # o que reparar); sem reparo pendente, listar é só leitura
    run = disk_coordinated.reconcile(coordinator=_disk_coordinator(), book=q)
    uncertain = _emit_uncertain(args, "disk.list", run)
    if uncertain is not None:
        return uncertain
    report = run.result
    if report is not None and report.problems:
        # manifesto ilegível/inconsistente: não se finge vazio nem se lista o que
        # não é confiável — a mutação fica bloqueada até o reparo humano
        reason = ("manifesto da quarentena inconsistente; mutações bloqueadas e "
                  "listagem não confiável: " + "; ".join(report.problems))
        sys.stderr.write("refused: " + reason + "\n")
        if getattr(args, "json", False):
            _emit_machine({"acao": "disk.list", "ok": False, "exit": EXIT_REFUSED,
                           "outcome": "recusa", "reason": reason})
        return EXIT_REFUSED
    if run.result is None:
        # porta fechada (trava/diário): o reparo não rodou, mas a leitura continua
        sys.stderr.write(f"aviso: reparo bloqueado: {run.verdict.reason}\n")
    elif report.manual:
        sys.stderr.write(f"aviso: {len(report.manual)} entrada(s) de quarentena "
                         f"ambígua(s), decisão manual: {', '.join(report.manual)}\n")
    entries = sorted(q.entries().values(), key=lambda e: -e.bytes)
    rows = []
    for entry in entries:
        stat = measure_tree(entry.stored) if entry.state == "stored" else None
        size = stat.bytes if stat else 0
        row = {**entry.to_dict(), "observed_bytes": size}
        rows.append(row)
        if not getattr(args, "json", False):
            print(f"{entry.entry_id} · {Path(entry.original).name} · "
                  f"{planner.fmt_bytes(size)} · {entry.state} · {entry.original}")
    if getattr(args, "json", False):
        _emit_machine({"acao": "disk.list", "ok": True, "exit": EXIT_OK,
                       "outcome": "sucesso", "entries": rows,
                       "reclaimable_bytes": q.reclaimable_bytes()})
        return EXIT_OK
    if not entries:
        print("quarentena vazia")
        return EXIT_OK
    print(f"\nem quarentena: {planner.fmt_bytes(q.reclaimable_bytes())}")
    return EXIT_OK


def _tmp_legacy_roots() -> tuple:
    """Raízes que a rota legada aceita. O default é o /tmp; o teste troca a costura."""
    return ("/tmp",)


def _tmp_legacy_mounts():
    from .core.tmpfs import read_mounts
    return read_mounts()


def _tmp_legacy_holders(root: Path):
    from .actions.tmpfs.holders import holder_index
    return holder_index(prefixes=(str(root),))


def _cmd_tmp(args) -> int:
    """Lista o que a rota legada considerava vencido — e não muta mais.

    R01/F1.1: a seleção antiga olhava só o filho direto e o `rmtree` não consultava
    holders nem montes. Até a unificação no planejador conservador (F2), esta rota
    fica somente leitura e aponta para `folego tmpfs plan/release`, que copia,
    verifica e retém em vez de apagar direto.
    """
    root = Path(args.raiz)
    try:
        resolved = root.resolve()
    except OSError:
        resolved = root
    supported = [Path(r).resolve() for r in _tmp_legacy_roots()]
    if resolved not in supported:
        sys.stderr.write(
            f"refused: {root} não é uma raiz suportada pela rota legada "
            f"({', '.join(str(s) for s in supported)}); a rota legada só lista, e a "
            "liberação real é `folego tmpfs plan` → `folego tmpfs release`\n")
        return EXIT_REFUSED
    mounts = _tmp_legacy_mounts()
    inner = [m for m, _ in mounts if m != str(resolved) and m.startswith(str(resolved) + os.sep)]
    if inner:
        sys.stderr.write(
            f"refused: há um monte dentro de {root} ({', '.join(inner)}); a rota legada "
            "não atravessa montagem — libere item por item com `folego tmpfs release`\n")
        return EXIT_REFUSED

    plan = tmpclean.plan_tmp(resolved, min_age_days=args.dias)
    holders = _tmp_legacy_holders(resolved)
    in_use = {p.path for p in plan.items
              if holders.pids_holding(p.path)}
    if not plan.items:
        print(f"{root}: nada com mais de {args.dias:g} dia(s) pertencente a você")
    else:
        print(f"{root} · {len(plan.items)} item(ns) vencidos · "
              f"{planner.fmt_bytes(plan.total_bytes)} · {len(plan.kept)} mantido(s)")
        for item in sorted(plan.items, key=lambda i: -i.bytes):
            note = ""
            if item.path in in_use:
                pids = ", ".join(str(p) for p in holders.pids_holding(item.path))
                note = f" · em uso por pid {pids}"
            print(f"  · {Path(item.path).name} · {planner.fmt_bytes(item.bytes)} · "
                  f"{item.age_days:.0f} d · {item.path}{note}")
    if holders.state != "complete":
        sys.stderr.write(
            "aviso: o índice de holders está incompleto; ausência de 'em uso' aqui "
            "não prova que o item está livre\n")

    if args.confirmar or args.irreversivel:
        sys.stderr.write(
            "refused: a exclusão direta desta rota foi desativada (F1.1): ela não "
            "consultava holders nem montes e apagava sem retenção. Nada foi alterado. "
            "Para liberar com cópia verificada e retorno pelo ledger, use "
            "`folego tmpfs plan` e `folego tmpfs release <caminho> --confirmar`\n")
        return EXIT_REFUSED
    sys.stderr.write("\ndry-run: nada alterado. Esta rota não apaga mais; use "
                     "`folego tmpfs plan` → `folego tmpfs release`\n")
    return EXIT_OK


_HANDLERS = {
    "health": lambda args: _cmd_host_health(args),
    "kernels": lambda args: _cmd_kernels(args),
    "usage": _cmd_disk_usage,
    "guide": lambda args: _cmd_host_guide(args),
    "recovery": lambda args: _cmd_ntfs_recovery(args),
    "timeline": lambda args: _cmd_host_timeline(args),
    "timeline-archive": lambda args: _cmd_timeline_archive(args),
    "crash-evidence": lambda args: _cmd_crash_evidence(args),
    "plan": _cmd_plan,
    "quarantine": _cmd_quarantine,
    "restore": _cmd_restore,
    "purge": _cmd_purge,
    "list": _cmd_list,
    "tmp": _cmd_tmp,
}


def _cmd_kernels(args):
    from .adapters.kernel_history import compare
    report = compare()
    if args.json:
        _emit_machine({"ok": report["quality"] == "ok", "effect": "none", **report})
    else:
        print(report["detail"])
    return EXIT_UNKNOWN if report["quality"] == "unknown" else EXIT_OK


def _cmd_host_health(args) -> int:
    from .adapters.host_guard import HostObserver
    from .core.collector import MetricsCollector
    from .core.host_guard import ThermalTracker, storage_lines
    from .core.battery_alerts import power_supply_status
    from .actions.power_profile_guard import PowerProfileGuard, PowerProfileError
    from dataclasses import replace
    from .adapters.display_health import DisplayProbe
    from .core.workload_history import fan_text, processor_text
    report = HostObserver(record=False).observe()
    snapshot = replace(MetricsCollector().collect(),
                       desktop=DisplayProbe(paths.sys_root()).sample(timeout=.25))
    report["thermal"] = ThermalTracker().observe(snapshot)
    report["power"] = power_supply_status(snapshot)
    try:
        report["power_guard"] = PowerProfileGuard().status(reconcile=False)
    except (PowerProfileError, OSError, ValueError) as exc:
        report["power_guard"] = {"unavailable": True, "enabled": None, "message": str(exc)}
    if args.json:
        _emit_machine({"ok": True, "outcome": "observado", **report})
    else:
        thermal = report["thermal"]
        print("Saúde do host — somente leitura")
        print(fan_text(thermal))
        if (advice := thermal.get("thermal_guard")) and advice["message"]:
            print(advice["message"])
        if detail := processor_text(thermal):
            print(detail)
        print(f"Temperatura: {thermal['sensor'] or 'fonte desconhecida'} "
              f"{thermal['current_c'] if thermal['current_c'] is not None else '—'} °C")
        print(f"Alimentação: {report['power']['message']}")
        print(f"Proteção de energia: {report['power_guard']['message']}")
        for line in storage_lines(report.get("storage", {})):
            print("Disco · " + line)
        for row in report["btrfs"]:
            print(f"Btrfs {row['id']}: "
                  + (f"corrupção {row['counters']['corruption_errs']}; tendência {row['trend']}"
                     if row['quality'] == 'ok' else f"desconhecido: {row['reason']}"))
        ntfs = report["ntfs"]
        print(f"NTFS: {ntfs.get('count_10m', '—')} aviso(s) em 10 min; "
              f"qualidade {ntfs['quality']}")
        for row in report["services"]["items"]:
            print(f"Serviço: {row['unit']} · reinícios {row.get('restarts', '—')}")
        for row in report["services"].get("churn", {}).get("items", ()):
            print(f"{row['unit']} · {row['starts']} partidas observadas em 5 min")
        print(f"Boot anterior: {report['boots'].get('previous_end', 'desconhecido')} "
              f"({report['boots'].get('reason', '')})")
        items = report['boots'].get('items', [])
        if len(items) >= 2:
            from .core.host_guard import boot_end_text, gap_text, last_discharge_text
            if end_text := boot_end_text(items[-2]):
                print(f"Registro do boot anterior: {end_text}")
            from .core.workload_history import incident_video
            if video := incident_video(items[-2]):
                print(video)
            if items[-2].get("incident"):
                print(items[-2]["incident"]["detail"])
            if items[-2].get("kernel_detail"):
                print(items[-2]["kernel_detail"])
            evidence = items[-2].get('timeline', {})
            last = evidence.get('last')
            if last:
                print(f"Última amostra daquele boot: {last['at']} · "
                      f"qualidade {evidence['quality']} · "
                      f"janela recente {evidence['recent_samples']} amostra(s)")
                if gap := gap_text(items[-2]):
                    print(gap)
            else:
                print(f"Amostras daquele boot: {evidence.get('quality', 'desconhecido')} "
                      f"({evidence.get('reason', 'sem evidência local')})")
            for item in items[:-1]:
                if change := last_discharge_text(item):
                    print(f"{item['period']} · {change}")
        print(f"Custo desta observação: {report['observer_duration_ms']:.1f} ms")
        print("Orientações: folego disk guide storage|thermal|pressure|power|ntfs|btrfs|service|reboot")
    return EXIT_OK


def _cmd_host_guide(args) -> int:
    from .core.host_guard import GUIDES
    title, guidance = GUIDES[args.issue]
    if args.json:
        _emit_machine({"ok": True, "outcome": "orientacao", "issue": args.issue,
                       "title": title, "guidance": guidance, "effect": "none"})
    else:
        print(f"{title}\n\n{guidance}")
    return EXIT_OK


def _cmd_ntfs_recovery(args) -> int:
    from .adapters.ntfs_recovery import assess_ntfs_recovery
    report = assess_ntfs_recovery(args.source, args.destination)
    if args.json:
        _emit_machine({"ok": True, "outcome": "avaliado", "effect": "none", **report})
    else:
        print("Recuperação NTFS — pré-checagem, nada alterado")
        print(f"Origem: {report['source']} · UUID {report['source_uuid'] or 'desconhecido'}")
        if report["required_free_bytes"] is not None:
            print(f"Espaço exigido no destino: {report['required_free_bytes']:,} bytes")
        for blocker in report["blockers"]:
            print(f"  · {blocker}")
        if report["can_image"]:
            print("Condições observadas para planejar a imagem; revalidar no ato da execução.")
    return EXIT_OK


def _timeline_sample_count(value):
    count = int(value)
    if not 1 <= count <= 576:
        raise argparse.ArgumentTypeError("Informe de 1 a 576 amostras")
    return count


def _cmd_host_timeline(args) -> int:
    from .adapters.host_timeline import POWER_EVENT_LABELS, read_timeline
    from .core.workload_history import fan_text, processor_text
    try:
        active_boot_id = (Path(paths.proc_root()) /
                          "sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        active_boot_id = None
    requested = getattr(args, "samples", None)
    report = read_timeline(limit=requested or 80, boot_id=args.boot_id,
                           active_boot_id=active_boot_id or None, include_rolling=True)
    from .core.diagnostic_graph import floor_report, floor_text, point
    report["cpu_floor"] = floor_report(point(r, r["boot_id"]) for r in report["samples"])
    if args.json:
        _emit_machine({"ok": report["quality"] == "ok", "outcome": "observado",
                       "effect": "none", **report})
    else:
        print(f"Histórico local: {report['quality']} · {report['reason'] or 'amostras recentes'}")
        if report["cpu_floor"]:
            print(floor_text(report["cpu_floor"]))
        evidence = (report.get("incident") or {}).get("display_events") or {}
        if evidence.get("kernel"):
            from .adapters.kernel_evidence import kernel_text
            print("Incidente preservado · " + kernel_text(evidence))
        capacity = report.get("capacity") or {}
        if capacity.get("at_limit"):
            print(f"Cota do histórico esgotada ({capacity.get('remaining_bytes', 0)} bytes restantes). "
                  "Use folego disk timeline-archive para revisar o arquivamento.")
        elif capacity.get("near_limit"):
            print(f"Histórico: {capacity['boot_files']}/{capacity['boot_files_limit']} boots ativos. "
                  "Use folego disk timeline-archive para revisar o arquivamento.")
        rolling = capacity.get("rolling") or {}
        if rolling.get("state") == "observed":
            print(f"Janela rotativa · {rolling['pages']}/{rolling['page_limit']} páginas privadas")
        from .core.workload_history import desktop_text
        for row in report["samples"][-(requested or 10):]:
            if "fan_status" in row:
                print("  " + fan_text(row))
            if clocks := processor_text({"cpu_frequency_khz": row.get("cpu_frequency_khz"),
                                         "cpu_frequency_state": row.get("cpu_frequency_state")}):
                print("  " + clocks)
            if video := desktop_text(row):
                print("  " + video)
            battery = (f" · bateria {row['battery_percent']}% ({row['battery_status']})"
                       if row.get("battery_percent") is not None else "")
            electrical = ""
            if row.get("battery_voltage_uv") is not None:
                electrical += f" · {row['battery_voltage_uv'] / 1_000_000:.3f} V"
            if row.get("battery_current_ua") is not None:
                electrical += f" · corrente |{row['battery_current_ua'] / 1_000_000:.3f}| A"
            if row.get("battery_power_uw") is not None:
                electrical += f" · potência {row['battery_power_uw'] / 1_000_000:.2f} W"
            external = (f" · energia externa {'sim' if row['external_power_online'] else 'não'}"
                        if row.get("external_power_online") is not None else "")
            events = (row.get("power_events") or ()) if row.get("schema") == 2 else ()
            event_text = "".join(f" · {POWER_EVENT_LABELS[event]}" for event in events)
            print(f"  {row['at']} · RAM {row['mem_available_kb']} KiB · "
                  f"PSI memória {row['psi_mem_avg10']}% · "
                  f"PSI I/O {row['psi_io_avg10']}% · "
                  f"temperatura {row['temperature_c']} °C{battery}{electrical}{external}{event_text}")
    return EXIT_OK


def _cmd_timeline_archive(args) -> int:
    from .actions.disk import timeline_archive
    from .orchestration import ActionPlan

    folder = paths.host_timeline_dir()
    try:
        if args.confirmar or args.plan:
            if not args.confirmar or not args.plan or args.boot_id:
                raise ValueError("use --plan com o JSON da revisão e --confirmar")
            plan = ActionPlan.from_dict(json.loads(args.plan))
            result = timeline_archive.archive(folder, plan, _disk_coordinator())
            if args.json:
                _emit_machine({**result.to_dict(), "ok": result.outcome == Outcome.OK})
            else:
                print(f"{result.reason} · operação {result.operation_id}")
                if result.outcome == Outcome.OK:
                    print(f"Consulta: folego disk timeline --boot-id {plan.params['boot_id']}")
            return EXIT_BY_OUTCOME[result.outcome]
        if args.boot_id:
            plan = timeline_archive.review(folder, args.boot_id)
            if args.json:
                _emit_machine(plan.to_dict())
            else:
                print(f"Boot {args.boot_id} · {plan.target.detail['stat'][2]} bytes")
                print(f"Destino: {plan.params['archive']}")
                print("Peça a revisão com --json e use o JSON com --plan e --confirmar.")
        else:
            candidates = timeline_archive.candidates(folder)
            if args.json:
                _emit_machine({"ok": True, "items": candidates})
            else:
                for row in candidates:
                    print(f"{row['boot_id']} · {planner.fmt_bytes(row['bytes'])}")
                print("Selecione um boot anterior para revisar o arquivamento.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _emit_gate_refusal(args, timeline_archive.ACTION, str(exc))
    return EXIT_OK


def _emit_machine(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))


def _protection_checker():
    from .core.process_protection import snapshot_checker
    return snapshot_checker()


def _reaper(protected_fn=None):
    from .actions.orphans.reaper import Reaper
    if protected_fn is None:
        from .core.process_protection import ProcessProtection
        protected_fn = ProcessProtection()
    return Reaper(audit=AuditLog(), protected_fn=protected_fn)


def _session_error(args, action: str, exc: Exception,
                   code: int = EXIT_REFUSED) -> int:
    message = str(exc)
    sys.stderr.write(f"refused: {message}\n")
    if getattr(args, "json", False):
        _emit_machine({"acao": action, "ok": False, "exit": code,
                       "reason": message})
    return code


def _session_ok(args, action: str, payload: dict, human: str) -> int:
    if getattr(args, "json", False):
        _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                       **payload})
    else:
        print(human)
    return EXIT_OK


def _rss(rss_kb: int) -> str:
    return planner.fmt_bytes(rss_kb * 1024)


def _cmd_performance(args) -> int:
    import time
    from . import paths
    from .core import perf_model, perf_rules
    rules_path = paths.performance_rules_path()
    if args.sub in ("rules", "set"):
        try:
            modes = perf_rules.load_modes(rules_path)
            if args.sub == "set":
                if args.rule not in perf_rules.BY_ID or args.mode is None:
                    sys.stderr.write("uso: folego performance set <regra> off|suggest|assisted|automatic\n")
                    return EXIT_REFUSED
                modes[args.rule] = args.mode
                perf_rules.save_modes(rules_path, modes)
        except (perf_rules.PolicyError, OSError) as exc:
            sys.stderr.write(f"Modo Desempenho desligado: {exc}\n")
            return EXIT_REFUSED
        for rule in perf_rules.RULES:
            print(f"{modes[rule.id]:<8} {rule.id:<18} {rule.title} — {rule.closer}")
        return EXIT_OK
    if args.sub in ("bridges", "bridge-stop"):
        return _performance_bridges(args)
    if args.sub in ("auto", "watch", "resume", "snooze", "install", "uninstall", "auto-off", "auto-on"):
        return _performance_auto(args)
    collector = scan.collector_for()
    collector.collect()
    time.sleep(1.0)  # CPU fractions exist only across two samples
    snapshot = collector.collect()
    view = perf_model.observe(snapshot, protected_fn=_protection_checker())
    act = view.activity
    if args.sub == "protect":
        group = next((g for g in view.groups if g.unit == args.unit), None)
        by_pid = {p.pid: p for p in snapshot.procs}
        members = [by_pid[pid] for pid in group.pids if pid in by_pid] if group else []
        if not members:
            sys.stderr.write("unit não encontrada na observação atual\n")
            return EXIT_REFUSED
        root = min(members, key=lambda p: p.starttime)
        if not args.confirmar:
            sys.stderr.write(f"dry-run: protegeria o app {root.comm!r} sempre; use --confirmar\n")
            return EXIT_NEEDS_CONFIRM
        try:
            item = ExclusionList().add("app", root.comm)
        except ExclusionError as exc:
            sys.stderr.write(f"exclusão não gravada: {exc}\n")
            return EXIT_REFUSED
        print(json.dumps({"ok": True, "outcome": "sucesso", "exclusion_id": item.exclusion_id,
                          "app": root.comm, "reason": f"{root.comm} protegido sempre"},
                         ensure_ascii=False)
              if args.json else f"{root.comm} protegido sempre (exclusão {item.exclusion_id})")
        return EXIT_OK
    if args.sub == "close":
        return _performance_close(args, collector, snapshot, view, rules_path)
    if args.sub == "plan":
        try:
            modes = perf_rules.load_modes(rules_path)
        except perf_rules.PolicyError as exc:
            sys.stderr.write(f"Modo Desempenho desligado: {exc}\n")
            return EXIT_REFUSED
        items = perf_rules.plan(view, snapshot.procs, modes, perf_rules.ConditionTracker(),
                                time.monotonic())
        if args.json:
            print(json.dumps([s.__dict__ for s in items], indent=2, ensure_ascii=False))
            return EXIT_OK
        for item in items:
            print(f"{item.title}: {item.label} · {_rss(item.rss_kb)} · {item.reason}"
                  f" · espera {item.need_s:.0f} s · {item.action}")
        if not items:
            print("nenhuma sugestão agora")
        print("somente sugestão: a espera só é provada por observação contínua (aba desempenho);"
              " nada é fechado")
        return EXIT_OK
    if args.json:
        print(json.dumps({
            "load": act.load, "agent_cpu": act.cpu_frac, "projects": sorted(act.projects),
            "mem_available_kb": view.mem_available_kb, "mem_total_kb": view.mem_total_kb,
            "psi_memory_some_avg60": view.pressure.some_avg60 if view.pressure else None,
            "psi_cpu_some_avg60": view.pressure_cpu.some_avg60 if view.pressure_cpu else None,
            "reclaimable_kb": view.reclaimable_kb(),
            "groups": [dict(unit=g.unit, label=g.label, state=g.state, reason=g.reason,
                            procs=g.procs, rss_kb=g.rss_kb, cpu_frac=g.cpu_frac,
                            in_use=view.in_use.get(g.unit))
                       for g in view.groups]}, indent=2))
        return EXIT_OK
    psi = f"{view.pressure.some_avg60:.2f}%" if view.pressure else "indisponível"
    psi_cpu = f"{view.pressure_cpu.some_avg60:.2f}%" if view.pressure_cpu else "indisponível"
    avail = _rss(view.mem_available_kb) if view.mem_available_kb is not None else "?"
    print(f"carga nas árvores de agentes: {act.load} · projetos: {len(act.projects)}"
          f" · RAM disponível {avail} · PSI 60 s: memória {psi}, CPU {psi_cpu}")
    top = " · ".join(f"{g.label} {g.cpu_frac:.0f}%" for g in view.top_cpu())
    if top:
        print(f"CPU por aplicativo (100% = 1 núcleo) · {top}")
    names = {perf_model.AGENT: "agente", perf_model.PROTECTED: "protegido",
             perf_model.OBSERVED: "observado"}
    for g in view.groups:
        if g.rss_kb < 20 * 1024:
            continue
        cpu = "?" if g.cpu_frac is None else f"{g.cpu_frac:.0f}%"
        using = view.in_use.get(g.unit)
        print(f"  {names[g.state]:<10} {_rss(g.rss_kb):>9} {cpu:>5} {g.procs:>3} proc · "
              f"{g.label} — {g.reason}" + (f" · em uso: {using}" if using else ""))
    print(f"observado sem agente: {_rss(view.reclaimable_kb())} · nenhuma ação é executada")
    return EXIT_OK


def _performance_bridges(args) -> int:
    from .actions.orphans.reaper import Reaper
    from .actions.performance import bridges as bridge_actions
    from .core import mcp_bridges
    from .core.sessions import read_boot_id
    collector = scan.collector_for()

    def current():
        return mcp_bridges.scan(collector.collect().procs, peers=mcp_bridges.socket_peers())

    items = current()
    if args.sub == "bridges":
        rows = []
        for b in items:
            ok, why = mcp_bridges.stoppable(b, items)
            rows.append(dict(pid=b.pid, client=b.client, client_pid=b.client_pid, endpoint=b.endpoint,
                             started=b.starttime, connected=b.connected, status=b.status,
                             rss_kb=b.rss_kb, stoppable=ok, why=why,
                             members=[m.pid for m in b.members]))
        if args.json:
            print(json.dumps(rows, indent=2, ensure_ascii=False))
            return EXIT_OK
        for row in rows:
            print(f"pid {row['pid']} · {row['client']} ({row['client_pid']}) → {row['endpoint']} · "
                  f"{row['status']} · {_rss(row['rss_kb'])} · "
                  + ("pode finalizar: " if row["stoppable"] else "manter: ") + row["why"])
        if not rows:
            print("nenhuma ponte MCP (mcp-remote) em execução")
        return EXIT_OK

    def answer(outcome, reason, code, **extra):
        payload = dict(acao="performance-bridge-stop", ok=outcome == "sucesso", outcome=outcome,
                       reason=reason, exit=code, pid=args.pid, **extra)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            (sys.stdout if code == EXIT_OK else sys.stderr).write(f"{outcome}: {reason}\n")
        return code

    bridge = next((b for b in items if b.pid == args.pid), None)
    if bridge is None:
        return answer("recusa", "ponte não encontrada na observação atual", EXIT_REFUSED)
    ok, why = mcp_bridges.stoppable(bridge, items)
    if not ok:
        return answer("recusa", why, EXIT_REFUSED)
    if not args.confirmar:
        return answer("recusa", f"dry-run: finalizaria a ponte {bridge.pid} de {bridge.client} "
                      f"({why}); use --confirmar", EXIT_NEEDS_CONFIRM)
    plan = bridge_actions.plan_for(bridge, boot_id=read_boot_id())
    verdict = bridge_actions.execute(plan, scan=current, reaper=Reaper(follow_up_s=5.0), confirm=True)
    code = {"sucesso": EXIT_OK, "parcial": EXIT_PARTIAL, "recusa": EXIT_REFUSED}.get(
        str(verdict.outcome), EXIT_UNKNOWN)
    return answer(str(verdict.outcome), verdict.reason or "", code, operation_id=verdict.operation_id,
                  health=dict(verdict.effects.get("health", {})))


def _performance_auto(args) -> int:
    import time
    from .actions.performance import auto
    from .core import perf_auto
    if args.sub == "watch":
        result = auto.watch(interval=max(2.0, args.intervalo), cycles=args.ciclos)
        if not result["ok"]:
            sys.stderr.write(result["reason"] + "\n")
            return EXIT_REFUSED
        return EXIT_OK
    if args.sub in ("install", "uninstall"):
        if not args.confirmar:
            sys.stderr.write(f"dry-run: {args.sub} {auto.UNIT}; use --confirmar\n")
            return EXIT_NEEDS_CONFIRM
        try:
            result = (auto.install if args.sub == "install" else auto.uninstall)(confirmed=True)
        except ValueError as exc:
            sys.stderr.write(f"{exc}\n")
            return EXIT_REFUSED
        print(json.dumps(result) if args.json else f"{args.sub}: {result['unit']}")
        return EXIT_OK
    store = auto.state_store()
    try:
        if args.sub in ("auto-off", "auto-on"):
            with store.update() as state:
                state.paused = args.sub == "auto-off"
                state.announced.clear()
            text = ("automático desligado: nada será fechado sozinho" if args.sub == "auto-off"
                    else "automático ligado: volta a avaliar no próximo ciclo")
            print(json.dumps({"ok": True, "outcome": "sucesso", "reason": text}, ensure_ascii=False)
                  if args.json else text)
            return EXIT_OK
        if args.sub == "resume":
            with store.update() as state:
                state.breaker, state.failures = "", 0
            text = "disjuntor fechado: o automático volta a avaliar no próximo ciclo"
            print(json.dumps({"ok": True, "outcome": "sucesso", "reason": text}, ensure_ascii=False)
                  if args.json else text)
            return EXIT_OK
        if args.sub == "snooze":
            if not args.rule or not args.unit:
                sys.stderr.write("uso: folego performance snooze <regra> --unit U\n")
                return EXIT_REFUSED
            with store.update() as state:
                state.snoozed[perf_auto.key_of(args.rule, args.unit)] = time.time() + perf_auto.SNOOZE_S
                state.announced.pop(perf_auto.key_of(args.rule, args.unit), None)
            print(json.dumps({"ok": True, "outcome": "sucesso", "snoozed_s": perf_auto.SNOOZE_S,
                              "reason": f"adiado por {perf_auto.SNOOZE_S / 60:.0f} min"},
                             ensure_ascii=False) if args.json
                  else f"adiado por {perf_auto.SNOOZE_S / 60:.0f} min")
            return EXIT_OK
        state = store.read()
    except perf_auto.AutoStateError as exc:
        sys.stderr.write(f"automático desligado: {exc}\n")
        return EXIT_REFUSED
    if args.json:
        print(json.dumps(state.to_dict(), indent=2, ensure_ascii=False))
        return EXIT_OK
    print("automático: " + ("desligado pelo usuário" if state.paused else "ligado"))
    print("disjuntor: " + (state.breaker or "fechado"))
    last = state.last
    if last:
        print(f"último ciclo: gatilho {last.get('trigger') or 'nenhum'}")
        for item in last.get("waiting", []):
            print(f"  {item['label']} ({item['rule']}): {item['why']}")
    for item in state.history[-5:]:
        print(f"  {time.strftime('%d/%m %H:%M', time.localtime(item['ts']))} {item['label']}: {item['outcome']}")
    return EXIT_OK


def _performance_close(args, collector, snapshot, view, rules_path) -> int:
    import time
    from pathlib import Path
    from . import paths
    from .actions.performance import executor
    from .core import perf_model, perf_rules, procfs
    from .core.process_protection import snapshot_checker
    from .core.sessions import read_boot_id

    def answer(outcome, reason, code, **extra):
        payload = dict(acao="performance-close", ok=outcome == "sucesso", outcome=outcome,
                       reason=reason, exit=code, rule=args.rule, unit=args.unit, **extra)
        if args.json:
            print(json.dumps(payload, ensure_ascii=False))
        else:
            (sys.stdout if code == EXIT_OK else sys.stderr).write(f"{outcome}: {reason}\n")
        return code

    try:
        modes = perf_rules.load_modes(rules_path)
    except perf_rules.PolicyError as exc:
        return answer("recusa", f"Modo Desempenho desligado: {exc}", EXIT_REFUSED)
    rule = perf_rules.BY_ID.get(args.rule)
    group = next((g for g in view.groups if g.unit == args.unit), None)
    if rule is None or group is None:
        return answer("recusa", "regra ou unit não encontrada na observação atual", EXIT_REFUSED)
    if modes[rule.id] not in perf_rules.CLOSING_MODES:
        return answer("recusa", f"regra {rule.id} não está em modo assistido", EXIT_REFUSED)
    ok, why = perf_rules.condition(rule, group, snapshot.procs, view.in_use)
    if not ok:
        return answer("recusa", f"condição não vale: {why}", EXIT_REFUSED)
    suggestion = perf_rules.Suggestion(rule.id, rule.title, rule.kind, group.unit, group.label,
                                       group.rss_kb, why, rule.closer, True, 0.0, rule.idle_s,
                                       modes[rule.id], rule.channel, group.pids)
    plan = executor.plan_for(suggestion, snapshot.procs, boot_id=read_boot_id())
    if not args.confirmar:
        return answer("recusa", f"dry-run: {rule.closer} em {group.label} "
                      f"({_rss(group.rss_kb)}); use --confirmar", EXIT_NEEDS_CONFIRM)

    def observe():
        time.sleep(1.0)
        fresh = collector.collect()
        return (perf_model.observe(fresh, protected_fn=snapshot_checker()), fresh.procs,
                perf_rules.load_modes(rules_path))

    root = Path(paths.proc_root())
    verdict = executor.execute(plan, observe=observe, read_proc=lambda pid: procfs.read_proc(root, pid),
                               confirm=True)
    code = {"sucesso": EXIT_OK, "parcial": EXIT_PARTIAL, "recusa": EXIT_REFUSED}.get(
        str(verdict.outcome), EXIT_UNKNOWN)
    return answer(str(verdict.outcome), verdict.reason or "", code,
                  operation_id=verdict.operation_id, effects=dict(verdict.effects))


def _session_run(args) -> int:
    """Launch a command under a session; the child survives a lost launcher.

    `start_new_session=True` gives the child its own session, so Ctrl-C/SIGHUP
    that reaches this launcher does not take a useful build with it. The session
    heartbeat is renewed while the launcher lives; if it disappears, the record
    becomes `heartbeat_lost` and an explicit keep-active promise still protects
    the child. No signal is sent to the child by the launcher.
    """
    argv = list(args.argv)
    if argv and argv[0] == "--":
        argv = argv[1:]
    if not argv:
        return _session_error(
            args, "session.run",
            SessionError("informe o comando após --"), EXIT_NEEDS_CONFIRM)
    store = SessionRegistry()
    manifest = None
    if args.rechecks and (args.ram_mib is None or args.disk_mib is None):
        return _session_error(args, "session.run", SessionError("--rechecks exige --ram-mib e --disk-mib"))
    if args.ram_mib is not None or args.disk_mib is not None:
        from .actions import workload
        try:
            child, session, manifest = workload.launch(args, argv, store)
        except (OSError, ValueError, KeyError, TypeError, SessionError, subprocess.SubprocessError) as exc:
            return _session_error(args, "session.run", exc)
    else:
        try:
            from .safely.jobtemp import prepare_job_environment
            env = prepare_job_environment()
            manifest = env["FOLEGO_RUN_MANIFEST"]
            child = subprocess.Popen(
                [sys.executable, "-m", "folego.process.job_child", manifest, "--", *argv],
                start_new_session=True, env=env)
        except OSError as exc:
            return _session_error(args, "session.run",
                                  SessionError(f"não foi possível iniciar: {exc}"),
                                  EXIT_FAILED)
        try:
            session = store.register_child(child, project=args.project,
                                     label=args.label, keep_active=args.keep_active)
        except SessionError as exc:
            # O filho já existe; não deixamos um processo sem registro protetor.
            # SIGTERM e espera curta, sem escalada automática.
            try:
                child.terminate()
            except ProcessLookupError:
                pass
            try:
                child.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                sys.stderr.write(f"aviso: pid {child.pid} continua ativo; "
                                 f"escalada não é automática\n")
            return _session_error(args, "session.run", exc)

    protect = "sim" if session.keep_active else "não"
    sys.stderr.write(
        f"sessão {session.session_id} · pid {child.pid} · estado {session.state} "
        f"· manter ativo: {protect}\n")
    interval = args.heartbeat
    if interval is None:
        interval = max(1.0, min(30.0, store.policy.heartbeat_ttl_s / 3.0))
    interval = max(0.05, float(interval))
    last_beat = time.monotonic()
    beat_errors = False
    guard = None
    next_check = last_beat + 20
    advisory = "ready"
    if args.ram_mib is not None:
        guard = workload.RunningGuard((session.session_id, child.pid), args.destination)
    try:
        while True:
            code = child.poll()
            if code is not None:
                break
            now = time.monotonic()
            if guard is not None and now >= next_check:
                report = guard.check()
                next_check = time.monotonic() + workload.RECHECK_S
                if report["decision"] != advisory and report["reasons"] != ["Aguardando segunda leitura estável"]:
                    advisory = report["decision"]
                    detail = " · ".join(report["reasons"]) or "duas leituras estáveis"
                    action = "margem recuperada" if advisory == "ready" else "adie o próximo lote"
                    sys.stderr.write(f"Fôlego · {action} · {detail}\n")
            if now - last_beat >= interval:
                try:
                    store.heartbeat(session.session_id)
                    beat_errors = False
                except SessionError as exc:
                    if not beat_errors:
                        sys.stderr.write(f"aviso: heartbeat falhou: {exc}\n")
                        beat_errors = True
                last_beat = now
            time.sleep(0.1)
    except KeyboardInterrupt:
        try:
            store.disconnect(session.session_id)
        except SessionError:
            pass
        sys.stderr.write(
            f"launcher interrompido: a sessão {session.session_id} foi marcada "
            f"como desconectada; pid {child.pid} continua ativo\n")
        return EXIT_UNKNOWN

    if manifest is not None:
        from .safely.jobtemp import finish_job
        try:
            if not finish_job(manifest, child.pid, certain=True, maintain=True):
                sys.stderr.write("Encerramento do temporário sem confirmação; material preservado.\n")
        except (ValueError, OSError) as exc:
            sys.stderr.write(f"Temporários preservados: {exc}\n")
    reason = (f"processo filho saiu com código {code}" if code >= 0
              else f"processo filho terminou pelo sinal {-code}")
    try:
        store.end(session.session_id, reason=reason)
    except SessionError as exc:
        sys.stderr.write(f"aviso: não foi possível encerrar a sessão: {exc}\n")
    return 0 if code == 0 else (code if code > 0 else 128 + (-code))


def _cmd_session(args) -> int:
    action = f"session.{args.sub}"
    try:
        if args.sub in ("capacity", "checkpoint"):
            from .actions import workload
            try:
                if args.sub == "checkpoint":
                    result = workload.checkpoint(args)
                else:
                    with workload.admission(args) as report:
                        result = report
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result = {"decision": "unknown", "reasons": [str(exc)], "retry_after_s": 20}
            if (not args.json and (advice := result.get("thermal_guard"))
                    and advice["band"] == "watch"):
                print(advice["message"], file=sys.stderr)
            print(json.dumps(result, ensure_ascii=False) if args.json else
                  " · ".join([result["decision"], *workload.admission_details(result)]))
            return EXIT_OK if result["decision"] == "ready" else EXIT_REFUSED
        if args.sub == "run":
            return _session_run(args)
        if args.sub == "start":
            item = SessionRegistry().register(
                args.pid, project=args.project, label=args.label,
                keep_active=args.keep_active)
            protect = "sim" if item.keep_active else "não"
            return _session_ok(
                args, action, {"session": item.to_dict()},
                f"sessão {item.session_id} · pid {item.pid} · estado {item.state} "
                f"· manter ativo: {protect}")
        if args.sub == "list":
            items = SessionRegistry().snapshot()
            if args.json:
                return _session_ok(args, action,
                                   {"sessions": [item.to_dict() for item in items]},
                                   "")
            if not items:
                print("nenhuma sessão registrada (registro opt-in: nada observado "
                      "foi inferido como sessão)")
                return EXIT_OK
            for item in items:
                protect = " · manter ativo" if item.keep_active else ""
                project = f" · {item.project}" if item.project else ""
                label = item.label or "(sem rótulo)"
                print(f"{item.session_id} · pid {item.pid} · {item.state} · "
                      f"{label}{project}{protect}")
            return EXIT_OK
        if args.sub == "heartbeat":
            item = SessionRegistry().heartbeat(args.session_id)
            return _session_ok(args, action, {"session": item.to_dict()},
                               f"sessão {item.session_id} · estado {item.state}")
        if args.sub == "disconnect":
            item = SessionRegistry().disconnect(args.session_id)
            return _session_ok(args, action, {"session": item.to_dict()},
                               f"sessão {item.session_id} · estado {item.state} "
                               f"(processo não foi sinalizado)")
        if args.sub == "end":
            item = SessionRegistry().end(args.session_id)
            return _session_ok(args, action, {"session": item.to_dict()},
                               f"sessão {item.session_id} · estado {item.state} "
                               f"(processo não foi sinalizado)")
        if args.sub == "artifact":
            artifact = SessionRegistry().add_artifact(
                args.session_id, args.path, kind=args.kind,
                size_bytes=args.size_bytes, ttl_days=args.dias)
            return _session_ok(args, action, {"artifact": artifact.to_dict()},
                               f"artefato {artifact.path} · expira em "
                               f"{artifact.expires_at or 'nunca'}")
        if args.sub == "expired":
            artifacts = SessionRegistry().expired_artifacts()
            if args.json:
                return _session_ok(
                    args, action,
                    {"artifacts": [item.to_dict() for item in artifacts]}, "")
            if not artifacts:
                print("nenhum artefato vencido (nada foi apagado)")
            for item in artifacts:
                print(f"{item.path} · {item.kind} · vencido em {item.expires_at}")
            return EXIT_OK
    except SessionError as exc:
        code = EXIT_UNKNOWN if "ilegível" in str(exc) else EXIT_REFUSED
        return _session_error(args, action, exc, code)
    return _session_error(args, action, SessionError("subcomando desconhecido"))


def _cmd_exclusions(args) -> int:
    action = f"exclusions.{args.sub}"
    try:
        ledger = ExclusionList()
        if args.sub == "list":
            items = ledger.list()
            if args.json:
                return _session_ok(
                    args, action, {"exclusions": [item.to_dict() for item in items]},
                    "")
            if not items:
                print("nenhuma exclusão registrada")
            for item in items:
                protect = " · manter ativo" if item.keep_active else ""
                print(f"{item.exclusion_id} · {item.kind}:{item.value}{protect}")
            return EXIT_OK
        if args.sub == "add":
            item = ledger.add(args.kind, args.value,
                              keep_active=args.keep_active)
            protect = " · manter ativo" if item.keep_active else ""
            return _session_ok(
                args, action, {"exclusion": item.to_dict()},
                f"exclusão {item.exclusion_id} · {item.kind}:{item.value}{protect}")
        if args.sub == "remove":
            removed = ledger.remove(args.exclusion_id)
            if not removed:
                return _session_error(
                    args, action,
                    ExclusionError(f"exclusão {args.exclusion_id} não encontrada"))
            return _session_ok(args, action,
                               {"removed": args.exclusion_id, "exclusion_id":
                                args.exclusion_id},
                               f"exclusão {args.exclusion_id} removida")
    except ExclusionError as exc:
        code = EXIT_UNKNOWN if "ilegível" in str(exc) else EXIT_REFUSED
        return _session_error(args, action, exc, code)
    return _session_error(args, action,
                          ExclusionError("subcomando desconhecido"))


def _parse_limit_rows(rows) -> dict:
    limits = {}
    for row in rows:
        key, separator, raw = row.partition("=")
        if not separator or not key:
            raise GrantError(f"limite inválido: {row!r} (use CHAVE=JSON)")
        try:
            limits[key] = json.loads(raw)
        except ValueError as exc:
            raise GrantError(f"limite {key!r} não é JSON: {raw!r}") from exc
    return limits


def _automation_payload(config, grants, now=None) -> dict:
    now = time.time() if now is None else now
    active = [grant for grant in grants if grant.active(now)]
    return {
        "mode": config.mode,
        "preset": config.preset,
        "paused": config.paused,
        "updated_at": config.updated_at,
        "grants_total": len(grants),
        "grants_active": len(active),
        "automation_actions": list(FIRST_AUTOMATION_ACTIONS),
        "active_grants": [grant.to_dict() for grant in active],
    }


def _cmd_operation(args) -> int:
    from .orchestration.journal import Journal, CorruptJournal
    state = None
    try:
        state = Journal().state_of(args.operation_id)
        result = state.result if state is not None else None
        outcome = result.outcome if result is not None else Outcome.UNKNOWN
        reason = (result.reason if result is not None else
                  "intenção sem resultado; reconciliação pendente; não repetir" if state is not None
                  else "ID não encontrado; ausência de efeito não comprovada")
    except (OSError, CorruptJournal) as exc:
        outcome, reason = Outcome.UNKNOWN, f"histórico não comprovado: {exc}"
    code = EXIT_BY_OUTCOME[outcome]
    payload = {"acao": "operation.query", "operation_id": args.operation_id,
               "ok": outcome is Outcome.OK, "exit": code, "outcome": str(outcome),
               "reason": reason, "state": state.to_dict() if state is not None else None}
    if args.json:
        _emit_machine(payload)
    else:
        print(f"{args.operation_id} · {outcome} · {reason or 'resultado registrado'}")
    return code


def _cmd_grant(args) -> int:
    action = f"grant.{args.sub}"
    try:
        store = GrantStore()
        if args.sub == "list":
            items = store.list()
            if getattr(args, "json", False):
                _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                               "outcome": "sucesso",
                               "grants": [item.to_dict() for item in items]})
            elif not items:
                print("nenhum grant registrado (automação desligada)")
            else:
                now = time.time()
                for item in items:
                    state = "ativo" if item.active(now) else "inativo/revogado"
                    print(f"{item.grant_id} · {item.action} · {state} · "
                          f"limites {dict(item.limits)}")
            return EXIT_OK
        if args.sub == "add":
            from .orchestration.models import ResourceIdentity, ValidationError
            try:
                resources = tuple(ResourceIdentity.from_dict(json.loads(raw)) for raw in args.resource)
            except (ValueError, TypeError, ValidationError) as exc:
                raise GrantError(f"identidade de recurso inválida: {exc}") from exc
            grant = store.add(args.action, _parse_limit_rows(args.limit),
                              ttl_s=args.ttl, resources=resources)
            return _session_ok(
                args, action, {"outcome": "sucesso", "grant": grant.to_dict()},
                f"grant {grant.grant_id} criado para {grant.action} · "
                f"limites {dict(grant.limits)}")
        if args.sub == "revoke":
            grant = store.revoke(args.grant_id)
            return _session_ok(
                args, action, {"outcome": "sucesso", "grant": grant.to_dict()},
                f"grant {grant.grant_id} revogado; o registro permanece")
    except GrantError as exc:
        code = EXIT_UNKNOWN if "ilegível" in str(exc) else EXIT_REFUSED
        return _session_error(args, action, exc, code)
    return _session_error(args, action, GrantError("subcomando desconhecido"),
                          EXIT_NEEDS_CONFIRM)


def _cmd_automation(args) -> int:
    action = f"automation.{args.sub}"
    if args.sub == "decisions":
        # Revisar simulações não depende de config válida: o registro é evidência
        # histórica e continua legível mesmo quando o modo atual está corrompido.
        limit = min(max(0, args.limit), 500)
        records = DecisionLog().recent(limit)
        return _session_ok(
            args, action,
            {"outcome": "sucesso", "count": len(records), "decisions": records},
            "\n".join(
                f"{row['ts']} · {row['actor']} · {row['mode']}/{row['preset']} · "
                f"{row['action']} · {row['target'].get('key', '?')} · "
                f"executaria={row['would_execute']} · executado={row['executed']} · "
                f"plano {row['plan_digest'][:16]}"
                for row in records) or
            "nenhuma simulação registrada (nada foi executado)")
    try:
        store = ConfigStore()
        config = store.read()
        if args.sub == "status":
            grants = GrantStore().list()
            payload = _automation_payload(config, grants)
            return _session_ok(
                args, action, {"outcome": "sucesso", **payload},
                f"modo {config.mode} · preset {config.preset} · "
                f"{'pausado' if config.paused else 'ativo'} · "
                f"{payload['grants_active']} grant(s) ativo(s)")
        if args.sub == "mode":
            if args.mode == "automatico" and not args.confirmar:
                return _session_error(
                    args, action,
                    ConfigError("entrar no modo automático exige --confirmar"),
                    EXIT_NEEDS_CONFIRM)
            config = store.set_mode(args.mode)
            return _session_ok(
                args, action,
                {"outcome": "sucesso", **_automation_payload(
                    config, GrantStore().list())},
                f"modo {config.mode} · preset {config.preset} · "
                f"{'pausado' if config.paused else 'ativo'}")
        if args.sub == "preset":
            config = store.set_preset(args.preset)
            return _session_ok(
                args, action,
                {"outcome": "sucesso", **_automation_payload(
                    config, GrantStore().list())},
                f"preset {config.preset} · modo {config.mode}; grants não mudaram")
        if args.sub == "pause":
            config = store.set_paused(True)
            return _session_ok(
                args, action,
                {"outcome": "sucesso", **_automation_payload(
                    config, GrantStore().list())},
                "automação pausada; modo e grants preservados")
        if args.sub in ("auto-off", "auto-on"):
            with store.update() as state:
                state.paused = args.sub == "auto-off"
                state.announced.clear()
            text = ("automático desligado: nada será fechado sozinho" if args.sub == "auto-off"
                    else "automático ligado: volta a avaliar no próximo ciclo")
            print(json.dumps({"ok": True, "outcome": "sucesso", "reason": text}, ensure_ascii=False)
                  if args.json else text)
            return EXIT_OK
        if args.sub == "resume":
            config = store.set_paused(False)
            return _session_ok(
                args, action,
                {"outcome": "sucesso", **_automation_payload(
                    config, GrantStore().list())},
                f"automação retomada no modo {config.mode}")
    except (ConfigError, GrantError) as exc:
        code = EXIT_UNKNOWN if "ilegível" in str(exc) else EXIT_REFUSED
        return _session_error(args, action, exc, code)
    return _session_error(args, action, ConfigError("subcomando desconhecido"),
                          EXIT_NEEDS_CONFIRM)


def _cmd_ecosystem(args) -> int:
    adapters = default_adapters()
    if args.adapter:
        wanted = set(args.adapter)
        adapters = tuple(adapter for adapter in adapters
                         if adapter.name in wanted)
    inventory = EcosystemInventory(adapters)
    results = inventory.collect()
    if args.json:
        _emit_machine({"acao": "ecosystem.inventory", "ok": True,
                       "exit": EXIT_OK, "outcome": "sucesso",
                       **inventory.to_dict(results)})
        return EXIT_OK
    for result in results:
        state = "disponível" if result.available else "indisponível"
        print(f"{result.name} · {state} · {len(result.items)} item(ns) · "
              f"{len(result.protected)} protegido(s)")
        if result.reason:
            print(f"  {result.reason}")
        if result.error:
            print(f"  erro: {result.error}")
        for item in result.items[:10]:
            mark = " · protegido" if item.protected else ""
            print(f"  · {item.kind} {item.label}{mark} · {item.reason}")
        if len(result.items) > 10:
            print(f"  … {len(result.items) - 10} item(ns) omitido(s)")
    print("inventário somente leitura: nenhuma ferramenta, volume ou VM foi alterada")
    return EXIT_OK


def _cmd_doctor(args) -> int:
    report = doctor_mod.collect()
    if args.json:
        _emit_machine({"acao": "doctor", "ok": True, "exit": EXIT_OK,
                       "outcome": "sucesso", "healthy": report.status != "error",
                       **report.to_dict()})
        return EXIT_OK
    for check in report.checks:
        print(f"[{check.status:7}] {check.name}: {check.detail}")
    print(f"diagnóstico {report.status}: {len(report.errors)} erro(s), "
          f"{len(report.warnings)} aviso(s); nada foi alterado")
    return EXIT_OK


def _cmd_migrate(args) -> int:
    action = "migrate.deckwellness"
    try:
        plan = build_plan()
        if not plan.entries:
            if args.json:
                _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                               "outcome": "sucesso", "migrated": False,
                               "plan": plan.to_dict()})
            else:
                print("nenhum estado DeckWellness encontrado; nada a migrar")
            return EXIT_OK
        if not plan.ready:
            detail = "; ".join(error for entry in plan.conflicts
                               for error in entry.errors) or "conflito no plano"
            return _session_error(args, action, MigrationError(detail))
        if not args.confirmar:
            if args.json:
                _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                               "outcome": "sucesso", "migrated": False,
                               "plan": plan.to_dict()})
            else:
                for entry in plan.entries:
                    print(f"{entry.kind}: {entry.source} → {entry.destination} · "
                          f"{entry.files} arquivo(s) · {entry.bytes} bytes")
                print("\ndry-run: nada foi copiado nem removido. Repita com "
                      "--confirmar para copiar; a origem permanece.")
            return EXIT_OK
        apply_plan(plan, confirm=True)
        if args.json:
            _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                           "outcome": "sucesso", "migrated": True,
                           "plan": plan.to_dict()})
        else:
            for entry in plan.entries:
                print(f"copiado {entry.kind}: {entry.source} → {entry.destination}")
            print("origem preservada; rollback = continuar usando a árvore antiga")
        return EXIT_OK
    except MigrationError as exc:
        return _session_error(args, action, exc)


def _cmd_logs(args) -> int:
    action = f"logs.{args.sub}"
    log = AuditLog()
    if args.sub == "status":
        status = log.status()
        return _session_ok(
            args, action, {"outcome": "sucesso", **status},
            f"auditoria ativa {status['active_bytes']} bytes de "
            f"{status['max_bytes']} · {status['archive_count']} arquivo(s) "
            f"compactado(s), {status['archive_bytes']} bytes")
    if args.sub == "archives":
        status = log.status()
        return _session_ok(
            args, action, {"outcome": "sucesso", **status},
            "\n".join(item["path"] for item in status["archives"])
            or "nenhum arquivo de auditoria compactado")
    if args.sub == "rotate":
        if not args.confirmar:
            if args.json:
                _emit_machine({"acao": action, "ok": True, "exit": EXIT_OK,
                               "outcome": "sucesso", "rotated": False,
                               "reason": "dry-run: use --confirmar para compactar",
                               **log.status()})
            else:
                print("dry-run: a rotação ainda não aconteceu. Repita com "
                      "--confirmar para compactar o diário ativo.")
            return EXIT_OK
        try:
            result = log.rotate()
        except OSError as exc:
            return _session_error(args, action, exc, EXIT_FAILED)
        return _session_ok(
            args, action, {"outcome": "sucesso", **result},
            (f"auditoria compactada em {result['archive']}"
             if result["rotated"] else "nada a rotacionar: diário ativo vazio"))
    return _session_error(args, action, ValueError("subcomando desconhecido"),
                          EXIT_NEEDS_CONFIRM)


def _cmd_orphans(args) -> int:
    if args.forcar and not args.confirmar:
        sys.stderr.write("refused: SIGKILL é mais disruptivo que SIGTERM; use "
                         "--confirmar --forcar\n")
        return EXIT_NEEDS_CONFIRM
    min_idle = args.janela if args.ocioso is None else args.ocioso
    from .core.sessions import read_boot_id
    boot = read_boot_id()
    protection = _protection_checker()
    found = scan.scan_orphans(
        scan.collector_for(),
        tracker=OrphanTracker(min_idle_s=min_idle, protected_fn=protection),
        samples=max(2, args.amostras), window_s=args.janela, sleep=_sleep)
    if not found:
        print(f"sem órfão comprovado (janela de {args.janela:g} s, "
              f"{args.amostras} amostras)")
        print("órfão comprovado: adotado por PID 1 ou pelo supervisor da sessão, "
              "sem filhos vivos, fora da lista protegida e sem consumir CPU há "
              f"{min_idle:g} s")
        return EXIT_OK
    print(f"{len(found)} órfão(s) comprovado(s) · {_rss(sum(c.rss_kb for c in found))} "
          f"· ocioso ≥ {min_idle:g} s")
    for c in found:
        command = " ".join(c.cmdline)[:120] or "—"
        print(f"  · pid {c.pid} · {c.comm} · {_rss(c.rss_kb)} · "
              f"{c.idle_s:.0f} s sem CPU · estado {c.state} · pai {c.ppid}")
        print(f"      comando: {command}")
    if not args.confirmar:
        sys.stderr.write("\ndry-run: nenhum processo foi encerrado. Para encerrar use "
                         "--confirmar (SIGTERM) ou --confirmar --forcar (SIGKILL)\n")
        return EXIT_OK
    reaper = _reaper()
    run = _process_selection(found, reaper=reaper, boot_id=boot, force=args.forcar)
    if run.result is None or run.verdict.outcome is Outcome.UNKNOWN:
        sys.stderr.write(f"{run.verdict.reason} · operação {run.verdict.operation_id}\n")
        return EXIT_BY_OUTCOME[run.verdict.outcome]
    sent, refused, survivors = 0, 0, 0
    followed = False
    for result in run.result.results:
        if result.ok:
            sent += 1
            note = f" · {result.reason}" if result.reason else ""
            # R10/entrega 8: o sinal sair não prova encerramento — só o
            # acompanhamento observado autoriza a palavra "encerrado"
            if result.exited is True:
                print(f"encerrado: pid {result.pid} · {result.comm} saiu após o "
                      f"sinal{note}")
            elif result.exited is False:
                survivors += 1
                print(f"sinal enviado: pid {result.pid} · {result.comm} · continua "
                      f"ativo após o sinal{note}")
            else:
                print(f"sinal enviado: pid {result.pid} · {result.comm}{note}")
            followed = followed or result.exited is not None
        else:
            refused += 1
            sys.stderr.write(f"refused: pid {result.pid} · {result.reason}\n")
    if survivors or (sent and refused):
        detail = [f"{sent} sinalizado(s)"]
        if survivors:
            detail.append(f"{survivors} sobreviveu(aram) ao sinal")
        if refused:
            detail.append(f"{refused} recusado(s)")
        sys.stderr.write("resultado parcial: " + ", ".join(detail) + "\n")
    if survivors:
        sys.stderr.write("escalada não é automática: se for seguro, repita com "
                         "--confirmar --forcar (SIGKILL)\n")
    if sent and not followed:
        sys.stderr.write("sinal enviado não prova encerramento; a próxima leitura "
                         "confirma o efeito\n")
    if survivors or (sent and refused):
        return EXIT_PARTIAL
    return EXIT_BY_OUTCOME[run.verdict.outcome]


def _cmd_groups(args) -> int:
    if args.forcar and not args.confirmar:
        sys.stderr.write("refused: SIGKILL é mais disruptivo que SIGTERM; use "
                         "--confirmar --forcar\n")
        return EXIT_NEEDS_CONFIRM
    groups = (args.grupo,) if args.grupo else KILLABLE_GROUPS
    from .core.sessions import read_boot_id
    boot = read_boot_id()
    protection = _protection_checker()
    targets = group_targets(scan.collector_for().collect().procs, groups=groups,
                            protected_fn=protection)
    if not targets:
        print("nenhum grupo aberto (" + ", ".join(GROUP_LABELS[g] for g in groups) + ")")
        return EXIT_OK
    for target in targets:
        print(f"{target.label}: {len(target.members)} processo(s) · "
              f"{_rss(target.total_rss_kb)}")
        for member in target.members:
            print(f"  · pid {member.pid} · {member.comm} · {_rss(member.rss_kb)}")
    if not args.confirmar:
        sys.stderr.write("\ndry-run: nenhum processo foi encerrado. Para encerrar use "
                         "folego groups --grupo edge --confirmar (SIGTERM) ou "
                         "--confirmar --forcar (SIGKILL)\n")
        return EXIT_OK
    reaper = _reaper()
    results = []
    for target in targets:
        run = _process_selection(target.members, reaper=reaper, boot_id=boot,
                                 force=args.forcar, require_orphan=False, group=target.group)
        if run.result is None or run.verdict.outcome is Outcome.UNKNOWN:
            sys.stderr.write(f"{run.verdict.reason} · operação {run.verdict.operation_id}\n")
            if results and run.verdict.outcome is not Outcome.UNKNOWN:
                return EXIT_PARTIAL
            return EXIT_BY_OUTCOME[run.verdict.outcome]
        results.extend(run.result.results)
    sent = refused = survivors = 0
    followed = False
    for result in results:
        if result.ok:
            sent += 1
            if result.exited is True:
                print(f"encerrado: pid {result.pid} · {result.comm} saiu após o sinal")
            elif result.exited is False:
                survivors += 1
                print(f"sinal enviado: pid {result.pid} · {result.comm} · continua "
                      f"ativo após o sinal")
            else:
                print(f"sinal enviado: pid {result.pid} · {result.comm}")
            followed = followed or result.exited is not None
        else:
            refused += 1
            sys.stderr.write(f"refused: pid {result.pid} · {result.reason}\n")
    if survivors or (sent and refused):
        detail = [f"{sent} sinalizado(s)"]
        if survivors:
            detail.append(f"{survivors} sobreviveu(aram) ao sinal")
        if refused:
            detail.append(f"{refused} recusado(s)")
        sys.stderr.write("resultado parcial: " + ", ".join(detail) + "\n")
    if survivors:
        sys.stderr.write("escalada não é automática: se for seguro, repita com "
                         "--confirmar --forcar (SIGKILL)\n")
    if sent and not followed:
        sys.stderr.write("sinal enviado não prova encerramento; a próxima leitura "
                         "confirma o efeito\n")
    if survivors or (sent and refused) or (sent and any(r.ok and r.exited is None for r in results)):
        return EXIT_PARTIAL
    return EXIT_REFUSED if refused else EXIT_OK


def _process_selection(targets, *, reaper, boot_id, force=False, require_orphan=True, group=""):
    from .actions.orphans.coordinated import execute, plan_for
    plan = plan_for(targets, boot_id=boot_id, force=force, require_orphan=require_orphan, group=group)
    return execute(plan, reaper=reaper, confirm=True, force_confirm=force)


def _cmd_process(args):
    from .orchestration.models import ActionPlan, ValidationError
    from .actions.orphans.coordinated import execute
    try:
        plan = ActionPlan.from_dict(json.loads(args.plan))
    except (ValueError, TypeError, ValidationError) as exc:
        return _emit_gate_refusal(args, "process.signal", f"plano inválido: {exc}")
    if not args.confirmar or plan.params.get("signal") == 9 and not args.forcar:
        return _emit_gate_refusal(args, "process.signal", "sinal exige confirmação; SIGKILL exige --forcar separado", EXIT_NEEDS_CONFIRM)
    run = execute(plan, reaper=_reaper(), confirm=args.confirmar, force_confirm=args.forcar)
    result = run.verdict
    payload = result.to_dict()
    code = EXIT_BY_OUTCOME[result.outcome]
    payload.update(acao="process.signal", ok=result.ok, exit=code)
    if args.json:
        _emit_machine(payload)
    else:
        print(f"{result.operation_id} · {result.outcome} · {result.reason}")
    return code


def _worker(acao: str, tuning_id: str, *, confirmar: bool = False):
    """One tuning action, in a child the terminal can outlive."""
    argv = [sys.executable, "-m", WORKER_MODULE, acao, tuning_id]
    if confirmar:
        argv.append("--confirmar")
    from .safely.jobtemp import prepare_job_environment
    from .process.runner import RunResult
    try:
        env = prepare_job_environment()
    except OSError as exc:
        return RunResult(tuple(argv), refused=f"temporários do filho não comprovados: {exc}")
    return run_isolated(argv, timeout=TUNE_TIMEOUT_S, env=env)


def _worker_answer(res) -> dict | None:
    """The child's JSON line, or None when it never gave one."""
    if res.refused or res.timed_out or not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout.strip().splitlines()[-1])
    except ValueError:
        return None


def _child_failure(res) -> str:
    if res.refused:
        return res.refused
    if res.timed_out:
        return (f"o processo de leitura não respondeu em {TUNE_TIMEOUT_S:g} s e foi "
                f"encerrado (disco travado?)")
    if res.stderr.strip():
        return res.stderr.strip()
    return f"o processo filho terminou sem resposta (código {res.exit_code})"


def _tune_label(tuning_id: str) -> str:
    tuning = next((t for t in TUNINGS if t.id == tuning_id), None)
    return tuning.label if tuning else tuning_id


def _tune_state(payload) -> str:
    if payload is None:
        return "não respondeu"
    if payload.get("error"):
        if not payload.get("exists"):
            return "arquivo não existe"
        return payload["error"]
    if not payload.get("present"):
        return "padrão do navegador (chave ausente)"
    return "ligado" if payload.get("current") else "desligado"


def _cmd_tune_status(args) -> int:
    rows, failures = [], 0
    for tuning in TUNINGS:
        res = _worker("detect", tuning.id)
        payload = _worker_answer(res)
        if payload is None:
            failures += 1
        row = {"id": tuning.id, "label": tuning.label, "key": tuning.key,
               "state": _tune_state(payload)}
        if payload is not None:
            row.update(file=payload.get("file"), present=payload.get("present"),
                       current=payload.get("current"), desired=payload.get("desired"),
                       change_needed=payload.get("change_needed"),
                       error=payload.get("error"))
        else:
            row.update(file=None, present=None, current=None, desired=tuning.desired,
                       change_needed=None, error=_child_failure(res))
        rows.append(row)

    if args.json:
        print(json.dumps({"tunings": rows}, ensure_ascii=False))
        return EXIT_REFUSED if failures else EXIT_OK

    print("Ajustes de economia (dry-run: nada foi escrito):")
    for row in rows:
        print(f"{row['id']} · {row['label']}")
        print(f"   chave:   {row['key']}")
        print(f"   arquivo: {row['file'] or '—'}")
        note = ""
        if row["present"] and not row["change_needed"]:
            note = " (já econômico)"
        print(f"   estado: {row['state']}{note}")
        if row["error"]:
            print(f"   aviso:  {row['error']}")
    if failures:
        print(f"\n{failures} ajuste(s) sem leitura confiável — o arquivo pode estar "
              "em um disco travado")
    print("\nPara aplicar: folego tune apply <id> --confirmar "
          "(o Edge precisa estar fechado)")
    return EXIT_REFUSED if failures else EXIT_OK


def _report_mutation(res, acao: str, tuning_id: str) -> int:
    label = _tune_label(tuning_id)
    payload = _worker_answer(res)
    if payload is None:
        uncertain = res.timed_out or res.pid is not None
        prefix = "resultado desconhecido" if uncertain else "refused"
        sys.stderr.write(f"{prefix}: {_child_failure(res)}\n")
        return EXIT_UNKNOWN if uncertain else EXIT_REFUSED
    if payload.get("conhecidos") is not None:
        sys.stderr.write(f"refused: {payload['reason']}\n")
        sys.stderr.write("existem: " + ", ".join(payload["conhecidos"]) + "\n")
        return EXIT_REFUSED

    ok = bool(payload.get("ok"))
    exit_code = payload.get("exit", EXIT_OK if ok else EXIT_REFUSED)
    if ok:
        if acao == "apply" and not payload.get("changed"):
            print(f"nada a fazer: {payload.get('reason') or 'já está no valor desejado'}")
            return EXIT_OK
        print(f"{'aplicado' if acao == 'apply' else 'restaurado'}: {label}")
        print(f"   arquivo: {payload.get('file')}")
        print(f"   sha256:  {payload.get('sha')}")
        if payload.get("backup_id"):
            print(f"   backup:  {payload['backup_id']}")
        if acao == "apply":
            print(f"   reverta: folego tune revert {tuning_id} --confirmar")
        return EXIT_OK

    if exit_code == EXIT_NEEDS_CONFIRM:
        sys.stderr.write(f"dry-run: nada foi escrito ({payload.get('reason')}).\n")
        sys.stderr.write(f"        para aplicar: folego tune apply "
                         f"{tuning_id} --confirmar\n")
        return EXIT_NEEDS_CONFIRM
    prefix = "resultado desconhecido" if exit_code == EXIT_UNKNOWN else "refused"
    sys.stderr.write(f"{prefix}: {payload.get('reason')}\n")
    if payload.get("operation_id"):
        sys.stderr.write(f"operação: {payload['operation_id']}\n")
    return exit_code


def _cmd_tune_apply(args) -> int:
    return _report_mutation(_worker("apply", args.tuning, confirmar=args.confirmar),
                            "apply", args.tuning)


def _cmd_tune_revert(args) -> int:
    if not args.confirmar:
        sys.stderr.write("refused: restaurar regrava o arquivo do navegador e exige "
                         "--confirmar (nada foi alterado)\n")
        return EXIT_NEEDS_CONFIRM
    return _report_mutation(_worker("revert", args.tuning, confirmar=True),
                            "revert", args.tuning)


def _tmpfs_roots(raiz=None) -> list:
    """`--raiz` só aceita o que a watch-list conhece: /run e /run/credentials não."""
    wanted = list(raiz or WATCHED)
    outside = [w for w in wanted if w not in WATCHED]
    if outside:
        sys.stderr.write("refused: fora da watch-list: " + ", ".join(outside) +
                         " (o que não medimos não mutamos)\n")
    return [w for w in wanted if w in WATCHED]


def tmpfs_policy(permitir=(), dias=None, volumes=None) -> tmpfs_policy_mod.Policy:
    """O escopo de volume segue o que foi medido: em produção `_tmpfs_roots` já
    garantiu que é watch-list, e num teste o chão falso é o próprio volume."""
    allow = tuple(tmpfs_policy_mod.DEFAULT_ALLOW_PATTERNS) + tuple(permitir or ())
    return tmpfs_policy_mod.Policy(
        allow_patterns=allow,
        min_age_days=tmpfs_policy_mod.MIN_AGE_DAYS if dias is None else dias,
        volumes=tuple(volumes) if volumes else tmpfs_policy_mod.WATCHED)


def _tmpfs_mounted_volumes(raiz=None) -> list:
    """Os volumes montados que a watch-list aceita, com a recusa dita **uma** vez.

    O filtro vive aqui, e não dentro de uma compreensão: `[v for v in _tmpfs_volumes()
    if v.path in _tmpfs_roots(raiz)]` reavalia `_tmpfs_roots` a cada iteração, e num
    host com `/tmp`, `/run/user/1000` e `/dev/shm` isso escrevia a mesma recusa de
    `--raiz` três vezes no stderr do usuário. Um volume por linha é o acordo; a
    recusa é uma linha só.
    """
    roots = _tmpfs_roots(raiz)
    return [v for v in _tmpfs_volumes() if v.path in roots]


def _scan_tmpfs(raiz=None, prazo: float = 10.0):
    volumes = _tmpfs_mounted_volumes(raiz)
    entries = []
    for volume in volumes:
        _, _, found = inventory.scan_volume(volume, now=_tmpfs_now(),
                                            deadline_s=prazo)
        entries.extend(found)
    return volumes, entries


def _build_tmpfs_plan(raiz=None, permitir=(), dias=None, prazo: float = 10.0):
    """A única porta para um plano: leitura + política, sem mutação nenhuma."""
    volumes, entries = _scan_tmpfs(raiz, prazo)
    plan = tmpfs_plan.build_plan(volumes, entries,
                                 tmpfs_policy(permitir, dias, [v.path for v in volumes]),
                                 now=_tmpfs_now())
    return plan


def _cmd_tmpfs_status(args) -> int:
    volumes = _tmpfs_mounted_volumes(args.raiz)
    if not volumes:
        return _emit_gate_refusal(
            args, "status", "refused: nenhum volume da watch-list montado "
                            "(nem /tmp, nem /run/user/1000, nem /dev/shm)")
    if args.json:
        print(json.dumps({"volumes": [v.to_dict() for v in volumes],
                          "worst": max(volumes, key=lambda v: v.used_frac).to_dict()},
                         ensure_ascii=False))
        return EXIT_OK
    print("Espaços temporários (são RAM; seco aqui = ENOSPC no agente):")
    for volume in sorted(volumes, key=lambda v: v.used_frac, reverse=True):
        print(f"{volume.path} · {volume.fs_type} · {planner.fmt_bytes(volume.total_bytes)} · "
              f"usado {planner.fmt_bytes(volume.used_bytes)} · "
              f"livre {planner.fmt_bytes(volume.avail_bytes)} · "
              f"{round(volume.used_frac * 100)}%")
    worst = max(volumes, key=lambda v: v.used_frac)
    print(f"\npior volume: {worst.path} a {round(worst.used_frac * 100)}%")
    print("Para ver o plano: folego tmpfs plan (dry-run, nada muda)")
    return EXIT_OK


def _tmpfs_reconciles(result) -> bool:
    return result.scanned_entries == len(result.reclaimable) + len(result.protected)


def _cmd_tmpfs_plan(args) -> int:
    result = _build_tmpfs_plan(args.raiz, args.permitir, args.dias, args.prazo)
    if not result.volumes:
        return _emit_gate_refusal(args, "plan",
                                  "refused: nenhum volume da watch-list montado")
    if args.json:
        # o payload sai primeiro: um script precisa ler o plano parcial para saber o
        # que falta; o que combina com a honestidade é o código de saída, não o silêncio
        print(result.to_json())
        if not _tmpfs_reconciles(result):
            sys.stderr.write("aviso: a contagem não fechou — o plano é incompleto\n")
            return EXIT_REFUSED
        return EXIT_OK
    print("Plano de liberação (dry-run: nada foi movido):")
    print(f"volumes: {', '.join(v.path for v in result.volumes)}")
    print(f"recuperáveis {planner.fmt_bytes(result.total_bytes)} em "
          f"{len(result.reclaimable)} item(ns); protegidos {len(result.protected)}")
    for item in result.reclaimable:
        print(f"  · {item.path} · {planner.fmt_bytes(item.bytes)} · "
              f"{item.age_days:.0f} d · padrão {item.matched}")
    for item in result.protected:
        print(f"  protegido: {item.path} · {item.reason}")
    print(f"\nscanned {result.scanned_entries} item(ns) · "
          f"{planner.fmt_bytes(result.scanned_bytes)} lidos · "
          f"impressão: {result.digest[:16]}")
    if not result.scanned_entries:
        # o contrato que a T3 assinou e deixou para cá: `inventory` engole o OSError do
        # `listdir` de propósito (fail-closed: sem item, nada é liberado) e diz que quem
        # apresenta tem de declarar que a lista vazia pode ser permissão, não limpeza
        print(f"\natenção: nenhum item lido em "
              f"{', '.join(v.path for v in result.volumes)} — ilegível (permissão) ou "
              f"de fato vazio; lista vazia aqui não é prova de limpeza")
    if not _tmpfs_reconciles(result):
        sys.stderr.write("aviso: a contagem não fechou — o plano é incompleto\n")
        return EXIT_REFUSED
    print("\nPara liberar um item: folego tmpfs release <caminho> --confirmar "
          "(vai para a SSD e volta com tmpfs restore)")
    return EXIT_OK


_TMPFS_HANDLERS = {
    "status": _cmd_tmpfs_status,
    "plan": _cmd_tmpfs_plan,
}


def _cmd_tmpfs_release(args) -> int:
    # o plano é refeito no ato: só se libera o que a política classificou agora
    plan = _build_tmpfs_plan(prazo=args.prazo)
    item = plan.find(args.target)
    if item is None:
        return _emit_gate_refusal(
            args, "release",
            f"refused: {args.target} não está no plano — só se libera o "
            f"que o plano classificou (folego tmpfs plan)")
    run = tmpfs_coordinated.release(
        coordinator=_tmpfs_coordinator(), confirm=args.confirmar, plan=plan, item=item,
        ledger=_tmpfs_ledger(), dest_root=_tmpfs_dest(), audit=_tmpfs_audit(),
        allowed_roots=_tmpfs_guard_roots(), now=_tmpfs_now())
    if run.result is None:
        # a porta do coordenador fechou antes do ato (trava entre processos, diário
        # corrompido, plano expirado): nada rodou e o diário não ganhou operação
        code = _door_refused(run)
        _emit_failure(args, "release", run, code)
        return code
    uncertain = _emit_uncertain(args, 'release', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        # parcial (clone retido, origem intacta) tem código próprio: parte do
        # efeito existe, e chamar isso de recusa mentiria sobre o byte na SSD
        code = EXIT_NEEDS_CONFIRM if not args.confirmar else \
            EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED, EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "release", run, code)
        return code
    if _emit_success(args, "release", result.to_dict()):
        return EXIT_OK
    # Contabilidade fina (6b): conteúdo que saiu da RAM, o que o clone ocupa de
    # verdade na SSD (st_blocks) e a variação observada do volume (statvfs) —
    # desconhecida quando o volume não responde, nunca zero por omissão.
    print(f"liberado: {planner.fmt_bytes(result.freed_bytes)} de conteúdo · "
          f"{item.path}")
    print(f"   transferidos: {planner.fmt_bytes(result.bytes)} para {result.stored}")
    print(f"   no SSD:    {planner.fmt_bytes(result.allocated_bytes)} alocados")
    observado = (f"{result.ram_observed_bytes:+d} bytes"
                 if result.ram_observed_bytes is not None else "não medido")
    print(f"   RAM:       variação observada {observado} (statvfs)")
    print(f"   sha256:    {result.sha256}")
    print(f"   id:        {result.entry_id}")
    print(f"   devolve:   folego tmpfs restore {result.entry_id} --confirmar")
    return EXIT_OK


def _cmd_tmpfs_restore(args) -> int:
    # uma porta só: quem manda na confirmação é o portão `if not confirm` no topo do
    # `restore_item` (citado por função para não apodrecer), que já tem a sua mensagem
    # própria. Checar aqui e chamar com `confirm=True` seriam duas decisões para a
    # mesma regra -- e a de cima passaria a ser a única que o resto do código nunca
    # exercita. Confirmado, o ato passa pelo coordenador (intenção antes do efeito).
    run = tmpfs_coordinated.restore(
        coordinator=_tmpfs_coordinator(), confirm=args.confirmar, target=args.target,
        ledger=_tmpfs_ledger(), audit=_tmpfs_audit(),
        allowed_roots=_tmpfs_guard_roots(), now=_tmpfs_now())
    if run.result is None:
        code = _door_refused(run)
        _emit_failure(args, "restore", run, code)
        return code
    uncertain = _emit_uncertain(args, 'restore', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        code = EXIT_NEEDS_CONFIRM if not args.confirmar else \
            EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED, EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "restore", run, code)
        return code
    if _emit_success(args, "restore", result.to_dict()):
        return EXIT_OK
    print(f"devolvido: {planner.fmt_bytes(result.bytes)} para {result.restored_to}")
    return EXIT_OK


def _cmd_tmpfs_ledger(args) -> int:
    book = _tmpfs_ledger()
    now = _tmpfs_now()
    problems = book.problems()
    if problems:
        # o que não pôde ser lido é nomeado; as mutações ficam recusadas até o
        # reparo (o `_ledger_refusal` dos quatro atos usa a mesma lista)
        for line in problems:
            sys.stderr.write(f"aviso: ledger inconsistente — {line}\n")
        sys.stderr.write("aviso: mutações de tmpfs ficam recusadas até o reparo\n")
    view = book.budget_view(now=now)
    records = [r.to_dict() for r in book.records().values()]
    # as vítimas EFETIVAS do `expire` (idade vencida ou excesso de orçamento): o
    # total retido não diz o que seria apagado, e a confirmação da aba (R07) precisa
    # listar exatamente o que o executor vai remover — nunca "tudo o que está retido"
    victims = book.over_budget(now=now)
    if args.json:
        print(json.dumps({"records": records, "problems": problems, "budget": {
            "retained_bytes": view.retained_bytes, "retained_count": view.retained_count,
            "oldest_days": round(view.oldest_days, 1), "slack_bytes": view.slack_bytes,
            "freed_bytes": view.freed_bytes, "by_volume": view.by_volume,
            "max_bytes": MAX_RETAINED_BYTES, "days": RETENTION_DAYS},
            "victims": [{"entry_id": r.entry_id, "bytes": r.bytes, "src": r.src}
                        for r in victims]},
            ensure_ascii=False))
        return EXIT_OK
    if not records:
        print("ledger vazio: nada retido na SSD")
        return EXIT_OK
    for record in sorted(records, key=lambda r: r["ts"]):
        print(f"{record['entry_id']} · {record['state']} · "
              f"{planner.fmt_bytes(record['bytes'])} · {record['src']}")
    mais_velho = f"{view.oldest_days:.1f}".replace(".", ",")
    print(f"\nretido na SSD: {planner.fmt_bytes(view.retained_bytes)} em "
          f"{view.retained_count} item(ns) · mais velho {mais_velho} d")
    print(f"saiu da RAM e não voltou: {planner.fmt_bytes(view.freed_bytes)} · "
          f"folga do orçamento: {planner.fmt_bytes(view.slack_bytes)} "
          f"de {planner.fmt_bytes(MAX_RETAINED_BYTES)}")
    if view.retained_bytes > MAX_RETAINED_BYTES:
        sys.stderr.write("aviso: a retenção estourou o orçamento — rode "
                         "folego tmpfs expire\n")
    return EXIT_OK


def _cmd_tmpfs_expire(args) -> int:
    run = tmpfs_coordinated.expire(
        coordinator=_tmpfs_coordinator(), confirm=args.confirmar,
        irreversible=args.irreversivel, ledger=_tmpfs_ledger(), audit=_tmpfs_audit(),
        days=args.dias, max_bytes=args.max_bytes,
        allowed_roots=_tmpfs_guard_roots(), now=_tmpfs_now())
    if run.result is None:
        # coordenado só com as duas flags (é o único caminho que muta); aqui só cai
        # a porta fechada (trava/diário), e o ato não rodou
        code = _door_refused(run)
        _emit_failure(args, "expire", run, code)
        return code
    uncertain = _emit_uncertain(args, 'expire', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok:
        # sem as duas flags a recusa é "falta confirmar"; com elas, é o ato recusando
        # (ex.: ledger inconsistente) — códigos diferentes, os dois no stderr
        if not args.confirmar or not args.irreversivel:
            code = EXIT_NEEDS_CONFIRM
        else:
            code = EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED,
                                       EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "expire", run, code)
        return code
    # erros em vítimas não são sucesso pleno: o veredito do diário diz `parcial`
    # (T13), e a CLI devolve o mesmo desfecho — exit 3 e `outcome` no --json
    outcome = _outcome_of(run) or Outcome.OK
    parcial = outcome is Outcome.PARTIAL
    if parcial:
        _emit_failure(args, "expire", run, EXIT_PARTIAL)
    elif _emit_success(args, "expire", result.to_dict()):
        return EXIT_OK
    if getattr(args, "json", False):
        return EXIT_PARTIAL if parcial else EXIT_OK
    print(result.reason)
    for line in result.errors:
        # a suspeita vai para o stderr, como em todo o resto desta CLI: o stdout do
        # `expire` tem de continuar legível pela aba da T13
        sys.stderr.write(f"aviso: {line}\n")
    if result.freed_bytes:
        print(f"expirado: {planner.fmt_bytes(result.freed_bytes)} da SSD")
    return EXIT_PARTIAL if parcial else EXIT_OK


def _cmd_tmpfs_recover(args) -> int:
    run = tmpfs_coordinated.recover(
        coordinator=_tmpfs_coordinator(), confirm=args.confirmar,
        ledger=_tmpfs_ledger(), audit=_tmpfs_audit(),
        allowed_roots=_tmpfs_guard_roots())
    if run.result is None:
        # só o caminho confirmado é coordenado; aqui só cai a porta fechada
        # (trava/diário), e o ato não rodou
        code = _door_refused(run)
        _emit_failure(args, "recover", run, code)
        return code
    uncertain = _emit_uncertain(args, 'recover', run)
    if uncertain is not None:
        return uncertain
    result = run.result
    if not result.ok and not result.errors:
        # recusa pura (ledger inconsistente, porta): nada rodou, e o "ok" do stdout
        # seria mentira; sai pelo stderr com código de recusa. Erros de um recover
        # confirmado (parcial) continuam no relatório com avisos abaixo.
        code = EXIT_BY_OUTCOME.get(_outcome_of(run) or Outcome.REFUSED, EXIT_REFUSED)
        sys.stderr.write(f"{result.reason}\n")
        _emit_failure(args, "recover", run, code)
        return code
    # clone preservado para decisão manual (ou erro de recover confirmado) é o
    # parcial do veredito: exit 3 e `outcome` no --json, nunca "sucesso" por cima
    # do que ficou pendente
    outcome = _outcome_of(run) or Outcome.OK
    parcial = outcome is Outcome.PARTIAL
    if parcial:
        _emit_failure(args, "recover", run, EXIT_PARTIAL)
    elif _emit_success(args, "recover", result.to_dict()):
        return EXIT_OK
    if getattr(args, "json", False):
        return EXIT_PARTIAL if parcial else EXIT_OK
    print(result.reason)
    for line in result.notes:
        # clone preservado para decisão manual é o recado mais importante daqui:
        # vai no stdout, não como aviso
        print(f"  · {line}")
    for line in result.errors:
        sys.stderr.write(f"aviso: {line}\n")
    return EXIT_PARTIAL if parcial else EXIT_OK


def _cmd_tmpfs_diagnose(args) -> int:
    volumes, entries = _scan_tmpfs(args.raiz, args.prazo)
    if not volumes:
        return _emit_gate_refusal(args, "diagnose", "refused: nenhum volume da watch-list montado")
    worst = max(volumes, key=lambda v: v.used_frac)
    plan = tmpfs_plan.build_plan(volumes, entries, tmpfs_policy((), None, [v.path for v in volumes]),
                                 now=_tmpfs_now())
    items = [item for item in (*plan.protected, *plan.reclaimable) if item.volume == worst.path]
    consumers = tmpfs_diagnosis.diagnose(items)
    if args.json:
        print(json.dumps({"volume": worst.to_dict(), "consumers": [c.to_dict() for c in consumers]},
                         ensure_ascii=False))
        return EXIT_OK
    print(f"{worst.path}: {round(worst.used_frac * 100)}% "
          f"({planner.fmt_bytes(worst.used_bytes)} de {planner.fmt_bytes(worst.total_bytes)})")
    for consumer in consumers:
        print(f"\n· {consumer.path} · {planner.fmt_bytes(consumer.bytes)}")
        for path, size in consumer.largest_files:
            print(f"    arquivo: {path} · {planner.fmt_bytes(size)}")
        for holder in consumer.holders:
            print(f"    aberto por PID {holder.pid} ({holder.name})"
                  + (" · árvore órfã: quem a iniciou já saiu (adotada pelo systemd --user)" if holder.adopted else "")
                  + f"\n      {holder.cmdline}"
                  + (f"\n      raiz da árvore: {holder.tree_root}" if holder.tree_root else ""))
        print(f"    estado no plano: {consumer.reason}")
        if consumer.official_action:
            print(f"    dono: {consumer.owner}\n    caminho oficial: {consumer.official_action}")
    print("\nNada foi alterado. Encerrar o dono preserva dados; o Fôlego não sinaliza sessões alheias.")
    if worst.is_runtime and worst.used_frac >= 0.9:
        print("Espaço insuficiente de forma recorrente: folego tmpfs runtime-size (aumentar o volume)")
    return EXIT_OK


def _cmd_tmpfs_runtime_size(args) -> int:
    coordinator = _tmpfs_coordinator()
    if args.reconciliar:
        if args.confirmar or args.vezes is not None or args.reviewed_plan:
            return _emit_gate_refusal(args, "runtime-size", "reconciliação não aceita pedido de execução")
        try:
            result = runtime_actions.reconcile(args.reconciliar, coordinator=coordinator,
                                               volume_fn=_tmpfs_runtime_volume)
        except (OSError, ValueError) as exc:
            return _emit_gate_refusal(args, "runtime-size", str(exc))
        return _emit_runtime_result(result)
    location = _tmpfs_runtime_volume()
    if location is None:
        return _emit_gate_refusal(args, "runtime-size", "refused: runtime do usuário não montado como tmpfs")
    choices = runtime_size.options(location.total_bytes, runtime_size.mem_total_bytes())
    configured = runtime_size.configured_size()
    if (args.vezes is None and not args.reviewed_plan) or not args.confirmar:
        try:
            unresolved = runtime_actions.pending(coordinator.journal, location.path)
            option_rows = []
            for choice in choices:
                row = choice.to_dict()
                if choice.allowed:
                    row["plan"] = runtime_actions.plan_for(location, choice.bytes).to_dict()
                option_rows.append(row)
        except (OSError, ValueError) as exc:
            return _emit_gate_refusal(args, "runtime-size", str(exc))
        payload = {"runtime": location.path, "current_bytes": location.total_bytes,
                   "configured_bytes": configured, "options": option_rows,
                   "pending_operation_ids": unresolved}
        if args.json:
            print(json.dumps(payload, ensure_ascii=False))
            return EXIT_OK
        print(f"{location.path}: {planner.fmt_bytes(location.total_bytes)} "
              f"(usado {round(location.used_frac * 100)}%)"
              + (f" · drop-in do Fôlego: {configured // runtime_size.MIB} MiB" if configured else ""))
        for option in choices:
            print(f"  {option.multiplier}× → {option.mib} MiB"
                  + ("" if option.allowed else f" · recusado: {option.reason}"))
        print("Aplicar: folego tmpfs runtime-size --vezes N --confirmar (pede a senha de administrador)")
        return EXIT_OK
    try:
        from .orchestration.models import ActionPlan
        if args.reviewed_plan:
            if args.vezes is not None:
                raise ValueError("use plano revisado ou multiplicador, não ambos")
            plan = ActionPlan.from_dict(json.loads(args.reviewed_plan))
        else:
            option = next(o for o in choices if o.multiplier == args.vezes)
            if not option.allowed:
                raise ValueError(option.reason)
            plan = runtime_actions.plan_for(location, option.bytes)
        if plan.action != runtime_actions.ACTION:
            raise ValueError("plano não é de redimensionamento")
        result = runtime_actions.apply(plan, coordinator=coordinator, volume_fn=_tmpfs_runtime_volume)
    except (OSError, ValueError) as exc:
        return _emit_gate_refusal(args, "runtime-size", str(exc))
    return _emit_runtime_result(result)


def _emit_runtime_result(result):
    code = EXIT_BY_OUTCOME[result.outcome]
    print(json.dumps({"acao": "runtime-size", "ok": result.outcome == Outcome.OK,
                      "exit": code, "outcome": str(result.outcome),
                      "operation_id": result.operation_id, "reason": result.reason,
                      **dict(result.effects)}, ensure_ascii=False))
    return code


def _tmpfs_runtime_volume():
    return next((v for v in _tmpfs_volumes() if v.is_runtime), None)


_TMPFS_HANDLERS.update({
    "diagnose": _cmd_tmpfs_diagnose,
    "runtime-size": _cmd_tmpfs_runtime_size,
    "release": _cmd_tmpfs_release,
    "restore": _cmd_tmpfs_restore,
    "ledger": _cmd_tmpfs_ledger,
    "expire": _cmd_tmpfs_expire,
    "recover": _cmd_tmpfs_recover,
})


_TUNE_HANDLERS = {
    "status": _cmd_tune_status,
    "apply": _cmd_tune_apply,
    "revert": _cmd_tune_revert,
}


def _cmd_widget_rule(args) -> int:
    from .ui import kwin_rule
    try:
        if args.remover:
            print(json.dumps(kwin_rule.remove(), ensure_ascii=False))
        else:
            print("regra do KWin do widget: " + ("instalada" if kwin_rule.installed() else "ausente") +
                  " · criação: botão Modo widget na GUI (Plasma/Wayland)")
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        sys.stderr.write(f"refused: {exc}\n")
        return EXIT_REFUSED
    return EXIT_OK


def _cmd_shortcuts(args) -> int:
    from . import shortcuts
    states = shortcuts.ensure()
    if args.json:
        print(json.dumps([s.to_dict() for s in states], ensure_ascii=False))
    else:
        for state in states:
            print(f"{state.location}: {state.status} · {state.path}" + (f" · {state.detail}" if state.detail else ""))
    return EXIT_REFUSED if any(s.status == "failed" for s in states) else EXIT_OK


def _cmd_accessibility(args):
    from .actions.accessibility import Supervisor, publish_lease, reconcile_lease
    from .orchestration.models import ActionPlan
    from .orchestration.coordinator import CoordinatorBusy
    if args.sub == "trackpad-test":
        from .adapters.deck_hid import test_pointer_motion
        if not args.json:
            print("Deslize o dedo no trackpad direito nos próximos 8 segundos.", flush=True)
        from .actions.deck_mapping import DeckMapping
        result = test_pointer_motion(DeckMapping().pointer_token)
        print(json.dumps(result, ensure_ascii=False) if args.json else result["reason"])
        return EXIT_OK if result["ok"] else EXIT_UNKNOWN
    supervisor = Supervisor()
    try:
        if args.sub in ("activation-plan", "activate", "save-profile", "activation-reconcile"):
            from .actions.accessibility_recovery import Recovery
            recovery = Recovery(supervisor)
            if args.sub == "activation-plan":
                plan = recovery.prepare(args.capability, save=args.save_profile)
                print(json.dumps({"ok": True, "outcome": "sucesso", "plan": plan.to_dict()}, ensure_ascii=False))
                return EXIT_OK
            if args.sub == "activation-reconcile":
                result = recovery.reconcile(args.operation_id)
            else:
                plan = ActionPlan.from_dict(json.loads(args.plan))
                expected = "accessibility.save-profile" if args.sub == "save-profile" else "accessibility.activate"
                if plan.action != expected:
                    raise ValueError("plano não corresponde ao comando de acessibilidade")
                result = recovery.execute(plan, confirmed=args.confirmar)
            code = EXIT_BY_OUTCOME[result.outcome]
            print(json.dumps({**result.to_dict(), "ok": result.ok, "exit": code}, ensure_ascii=False))
            return code
        if args.sub == "lease-run":
            from .actions.input_lease import run, LeaseRunUnknown
            try:
                return run(args.provider, args.argv[1:] if args.argv[:1] == ["--"] else args.argv)
            except LeaseRunUnknown as exc:
                sys.stderr.write(str(exc) + "\n")
                return EXIT_UNKNOWN
        if args.sub == "transitions":
            from .actions.accessibility import transition_history
            print(json.dumps(transition_history(supervisor.store), ensure_ascii=False))
            return EXIT_OK
        if args.sub in ("status", "plan"):
            report = supervisor.inspect()
            if args.json:
                print(json.dumps(report, ensure_ascii=False))
            else:
                print(f"Entrada: {report['backend']} · automação {'habilitada' if report['policy']['enabled'] else 'desabilitada'}")
                for card in report["cards"]:
                    print(f"{card['label']}: {card['state']} · {card['detail']}")
                for reason in report["blockers"]:
                    print("aguardando: " + reason)
            return EXIT_OK if not report["errors"] else EXIT_REFUSED
        if args.sub == "deck-games":
            from .actions.deck_mapping import DeckMapping
            result = DeckMapping(supervisor.store, supervisor.coordinator).catalog(args.add, args.remove)
        elif args.sub == "deck-map":
            from .actions.deck_mapping import DeckMapping
            mapping = DeckMapping(supervisor.store, supervisor.coordinator)
            result = mapping.select(args.choice) if args.choice else mapping.status()
        elif args.sub == "watch":
            from .actions.accessibility_service import watch
            if not 5 <= args.interval <= 120 or (args.cycles is not None and not 1 <= args.cycles <= 10000):
                raise ValueError("intervalo 5–120 s; cycles precisa ser positivo e limitado")
            result = watch(supervisor=supervisor, interval=args.interval, cycles=args.cycles)
        elif args.sub == "reconcile":
            result = supervisor.reconcile(args.operation_id)
        elif args.sub == "profile-reconcile":
            if supervisor.profile_guard is None:
                raise ValueError("supervisão de perfis indisponível")
            result = supervisor.profile_guard.reconcile(args.operation_id, confirmed=args.confirmar)
        elif args.sub == "profile-rearm":
            if supervisor.profile_guard is None:
                raise ValueError("supervisão de perfis indisponível")
            result = supervisor.profile_guard.rearm(args.profile, confirmed=args.confirmar)
        elif args.sub == "profile-capture":
            if supervisor.profile_guard is None:
                raise ValueError("supervisão de perfis indisponível")
            result = supervisor.profile_guard.capture(args.profile, confirmed=args.confirmar)
        elif args.sub == "repair":
            result = supervisor.repair(ActionPlan.from_dict(json.loads(args.plan)), confirm=args.confirmar)
        else:
            if not args.confirmar:
                return _emit_gate_refusal(args, "accessibility", "operação exige --confirmar", EXIT_NEEDS_CONFIRM)
            if args.sub == "install":
                from .actions.accessibility_service import install
                result = install(confirmed=True)
            elif args.sub == "lease":
                result = {"ok": True, "lease": publish_lease(args.provider, args.pid, args.state,
                                                             child_pids=args.child_pid)}
            elif args.sub == "lease-reconcile":
                result = reconcile_lease(args.lease_id, confirmed=True, supervisor=supervisor)
            else:
                result = supervisor.configure(enabled=(args.sub == "enable") if args.sub in ("enable", "disable") else None,
                                              capture=args.sub == "capture", rearm=args.sub == "rearm",
                                              audio_reprobe=(args.sub == 'audio-reprobe-enable')
                                              if args.sub in ('audio-reprobe-enable', 'audio-reprobe-disable') else None)
        if hasattr(result, "outcome"):
            code = EXIT_BY_OUTCOME[result.outcome]
            payload = {**result.to_dict(), "ok": result.ok, "exit": code}
        else:
            code = EXIT_OK
            payload = {**result, "outcome": "sucesso", "exit": code}
        print(json.dumps(payload, ensure_ascii=False))
        return code
    except (OSError, ValueError, RuntimeError, CoordinatorBusy) as exc:
        return _emit_gate_refusal(args, "accessibility", str(exc))


def _cmd_audit(args):
    from datetime import datetime
    from . import audit_profile
    from .adapters import host_audit
    from .core.instance import AlreadyRunning

    if args.sub == "summary":
        try:
            result = host_audit.hourly(args.hours)
        except ValueError as exc:
            return _emit_gate_refusal(args, "audit", str(exc))
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            from .core.workload_history import describe_summary
            for hour in result["hours"]:
                print(hour["from"], "· boot", hour["boot"], describe_summary(hour))
            print(result["reason"] or "Fim da janela observada")
        return EXIT_REFUSED if result["quality"] in ("unknown", "missing") else EXIT_OK
    if args.sub in ("mark", "episode"):
        import sqlite3
        from .core.workload_history import describe
        try:
            if args.sub == "mark":
                marker = host_audit.mark_slow()
                result = {"ok": True, "marker": marker, "reason": f"Marcador {marker} registrado"}
                print(json.dumps(result) if args.json else result["reason"])
            else:
                result = host_audit.episode(args.marker)
                if args.json:
                    print(json.dumps(result, ensure_ascii=False))
                else:
                    print(f"Marcador {args.marker} · {result['at']} · amostras antes/depois: "
                          f"{result['before']['samples']}/{result['after']['samples']}")
                    for entry in result["events"]:
                        if entry["kind"] == "sample":
                            print(entry["at"], describe(entry["data"]))
                    if result["reason"]:
                        print(result["reason"])
                if result["quality"] in ("missing", "unknown"):
                    return EXIT_REFUSED
            return EXIT_OK
        except (ValueError, OSError, sqlite3.Error) as exc:
            return _emit_gate_refusal(args, "audit", str(exc))
    if args.sub == "watch":
        if not audit_profile.records():
            return _emit_gate_refusal(args, "audit", "Ative primeiro com folego audit enable "
                                      "ou folego audit history-enable")
        try:
            for cycle in host_audit.watch():
                print(json.dumps(cycle, ensure_ascii=False) if args.json else
                      f"{cycle['at']} · {cycle['reason'] or 'amostragem ativa'}"
                      + (f" · histórico de recursos: {cycle['timeline_issue']}" if cycle["timeline_issue"] else ""),
                      flush=True)
        except KeyboardInterrupt:
            return EXIT_OK
        except (AlreadyRunning, OSError) as exc:
            return _emit_gate_refusal(args, "audit", str(exc))
        return EXIT_OK
    if args.sub == "history":
        try:
            since, until = (datetime.fromisoformat(value).timestamp() if value else None
                            for value in (args.since, args.until))
            if since is not None and until is not None and since >= until:
                raise ValueError("O início precisa anteceder o fim")
            result = host_audit.history(source=args.source, boot=args.boot, since=since,
                                        until=until, before_id=args.before_id, limit=args.limit,
                                        changes_only=args.changes)
        except (ValueError, OSError, OverflowError) as exc:
            return _emit_gate_refusal(args, "audit", str(exc))
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            for event in result["events"]:
                print(event["at"], f'#{event["id"]}', host_audit.LABELS[event["source"]],
                      event["kind"], repr(event["subject"]), json.dumps(event["data"], ensure_ascii=False))
            if result["reason"]:
                print(result["reason"])
            for name, source in result["sources"].items():
                if source["quality"] != "ok":
                    print(f"{host_audit.LABELS[name]} · {source['quality']} · {source['reason']}")
            if result.get("limited"):
                print(f"Página anterior no tempo: --before-id {result['events'][0]['id']}")
        return EXIT_REFUSED if result["quality"] == "unknown" else EXIT_OK
    if args.sub.startswith("history-"):
        result = (audit_profile.history_status() if args.sub == "history-status" else
                  audit_profile.configure_history(args.sub == "history-enable"))
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        elif not result["ok"]:
            print(result["reason"], file=sys.stderr)
        else:
            print("Histórico contínuo do host " + ("ligado." if result["enabled"] else "desligado (só no Modo Auditor)."))
        return EXIT_OK if result["ok"] else EXIT_REFUSED
    result = (audit_profile.status() if args.sub == "status" else
              audit_profile.configure(args.sub == "enable"))
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    elif not result["ok"]:
        print(result["reason"], file=sys.stderr)
    else:
        print("Modo Auditor " + ("ligado." if result["enabled"] else "desligado."))
    return EXIT_OK if result["ok"] else EXIT_REFUSED


def _dispatch(ns, argv) -> int:
    """Dispatch without importing Qt in CLI invocations."""
    if ns.command == "deck-kernel":
        from .actions import deck_kernel
        return deck_kernel.main(ns)
    if ns.command == "downloads":
        from .actions import download_networks
        from .orchestration import CoordinatorBusy
        try:
            if ns.sub in ("status", "check"):
                result = download_networks.status()
                if ns.sub == "check":
                    result.pop("networks")
            elif not ns.confirmar or not ns.profile:
                return _emit_gate_refusal(ns, "downloads", "Informe UUID e --confirmar", EXIT_NEEDS_CONFIRM)
            else:
                result = download_networks.configure(ns.profile, ns.sub == "exempt")
        except (OSError, ValueError, CoordinatorBusy) as exc:
            result = dict(ok=False, exempt=False, manual_above_bytes=download_networks.LIMIT_BYTES,
                          message=f"Restrição mantida nesta consulta. {exc}")
        if ns.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            print(result["message"])
            for row in result.get("networks", []):
                rule = "exceção" if row["exempt"] else "restrita"
                print(row["uuid"], row["kind"], row["name"], rule, "· atual" if row["current"] else "")
        return EXIT_OK if result["ok"] else EXIT_REFUSED
    if ns.command == "audit":
        return _cmd_audit(ns)
    if ns.command == "performance":
        return _cmd_performance(ns)
    if ns.command == "ai":
        if ns.sub.startswith('care-'):
            from .actions.agent_guidelines import AgentGuidelines
            from .orchestration import CoordinatorBusy
            action = ns.sub.removeprefix('care-')
            if action in ('enable', 'disable') and not ns.confirmar:
                return _emit_gate_refusal(ns, 'agent-guidelines', 'operação exige --confirmar', EXIT_NEEDS_CONFIRM)
            manager = AgentGuidelines()
            try:
                if ns.adopt_legacy and action != 'enable':
                    raise ValueError('Migração manual exige care-enable --confirmar')
                result = (manager.status() if action == 'status' else
                          manager.configure(reconcile=True) if action == 'reconcile' else
                          manager.keep(ns.item, action == 'keep') if action in ('keep', 'release') else
                          manager.configure(None if action == 'sync' else action == 'enable',
                                            adopt=ns.adopt_legacy))
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, CoordinatorBusy) as exc:
                result = {'ok': False, 'state': 'busy' if isinstance(exc, CoordinatorBusy) else 'conflict',
                          'outcome': 'recusa', 'message': str(exc)}
                try:
                    result['enabled'] = manager.preference()
                except (OSError, ValueError):
                    pass
            print(json.dumps(result, ensure_ascii=False))
            return EXIT_BY_OUTCOME.get(result.get('outcome'), EXIT_OK if result.get('ok') else EXIT_REFUSED)
        if ns.sub.startswith('render-'):
            from .actions.codex_rendering import CodexRendering, RenderingUnconfirmed
            if ns.sub != 'render-status' and not ns.confirmar:
                return _emit_gate_refusal(ns, 'codex-rendering',
                                         'Use --confirmar para configurar as próximas aberturas')
            try:
                profile = CodexRendering()
                result = (profile.status() if ns.sub == 'render-status' else
                          profile.apply(restore=ns.sub == 'render-restore'))
            except RenderingUnconfirmed as exc:
                if ns.json:
                    print(json.dumps({'schema': 1, 'ok': False, 'outcome': 'desconhecido',
                                      'operation_id': exc.operation_id,
                                      'exit': EXIT_UNKNOWN, 'reason': str(exc)}, ensure_ascii=False))
                else:
                    print(str(exc))
                return EXIT_UNKNOWN
            except (OSError, ValueError, RuntimeError, CoordinatorBusy) as exc:
                return _emit_gate_refusal(ns, 'codex-rendering', str(exc))
            if ns.json:
                print(json.dumps(result, ensure_ascii=False))
            else:
                print(result['message'] + '\n' + result['scope'])
            return EXIT_REFUSED if result['state'] == 'conflict' else EXIT_OK
        if ns.sub.startswith('state-'):
            from .actions.codex_state_recovery import CodexStateRecovery
            recovery = CodexStateRecovery()
            if ns.sub == 'state-status':
                report = recovery.status()
                print(json.dumps(dict(schema=1, **report), ensure_ascii=False) if ns.json else report['detail'])
                return EXIT_OK if report['state'] == 'clean' else EXIT_PARTIAL if report['state'] == 'pending' else EXIT_UNKNOWN
            if not ns.confirmar:
                return _emit_gate_refusal(ns, 'codex-state', 'Use --confirmar para reverter a transação interrompida',
                                          EXIT_NEEDS_CONFIRM)
            reports = recovery.handle()
            if ns.json:
                print(json.dumps(dict(schema=1, reports=reports), ensure_ascii=False))
            else:
                print('\n'.join(r['detail'] for r in reports) or 'Nenhuma transação interrompida nos bancos do Codex')
            outcomes = {r['outcome'] for r in reports}
            return (EXIT_UNKNOWN if 'desconhecido' in outcomes else EXIT_REFUSED if 'recusa' in outcomes
                    else EXIT_OK)
        if ns.sub == 'recover-web':
            if not ns.confirmar:
                print('Use --confirmar para solicitar o ciclo ao responsável Web já habilitado')
                return EXIT_NEEDS_CONFIRM
            from .core.agent_deliveries import DeliveryMonitor
            from .actions.web_recovery import WebRecovery
            monitor = DeliveryMonitor()
            rows = WebRecovery(monitor).handle(monitor.collect(), since=time.time() - 900, account_id=ns.account)
            receipts = [p for row in rows if row['provider'] == 'web'
                        for p in row['pending'] if 'web_recovery' in p]
            if ns.json:
                print(json.dumps(dict(schema=1, receipts=receipts), ensure_ascii=False))
            else:
                print('\n'.join(p['web_recovery']['detail'] for p in receipts)
                      or 'Nenhum erro de capacidade recente e não visto nesta conta')
            return (EXIT_UNKNOWN if any(p['web_recovery']['outcome'] == 'desconhecido' for p in receipts)
                    else EXIT_PARTIAL if any(p['web_recovery']['outcome'] == 'parcial' for p in receipts)
                    else EXIT_REFUSED)
        if ns.sub in ('reset-note', 'limit-note'):
            from .core.ai_sessions import parse_local_time, set_limit_note, set_reset_note
            try:
                if not ns.account or bool(ns.expires) == ns.clear:
                    raise ValueError('Informe --account e --expires "DD/MM/AAAA HH:MM" ou --clear')
                moment = None if ns.clear else parse_local_time(ns.expires)
                print(set_reset_note(ns.account, moment, ns.count) if ns.sub == 'reset-note'
                      else set_limit_note(ns.account, moment))
            except (OSError, ValueError) as exc:
                print(f'Lembrete não registrado: {exc}')
                return EXIT_REFUSED
            return EXIT_OK
        from .core.ai_sessions import collect, describe
        items = collect()
        if ns.json:
            print(json.dumps({"schema": 1, "meters": items}, ensure_ascii=False))
        else:
            print("\n\n".join(describe(item) for item in items))
        return EXIT_OK
    if ns.command is None:
        return run_gui(argv)
    if ns.command == "review":
        from .orchestration import review
        if ns.sub == "plan":
            result = {"ok": True, "outcome": "sucesso", "review": review.prepare(json.loads(ns.review_command))}
        elif ns.sub == "pending":
            result = {"ok": True, "outcome": "sucesso", "pending": review.pending()}
        elif ns.sub == "cancel":
            outcome = review.cancel(ns.operation_id, confirmed=ns.confirmar)
            result = {**outcome.to_dict(), "ok": outcome.ok}
        else:
            outcome = (review.reconcile(ns.operation_id) if ns.sub == "reconcile" else
                       review.execute(json.loads(ns.plan), confirmed=ns.confirmar, irreversible=ns.irreversivel))
            result = {**outcome.to_dict(), "ok": outcome.ok}
        print(json.dumps(result, ensure_ascii=False))
        return EXIT_BY_OUTCOME.get(result.get("outcome"), EXIT_REFUSED)
    if ns.command == "jobs":
        from .safely.jobtemp import job_root_for, migrate_job_root, retention_status, retain_completed, recover_retained
        if ns.sub == "retain" and not ns.confirmar:
            return _emit_gate_refusal(ns, "jobs", "operação exige --confirmar", EXIT_NEEDS_CONFIRM)
        try:
            root = ns.root
            if root is None:
                from .core.tmpfs import read_mounts_checked
                mounts, error = read_mounts_checked()
                if error:
                    raise OSError(error)
                root = job_root_for(os.environ, mounts)
            if ns.sub == "migrate":
                result = migrate_job_root(root, confirm=ns.confirmar)
            elif ns.sub == "status":
                result = retention_status(root)
            elif ns.sub == "retain":
                result = retain_completed(root)
            else:
                result = recover_retained(root, ns.run_id)
        except (OSError, ValueError) as exc:
            print(json.dumps({"ok": False, "outcome": "recusa", "reason": str(exc)}, ensure_ascii=False))
            return EXIT_REFUSED
        blocked = bool(result.get("blocked"))
        outcome = ("parcial" if result.get("archived", 0) else "recusa") if blocked else "sucesso"
        print(json.dumps({"ok": not blocked, "outcome": outcome, **result}, ensure_ascii=False))
        return EXIT_REFUSED if blocked else EXIT_OK
    if ns.command == "startup":
        from . import startup
        if ns.sub == 'basic-widgets-prepare':
            from .plasma_widgets import prepare
            try:
                print(json.dumps(prepare(), ensure_ascii=False))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                return _emit_gate_refusal(ns, 'startup.basic-widgets-prepare', str(exc))
            return EXIT_OK
        if ns.sub.startswith('basic-'):
            from .basic_session import BasicSession
            action = ns.sub.removeprefix('basic-')
            if action not in ('status', 'reconcile') and not ns.confirmar:
                return _emit_gate_refusal(ns, 'startup', 'operação exige --confirmar', EXIT_NEEDS_CONFIRM)
            try:
                manager = BasicSession()
                result = (manager.status() if action == 'status' else
                          manager.configure(reconcile=True) if action == 'reconcile' else
                          manager.keep(ns.item, action == 'keep') if action in ('keep', 'release') else
                          manager.configure(None if action == 'sync' else action == 'enable'))
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result = {'ok': False, 'state': 'unknown', 'outcome': 'recusa', 'message': str(exc)}
        elif ns.sub == "status":
            result = startup.status()
        else:
            if ns.sub != "sync" and not ns.confirmar:
                return _emit_gate_refusal(ns, "startup", "operação exige --confirmar", EXIT_NEEDS_CONFIRM)
            result = startup.configure(None if ns.sub == "sync" else ns.sub == "enable", confirmed=ns.confirmar)
        print(json.dumps(result, ensure_ascii=False))
        return EXIT_BY_OUTCOME.get(result.get("outcome"), EXIT_OK if result.get("ok", True) else EXIT_REFUSED)
    if ns.command == "accessibility":
        return _cmd_accessibility(ns)
    if ns.command == "shortcuts":
        return _cmd_shortcuts(ns)
    if ns.command == "widget-rule":
        return _cmd_widget_rule(ns)
    if ns.command == "orphans":
        return _cmd_orphans(ns)
    if ns.command == "groups":
        return _cmd_groups(ns)
    if ns.command == "process":
        return _cmd_process(ns)
    if ns.command == "session":
        return _cmd_session(ns)
    if ns.command == "exclusions":
        return _cmd_exclusions(ns)
    if ns.command == "grant":
        return _cmd_grant(ns)
    if ns.command == "operation":
        return _cmd_operation(ns)
    if ns.command == "automation":
        return _cmd_automation(ns)
    if ns.command == "ecosystem":
        return _cmd_ecosystem(ns)
    if ns.command == "doctor":
        return _cmd_doctor(ns)
    if ns.command == "migrate":
        return _cmd_migrate(ns)
    if ns.command == "logs":
        return _cmd_logs(ns)
    if ns.command == "tune":
        handler = _TUNE_HANDLERS.get(ns.sub)
        if handler is None:
            sys.stderr.write(f"refused: subcomando desconhecido: {ns.sub}\n")
            return EXIT_NEEDS_CONFIRM
        return handler(ns)
    if ns.command == "tmpfs":
        handler = _TMPFS_HANDLERS.get(ns.sub)
        if handler is None:
            sys.stderr.write(f"refused: subcomando desconhecido: "
                             f"{ns.sub or '(nenhum)'}\n")
            return EXIT_NEEDS_CONFIRM
        return handler(ns)
    handler = _HANDLERS.get(ns.sub) if ns.command == "disk" else None
    if handler is None:
        sys.stderr.write(
            f"refused: comando desconhecido: {ns.command or ''} {ns.sub or ''}\n"
            f"usage: folego [disk plan|quarantine|restore|purge|list|tmp] "
            f"[orphans] [groups] [session ...] [exclusions ...] "
            f"[grant list|add|revoke] [automation status|mode|preset|pause|resume|decisions] "
            f"[ecosystem] [doctor] [migrate] [logs status|rotate|archives] "
            f"[tune status|apply|revert] "
            f"[tmpfs status|plan|release|restore|ledger|expire]\n")
        return EXIT_NEEDS_CONFIRM
    return handler(ns)


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    try:
        ns = parser.parse_args(args)
    except SystemExit as exit_request:
        # `--help` sai 0; invocação inválida mantém o 2 do argparse (nada mutou —
        # o desfecho é de uso, e o erro do argparse já foi para o stderr)
        code = exit_request.code
        return int(code if code is not None else EXIT_NEEDS_CONFIRM)
    try:
        return _dispatch(ns, args)
    except KeyboardInterrupt:
        # entrega 7: interromper no meio não prova ausência de efeitos — o ato
        # pode ter começado e o diário tem a intenção; cancelamento (6) é
        # reservado para quem de fato cancela antes de efeitos
        return _interrupted(ns)
    except Exception as exc:  # noqa: BLE001 — desfecho de protocolo, não traceback
        return _failed(ns, exc)
