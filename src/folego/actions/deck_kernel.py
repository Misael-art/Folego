"""Explicit, single-use Deck kernel maintenance. Never called by a timer."""
from contextlib import contextmanager
from dataclasses import asdict
import json
import re
import subprocess
import sys
import time
from types import SimpleNamespace
import uuid

from .. import audit_profile, paths
from ..adapters.accessibility import ProbeError
from ..adapters.deck_kernel import (BigLinux, MEGABYTES, RELEASE, SHA256, SIZE, TARGET, URL, Request,
                                    Unproven)
from ..core.sessions import SessionError, read_boot_id
from ..orchestration import Coordinator, CoordinatorBusy
from .accessibility import private_path, read_object, save_object
from . import workload

RAM, DISK, DEST = 2048, 2048, "/boot"
LIFETIME = 600
PENDING = ("running", "unknown")
ERRORS = (OSError, ValueError, TypeError, KeyError, RuntimeError, CoordinatorBusy, ProbeError,
          SessionError, subprocess.SubprocessError)
NAMES = {"install": f"Instalar {TARGET} em paralelo e torná-lo padrão no GRUB",
         "select": f"Usar o kernel já instalado {RELEASE} como padrão no GRUB",
         "restore": "Voltar ao kernel anterior como padrão do GRUB"}
STEPS = {"download": "download", "fallback": "proteção do retorno", "install": "instalação",
         "select": "seleção no GRUB", "restore": "retorno no GRUB"}
WARNING = "Resultado incerto. Não reinicie nem repita a operação. Confira o recibo e o GRUB."
DONE = (f"Entrada {RELEASE} confirmada como padrão do GRUB. O kernel em execução não mudou. "
        "Salve o trabalho e reinicie manualmente quando for conveniente. Depois, confira o driver e os sensores.")
RETURNED = "Entrada anterior confirmada como padrão. Os dois kernels foram mantidos."
STOPPED = "O retorno foi verificado. Para avançar, faça uma nova revisão e confirme outra operação."


def _time():
    return time.clock_gettime(time.CLOCK_BOOTTIME)


def _state():
    return paths.state_dir() / "deck-kernel.json"


def _id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value)


def _expected(ok, message="Estado da manutenção de kernel ilegível. Preserve o recibo para revisão."):
    if not ok:
        raise Unproven(message)


def _request(rec):
    _expected(isinstance(rec, dict) and _id(rec.get("id")) and isinstance(rec.get("request"), dict))
    request = Request(**rec["request"])
    _expected(asdict(request) == rec["request"] and request.target == TARGET and request.digest == SHA256
              and request.model in ("Jupiter", "Galileo") and request.operation in NAMES
              and type(request.download) is bool and (not request.download or request.operation == "install")
              and all(isinstance(s, str) and 1 <= len(s) <= 80
                      for s in (request.running, request.fallback, request.boot)))
    return request


def _read():
    state = read_object(_state())
    if state is None:
        return {"schema": 1, "offer": None, "receipt": None, "selected": None, "previous": []}
    _expected(set(state) == {"schema", "offer", "receipt", "selected", "previous"}
              and isinstance(state["previous"], list) and len(state["previous"]) <= 8)
    if state["offer"] is not None:
        _request(state["offer"])
        _expected(type(state["offer"].get("at")) in (int, float))
    if state["selected"] is not None:
        selected = state["selected"]
        _expected(isinstance(selected, dict) and set(selected) == {"fallback", "old", "target"}
                  and all(isinstance(x, str) and 0 < len(x) < 400 for x in selected.values())
                  and selected["old"] != selected["target"])
    rec = state["receipt"]
    if rec is not None:
        _request(rec)
        _expected(rec["state"] in (*PENDING, "done", "stopped") and isinstance(rec["message"], str)
                  and isinstance(rec["steps"], list) and len(rec["steps"]) <= 5
                  and all(s["action"] in STEPS and s["result"] in ("intent", "confirmed")
                          for s in rec["steps"])
                  and all(isinstance(rec[k], str) for k in ("old", "target", "before")))
    return state


def _save(state):
    save_object(_state(), state)
    _expected(_read() == state, "Não foi possível confirmar o recibo privado. " + WARNING)


@contextmanager
def _exclusive():
    # A separate lock avoids holding the input recovery coordinator while Polkit waits.
    path = _state().with_suffix(".lock")
    private_path(path, create=True)
    with Coordinator(lock_path=path).lock(wait=0), audit_profile.normal_effects() as allowed:
        _expected(allowed, audit_profile.SUSPENDED)
        yield _read()


