"""Private persistent temporaries for children; never rewrite session profiles.

Completed owned runs can move to bounded persistent retention. Payloads and
legacy/unknown runs are preserved; no pytest fixture is adopted or deleted.
"""
import json
import os
import stat
import tempfile
import shlex
import fcntl
import time
import hashlib
import re
from contextlib import contextmanager
from pathlib import Path

from ..core.tmpfs import read_mounts_checked
from .atomicfile import rename_noreplace
from .job_layout import (LAYOUT, MAX_STORES, activate, btrfs_identity, closed_stores,
                         read_layout, retire, store_for, stores_for)
from .job_prune import JOURNAL
from .mounts import destination_verdict


MAX_RUNS = 256
MAX_ROOTS = 16
MAX_STORED_RUNS = 1024
STORE_METADATA = {".retention.lock", ".retained", LAYOUT}


class JobTempCapacityError(OSError):
    """A temporary job store reached a bound that needs review."""


def _run_rows(store, *, separated, excluded=(), inspect_legacy=False):
    deadline = time.monotonic() + 1
    limit = MAX_STORED_RUNS if separated else MAX_RUNS
    rows = []
    with os.scandir(store) as entries:
        for entry in entries:
            if entry.name in STORE_METADATA or entry.name in excluded or (separated and entry.name == JOURNAL):
                continue
            if len(rows) >= limit or time.monotonic() > deadline:
                raise JobTempCapacityError(f"inventário de temporários excede orçamento em {store}")
            state = "unknown"
            if separated or inspect_legacy:
                try:
                    value = _manifest(store / entry.name / "run.json")
                    state = _slot_state(value) if separated else value.get("state", "unknown")
                except (OSError, ValueError):
                    pass
            rows.append({"name": entry.name, "state": state})
    return rows


def _check_run_slots(root, max_runs):
    from ..audit_profile import normal

    stores = stores_for(root)
    count = 0
    inactive = set()
    for store in stores:
        rows = _run_rows(store, separated=store != root)
        active = sum(row["state"] not in ("complete", "previous-boot") for row in rows)
        count += active
        if not active and store != root:
            inactive.add(store)
    full = store != root and len(rows) >= MAX_STORED_RUNS
    if not full:
        inactive.discard(store)
    if full and (len(stores) - len(inactive) >= MAX_STORES or not normal()):
        raise JobTempCapacityError(f"histórico de temporários cheio em {store}; revisão necessária")
    if count >= max_runs:
        raise JobTempCapacityError(
            f"temporários: limite de execuções {'retidas' if store == root else 'ativas ou incertas'} "
            f"em {store} ({max_runs}); revisão necessária")
    return store, full, inactive, len(rows)


def phasezero_tmpdir(env) -> str | None:
    home = Path(env.get("HOME", str(Path.home())))
    config = Path(env.get("XDG_CONFIG_HOME", str(home / ".config")))
    config = config / "environment.d/70-phasezero-agent-tmp.conf"
    try:
        for line in config.read_text().splitlines():
            if line.startswith("TMPDIR="):
                values = shlex.split(line.partition("=")[2])
                if len(values) == 1:
                    value = values[0].replace("${HOME}", str(home)).replace("$HOME", str(home))
                    if "$" not in value and Path(value).is_absolute():
                        return value
    except (OSError, ValueError):
        pass
    return None


def prevention_status(env=None) -> dict:
    env = os.environ if env is None else env
    configured = phasezero_tmpdir(env)
    runtime = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    inherited = env.get("TMPDIR", "")
    old_environment = inherited == runtime or inherited.startswith(runtime.rstrip("/") + "/")
    return {"phasezero_configured_tmpdir": configured,
            "inherited_tmpdir": inherited, "inherited_runtime_tmpdir": old_environment,
            "message": ("novos filhos protegidos; este processo ainda herdou temporários no runtime; "
                        "processos antigos não foram alterados" if old_environment else
                        "novos filhos usam temporários privados verificados; ambiente de outros processos desconhecido")}


