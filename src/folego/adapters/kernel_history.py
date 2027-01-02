"""User-requested comparison of recorded boot endings, with no bootloader access."""
import json
import re
import subprocess
import uuid

from ..core.sessions import read_boot_id
from .accessibility import bounded_command
from .host_guard import _BOOT_END_MESSAGES, _BOOT_END_PATTERN

_RELEASE = re.compile(r"Linux version ([0-9][a-zA-Z0-9._+-]{0,94})(?:\s|$)")


def _journal(*args):
    result = bounded_command(["journalctl", "--no-pager", "-o", "json", *args],
                             timeout=2.5, max_bytes=65536)
    if result.returncode or result.stderr.strip():
        raise ValueError("diário parcial")
    return result.stdout


def _items(active):
    listing = json.loads(_journal("--list-boots", "-n", "9"))
    if not isinstance(listing, list) or not 1 <= len(listing) <= 9:
        raise ValueError
    boots = {}
    for index, row in enumerate(listing, 1-len(listing)):
        boot = row["boot_id"]
        if (type(row["index"]) is not int or row["index"] != index or boot in boots
                or not re.fullmatch(r"[0-9a-f]{32}", boot) or (index == 0) != (boot == active)):
            raise ValueError
        first, last = row["first_entry"], row["last_entry"]
        if type(first) is not int or type(last) is not int or not 0 < first <= last:
            raise ValueError
        if index:
            boots[boot] = {"boot_id": str(uuid.UUID(hex=boot)), "kernel": None, "first_us": first,
                           "last_us": last, "end": "inconclusive"}
    if not boots:
        return []
    matches = ["_BOOT_ID=" + boot for boot in boots]
    raw = _journal("--output-fields=MESSAGE,_SYSTEMD_UNIT,_TRANSPORT", "-n", "32",
                   "--case-sensitive=yes", "-g", "^Linux version |" + _BOOT_END_PATTERN,
                   "_TRANSPORT=kernel", *matches, "+", "_SYSTEMD_UNIT=systemd-logind.service", *matches)
    rows = raw.splitlines()
    if len(rows) >= 32:
        raise ValueError
    for line in rows:
        row = json.loads(line)
        item = boots[row["_BOOT_ID"]]
        message = row["MESSAGE"]
        if row.get("_TRANSPORT") == "kernel" and (match := _RELEASE.match(message)):
            if item["kernel"] and item["kernel"] != match[1]:
                raise ValueError
            item["kernel"] = match[1]
        elif (row.get("_SYSTEMD_UNIT") == "systemd-logind.service"
              and isinstance(message, str) and message.removesuffix(".") in _BOOT_END_MESSAGES):
            item["end"] = "shutdown_recorded"
        else:
            raise ValueError
    return list(boots.values())


def compare():
    try:
        active = read_boot_id().replace("-", "")
        if not re.fullmatch(r"[0-9a-f]{32}", active):
            raise ValueError
        items = _items(active)
        if active != read_boot_id().replace("-", ""):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.SubprocessError):
        return {"quality": "unknown", "boots": [], "kernels": {},
                "detail": "Comparação indisponível. Confira o acesso ao journal e os boots retidos."}
    groups = {}
    missing = 0
    for item in items:
        if not item["kernel"]:
            missing += 1
            continue
        counts = groups.setdefault(item["kernel"], {"requested": 0, "without_record": 0})
        counts["requested" if item["end"] == "shutdown_recorded" else "without_record"] += 1
    lines = ["Sessões anteriores no journal · sessão atual excluída"]
    for release, row in reversed(groups.items()):
        lines.append(f"{release} · {row['requested']} com pedido de encerramento · "
                     f"{row['without_record']} sem registro final")
    if missing:
        lines.append(f"Kernel não identificado em {missing} sessão(ões).")
    if not items:
        lines.append("Sem sessão anterior disponível.")
    lines.append("O pedido não confirma a conclusão. A ausência de registro não comprova falha do kernel.")
    return {"quality": "partial" if missing or not items else "ok", "boots": items, "kernels": groups,
            "detail": "\n".join(lines)}