def _summary(rec):
    return {k: rec[k] for k in ("id", "state", "message", "steps")}


def _capacity(participant=False):
    if participant:
        result = workload.checkpoint(SimpleNamespace(ram_mib=RAM, disk_mib=DISK,
                                                     destination=DEST, rechecks=1))
    else:
        result = workload.capacity(RAM, DISK, DEST)
    _expected(result["decision"] == "ready",
              "Manutenção adiada. " + " · ".join(workload.admission_details(result)))
    thermal = result.get("thermal_guard")
    _expected(result["boot_id"] == read_boot_id() and result["ram_available_mib"] >= RAM + 4096
              and result["temperature_sensor"] and (thermal is None or thermal.get("band") == "normal"),
              "Aguarde margem comprovada de memória e temperatura no Deck.")


def _status_notice(rec, driver):
    """The receipt describes the transaction, not necessarily the current boot."""
    if rec["state"] in PENDING:
        return WARNING
    if rec["state"] != "done":
        return rec["message"]
    request = _request(rec)
    boot = read_boot_id()
    if not boot or request.model != driver.model:
        return "Operação concluída anteriormente. Confira a inicialização atual e o GRUB."
    if boot == request.boot and driver.release == request.running:
        return rec["message"]
    expected = request.fallback if request.operation == "restore" else RELEASE
    if driver.release != expected:
        return (f"O sistema iniciou com outro kernel. A operação selecionou {expected}. "
                "Confira qual entrada do GRUB foi usada.")
    if request.operation != "restore" and driver.state == "active":
        return (f"O kernel {expected} já está em uso e o driver está ativo. "
                "Não é preciso reiniciar para ativá-lo.")
    return f"O kernel {expected} já está em uso. Esta consulta não relê o padrão do GRUB."


def status(host):
    driver = host.detect()
    state = _read()
    rec, selected = state["receipt"], state["selected"]
    pending = rec is not None and rec["state"] in PENDING
    enabled = audit_profile.normal()
    lines = [f"{'Steam Deck ' + driver.model if driver.model else 'Host'} · {driver.release}", driver.message]
    if selected:
        lines.append(f"Última seleção confirmada pelo Fôlego · {RELEASE}. Retorno · {selected['fallback']}.")
    if rec:
        lines.append(f"Operação {rec['id']} · " + _status_notice(rec, driver))
    if not enabled:
        lines.append(audit_profile.SUSPENDED)
    if driver.state == "missing" and not selected:
        lines.append(f"Candidato no BigLinux · {TARGET}. A mudança permite consultar sensores compatíveis. "
                     "Não garante que a CPU sairá de 400 MHz.")
        lines.extend(host.notes())
    return {"ok": True, "driver": asdict(driver), "message": "\n".join(lines),
            "receipt": _summary(rec) if rec else None, "pending": pending,
            "can_plan": enabled and not pending and not selected and driver.state == "missing",
            "can_restore": enabled and not pending and bool(selected)}


def _review(request, key):
    items = [NAMES[request.operation], f"Steam Deck {request.model} · em uso {request.running}",
             f"Retorno preservado · {request.fallback}. Nenhum kernel será removido.",
             "O Polkit pede uma única autenticação para conferir e gravar o padrão do GRUB."]
    if request.operation == "install":
        items.extend(["O Pacman gera initramfs e menu pelos ganchos da distribuição. "
                      "O kernel atual fica selecionado até conferir as duas entradas, os módulos da Valve "
                      "e o driver do disco no initramfs.",
                      "Só este pacote será adicionado. Os índices e as atualizações pendentes do BigLinux "
                      "ficam como estão.",
                      f"O Fôlego baixa {MEGABYTES} pela rede em uso. A confirmação autoriza só esta transferência, "
                      "mesmo sem exceção para a rede." if request.download
                      else "Usar o arquivo já baixado e conferido.",
                      f"{URL}\n{SIZE} bytes\nSHA-256 {SHA256}"])
    items.append("Uma única operação, sem reinício automático. Falhas no boot podem exigir "
                 "seleção manual da entrada de retorno. Salve o trabalho e tenha uma cópia independente.")
    return {"ok": True, "id": key, "operation": request.operation, "expires_s": LIFETIME,
            "message": "\n\n".join(items), "target": TARGET, "running": request.running,
            "fallback": request.fallback, "download": request.download, "sha256": SHA256}