def _default_job_root(env):
    home = Path(env.get("HOME", str(Path.home())))
    return Path(env.get("XDG_DATA_HOME", str(home / ".local/share"))) / "folego/job-tmp"


def job_root_for(result, mounts, *, root=None):
    # Respect an existing PhaseZero root when its effective TMPDIR is already
    # persistent. Never read/source shell profiles or change XDG_RUNTIME_DIR.
    inherited = Path(result.get("TMPDIR", "/tmp"))
    if root is None and result.get("FOLEGO_JOB_ROOT"):
        root = Path(result["FOLEGO_JOB_ROOT"])
    if root is None:
        configured = phasezero_tmpdir(result)
        persistent = inherited.is_absolute() and destination_verdict(inherited, mounts=mounts).ok
        if not persistent and configured and destination_verdict(configured, mounts=mounts).ok:
            inherited = Path(configured)
        persistent = inherited.is_absolute() and destination_verdict(inherited, mounts=mounts).ok
        root = inherited / "folego-jobs" if persistent else _default_job_root(result)
    return Path(root)


def select_job_root(env, mounts, *, root=None):
    """Select storage for a new job only. Never redirect maintenance operations."""
    requested = job_root_for(env, mounts, root=root)
    if root is not None or env.get("FOLEGO_JOB_ROOT") or not env.get("TMPDIR"):
        return requested, False
    if requested != Path(env["TMPDIR"]) / "folego-jobs":
        return requested, False
    _validate_job_root(requested, mounts)
    try:
        requested.lstat()
        return requested, False
    except FileNotFoundError:
        pass
    # A fresh TMPDIR per invocation would otherwise need a registration
    # per job. Only reuse this profile's proven, already migrated store.
    try:
        _registration_path(requested, env)
    except JobTempCapacityError:
        default = _default_job_root(env)
        _validate_job_root(default, mounts)
        if _pending_registration(default, env) is None:
            _check_job_root_owner(default)
            if store_for(default) != default:
                return default, True
    return requested, False


def _validate_job_root(root, mounts):
    if not root.is_absolute() or ".." in root.parts:
        raise OSError("temporários: raiz precisa ser absoluta")
    for ancestor in (root, *root.parents):
        if ancestor.is_symlink():
            raise OSError("temporários: ancestral simbólico recusado")
    verdict = destination_verdict(root, mounts=mounts)
    if not verdict.ok:
        raise OSError(verdict.reason)


def _check_job_root_owner(root):
    info = root.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise OSError("temporários: raiz não é privada do UID")


def check_job_capacity(root, env, mounts):
    """Read the same storage bounds the launcher enforces, without reserving a slot."""
    _validate_job_root(root, mounts)
    try:
        _check_job_root_owner(root)
    except FileNotFoundError:
        pass
    else:
        _check_run_slots(root, MAX_RUNS)
    _registration_path(root, env)


