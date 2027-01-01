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
CONTEXT_BYTES = 512 * 1024
CONTEXT_ROWS = 181
CONTEXT_NS = 900 * 10**9


def _bytes(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False,
                      separators=(",", ":")).encode()


def _path(folder, boot, *, context=False):
    if not _BOOT_ID.fullmatch(boot):
        raise ValueError("identidade do boot inválida")
    suffix = "-context" if context else "-incidents"
    return folder.with_name(folder.name + suffix) / (boot + ".json")


def _validate(data, boot, *, context=False):
    if not isinstance(data, dict):
        raise ValueError("incidente sem identificação")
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
    if (data["boot_id"] != boot or not isinstance(rows, list)
            or len(rows) > (CONTEXT_ROWS if context else _TAIL_ROWS)
            or not rows and not kernel
            or any(not _valid_sample(row) or row["boot_id"] != boot
                   or row.get("schema") != 2 or not row.get("mono_ns") for row in rows)
            or any(a["mono_ns"] >= b["mono_ns"] for a, b in zip(rows, rows[1:]))):
        raise ValueError("identidade ou ordem das amostras inválida")
    if context and (not rows or rows[-1]["mono_ns"] - rows[0]["mono_ns"] > CONTEXT_NS):
        raise ValueError("janela do incidente inválida")


def load(folder: Path, boot: str, *, context=False):
    path = _path(folder, boot, context=context)
    private_path(path)
    if not path.parent.exists():
        return None
    _private_directory(path.parent)
    if context:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_nlink != 1
                    or not 0 < info.st_size <= CONTEXT_BYTES):
                raise ValueError("janela do incidente sem proteção ou fora do limite")
            raw = stream.read(CONTEXT_BYTES + 1)
        if len(raw) != info.st_size:
            raise ValueError("janela do incidente alterada durante a leitura")
        value = json.loads(raw)
        if not isinstance(value, dict) or type(value.get("schema")) is not int or value["schema"] != 1:
            raise ValueError("formato da janela do incidente desconhecido")
    else:
        value = read_object(path)
    if value is None:
        return None
    data = value["data"]
    if hashlib.sha256(_bytes(data)).hexdigest() != value["sha256"]:
        raise ValueError("integridade do incidente não comprovada")
    _validate(data, boot, context=context)
    return data


def _capture(folder, boot, item):
    report = read_timeline(folder, limit=_TAIL_ROWS, boot_id=boot, tail_bytes=MAX_BYTES)
    if not report["samples"] and not (item.get("display_events") or {}).get("kernel"):
        return None
    data = {"boot_id": boot, "samples": report["samples"], "quality": report["quality"],
            "reason": report["reason"], "journal_tail": item["journal_tail"],
            "display_events": item.get("display_events"), "gap": item.get("gap")}
    return _store(folder, boot, data)


def _store(folder, boot, data, *, context=False):
    _validate(data, boot, context=context)
    maximum = CONTEXT_BYTES if context else MAX_BYTES
    payload = _bytes({"schema": 1, "data": data,
                      "sha256": hashlib.sha256(_bytes(data)).hexdigest()})
    if len(payload) > maximum:
        raise ValueError("incidente excede a cota")
    path = _path(folder, boot, context=context)
    private_path(path, create=True)
    directory = path.parent
    _private_directory(directory)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        existing = load(folder, boot, context=context)
        if existing is not None:
            return existing
        entries = _entries(directory, MAX_REPORTS)
        if len(entries) >= MAX_REPORTS:
            raise ValueError("cota de incidentes atingida")
        for entry in entries:
            info = entry.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > maximum
                    or info.st_nlink != 1 or not _BOOT_ID.fullmatch(entry.stem)
                    or entry.suffix != ".json"):
                raise ValueError("arquivo de incidentes inesperado")
        temp = directory / (uuid.uuid4().hex + ".pending")
        write_atomic(temp, payload, mode=0o600)
        rename_noreplace(temp, path)
        fsync_dir(directory)
        fsync_dir(directory.parent)
        if load(folder, boot, context=context) != data:
            raise ValueError("não foi possível confirmar o incidente")
        return data
    finally:
        os.close(fd)


