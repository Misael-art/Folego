"""Enable or disable the crash evidence drop-ins through one pkexec request.

The files on disk are the authority. An intention is saved before the
privileged request; the root-owned receipt and a fresh read of both files
settle it. A missing receipt is ``unknown``, never "nothing happened".
"""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import json
import os
import re
import stat
import subprocess
import time
from pathlib import Path

from .. import paths
from ..core import crash_evidence as spec
from ..safely.audit import AuditLog
from ..safely.persist import read_json, write_json_atomic
from .accessibility import private_path

STAGES = {0: "nada alterado", 1: "arquivos alterados", 2: "journal reiniciado",
          3: "GRUB regenerado"}


class CrashEvidenceError(RuntimeError):
    pass


def state_path() -> Path:
    return paths.state_dir() / "crash-evidence.json"


def _boot_id() -> str:
    try:
        return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    except OSError:
        return ""


def _read(path: str, owner_uid: int) -> str | None:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise CrashEvidenceError(f"{path} ilegível: {exc.strerror}") from exc
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_size > 8192
                or info.st_uid != owner_uid or info.st_mode & 0o022):
            return "\0foreign"
        return os.read(fd, 8193).decode("utf-8", "replace")
    finally:
        os.close(fd)


def receipt(operation_id: str, *, dropin: str = spec.JOURNALD_DROPIN):
    """``(action, code, stage)`` from the root-owned receipt, or None if absent."""
    if not re.fullmatch(r"[a-f0-9]{32}", operation_id):
        raise ValueError("ID de operação inválido")
    try:
        fd = os.open(f"{dropin}.result-{operation_id}", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                or stat.S_IMODE(info.st_mode) & 0o022):
            raise CrashEvidenceError("recibo privilegiado não comprovado")
        fields = os.read(fd, 256).decode("ascii").split()
    finally:
        os.close(fd)
    if (len(fields) != 4 or fields[0] != operation_id or fields[1] not in spec.ACTIONS
            or not fields[2].isdigit() or fields[3] not in ("0", "1", "2", "3")):
        raise CrashEvidenceError("recibo privilegiado inválido")
    return fields[1], int(fields[2]), int(fields[3])