def prepare_job_environment(env=None, *, root=None, mounts=None, expected_root=None,
                            min_free_bytes=64 * 1024 * 1024, max_runs=MAX_RUNS) -> dict:
    result = dict(os.environ if env is None else env)
    if mounts is None:
        mounts, error = read_mounts_checked()
        if error:
            raise OSError(f"temporários: montagens desconhecidas: {error}")
    root, reused = select_job_root(result, mounts, root=root)
    if expected_root is not None and root != Path(expected_root):
        raise OSError("temporários: destino mudou desde a medição de capacidade")
    _validate_job_root(root, mounts)
    if not reused:
        _registration_path(root, result)
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
    _check_job_root_owner(root)
    with _root_lock(root):
        store, full, inactive, occupied = _check_run_slots(root, max_runs)
        if reused and (store == root or _registration_path(root, result) is not None):
            raise OSError("temporários: raiz padrão perdeu o registro ou a migração")
        capacity = os.statvfs(root)
        if capacity.f_bavail * (capacity.f_frsize or capacity.f_bsize) < min_free_bytes:
            raise OSError("temporários: destino sem folga mínima")
        if capacity.f_files > 0 and capacity.f_favail < 16:
            raise OSError("temporários: destino sem inodes suficientes")
        _register_root(root, result)
        if full or inactive:
            from ..audit_profile import normal_effects

            with normal_effects() as allowed:
                if not allowed and full:
                    raise JobTempCapacityError("Modo Auditor bloqueia a rotação")
                if allowed:
                    store = retire(root, store, inactive, rotate=full)
        run = Path(tempfile.mkdtemp(prefix="run-", dir=store))
        for name in ("general", "pytest-root"):
            (run / name).mkdir(mode=0o700)
        from ..actions.accessibility import save_object
        value = {
            "schema": 2, "run_id": run.name, "uid": os.getuid(),
            "launcher_pid": os.getpid(), "state": "prepared", "child": None,
            "root_identity": [root.stat().st_dev, root.stat().st_ino],
            "run_identity": [run.stat().st_dev, run.stat().st_ino],
            "inherited_tmpdir": result.get("TMPDIR"),
            "note": "retido até encerramento certificado; legado e desconhecido são protegidos",
        }
        if store != root:
            from ..core.sessions import read_boot_id

            value.update(schema=3, root_identity=btrfs_identity(store), run_identity=btrfs_identity(run),
                         created_boot=read_boot_id(), maintenance_due=bool(inactive) or (occupied + 1) % 16 == 0)
        save_object(run / "run.json", value)
    result.update(TMPDIR=str(run / "general"),
                  PYTEST_DEBUG_TEMPROOT=str(run / "pytest-root"),
                  FOLEGO_RUN_ID=run.name, FOLEGO_RUN_MANIFEST=str(run / "run.json"),
                  FOLEGO_JOB_ROOT=str(root))
    return result


@contextmanager
def _root_lock(root):
    path = root / ".retention.lock"
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise OSError("trava de temporários não é privada")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def _manifest(path, *, root=None):
    from ..actions.accessibility import private_path
    private_path(path)
    info = path.stat()
    if info.st_uid != os.getuid() or not stat.S_ISREG(info.st_mode) or info.st_size > 16384 or info.st_mode & 0o077:
        raise OSError("manifesto de temporários não é privado")
    value = json.loads(path.read_text())
    if (not isinstance(value, dict) or type(value.get("schema")) is not int or value["schema"] not in (2, 3)
            or value.get("uid") != os.getuid() or value.get("run_id") != path.parent.name):
        raise OSError("manifesto legado/desconhecido; preservado")
    root = Path(root) if root is not None else path.parent.parent
    run = path.parent.stat()
    if value["schema"] == 3:
        root_identity, run_identity = btrfs_identity(root), btrfs_identity(path.parent)
    else:
        root_info = root.stat()
        root_identity, run_identity = [root_info.st_dev, root_info.st_ino], [run.st_dev, run.st_ino]
    if (value.get("root_identity") != root_identity
            or value.get("run_identity") != run_identity
            or run.st_uid != os.getuid() or stat.S_IMODE(run.st_mode) != 0o700):
        raise OSError("identidade do temporário/raiz mudou; preservado")
    return value


def begin_job(path):
    from ..actions.accessibility import save_object
    from ..core.sessions import read_boot_id
    path = Path(path)
    value = _manifest(path)
    if value.get("state") != "prepared" or value.get("launcher_pid") != os.getppid():
        raise OSError("launcher/estado de temporários mudou")
    if os.getsid(0) != os.getpid():
        os.setsid()  # Only this freshly spawned job, before executing its command.
    fields = Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()
    value.update(state="running", child={"pid": os.getpid(), "start_ticks": int(fields[19]),
                                        "boot_id": read_boot_id()}, session=os.getsid(0))
    save_object(path, value)