def propose(host, restore=False):
    with _exclusive() as state:
        rec, selected = state["receipt"], state["selected"]
        _expected(not rec or rec["state"] not in PENDING, WARNING)
        _expected(restore == bool(selected),
                  "Confira o recibo da última seleção antes de trocar o padrão.")
        fallback = selected["fallback"] if restore else None
        host.eligible(fallback)
        _capacity()
        request = host.prepare(fallback)
        key = uuid.uuid4().hex
        state["offer"] = {"id": key, "at": _time(), "request": asdict(request)}
        _save(state)
        return _review(request, key)


def _offer(state, key):
    rec, offer = state["receipt"], state["offer"]
    _expected(_id(key) and offer and offer["id"] == key and (not rec or rec["state"] not in PENDING),
              "Informe o código exato de uma revisão ainda não utilizada.")
    request = _request(offer)
    _expected(request.boot == read_boot_id() and 0 <= _time() - offer["at"] <= LIFETIME
              and (request.operation == "restore") == bool(state["selected"]),
              "Revisão vencida ou estado alterado. Revise novamente.")
    return request


def _finish(state, phase, message):
    rec = state["receipt"]
    rec.update(state=phase, message=message)
    _save(state)
    return {"ok": phase in ("done", "stopped"), **_summary(rec)}


def _transaction(host, state, request):
    rec = state["receipt"]

    def step(action, effect, confirm):
        _expected(_read() == state and audit_profile.normal(), "A autorização mudou. " + WARNING)
        rec["steps"].append({"action": action, "at": time.time(), "result": "intent"})
        _save(state)
        effect()
        confirm()
        _expected(_read() == state)
        rec["steps"][-1]["result"] = "confirmed"
        _save(state)

    def choose(action, before, after):
        step(action, lambda: host.choose(request, before, after, stamp),
             lambda: _expected(host.saved() == after, WARNING))

    restore = request.operation == "restore"
    _expected(host.prepare(request.fallback if restore else None) == request,
              "O plano mudou desde a revisão. Faça nova consulta.")
    # Before any step: a cancelled or expired prompt leaves nothing to reconcile.
    host.authorize()
    if request.download:
        step("download", lambda: host.download(request), host.verify_cache)
    if request.operation == "install":
        host.package(request)
    old, simple, target, stamp = host.entries(request, both=request.operation == "select")
    saved = host.saved()
    if restore:
        prior = state["selected"]
        _expected(prior["fallback"] == request.fallback and old == prior["old"] and saved == prior["target"],
                  "O padrão mudou fora do Fôlego. A escolha atual foi preservada.")
        target = prior["target"]
    rec.update(old=old, target=target or "", before=saved)
    _save(state)
    if restore:
        choose("restore", saved, old)
        state["selected"] = None
        return _finish(state, "done", RETURNED)

    _expected(saved == old or simple and saved in ("", "0", simple),
              "Não foi possível provar que o padrão corresponde ao kernel atual. Escolha preservada.")
    if request.operation == "install":
        # Package hooks may reorder the first simple entry. Pin the known-good
        # advanced ID before letting the package manager regenerate the menu.
        if saved != old:
            choose("fallback", saved, old)
        _capacity(participant=True)

        def installed():
            nonlocal stamp, target
            prior, _, target, stamp = host.entries(request, both=True)
            _expected(old == prior and target and host.saved() == old, WARNING)

        step("install", lambda: host.install(request, old, stamp), installed)
        rec["target"] = target
        _save(state)
        saved = old
    _expected(target and target != old, "As duas entradas não foram confirmadas.")
    choose("select", saved, target)
    state["selected"] = {"fallback": request.fallback, "old": old, "target": target}
    return _finish(state, "done", DONE)


def _reconcile(host, state, key):
    """Only observe. Even a complete installation never authorises the next step."""
    rec = state["receipt"]
    _expected(rec and rec["id"] == key and rec["state"] in PENDING,
              "Não há operação incerta com esse código.")
    if not rec["steps"]:
        return _finish(state, "stopped", "Nenhuma etapa de alteração foi iniciada.")
    request = _request(rec)
    last = rec["steps"][-1]["action"]
    driver = host.detect()
    _expected(driver.model == request.model, WARNING)
    check = Request(read_boot_id(), driver.model, driver.release, request.fallback, "restore", False)
    host.identity(check)
    if last == "download":
        host.verify_cache()
        return _finish(state, "stopped", "Pacote em cache verificado. Revise de novo para instalar.")
    both = last in ("install", "select")
    old, _, target, _ = host.entries(check, both=both)
    saved = host.saved()
    _expected(rec["old"] == old, WARNING)
    if last == "select" and saved == target == rec["target"] and target:
        state["selected"] = {"fallback": request.fallback, "old": old, "target": target}
        return _finish(state, "done", f"Padrão {RELEASE} confirmado. Confira o kernel em uso.")
    if last == "restore" and saved == old:
        state["selected"] = None
        return _finish(state, "done", RETURNED)
    if last == "restore" and saved == rec["target"]:
        return _finish(state, "stopped", "A seleção anterior continua válida. Revise antes de solicitar o retorno.")
    _expected(saved == old or last == "fallback" and saved == rec["before"], WARNING)
    return _finish(state, "stopped", STOPPED)


