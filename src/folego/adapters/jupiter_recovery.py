"""A small boot-scoped latch shared by the resource worker and participants.

The latch stores measurements only. No control of other processes or hardware.
"""
from contextlib import contextmanager
import fcntl
import math
import os
import stat
import uuid

from .. import paths
from ..actions.accessibility import private_path, read_object, save_object
from ..core.cpu_frequency import FLOOR_KHZ, MAX_GAP_S, RECOVERY_KHZ, RECOVERY_S, jupiter_khz, valid_clocks
from ..core.host_guard import thermal_guard
from ..core.snapshot import OK
from .thermal_window import WINDOW_S

UNKNOWN = "Recuperação do Jupiter sem evidência confiável"
WAIT = "Recuperação do Jupiter pendente. Aguarde frequência e temperatura estáveis por pelo menos 40 s."


@contextmanager
def _locked(path):
    lock = path.with_suffix(".lock")
    private_path(lock, create=True)
    fd = os.open(lock, os.O_NOFOLLOW | os.O_RDWR | os.O_CREAT | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("trava de recuperação inválida")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def _clock(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def _check(old):
    if (set(old) != {"schema", "kind", "boot_id", "state", "sensor", "last", "since", "count", "until"}
            or old["kind"] != "jupiter-recovery" or not isinstance(old["boot_id"], str)
            or str(uuid.UUID(old["boot_id"])) != old["boot_id"]
            or old["state"] not in ("hold", "recovering", "clear")
            or not isinstance(old["sensor"], str) or len(old["sensor"]) > 80
            or not all(_clock(old[k]) for k in ("last", "since", "until"))
            or not 0 <= old["since"] <= old["last"] or old["until"] > old["last"] + WINDOW_S
            or type(old["count"]) is not int or not 0 <= old["count"] <= 3
            or (old["count"] == 0) != (old["since"] == 0)
            or (old["state"] == "hold" and old["count"] != 0)
            or (old["state"] == "clear" and (old["count"] != 3 or old["until"] > old["last"]
                                              or old["last"] - old["since"] < RECOVERY_S))):
        raise ValueError("estado de recuperação inválido")


def observe(boot, now, sensor, thermal, khz, *, directory=None):
    """Use the most restrictive complete reading seen in this check."""
    path = (directory or paths.state_dir()) / "jupiter-recovery.json"
    try:
        if (not isinstance(boot, str) or str(uuid.UUID(boot)) != boot or not _clock(now) or not now
                or not isinstance(sensor, str) or len(sensor) > 80):
            raise ValueError("identidade ausente")
        with _locked(path):
            old = read_object(path)
            if old is not None:
                _check(old)
                if old["boot_id"] != boot:
                    old = None
                elif old["last"] > now:
                    raise ValueError("relógio inconsistente")
            band = thermal["band"]
            hot = band in ("hold", "stop")
            blocked = hot or (khz is not None and khz <= FLOOR_KHZ)
            complete = khz is not None and band != "unknown" and bool(sensor)
            if not blocked and (not old or old["state"] == "clear"):
                return {"state": "clear"} if complete else {"state": "unknown", "reason": UNKNOWN}
            until = old["until"] if old else 0
            if band == "stop":
                until = now + WINDOW_S
            state, since, count = "hold" if blocked else "recovering", 0, 0
            if complete and band == "normal" and khz >= RECOVERY_KHZ:
                since, count = now, 1
                if (old and old["count"] and old["sensor"] == sensor
                        and now - old["last"] <= MAX_GAP_S):
                    last = old["last"]
                    since, count = old["since"], min(3, old["count"] + int(now > last))
                if count >= 3 and now - since >= RECOVERY_S and now >= until:
                    state = "clear"
            value = dict(schema=1, kind="jupiter-recovery", boot_id=boot, state=state,
                         sensor=sensor, last=now, since=since, count=count, until=until)
            # Frequent polls and a prolonged floor must not cause a stream of fsyncs.
            if (not old or old["state"] != state or old["sensor"] != sensor or until != old["until"]
                    or bool(old["count"]) != bool(count)
                    or (count and now - old["last"] >= 8)):
                save_object(path, value)
            if not complete:
                return {"state": "unknown", "reason": UNKNOWN}
            return {"state": state, "stable_s": round(now - since, 1) if count else 0,
                    "remaining_peak_s": max(0, math.ceil(until - now))}
    except (OSError, ValueError, OverflowError, RecursionError):
        return {"state": "unknown", "reason": UNKNOWN}


def from_snapshot(snapshot, directory):
    temperature = snapshot.temperature_c if snapshot.source("temperature").status == OK else None
    thermal = thermal_guard(temperature, snapshot.thermal_passive_c, jupiter=True)
    clocks = snapshot.cpu_frequency_khz
    khz = jupiter_khz(clocks) if valid_clocks(clocks, snapshot.cpu_count) else None
    return observe(snapshot.boot_id, snapshot.mono, snapshot.temperature_sensor, thermal, khz,
                   directory=directory)
