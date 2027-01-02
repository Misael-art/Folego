"""Bounded post-mortem signals. No raw logs, firmware writes or boot attribution by mtime."""
import os
from pathlib import Path
import re
import stat

from .. import paths


# Avoid generic words such as "watchdog" and "thermal" in normal boot messages.
_SIGNALS = {
    "panic": r"kernel panic|kernel BUG at|Oops:|BUG: unable to handle",
    "lockup": r"(?:soft|hard)[ -]?lockup|blocked for more than|rcu: .*detected stalls",
    "oom": r"out of memory:|invoked oom-killer|oom-kill:",
    "thermal": r"critical temperature reached|temperature above threshold|thermal shutdown",
    "hardware": r"hardware error|machine check exception",
    "storage": r"I/O error|nvme.*(?:timeout|timed out|resetting controller)|BTRFS.*error \(device",
    "gpu": r"gpu (?:hang|reset|fault)|ring .*timeout|amdgpu.*(?:timed out|page fault)|flip_done timed out",
}
KERNEL_PATTERN = "|".join(_SIGNALS.values())
_CODES = tuple((key, re.compile(value, re.I)) for key, value in _SIGNALS.items())
LABELS = {"panic": "panic ou erro interno", "lockup": "travamento", "oom": "memória esgotada",
          "thermal": "proteção térmica", "hardware": "erro de hardware",
          "storage": "erro de armazenamento", "gpu": "falha ou reset da GPU"}
_RECORD = re.compile(r"(?:dmesg|console)-(?:efi|ramoops|erst|pstore-blk)-[0-9A-Za-z_.-]{1,80}")
_DIR = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
_SIZE = 16384


def signal(message):
    return next((name for name, pattern in _CODES if pattern.search(message)), None)


def _read_store(root, owner):
    """Inspect at most 24 directory entries and 4 x 16 KiB, including systemd subfolders."""
    result = {"state": "ok", "records": 0, "signals": []}
    remaining = 24

    def visit(fd, nested=False):
        nonlocal remaining
        info = os.fstat(fd)
        if info.st_uid != owner or info.st_mode & 0o022:
            raise ValueError
        with os.scandir(fd) as entries:
            for entry in entries:
                if remaining == 0 or result["records"] == 4:
                    result["state"] = "limited"
                    return
                remaining -= 1
                if not nested and re.fullmatch(r"[0-9]{1,24}", entry.name):
                    sub = os.open(entry.name, _DIR, dir_fd=fd)
                    try:
                        visit(sub, True)
                    finally:
                        os.close(sub)
                    continue
                if not _RECORD.fullmatch(entry.name):
                    result["state"] = "limited"
                    continue
                flags = os.O_NOFOLLOW | os.O_RDONLY | os.O_NONBLOCK
                with os.fdopen(os.open(entry.name, flags, dir_fd=fd), "rb") as stream:
                    info = os.fstat(stream.fileno())
                    if (not stat.S_ISREG(info.st_mode) or info.st_uid != owner
                            or info.st_nlink != 1 or info.st_mode & 0o022):
                        raise ValueError
                    raw = stream.read(_SIZE + 1)
                result["records"] += 1
                if not raw or len(raw) > _SIZE or b"\x00" in raw:
                    result["state"] = "limited"
                for line in raw[:_SIZE].decode("utf-8", "replace").splitlines():
                    kind = signal(line)
                    if kind and kind not in result["signals"]:
                        result["signals"].append(kind)
    try:
        fd = os.open(root, _DIR)
        try:
            visit(fd)
        finally:
            os.close(fd)
    except (ValueError, OSError):
        result["state"] = "unknown"
    return result


def observe_pstore(sys_root=None, archive="/var/lib/systemd/pstore", *, owner=0):
    sys = Path(sys_root or paths.sys_root())
    try:
        with (sys / "module/efi_pstore/parameters/pstore_disable").open("rb") as stream:
            raw = stream.read(8).strip()
    except OSError:
        raw = None
    return {"efi": {b"Y": "disabled", b"1": "disabled", b"N": "allowed",
                    b"0": "allowed"}.get(raw, "unknown"),
            "live": _read_store(sys / "fs/pstore", owner),
            "archive": _read_store(archive, owner)}


def pstore_text(data):
    efi = {"disabled": "desativado", "allowed": "permitido, gravação não comprovada"}.get(
        data.get("efi"), "desconhecido")
    parts = [f"pstore EFI {efi}"]
    for key, name in (("live", "kernel"), ("archive", "arquivo do systemd")):
        part = data[key]
        count = part["records"]
        detail = {"limited": "parcial", "unknown": "leitura não confirmada"}.get(part["state"])
        summary = f"{count} registro(s)" if not detail or count else ""
        labels = ", ".join(LABELS[k] for k in part["signals"])
        parts.append(" ".join(filter(None, (name, summary, detail, labels))))
    return " · ".join(parts) + ". Registros do pstore sem atribuição a um boot."


def kernel_text(report):
    if not report or report.get("state") != "limited" or "kernel" not in report:
        return "Journal do kernel sem confirmação"
    events = report["kernel"]
    if not events:
        return "Sem sinal crítico identificado na janela limitada do kernel"
    return "Kernel · " + ", ".join(dict.fromkeys(LABELS[e["kind"]] for e in events))