def _participant(host, action, key):
    """Only a live reservation belonging to this session may enter the transaction."""
    with _exclusive() as state:
        _capacity(participant=True)
        if action == "reconcile":
            return _reconcile(host, state, key)
        _expected(action == "apply")
        request = _offer(state, key)
        _expected(state == _read())
        if state["receipt"]:
            state["previous"] = (state["previous"] + [_summary(state["receipt"])])[-8:]
        rec = state["receipt"] = dict(id=key, request=asdict(request), state="running", steps=[],
                                      message="Em manutenção.", old="", target="", before="")
        state["offer"] = None
        _save(state)
        try:
            return _transaction(host, state, request)
        except ERRORS as exc:
            _expected(state == _read(), WARNING)
            message = _message(exc)
            if rec["steps"]:
                message = STEPS[rec["steps"][-1]["action"]].capitalize() + " · " + message + " " + WARNING
                return _finish(state, "unknown", message)
            return {**_finish(state, "stopped", message), "ok": False}


def _message(exc):
    if isinstance(exc, Unproven):
        return str(exc)[:750]
    if isinstance(exc, CoordinatorBusy):
        return "Outra manutenção do kernel está em andamento. Consulte o recibo."
    if isinstance(exc, FileNotFoundError):
        return "Um arquivo ou utilitário necessário não foi encontrado. Confira a instalação do BigLinux."
    return "Não foi possível confirmar todos os requisitos. Verifique o recibo antes de continuar."


def _launch(action, key):
    _expected(_id(key), "Informe o código da operação com --confirmar.")
    state = _read()
    if action == "apply":
        _offer(state, key)
    else:
        last = state["receipt"]
        _expected(action == "reconcile" and last and last["id"] == key and last["state"] in PENDING,
                  "Não há operação incerta com esse código.")
    _expected(audit_profile.normal(), audit_profile.SUSPENDED)
    argv = [sys.executable, "-I", "-m", "folego", "session", "run", "--rechecks", "0",
            "--label", "Kernel do Steam Deck", "--ram-mib", str(RAM), "--disk-mib", str(DISK),
            "--destination", DEST, "--", sys.executable, "-I", "-m", "folego.actions.deck_kernel",
            action, key]
    reply = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, start_new_session=True)
    # The durable receipt and exact ID win over process status or a lost GUI.
    rec = _read()["receipt"]
    if rec and rec["id"] == key:
        if rec["state"] in PENDING:
            return {"ok": False, **_summary(rec),
                    "message": WARNING if rec["state"] == "running" else rec["message"]}
        return {"ok": reply.returncode == 0, **_summary(rec)}
    raise Unproven("Início não comprovado. Consulte o recibo e a capacidade do host antes de continuar.")


def execute(action, key=None):
    try:
        if action == "status":
            return status(BigLinux())
        if action in ("plan", "plan-restore"):
            return propose(BigLinux(), restore=action == "plan-restore")
        return _launch(action, key)
    except ERRORS as exc:
        return {"ok": False, "message": _message(exc)}


def main(args):
    result = execute(args.sub, args.confirmar)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(result["message"])
        if args.sub.startswith("plan") and result.get("id"):
            print(f"\nPara confirmar em até 10 minutos, use folego deck-kernel apply --confirmar {result['id']}")
        elif result.get("pending"):
            print(f"\nPara conferir sem repetir, use folego deck-kernel reconcile --confirmar {result['receipt']['id']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or not _id(sys.argv[2]):
            raise SystemExit(2)
        host = BigLinux()
        try:
            result = _participant(host, *sys.argv[1:])
        finally:
            host.close()
    except ERRORS:
        raise SystemExit(1)
    raise SystemExit(0 if result["ok"] else 1)