def finish_job(path, pid, *, certain, maintain=False):
    from ..actions.accessibility import save_object, _alive
    path = Path(path)
    value = _manifest(path)
    child = value.get("child")
    if not child or child.get("pid") != pid or _alive(child) is not False:
        return False
    value.update(state="complete" if certain else "unknown", finished_at=time.time())
    save_object(path, value)
    if maintain and certain and value["schema"] == 3 and value.get("maintenance_due") is True:
        # Periodic CLI maintenance runs after the child exits, outside the GUI.
        root = path.parents[2]
        try:
            if _registration_path(root, os.environ) is None and path.parents[1] in stores_for(root):
                cursor = int(hashlib.sha256(value["run_id"].encode()).hexdigest(), 16)
                retain_completed(root, maintenance_cursor=cursor)
        except (OSError, ValueError):
            pass  # A failed collection cannot undo a certified completion.
    return True


def _consumers():
    """Read identities/session and run markers only; never retain environment."""
    deadline = time.monotonic() + 2
    sessions, runs, pids = set(), set(), set()
    for index, path in enumerate(Path("/proc").iterdir()):
        if index > 8192 or time.monotonic() > deadline:
            raise OSError("inventário de consumidores de temporários incompleto")
        if not path.name.isdigit():
            continue
        try:
            if path.stat().st_uid != os.getuid():
                continue
            fields = (path / "stat").read_text().rsplit(")", 1)[1].split()
            if fields[0] == "Z":
                continue
            pids.add(int(path.name))
            sessions.add(int(fields[3]))
            with (path / "environ").open("rb") as stream:
                raw = stream.read(131073)
            if len(raw) > 131072:
                raise OSError("ambiente de consumidor excede orçamento")
            for part in raw.split(b"\0"):
                if part.startswith(b"FOLEGO_RUN_ID="):
                    runs.add(part.partition(b"=")[2].decode())
        except (FileNotFoundError, ProcessLookupError):
            continue
        except (OSError, ValueError) as exc:
            raise OSError("propriedade de consumidores desconhecida; temporários preservados") from exc
    if os.getpid() not in pids:
        raise OSError("inventário de consumidores sem evidência do próprio processo")
    return sessions, runs, pids


def _completed(value):
    from ..actions.accessibility import _alive

    child = value.get("child")
    return (value.get("state") == "complete" and isinstance(child, dict)
            and type(value.get("session")) is int and value["session"] == child.get("pid")
            and _alive(child) is False)


def _slot_state(value):
    from ..core.sessions import read_boot_id

    if _completed(value):
        return "complete"
    created = value.get("created_boot")
    if isinstance(created, str):
        import uuid

        try:
            uuid.UUID(created)
        except ValueError:
            pass
        else:
            if (boot := read_boot_id()) and created != boot:
                return "previous-boot"
    state = value.get("state")
    return state if state in ("running", "prepared") else "unknown"


