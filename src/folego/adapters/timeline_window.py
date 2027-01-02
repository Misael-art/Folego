"""Private rotating pages for a saturated timeline. Never modify the JSONL archive."""
from contextlib import contextmanager
import fcntl
from hashlib import sha256
import json
import os
import stat

from ..actions.accessibility import private_path
from ..safely.atomicfile import fsync_dir, write_atomic
from .host_timeline import _entries, _private_directory, _TAIL_ROWS, _valid_sample

PAGES = 96
PAGE_BYTES = 65536
_PREFIX = b'{"schema":1,"folego_window":"'


def directory(folder):
    return folder.with_name(folder.name + "-rolling")


def _encode(sequence, rows):
    body = json.dumps(rows, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    number = f"{sequence:016d}".encode()
    digest = sha256(number + body).hexdigest().encode()
    return _PREFIX + number + b'","sha256":"' + digest + b'","rows":' + body + b'}'


def _read(path, *, header=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != 0o600 or not 0 < info.st_size <= PAGE_BYTES):
            raise ValueError("página de histórico sem proteção ou fora do limite")
        return stream.read(len(_PREFIX) + 17 if header else PAGE_BYTES + 1)


def _load(sequence, path):
    raw = _read(path)
    obj = json.loads(raw)
    rows = obj.get("rows") if isinstance(obj, dict) else None
    if (not isinstance(rows, list) or len(rows) != _TAIL_ROWS or raw != _encode(sequence, rows)
            or any(not _valid_sample(row) or row.get("schema") != 2 or not row.get("mono_ns")
                   or row["boot_id"] != rows[0]["boot_id"] for row in rows)
            or any(a["mono_ns"] >= b["mono_ns"] for a, b in zip(rows, rows[1:]))):
        raise ValueError("integridade da página não comprovada")
    return rows


@contextmanager
def _inventory(root, *, write):
    private_path(root)
    if write:
        try:
            root.mkdir(mode=0o700)
        except FileExistsError:
            pass
        else:
            fsync_dir(root.parent)
    _private_directory(root)
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, (fcntl.LOCK_EX if write else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        pages = {}
        # Fixed headers locate the newest page without a second mutable index.
        for path in _entries(root, PAGES):
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError("entrada inesperada na janela rotativa")
            header = _read(path, header=True)
            number = header[len(_PREFIX):-1]
            if (not header.startswith(_PREFIX) or not header.endswith(b'"')
                    or not number.isdigit() or len(number) != 16):
                raise ValueError("cabeçalho da página inválido")
            sequence = int(number)
            if path.name != f"{sequence % PAGES:03d}.json":
                raise ValueError("página em posição inesperada")
            pages[sequence] = path
        end = max(pages, default=-1) + 1
        if sorted(pages) != list(range(max(0, end - PAGES), end)):
            raise ValueError("janela rotativa incompleta")
        yield pages
    finally:
        os.close(fd)


class PageWriter:
    """Checkpoint one full emergency batch at a time. Resume from the last verified page."""
    def __init__(self, folder):
        self.root = directory(folder)
        self.last = None
        self.error = ""

    def record(self, rows):
        if len(rows) < _TAIL_ROWS:
            return
        boot = rows[0]["boot_id"]
        if self.last and self.last[0] == boot and rows[0]["mono_ns"] <= self.last[1]:
            return
        try:
            with _inventory(self.root, write=True) as pages:
                if pages:
                    latest = max(pages)
                    last = _load(latest, pages[latest])[-1]
                    self.last = last["boot_id"], last["mono_ns"]
                    if boot == self.last[0] and rows[0]["mono_ns"] <= self.last[1]:
                        return
                sequence = max(pages, default=-1) + 1
                raw = _encode(sequence, rows)
                if sequence >= 10**16 or len(raw) > PAGE_BYTES:
                    raise ValueError("página fora do orçamento")
                path = self.root / f"{sequence % PAGES:03d}.json"
                if len(pages) == PAGES:
                    _load(sequence - PAGES, path)  # Never replace unverified bytes.
                elif path.exists() or path.is_symlink():
                    raise ValueError("posição da página ocupada")
                write_atomic(path, raw, mode=0o600)
                self.last = boot, rows[-1]["mono_ns"]
                self.error = ""
        except (OSError, ValueError, TypeError, RecursionError, OverflowError) as exc:
            self.error = f"janela rotativa indisponível ({exc})"


def extend(folder, report, boot, limit, batches, *, since_ns=None):
    """For explicit history and a one-time incident copy, never safety probes."""
    root = directory(folder)
    capacity = report["capacity"]
    try:
        private_path(root)
        try:
            root.lstat()
        except FileNotFoundError:
            return report
        found = {}
        with _inventory(root, write=False) as pages:
            # A late upgrade may find the target behind many newer pages.
            # The private inventory is bounded by PAGES. Check every page we
            # cross, but stop at the time boundary in the requested boot only.
            for sequence in sorted(pages, reverse=True):
                rows = _load(sequence, pages[sequence])
                boot = boot or rows[0]["boot_id"]
                if rows[0]["boot_id"] == boot:
                    for row in rows:
                        if row["mono_ns"] in found:
                            raise ValueError("amostra repetida entre páginas")
                        found[row["mono_ns"]] = row
                    if (len(found) >= limit or since_ns is not None
                            and rows[0]["mono_ns"] <= since_ns):
                        break
                elif since_ns is not None and found:
                    break
        capacity["rolling"] = {"state": "observed", "pages": len(pages),
                               "page_limit": PAGES, "byte_limit": PAGES * PAGE_BYTES}
        if not found:
            return report
        for batch in batches:
            for row in batch:
                if row["boot_id"] == boot:
                    if row["mono_ns"] in found and row != found[row["mono_ns"]]:
                        raise ValueError("amostras divergentes na janela recente")
                    found[row["mono_ns"]] = row
        earlier = []
        for row in report["samples"]:
            if row["boot_id"] == boot and row.get("mono_ns"):
                if row["mono_ns"] in found and row != found[row["mono_ns"]]:
                    raise ValueError("amostras divergentes na mesma leitura")
                found[row["mono_ns"]] = row
            else:
                earlier.append(row)
        report["samples"] = (earlier + [found[key] for key in sorted(found)])[-limit:]
        detail = "janela rotativa de diagnóstico"
    except (OSError, ValueError, TypeError, RecursionError, OverflowError) as exc:
        capacity["rolling"] = {"state": "unknown"}
        detail = f"janela rotativa indisponível ({exc})"
    report["quality"] = "partial" if report["samples"] else "unknown"
    report["window_limited"] = True
    previous = report["reason"]
    if previous in ("histórico vazio", "sem amostras locais para o boot"):
        previous = ""
    report["reason"] = " · ".join(filter(None, (previous, detail)))
    return report