def _capture_context(folder, boot, end):
    """Only once after a restart. Keep normal samples and admission reads unchanged."""
    from .timeline_window import extend
    report = read_timeline(folder, limit=CONTEXT_ROWS, boot_id=boot, tail_bytes=CONTEXT_BYTES)
    if not report.get("capacity"):
        raise ValueError("histórico sem confirmação")
    extend(folder, report, boot, CONTEXT_ROWS, (), since_ns=max(0, end - CONTEXT_NS))
    if report["capacity"].get("rolling", {}).get("state") == "unknown":
        raise ValueError("janela rotativa sem confirmação")
    rows, budget = [], CONTEXT_BYTES - 2048
    for row in reversed(report["samples"]):
        if row.get("schema") != 2 or not row.get("mono_ns"):
            break
        if not 0 <= end - row["mono_ns"] <= CONTEXT_NS:
            break
        budget -= len(_bytes(row)) + 1
        if budget < 0:
            break
        rows.append(row)
    if len(rows) <= _TAIL_ROWS or rows[0]["mono_ns"] != end:
        return None
    return _store(folder, boot, {"boot_id": boot, "samples": rows[::-1]}, context=True)


def _context_info(data):
    rows = data["samples"]
    span = (rows[-1]["mono_ns"] - rows[0]["mono_ns"]) / 1e9
    gaps = sum(b["mono_ns"] - a["mono_ns"] > 35 * 10**9 for a, b in zip(rows, rows[1:]))
    return {"state": "saved", "count": len(rows), "span_s": round(span, 1), "gaps": gaps}


def extend_context(folder, boot, report, limit):
    """Read the independent copy only on explicit diagnostic requests."""
    try:
        data = load(folder, boot, context=True)
        if not data:
            return
        by_time = {r["mono_ns"]: r for r in data["samples"]}
        earlier = []
        for row in report["samples"]:
            if not row.get("mono_ns") or row["boot_id"] != boot:
                earlier.append(row)
            elif by_time.setdefault(row["mono_ns"], row) != row:
                raise ValueError("amostras divergentes")
        report["samples"] = (earlier + [by_time[t] for t in sorted(by_time)])[-limit:]
        info = report["context"] = _context_info(data)
        reason = f"incidente · {info['count']} amostras em {info['span_s']:g} s · {info['gaps']} lacuna(s)"
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        report["context"] = {"state": "unknown"}
        reason = "janela preservada sem confirmação"
    report["window_limited"] = True
    report["quality"] = "partial" if report["samples"] else "unknown"
    report["reason"] = " · ".join(filter(None, (report["reason"], reason)))


def incident(folder, boot, item, *, record=False, latest=True):
    try:
        data = load(folder, boot)
        if data is None and record and item.get("end") == "inconclusive":
            data = _capture(folder, boot, item)
        if data:
            result = {"state": "saved", "count": len(data["samples"]), "detail": "incidente preservado"}
            try:
                context = load(folder, boot, context=True)
                if (not context and record and latest and item.get("end") == "inconclusive"
                        and data["samples"]):
                    context = _capture_context(folder, boot, data["samples"][-1]["mono_ns"])
                if context:
                    info = result["context"] = _context_info(context)
                    result["detail"] += f" · {info['count']} amostras em {info['span_s']:g} s"
                    if info["gaps"]:
                        result["detail"] += f" · {info['gaps']} lacuna(s)"
                elif latest and data["samples"]:
                    result["context"] = {"state": "missing"}
                    result["detail"] += " · somente a cópia curta"
            except (OSError, ValueError, KeyError, TypeError, RecursionError):
                result.update(context={"state": "unknown"}, detail="incidente preservado · janela ampliada indisponível")
            # Rotation can remove the kernel line after the original capture.
            current = (item.get("display_events") or {}).get("kernel", [])
            saved = (data.get("display_events") or {}).get("kernel", [])
            if missing := [event for event in saved if event not in current]:
                from .kernel_evidence import LABELS
                labels = dict.fromkeys(LABELS[event["kind"]] for event in missing)
                result["detail"] += " · sinais preservados do kernel · " + ", ".join(labels)
            return result
        return {"state": "missing", "detail": "sem cópia do incidente"}
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        return {"state": "unknown", "detail": f"cópia do incidente não confirmada ({exc})"}