def _archive_completed(root, *, mounts=None, separated=False):
    """Same-filesystem rename, never payload deletion. Legacy/unknown stays put."""
    from ..actions.accessibility import _alive
    from ..actions.tmpfs.holders import holder_index
    from ..actions.disk.review import identity
    deadline = time.monotonic() + 3
    info = root.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise OSError("raiz de temporários sem propriedade/permissões privadas")
    candidates = []
    with os.scandir(root) as entries:
        for index, entry in enumerate(entries):
            if index >= (MAX_STORED_RUNS if separated else MAX_RUNS) + 2:
                raise OSError("inventário de temporários excede orçamento; preservar")
            if not entry.name.startswith("run-") or not entry.is_dir(follow_symlinks=False):
                continue
            try:
                run = root / entry.name
                value = _manifest(run / "run.json")
                if _completed(value):
                    candidates.append((run, value))
            except (OSError, ValueError):
                continue
    if not candidates:
        return {"archived": 0, "blocked": False, "reason": "nenhum encerramento certificado"}
    try:
        sessions, consumers, pids = _consumers()
    except OSError as exc:
        return {"archived": 0, "blocked": True, "reason": str(exc)}
    holders = holder_index(proc_root="/proc", pids=pids, prefixes=(str(root),),
                           include_process_refs=True, deadline_s=1, max_fds=16384)
    if holders.state != "complete":
        return {"archived": 0, "blocked": True, "reason": "referências incompletas; temporários preservados"}
    archive = root / ".retained"
    archive.mkdir(mode=0o700, exist_ok=True)
    if archive.is_symlink() or archive.stat().st_uid != os.getuid() or archive.stat().st_mode & 0o077:
        raise OSError("arquivo de temporários não é privado")
    # Bounded retention without deleting evidence or raising the live-run cap.
    retained_bytes, retained_items = 0, 0
    for parent, directories, files in os.walk(archive, followlinks=False, onerror=_walk_error):
        for name in (*directories, *files):
            retained_items += 1
            if retained_items > 16384:
                return {"archived": 0, "blocked": True, "reason": "retenção exige revisão; inventário excedeu orçamento"}
            retained_bytes += (Path(parent) / name).lstat().st_size
    count = 0
    for run, value in candidates[:16]:
        if time.monotonic() >= deadline: break
        if value["session"] in sessions or run.name in consumers or holders.pids_holding(str(run)):
            continue
        try:
            before = identity(run, max_entries=1024, timeout_s=.25)
        except (OSError, ValueError):
            continue
        size = 0
        protected = False
        for parent, directories, files in os.walk(run, followlinks=False, onerror=_walk_error):
            for name in (*directories, *files):
                path = Path(parent) / name
                info = path.lstat()
                retained_items += 1
                if (path.is_symlink() or info.st_dev != root.stat().st_dev or info.st_uid != os.getuid()
                        or retained_items > 16384):
                    protected = True
                    break
                size += info.st_size
            if protected:
                break
        if protected or size + retained_bytes > 1024**3:
            continue
        target = archive / run.name
        if target.exists():
            continue
        # Recheck identity immediately before moving the private completed tree.
        if _manifest(run / "run.json") != value or _alive(value["child"]) is not False:
            continue
        try:
            if identity(run, max_entries=1024, timeout_s=.25) != before: continue
        except (OSError, ValueError):
            continue
        try:
            rename_noreplace(run, target)
        except FileExistsError:
            continue
        for directory in (root, archive):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try: os.fsync(fd)
            finally: os.close(fd)
        retained_bytes += size
        count += 1
    blocked = count < len(candidates)
    return {"archived": count, "blocked": blocked, "retained_bytes": retained_bytes,
            "archive": str(archive),
            "reason": ("candidatos restantes sem prova completa; preservados" if blocked else
                       "conteúdo preservado em destino persistente; nada apagado")}


def _walk_error(error):
    raise error


def retention_status(root):
    root = Path(root)
    try:
        root.lstat()
    except FileNotFoundError:
        return {"root": str(root), "runs": 0, "limit": MAX_RUNS, "state": "not-observed",
                "retained_count": 0, "retained_runs": []}
    from ..actions.accessibility import private_path
    private_path(root / "run.json")
    stores = stores_for(root)
    store = stores[-1]
    report = _retention_status(store, separated=store != root)
    if store != root:
        closed = closed_stores(root)
        report["closed_store_count"] = len(closed)
        from ..actions.accessibility import read_object
        report["cleanup"] = []
        for area in (*closed, *stores):
            try:
                last = read_object(area / JOURNAL) or {}
                report["cleanup"].append({"store": area.name, "state": last.get("state", "pending"),
                                          "removed": last.get("total", 0)})
            except (OSError, ValueError):
                report["cleanup"].append({"store": area.name, "state": "unknown"})
        legacy = _retention_status(root, excluded={area.name for area in (*stores, *closed)})
        previous = [_retention_status(area, separated=True) for area in stores[:-1]]
        report.update(previous_stores=previous, store_count=len(stores), store_limit=MAX_STORES)
        for old in previous:
            report["runs"] += old["runs"]
            report["history_in_place"] += old["history_in_place"]
            report["retained_count"] += old["retained_count"]
            report["retained_runs"].extend(old["retained_runs"])
        if report["runs"] >= 240:
            report["state"] = "review"
        report.update(root=str(root), execution_store=str(store), legacy_entries=legacy["entries"],
                      legacy_count=legacy["runs"], legacy_archive=legacy["archive"],
                      retained_count=report["retained_count"] + legacy["retained_count"],
                      retained_runs=sorted(report["retained_runs"] + legacy["retained_runs"],
                                           key=lambda row: row["name"]))
    return report