class CrashEvidence:
    """Backend for ``DesktopController`` and the CLI; never runs on the GUI thread."""

    def __init__(self, *, run=subprocess.run, receipt_fn=receipt, audit=None,
                 cmdline_path="/proc/cmdline", journald=spec.JOURNALD_DROPIN,
                 grub=spec.GRUB_DROPIN, path=None, clock=time.time, owner_uid=0):
        self.run = run
        self.receipt_fn = receipt_fn
        self.audit = audit
        self.cmdline_path = cmdline_path
        self.journald = journald
        self.grub = grub
        self.path = Path(path) if path else state_path()
        self.clock = clock
        self.owner_uid = owner_uid

    def close(self):
        pass

    # --- observation ------------------------------------------------------
    def _last(self):
        value, problems = read_json(self.path)
        if problems:
            raise CrashEvidenceError("Registro da evidência de cortes ilegível; revisão manual")
        if value is None:
            return None
        if (not isinstance(value, dict) or value.get("schema") != 1
                or value.get("action") not in spec.ACTIONS
                or not re.fullmatch(r"[a-f0-9]{32}", str(value.get("operation_id")))
                or value.get("state") not in ("intended", "ok", "partial", "refused", "unknown")):
            raise CrashEvidenceError("Registro da evidência de cortes inválido; revisão manual")
        return value

    def _files(self):
        return {"journald": spec.file_state(_read(self.journald, self.owner_uid), spec.JOURNALD_TEXT),
                "grub": spec.file_state(_read(self.grub, self.owner_uid), spec.GRUB_TEXT)}

    def status(self) -> dict:
        from ..adapters.kernel_evidence import observe_pstore, pstore_text
        pstore = observe_pstore()
        files = self._files()
        try:
            active_flags = spec.cmdline_flags(Path(self.cmdline_path).read_text(encoding="utf-8"))
        except OSError:
            active_flags = None
        last = self._last()
        if last and last["state"] in ("intended", "unknown"):
            last = self._settle(last)
        values = set(files.values())
        state = ("foreign" if "foreign" in values else "enabled" if values == {"ours"}
                 else "disabled" if values == {"absent"} else "partial")
        enabled = state == "enabled"
        if state == "foreign":
            message = ("Há um arquivo com o mesmo nome e conteúdo diferente do Fôlego; "
                       "nada será alterado. Revise "
                       + " e ".join(p for p, k in ((self.journald, "journald"), (self.grub, "grub"))
                                    if files[k] == "foreign") + ".")
        elif state == "partial":
            message = "Só parte da configuração está presente."
        elif enabled:
            message = "Ativa: journal de até 500 MB gravado a cada 15 s."
            if active_flags:
                message += (" O kernel atual ainda usa " + " ".join(active_flags)
                            + "; vale após reiniciar.")
            elif active_flags is not None:
                message += " Kernel sem " + " ".join(spec.FLAGS) + "."
        else:
            message = "Desligada: vale a configuração do sistema."
        if last and last["state"] in ("partial", "unknown"):
            message += " Última solicitação: " + last.get("detail", last["state"]) + "."
        return {"guard": True, "state": state, "enabled": enabled, "files": files,
                "kernel_flags": active_flags,
                "unavailable": state == "foreign" or bool(last and last["state"] == "unknown"),
                "last": last, "pstore": pstore, "message": message + "\n" + pstore_text(pstore)}

    def _settle(self, last):
        try:
            found = self.receipt_fn(last["operation_id"])
        except (OSError, ValueError, CrashEvidenceError) as exc:
            found, problem = None, str(exc)
        else:
            problem = ""
        if found is None:
            last = dict(last, state="unknown",
                        detail=problem or "sem recibo do comando privilegiado; confira os arquivos")
        else:
            last = dict(last, **self._outcome(last["action"], found))
        return last

    def _outcome(self, action, found):
        got_action, code, stage = found
        target = "ours" if action == "enable" else "absent"
        files_ok = set(self._files().values()) == {target}
        if got_action != action:
            return {"state": "unknown", "detail": "recibo de outra ação"}
        if code == 0 and stage == 3 and files_ok:
            return {"state": "ok", "detail": "arquivos, journal e GRUB confirmados"}
        if stage == 0:
            return {"state": "refused", "detail": f"comando encerrou antes de alterar (código {code})"}
        return {"state": "partial",
                "detail": f"parou em: {STAGES[stage]} (código {code})"}

    # --- effect -----------------------------------------------------------
    @contextmanager
    def _operation_lock(self):
        path = self.path.with_suffix(".lock")
        private_path(path, create=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600):
                raise CrashEvidenceError("Trava do diagnóstico sem identidade privada")
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise CrashEvidenceError("Já existe uma solicitação de diagnóstico em andamento") from None
            yield
        finally:
            os.close(fd)

    def set_enabled(self, enabled: bool) -> dict:
        with self._operation_lock():
            return self._set_enabled_locked(enabled)

    def _set_enabled_locked(self, enabled: bool) -> dict:
        from ..audit_profile import SUSPENDED, normal_effects
        action = "enable" if enabled else "disable"
        current = self.status()
        if current["state"] == "foreign":
            return dict(current, failed=True, outcome="refused")
        if current["last"] and current["last"]["state"] == "unknown":
            return dict(current, failed=True, outcome="unknown")
        if current["state"] == ("enabled" if enabled else "disabled") and not (
                current["last"] and current["last"]["state"] == "partial"):
            return current
        argv, operation_id = spec.command(action)
        with normal_effects() as allowed:
            if not allowed:
                return dict(current, failed=True, outcome="refused", message=SUSPENDED)
            write_json_atomic(self.path, {"schema": 1, "operation_id": operation_id,
                                          "action": action, "boot_id": _boot_id(),
                                          "at": self.clock(), "state": "intended"},
                              keep_backup=False)
            stdout, returncode = "", None
            try:
                completed = self.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                                     text=True, timeout=300)
                stdout, returncode = completed.stdout or "", completed.returncode
            except OSError as exc:
                record = {"state": "refused", "detail": f"pkexec não iniciado: {exc}"}
            except subprocess.TimeoutExpired:
                record = None
            else:
                record = None
            last = self._last()
            if record is None:
                last = self._settle(last)
                if (last["state"] == "unknown" and returncode in (126, 127)
                        and not stdout.strip()):
                    last = dict(last, state="refused", detail="autenticação cancelada ou não autorizada")
            else:
                last = dict(last, **record)
            write_json_atomic(self.path, last, keep_backup=False)
        try:
            (self.audit or AuditLog()).append(
                kind="crash-evidence", action_id=operation_id, outcome=last["state"],
                targets=[self.journald, self.grub], error=last.get("detail"),
                actor="user-confirm")
        except (OSError, ValueError):
            pass
        result = self.status()
        if last["state"] != "ok":
            result["failed"] = True
            result["outcome"] = last["state"]
            result["message"] = f"Solicitação {last['state']}: {last.get('detail', '')}. " + result["message"]
        return result

    def perform(self, action, value=None):
        if action == "status":
            return self.status()
        if action in ("enable", "disable"):
            return self.set_enabled(action == "enable")
        raise ValueError("Ação de evidência de cortes desconhecida")


def to_json(report: dict) -> str:
    return json.dumps(dict(schema=1, **report), ensure_ascii=False)
