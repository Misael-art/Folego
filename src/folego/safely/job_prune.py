"""Bounded collection of empty, certified runs in managed Btrfs generations."""
import os
import re
import stat
import time
import uuid

from .atomicfile import fsync_dir, rename_noreplace
from .job_layout import closed_stores, stores_for

MIN_AGE = 7 * 86400
BATCH = 16
JOURNAL = ".cleanup.json"
EMPTY = ("general", "pytest-root")


def _eligible(run, cutoff):
    from .jobtemp import _manifest, _completed

    if not re.fullmatch(r"run-[a-z0-9_]{8}", run.name):
        return None
    value = _manifest(run / "run.json")
    finished = value.get("finished_at")
    fields = {"schema", "run_id", "uid", "launcher_pid", "state", "child", "root_identity",
              "run_identity", "inherited_tmpdir", "note", "created_boot", "session", "finished_at"}
    if (set(value) - {"maintenance_due"} != fields or value["schema"] != 3 or not _completed(value)
            or value.get("created_boot") != value["child"]["boot_id"]
            or type(finished) not in (float, int) or not 0 < finished <= cutoff):
        return None
    with os.scandir(run) as entries:
        names = set()
        for entry in entries:
            if entry.name not in (*EMPTY, "run.json"):
                return None
            names.add(entry.name)
    if names != {*EMPTY, "run.json"}:
        return None
    receipt = (run / "run.json").lstat()
    if receipt.st_nlink != 1 or not stat.S_ISREG(receipt.st_mode):
        return None
    for name in EMPTY:
        path = run / name
        info = path.lstat()
        if (not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700
                or info.st_uid != os.getuid() or info.st_dev != receipt.st_dev):
            return None
        with os.scandir(path) as entries:
            if next(entries, None) is not None:
                return None
    return value, receipt.st_dev, receipt.st_ino, receipt.st_mtime_ns


def _remove(run, expected, operation):
    """Only rmdir empty directories. Isolate the exact receipt before unlink."""
    from .jobtemp import _manifest

    staged = run.parent / (".receipt-" + operation)
    fd = os.open(run, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if (not os.path.samestat(os.fstat(fd), run.lstat())
                or _manifest(run / "run.json") != expected[0]):
            raise OSError("execução mudou")
        for name in EMPTY:
            os.rmdir(name, dir_fd=fd)
        with os.scandir(fd) as entries:
            only_receipt = all(entry.name == "run.json" for entry in entries)
        if not only_receipt or _manifest(run / "run.json") != expected[0]:
            raise OSError("conteúdo mudou durante a limpeza")
        rename_noreplace(run / "run.json", staged)
        info = staged.lstat()
        if ((info.st_dev, info.st_ino, info.st_mtime_ns) != expected[1:]
                or info.st_nlink != 1 or not stat.S_ISREG(info.st_mode)
                or not os.path.samestat(os.fstat(fd), run.lstat())):
            raise OSError("recibo mudou durante a limpeza")
        run.rmdir()
        if staged.lstat() != info:
            raise OSError("recibo isolado mudou")
        staged.unlink()
        fsync_dir(run.parent)
    finally:
        os.close(fd)


def _unreferenced(store, batch):
    from .job_references import verified_free

    try:
        return _local_unreferenced(store)
    except OSError as exc:
        if not isinstance(exc.__cause__, PermissionError):
            raise
        free = verified_free(batch)
        return lambda run, proof: run.name in free


def _local_unreferenced(store):
    from ..actions.tmpfs.holders import holder_index
    from .jobtemp import _consumers

    sessions, consumers, pids = _consumers()
    holders = holder_index(proc_root="/proc", pids=pids, prefixes=(str(store),),
                           include_process_refs=True, deadline_s=1, max_fds=16384)
    if not pids or holders.state != "complete" or holders.proc_count != len(pids):
        raise OSError("referências incompletas; histórico preservado")

    def available(run, proof):
        return (proof[0]["session"] not in sessions and run.name not in consumers
                and not holders.pids_holding(str(run)))

    return available


def collect(root, store):
    """Caller holds the root and audit guards. Never replay an uncertain batch."""
    from ..actions.accessibility import read_object, save_object
    from .jobtemp import MAX_STORED_RUNS

    journal = store / JOURNAL
    last = read_object(journal)
    if last is not None and (last.get("state") != "done" or type(last.get("total")) is not int
                             or last["total"] < 0):
        raise OSError("limpeza anterior incerta; revisar o diário")
    cutoff = time.time() - MIN_AGE
    deadline = time.monotonic() + 1
    candidates = []
    with os.scandir(store) as entries:
        for index, entry in enumerate(entries):
            if index >= MAX_STORED_RUNS + 3 or time.monotonic() >= deadline:
                raise OSError("inventário de limpeza incompleto")
            if not entry.is_dir(follow_symlinks=False) or not entry.name.startswith("run-"):
                continue
            run = store / entry.name
            try:
                proof = _eligible(run, cutoff)
            except (OSError, ValueError):
                continue
            if proof:
                candidates.append((proof[0]["finished_at"], run, proof))
    if not candidates:
        return 0
    ordered = [(run, proof) for _, run, proof in sorted(candidates)]
    available = _unreferenced(store, ordered[:BATCH])
    batch = [(run, proof) for run, proof in ordered if available(run, proof)][:BATCH]
    if not batch:
        return 0
    intent = {"schema": 1, "operation_id": uuid.uuid4().hex, "state": "prepared",
              "total": last["total"] if last else 0,
              "runs": {run.name: proof[0]["run_identity"] for run, proof in batch}}
    if store == root or store not in stores_for(root) + closed_stores(root) or read_object(journal) != last:
        raise OSError("área de limpeza mudou")
    save_object(journal, intent)
    # Recheck consumers after durable intent, before the short destructive phase.
    try:
        available = _unreferenced(store, batch)
    except (OSError, ValueError):
        # No removal has started. A future cycle must obtain two new proofs.
        if read_object(journal) == intent:
            save_object(journal, {**intent, "state": "done", "removed": [], "blocked": True})
        raise
    removed = []
    deadline = time.monotonic() + 1
    for run, proof in batch:
        if time.monotonic() >= deadline:
            break
        if not available(run, proof):
            continue
        if _eligible(run, min(cutoff, time.time() - MIN_AGE)) != proof:
            continue
        _remove(run, proof, intent["operation_id"])
        removed.append(run.name)
    save_object(journal, {**intent, "state": "done", "removed": removed,
                          "total": intent["total"] + len(removed)})
    return len(removed)
