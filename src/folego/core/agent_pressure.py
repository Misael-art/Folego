"""Small, local, expiring request for cooperative agent load reduction.

This is an advisory channel. It never signals, throttles or suspends a process,
and a hook reading it does not prove that an agent complied.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import time
import uuid


LEVELS = {"danger", "critical"}


def _boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text(encoding='ascii').strip()


def channel_dir(runtime=None):
    root = Path(runtime or os.environ.get("XDG_RUNTIME_DIR", ""))
    if not root.is_absolute() or not root.is_dir() or root.is_symlink():
        raise ValueError("Runtime de sessão indisponível")
    root_stat = root.stat()
    if root_stat.st_uid != os.getuid() or root_stat.st_mode & 0o077:
        raise ValueError("Runtime de sessão compartilhado ou de outro usuário")
    directory = root / "folego"
    if directory.is_symlink(): raise ValueError("Canal vinculado")
    if directory.exists():
        stat = directory.stat()
        if stat.st_uid != os.getuid() or stat.st_mode & 0o077:
            raise ValueError("Canal compartilhado ou de outro usuário")
    else:
        directory.mkdir(mode=0o700)
    return directory


def _atomic(path, value):
    if path.is_symlink(): raise ValueError("Canal vinculado")
    temp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(value, output, sort_keys=True)
            output.flush(); os.fsync(output.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def publish(level, *, runtime=None, clock=time.time):
    if level not in LEVELS: raise ValueError("Nível de pressão desconhecido")
    now = clock()
    previous = current(runtime=runtime, clock=clock)
    if previous and previous["level"] == level and previous["expires_at"] - now >= 30:
        return previous
    payload = {"schema": 1, "id": uuid.uuid4().hex, "level": level,
               "boot_id": _boot_id(),
               "issued_at": now, "expires_at": now + 90,
               "request": "reduzir paralelismo ou aguardar no próximo checkpoint seguro"}
    _atomic(channel_dir(runtime) / "agent-pressure.json", payload)
    return payload


def clear(*, runtime=None):
    path = channel_dir(runtime) / "agent-pressure.json"
    if path.is_symlink(): raise ValueError("Canal vinculado")
    path.unlink(missing_ok=True)


def acknowledge(request, *, runtime=None, clock=time.time):
    """Record delivery to one opt-in hook, never compliance or reduced load."""
    active = current(runtime=runtime, clock=clock)
    if active is None or active["id"] != request.get("id"):
        return False
    if receipt(active, runtime=runtime, clock=clock):
        return True  # repeated tool calls do not write again
    _atomic(channel_dir(runtime) / "agent-pressure-receipt.json",
            {"schema": 1, "request_id": active["id"], "boot_id": active["boot_id"],
             "received_at": clock()})
    return True


def receipt(request, *, runtime=None, clock=time.time):
    try:
        path = channel_dir(runtime) / "agent-pressure-receipt.json"
        if path.is_symlink() or path.stat().st_size > 512: return None
        value = json.loads(path.read_text(encoding="utf-8"))
        if (value.get("schema") != 1 or value.get("request_id") != request["id"]
                or value.get("boot_id") != request["boot_id"]
                or not isinstance(value.get("received_at"), (int, float))
                or not request["issued_at"] <= value["received_at"] <= clock() + 5
                or request["expires_at"] <= clock()): return None
        return value
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        return None


def current(*, runtime=None, clock=time.time):
    try:
        path = channel_dir(runtime) / "agent-pressure.json"
        if path.is_symlink() or path.stat().st_size > 1024: return None
        value = json.loads(path.read_text(encoding="utf-8"))
        if (value.get("schema") != 1 or value.get("level") not in LEVELS
                or value.get("boot_id") != _boot_id()
                or not isinstance(value.get("id"), str) or len(value["id"]) != 32
                or not isinstance(value.get("expires_at"), (int, float))
                or not isinstance(value.get("issued_at"), (int, float))
                or value["issued_at"] > clock() + 5 or value["expires_at"] <= clock()):
            return None
        return value
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def attention(kind, *, runtime=None, clock=time.time):
    if kind not in ("PermissionRequest", "Stop"):
        raise ValueError("Evento de atenção desconhecido")
    payload = {"schema": 1, "id": uuid.uuid4().hex, "kind": kind,
               "at": clock(), "expires_at": clock() + 60}
    _atomic(channel_dir(runtime) / "agent-attention.json", payload)
    return payload


def latest_attention(*, runtime=None, clock=time.time):
    try:
        path = channel_dir(runtime) / "agent-attention.json"
        if path.is_symlink() or path.stat().st_size > 512: return None
        value = json.loads(path.read_text(encoding="utf-8"))
        if (value.get("schema") != 1 or value.get("kind") not in ("PermissionRequest", "Stop")
                or not isinstance(value.get("id"), str) or len(value["id"]) != 32
                or not isinstance(value.get("expires_at"), (int, float))
                or value["expires_at"] <= clock()): return None
        return value
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def _usage(snapshot, request):
    from .agents import footprint

    if (snapshot is None or snapshot.boot_id != request["boot_id"]
            or snapshot.is_stale(20) or snapshot.source("processes").status != "ok"):
        return None
    identities = set()
    groups = footprint(snapshot.procs, identities=identities)
    if not groups or any(g["cpu_measured"] != g["procs"] for g in groups.values()):
        return None
    return identities, sum(g["cpu_pct"] for g in groups.values())


class ReliefObservation:
    def __init__(self):
        self.request_id = None
        self.before = None
        self.first_low = None

    def baseline(self, request, snapshot):
        if request["id"] != self.request_id:
            self.request_id = request["id"]
            self.before = _usage(snapshot, request)
            self.first_low = None

    def observe(self, request, delivery, snapshot):
        if (request["id"] != self.request_id or not delivery or snapshot is None
                or not self.before or snapshot.ts - delivery["received_at"] < 15):
            return None
        usage = _usage(snapshot, request)
        members, before = self.before
        if not usage or usage[0] != members or before < 25 or usage[1] > before * .7:
            self.first_low = None
            return None
        if self.first_low is None or not 0 <= snapshot.mono - self.first_low <= 35:
            self.first_low = snapshot.mono
        if snapshot.mono - self.first_low >= 10:
            return round(before, 1), round(usage[1], 1)
        return None


class PressureBackend:
    def __init__(self):
        self.relief = ReliefObservation()

    def close(self):
        return None

    def perform(self, action, value=None):
        if action == "publish":
            from ..audit_profile import SUSPENDED, normal_effects
            with normal_effects() as allowed:
                if not allowed:
                    return {"message": SUSPENDED}
                payload = publish(value[0] if isinstance(value, tuple) else value)
            snapshot = None
            if isinstance(value, tuple):
                value, snapshot = value
            self.relief.baseline(payload, snapshot)
            confirmed = receipt(payload) is not None
            return {"message": ("Pedido recebido por ao menos um hook; redução de carga não comprovada."
                                if confirmed else "Pedido publicado; recebimento e redução de carga não confirmados."),
                    "request_id": payload["id"], "level": value}
        if action == "status":
            payload = current()
            if payload is None:
                return {"message": "Nenhum pedido cooperativo ativo."}
            delivery = receipt(payload)
            confirmed = delivery is not None
            observed = self.relief.observe(payload, delivery, value)
            if observed:
                before, after = observed
                return {"message": f"CPU das mesmas árvores caiu de {before:g}% para {after:g}% de um núcleo "
                                   "após o recebimento. Causa da redução indeterminada.",
                        "request_id": payload["id"], "level": payload["level"],
                        "delivery_confirmed": True, "observed_cpu_pct": observed}
            return {"message": ("Pedido recebido por ao menos um hook; redução de carga não comprovada."
                                if confirmed else "Pedido publicado; recebimento e redução de carga não confirmados."),
                    "request_id": payload["id"], "level": payload["level"],
                    "delivery_confirmed": confirmed}
        if action == "clear":
            clear()
            self.relief = ReliefObservation()
            return {"message": "Pedido cooperativo encerrado."}
        raise ValueError("Ação cooperativa desconhecida")
