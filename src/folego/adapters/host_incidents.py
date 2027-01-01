"""Private, bounded, immutable evidence for boots without an orderly end."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import uuid

from ..actions.accessibility import private_path, read_object
from ..safely.atomicfile import fsync_dir, rename_noreplace, write_atomic
from .host_timeline import (_BOOT_ID, _TAIL_ROWS, _entries, _private_directory,
                            _valid_sample, read_timeline)

MAX_REPORTS = 16
MAX_BYTES = 65536


def _bytes(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode()


def _path(folder, boot):
    if not _BOOT_ID.fullmatch(boot):
        raise ValueError("identidade do boot inválida")
    return folder.with_name(folder.name + "-incidents") / (boot + ".json")


def _validate(data, boot):
    rows = data["samples"]
    evidence = data.get("display_events") or {}
    from .kernel_evidence import LABELS
    if not isinstance(evidence, dict):
        raise ValueError("evidência de vídeo inválida")
    kernel = evidence.get("kernel", [])
    if (not isinstance(kernel, list) or len(kernel) > 24
            or any(not isinstance(e, dict) or e.get("kind") not in LABELS
                   or type(e.get("mono_us")) is not int or e["mono_us"] < 0 for e in kernel)):
        raise ValueError("evidência do kernel inválida")
    if (data["boot_id"] != boot or not isinstance(rows, list) or len(rows) > _TAIL_ROWS
            or not rows and not kernel
            or any(not _valid_sample(row) or row["boot_id"] != boot
                   or row.get("schema") != 2 or not row.get("mono_ns") for row in rows)
            or any(a["mono_ns"] >= b["mono_ns"] for a, b in zip(rows, rows[1:]))):
        raise ValueError("identidade ou ordem das amostras inválida")


def load(folder: Path, boot: str):
    path = _path(folder, boot)
    private_path(path)
    if not path.parent.exists():
        return None
    _private_directory(path.parent)
    value = read_object(path)
    if value is None:
        return None
    data = value["data"]
    if hashlib.sha256(_bytes(data)).hexdigest() != value["sha256"]:
        raise ValueError("integridade do incidente não comprovada")
    _validate(data, boot)
    return data


def _capture(folder, boot, item):
    report = read_timeline(folder, limit=_TAIL_ROWS, boot_id=boot, tail_bytes=MAX_BYTES)
    if not report["samples"] and not (item.get("display_events") or {}).get("kernel"):
        return None
    data = {"boot_id": boot, "samples": report["samples"], "quality": report["quality"],
            "reason": report["reason"], "journal_tail": item["journal_tail"],
            "display_events": item.get("display_events"), "gap": item.get("gap")}
    _validate(data, boot)
    payload = _bytes({"schema": 1, "data": data,
                      "sha256": hashlib.sha256(_bytes(data)).hexdigest()})
    if len(payload) > MAX_BYTES:
        raise ValueError("incidente excede 64 KiB")
    path = _path(folder, boot)
    private_path(path, create=True)
    directory = path.parent
    _private_directory(directory)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        existing = load(folder, boot)
        if existing is not None:
            return existing
        entries = _entries(directory, MAX_REPORTS)
        if len(entries) >= MAX_REPORTS:
            raise ValueError("cota de incidentes atingida")
        for entry in entries:
            info = entry.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > MAX_BYTES
                    or info.st_nlink != 1 or not _BOOT_ID.fullmatch(entry.stem)
                    or entry.suffix != ".json"):
                raise ValueError("arquivo de incidentes inesperado")
        temp = directory / (uuid.uuid4().hex + ".pending")
        write_atomic(temp, payload, mode=0o600)
        rename_noreplace(temp, path)
        fsync_dir(directory)
        fsync_dir(directory.parent)
        if load(folder, boot) != data:
            raise ValueError("não foi possível confirmar o incidente")
        return data
    finally:
        os.close(fd)


def incident(folder, boot, item, *, record=False):
    try:
        data = load(folder, boot)
        if data is None and record and item.get("end") == "inconclusive":
            data = _capture(folder, boot, item)
        if data:
            return {"state": "saved", "count": len(data["samples"]), "detail": "incidente preservado"}
        return {"state": "missing", "detail": "sem cópia do incidente"}
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        return {"state": "unknown", "detail": f"cópia do incidente não confirmada ({exc})"}