def _retention_status(root, *, separated=False, excluded=()):
    limit = MAX_STORED_RUNS if separated else MAX_RUNS
    rows = _run_rows(root, separated=separated, excluded=excluded, inspect_legacy=True)
    archive = root / ".retained"
    retained = []
    if archive.is_symlink():
        raise OSError("arquivo de temporários simbólico; preservar")
    try:
        archive_info = archive.stat()
        if archive_info.st_uid != os.getuid() or stat.S_IMODE(archive_info.st_mode) != 0o700:
            raise OSError("arquivo de temporários não é privado")
        with os.scandir(archive) as entries:
            for entry in entries:
                if len(retained) >= 1024:
                    raise OSError("inventário retido excede orçamento")
                try:
                    value = _manifest(archive / entry.name / "run.json", root=root)
                    state = value.get("state", "unknown")
                except (OSError, ValueError):
                    state = "unknown"
                retained.append({"name": entry.name, "state": state})
    except FileNotFoundError:
        pass
    active = sum(row["state"] not in ("complete", "previous-boot") for row in rows) if separated else len(rows)
    return {"root": str(root), "runs": active, "limit": MAX_RUNS, "entries": rows,
            "stored_runs": len(rows), "history_in_place": len(rows) - active, "storage_limit": limit,
            "retained_count": len(retained), "retained_runs": sorted(retained, key=lambda row: row["name"]),
            "archive": str(archive), "state": "review" if active >= 240 or len(rows) >= limit else "observed"}


def recover_retained(root, run_id, *, mounts=None):
    """Locate certified retained payload by stable ID without moving it back."""
    from ..actions.accessibility import private_path
    root = Path(root)
    if not isinstance(run_id, str) or not re.fullmatch(r"run-[A-Za-z0-9_]{8,64}", run_id):
        raise ValueError("ID de temporário inválido")
    if mounts is None:
        mounts, error = read_mounts_checked()
    else:
        error = None
    if error or not destination_verdict(root, mounts=mounts).ok:
        raise OSError("destino persistente não comprovado")
    private_path(root / "run.json")
    stores = stores_for(root) + closed_stores(root)
    locations = [(base, base / ".retained" / run_id) for base in dict.fromkeys((root, *stores))]
    for store in stores:
        if store == root:
            continue
        locations.append((store, store / run_id))
    found = []
    for base, source in locations:
        try:
            source.lstat()
        except FileNotFoundError:
            continue
        found.append((base, source))
    if len(found) != 1:
        raise OSError("ID ausente ou ambíguo no arquivo de temporários")
    root, source = found[0]
    _check_job_root_owner(source.parent)
    value = _manifest(source / "run.json", root=root)
    if not _completed(value):
        raise OSError("encerramento do temporário não certificado; preservar")
    return {"state": "retained", "run_id": run_id, "path": str(source),
            "run_identity": value["run_identity"]}


def _clean_area(root, area):
    from .job_prune import collect

    try:
        return {"removed": collect(root, area)}
    except (OSError, ValueError) as exc:
        return {"removed": 0, "blocked": True, "reason": str(exc)}


def retain_completed(root, *, maintenance_cursor=None):
    root = Path(root)
    mounts, error = read_mounts_checked()
    if error or not destination_verdict(root, mounts=mounts).ok:
        raise OSError("destino persistente não comprovado")
    from ..actions.accessibility import private_path
    private_path(root / "run.json")
    with _root_lock(root):
        store = store_for(root)
        if maintenance_cursor is not None and store != root:
            from ..audit_profile import normal_effects

            _validate_job_root(root, mounts)
            _check_job_root_owner(root)
            if _registration_path(root, os.environ) is not None:
                raise OSError("limpeza exige raiz registrada")

            # Keep migrated jobs addressable in place. The manual archive stays explicit.
            with normal_effects() as allowed:
                if not allowed:
                    return {"archived": 0, "blocked": True, "reason": "Modo Auditor"}
                areas = stores_for(root) + closed_stores(root)
                return {"archived": 0, **_clean_area(root, areas[maintenance_cursor % len(areas)])}
        return _archive_completed(store, mounts=mounts, separated=store != root)


def migrate_job_root(root, *, confirm=False):
    """Switch the allocation namespace. Existing paths and receipts stay in place."""
    from ..audit_profile import normal_effects

    root = Path(root)
    mounts, error = read_mounts_checked()
    if error:
        raise OSError(error)
    _validate_job_root(root, mounts)
    _check_job_root_owner(root)
    if _registration_path(root, os.environ) is not None:
        raise OSError("migração exige uma raiz de temporários já registrada")
    identity = btrfs_identity(root)
    if not confirm:
        layout = read_layout(root)
    else:
        with normal_effects() as allowed:
            if not allowed:
                raise OSError("Modo Auditor bloqueia a migração de temporários")
            with _root_lock(root):
                if btrfs_identity(root) != identity or _registration_path(root, os.environ) is not None:
                    raise OSError("raiz mudou durante a confirmação da migração")
                layout = activate(root)
    return {"root": str(root), "state": layout["state"] if layout else "eligible",
            "operation_id": layout["operation_id"] if layout else None,
            "execution_store": str(store_for(root)) if layout and layout["state"] == "active" else None}


def _pending_registration(root, env):
    from ..actions.accessibility import read_object
    home = Path(env.get("HOME", str(Path.home())))
    state = Path(env.get("XDG_STATE_HOME", str(home / ".local/state")))
    folder = state / "folego/job-roots"
    path = folder / (hashlib.sha256(str(root).encode()).hexdigest() + ".json")
    previous = read_object(path)
    expected = {"schema": 1, "root": str(root), "uid": os.getuid()}
    if previous is not None:
        if previous != expected:
            raise OSError("registro de raiz desconhecido; preservado")
        return  # An unchanged verified registration needs no repeated fsync.
    return path


def _registration_path(root, env):
    path = _pending_registration(root, env)
    if path is None:
        return None
    folder = path.parent
    try:
        with os.scandir(folder) as entries:
            for index, _ in enumerate(entries):
                if index >= MAX_ROOTS - 1:
                    raise JobTempCapacityError(
                        f"cadastro de raízes de temporários cheio; revisão necessária em {folder}")
    except FileNotFoundError:
        pass
    return path


def _register_root(root, env):
    from ..actions.accessibility import save_object

    if path := _registration_path(root, env):
        save_object(path, {"schema": 1, "root": str(root), "uid": os.getuid()})


def maintain_registered(*, cursor=0):
    from .. import paths
    from ..actions.accessibility import read_object, private_path
    folder = paths.state_dir() / "job-roots"
    private_path(folder / "registry")
    try:
        names = []
        with os.scandir(folder) as entries:
            for entry in entries:
                names.append(folder / entry.name)
                if len(names) > MAX_ROOTS:
                    raise OSError("registro de raízes excede orçamento")
    except FileNotFoundError:
        return {"archived": 0, "reason": "nenhuma raiz registrada"}
    if not names: return {"archived": 0, "reason": "registro vazio"}
    value = read_object(sorted(names)[cursor % len(names)])
    if not value or value.get("uid") != os.getuid() or not isinstance(value.get("root"), str):
        raise OSError("registro de raiz desconhecido; preservado")
    return retain_completed(value["root"], maintenance_cursor=cursor // len(names))
