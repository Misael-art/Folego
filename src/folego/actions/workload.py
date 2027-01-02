"""Admission for an explicitly participating foreground job. Never signals a process."""
from contextlib import ExitStack, contextmanager
import fcntl
import math
import os
import re
from pathlib import Path
import stat
import subprocess
import sys
import time
import uuid

from .. import paths
from ..core import sysfs
from ..core.collector import MetricsCollector
from ..core.cpu_frequency import FLOOR_KHZ, jupiter_khz, valid_clocks
from ..core.host_guard import thermal_guard
from ..core.policy import HealthThresholds
from ..core.sessions import SessionError
from ..core.tmpfs import read_mounts_checked
from ..safely.jobtemp import (JobTempCapacityError, check_job_capacity,
                              prepare_job_environment, select_job_root)
from ..safely.mounts import destination_verdict
from .accessibility import private_path, read_object, save_object

HEAVY = {"cc1", "cc1plus", "rustc", "cargo", "ninja", "make", "cmake", "pytest", "makepkg",
         "pacman", "rpm", "dpkg", "qemu-system-x86", "ld.lld", "sdcc"}
MIB = 1024 ** 2
# One cool reading hides the 15 s spikes that preceded the cuts of 26/11/2026.
THERMAL_RECENT_S = 240
SWAP_WAIT = "Paginação ativa durante a leitura"
RECHECK_S = 20
# On the Deck, 82 of 199 observed tasks exceeded a minute and p95 was 269 s.
CONCURRENCY_RECHECKS = 15
SETTLE_RECHECKS = 3


def _heavy_process(proc):
    if proc.state == "Z":
        return False
    if proc.comm in HEAVY:
        return True
    if proc.comm == "java" and any(arg in ("org.gradle.wrapper.GradleWrapperMain",
                                      "worker.org.gradle.process.internal.worker.GradleWorkerMain")
                                   for arg in proc.cmdline):
        return True
    if proc.comm == "java" and "smsforge.ForgeSMS" in proc.cmdline:
        return any(arg.startswith("-Dsmsforge.session=") for arg in proc.cmdline)
    return any(arg == "pytest" or arg.endswith(("/pytest", "/pytest.py"))
               for arg in proc.cmdline[:3])


def _cpu_start(root):
    """Only stat ticks, never a second inventory of process arguments."""
    from ..core.procfs import _parse_stat
    baseline = {}
    for index, path in enumerate(root.glob("[0-9]*/stat")):
        if index >= 8192:
            raise ValueError("Inventário de CPU excedeu o limite")
        try:
            raw = path.read_bytes().decode(errors="replace")
        except (ProcessLookupError, FileNotFoundError, PermissionError):
            continue
        if not re.match(r"^[0-9]+ \((?:ffmpeg|python[0-9.]*)\)", raw):
            continue
        row = _parse_stat(raw)
        if row:
            baseline[row[0], row[7]] = row[5] + row[6]
    return baseline, time.monotonic()


def _busy(procs, baseline, elapsed):
    """Group related workers. A name alone is never enough for Python or ffmpeg."""
    busy = set()
    groups = {}
    ticks = os.sysconf("SC_CLK_TCK")
    for p in procs:
        if _heavy_process(p):
            busy.add((p.comm, p.pid))
        if p.state == "Z" or not re.fullmatch(r"ffmpeg|python[0-9.]*", p.comm):
            continue
        old = baseline.get((p.pid, p.starttime))
        if old is None or elapsed < .5:
            continue
        percent = (p.utime + p.stime - old) * 100 / (ticks * elapsed)
        if percent > 0:
            groups.setdefault((p.session, p.pgrp), []).append((percent, p.comm, p.pid))
    for members in groups.values():
        if sum(row[0] for row in members) >= 80:
            _, name, pid = max(members)
            busy.add((name, pid))
    return sorted(busy)


def _state():
    return paths.state_dir() / "foreground-work.json"


def _recent_thermal_peak(snapshot):
    """Hottest recorded sample of this boot and sensor in the recent window.

    Returns ``(peak, problem)``. A missing history adds no evidence; an
    unreadable one is reported instead of being taken as cool.
    """
    from ..adapters.host_timeline import read_timeline
    from ..adapters.thermal_window import recent
    window = recent(snapshot)
    if window["quality"] in ("ok", "stale"):
        return window["peak_c"], None, window
    report = read_timeline(boot_id=snapshot.boot_id, limit=60, tail_bytes=96 * 1024)
    if report["quality"] == "missing":
        problem = "Janela térmica recente ilegível" if window["quality"] == "unknown" else None
        return None, problem, window
    if report["quality"] == "unknown":
        return None, "Histórico térmico recente ilegível", window
    now_ns = int(snapshot.mono * 1e9)
    values = []
    for row in report["samples"]:
        at, value = row.get("mono_ns"), row.get("temperature_c")
        if row.get("temperature_sensor") != snapshot.temperature_sensor or value is None:
            continue
        if type(at) is not int:
            # A wall-clock timestamp cannot establish a safe monotonic window.
            window = {**window, "quality": "legacy"}
            continue
        if 0 <= now_ns - at <= THERMAL_RECENT_S * 1_000_000_000:
            if type(value) not in (int, float) or not math.isfinite(value):
                return None, "Temperatura histórica ilegível", window
            values.append(value)
    return max(values, default=None), None, window


class _ReservationBusy(SessionError):
    pass


@contextmanager
def _reservation():
    path = _state().with_suffix(".lock")
    private_path(path, create=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
            raise ValueError("Trava de carga sem identidade privada")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise _ReservationBusy("Outra solicitação está verificando a margem do host") from None
        yield
    finally:
        os.close(fd)


def _previous(snapshot, namespace):
    record = read_object(_state())
    if record is None:
        return None
    for key in ("boot_id", "session_id"):
        if not isinstance(record.get(key), str):
            raise ValueError("Identidade da reserva anterior ilegível")
        uuid.UUID(record[key])
    if any(type(record.get(key)) is not int or record[key] <= 0 for key in ("pid", "starttime", "namespace")):
        raise ValueError("Reserva anterior ilegível")
    report = {"session_id": record["session_id"], "pid": record["pid"], "state": "boot anterior"}
    if record["boot_id"] != snapshot.boot_id:
        return report
    if namespace != record["namespace"] or snapshot.source("processes").status != "ok":
        return dict(report, state="inventário incerto")
    members = [p for p in snapshot.procs if p.session == record["pid"] and p.state != "Z"]
    if not members:
        return dict(report, state="sessão liberada", processes=0)
    leader = next((p for p in members if p.pid == record["pid"]), None)
    state = "membros após saída do líder"
    if leader:
        state = "em execução" if leader.starttime == record["starttime"] else "SID reutilizado"
    return dict(report, state=state, processes=len(members), rss_kb=sum(p.rss_kb for p in members))


def _swap(root):
    fields = dict(line.split() for line in (root / "vmstat").read_text().splitlines())
    counters = int(fields["pswpin"]), int(fields["pswpout"])
    if min(counters) < 0:
        raise ValueError("Contadores de swap inválidos")
    return counters


def _free_mib(path, mounts):
    resolved = Path(path).resolve()
    verdict = destination_verdict(resolved, mounts=mounts)
    if not verdict.ok:
        raise ValueError(verdict.reason)
    while not resolved.exists():
        resolved = resolved.parent
    fs = os.statvfs(resolved)
    return fs.f_bavail * fs.f_frsize // MIB


def _frequency_gate(before, after, count):
    """A cold CLI has no utilisation delta. Do not learn a baseline by launching a job."""
    initial = max(before) if valid_clocks(before, count) else None
    current = max(after) if valid_clocks(after, count) else None
    report = {"initial_max_khz": initial, "max_khz": current, "cpu_count": count}
    if initial is None or current is None:
        return dict(report, state="unknown", reason="Frequência incompleta no Jupiter")
    evidence = min(jupiter_khz(before), jupiter_khz(after))
    report["evidence_khz"] = evidence
    if evidence <= FLOOR_KHZ:
        return dict(report, state="floor", reason=(
            f"Frequência no piso do Jupiter ({evidence / 1000:.0f} MHz). "
            "Adie a carga até a recuperação da CPU"))
    return dict(report, state="clear")


def _confirm_start(result):
    if not result.get("frequency_guard"):
        return
    root = Path(paths.sys_root())
    temperature, sensor = sysfs.read_temperature(root)
    passive, _ = sysfs.read_thermal_trips(root, sensor)
    if not sysfs.is_jupiter(root) or sensor != result["temperature_sensor"]:
        raise SessionError("Identidade do Jupiter ou sensor térmico mudou")
    _confirm_frequency(result, thermal=thermal_guard(temperature, passive, jupiter=True))


def _confirm_frequency(result, *, thermal=None):
    """Check again before releasing the command. EOF leaves the child uncommitted."""
    guard = result.get("frequency_guard")
    if not guard:
        return
    count = guard["cpu_count"]
    current = sysfs.cpu_frequencies(Path(paths.sys_root()), count)
    khz = jupiter_khz(current) if valid_clocks(current, count) else None
    if thermal is not None:
        from ..adapters import jupiter_recovery
        recovery = jupiter_recovery.observe(result["boot_id"], time.monotonic(),
                                             result["temperature_sensor"], thermal, khz)
    if khz is None or khz <= FLOOR_KHZ:
        raise SessionError("Frequência indisponível ou no piso ao iniciar a carga no Jupiter")
    if thermal is not None:
        if thermal["band"] not in ("normal", "watch"):
            raise SessionError(thermal["message"])
        if recovery["state"] != "clear":
            raise SessionError(recovery.get("reason") or jupiter_recovery.WAIT)


def capacity(ram_mib, disk_mib, dest):
    """Measures on demand; a recommendation expires when a participant starts."""
    started = time.monotonic()
    result, counters = _measure(ram_mib, disk_mib, dest)
    pages = result["swap_pages"]
    # A small read can be a single cold page. Require an uninterrupted, longer
    # quiet window and a fresh check of every gate before admitting anything.
    if (result["reasons"] == [SWAP_WAIT] and pages and pages["out"] == 0
            and 0 < pages["in"] * os.sysconf("SC_PAGE_SIZE") <= MIB):
        initial = result
        result, _ = _measure(ram_mib, disk_mib, dest, previous_counters=counters)
        if any(result[k] != initial[k] for k in ("boot_id", "namespace")):
            raise ValueError("Identidade do host mudou durante a medição")
        result["initial_swap_pages"] = pages
    result["measurement_s"] = round(time.monotonic() - started, 3)
    return result


def _measure(ram_mib, disk_mib, dest, *, previous_counters=None, participant=None):
    if type(ram_mib) is not int or ram_mib <= 0 or type(disk_mib) is not int or disk_mib < 0:
        raise ValueError("Informe pico de RAM positivo e saída total em disco não negativa (MiB)")
    root = Path(paths.proc_root())
    if (root / "1/comm").read_text().strip() not in ("systemd", "init"):
        raise ValueError("O coletor precisa observar os processos da sessão no host")
    mounts, problem = read_mounts_checked()
    if problem:
        raise ValueError(problem)
    if not Path(dest).is_dir():
        raise ValueError("Destino da carga deve ser um diretório existente")
    namespace = (root / "self/ns/pid").stat().st_ino
    sys_root = Path(paths.sys_root())
    deck = sysfs.is_jupiter(sys_root)
    cpu_count = os.cpu_count() or 0
    clocks = sysfs.cpu_frequencies(sys_root, cpu_count) if deck else None
    before = _swap(root) if previous_counters is None else previous_counters
    baseline, started = _cpu_start(root)
    time.sleep(1 if previous_counters is None else 2)
    snapshot = MetricsCollector().collect()
    uuid.UUID(snapshot.boot_id)
    after = _swap(root)
    unknown, wait = [], []
    thermal_history = None
    frequency = None
    if deck:
        frequency = _frequency_gate(clocks, snapshot.cpu_frequency_khz, cpu_count)
        if frequency["state"] == "unknown":
            unknown.append(frequency["reason"])
        elif frequency["state"] == "floor":
            wait.append(frequency["reason"])
    previous = _previous(snapshot, namespace)
    occupied = previous is not None and previous["state"] in ("em execução", "membros após saída do líder")
    own_sid = None
    if participant is not None:
        # Never discount a task based on a label, environment variable or reused SID.
        if (not previous or previous["state"] != "em execução"
                or (previous["session_id"], previous["pid"]) != participant):
            raise ValueError("Sessão participante não comprovada")
        own_sid = previous["pid"]
        occupied = False
    if previous and previous["state"] in ("inventário incerto", "SID reutilizado"):
        unknown.append("Reserva anterior sem identidade verificável")
    elif occupied:
        wait.append(f"{previous['state']} (sessão Linux {previous['pid']})")
    if snapshot.source("processes").status != "ok":
        unknown.append("Inventário de processos incompleto")
    busy = _busy((p for p in snapshot.procs if p.session != own_sid), baseline, time.monotonic() - started)
    if busy:
        names = ", ".join(f"{name} (PID {pid})" for name, pid in busy[:5])
        wait.append("Outra carga local: " + names + (f" e mais {len(busy) - 5}" if len(busy) > 5 else ""))
    mem = snapshot.mem
    reserve = available = required = None
    if mem is None or snapshot.source("meminfo").status != "ok":
        unknown.append("RAM indisponível")
    else:
        reserve = max(4096 if deck else 512, (mem.mem_total_kb + 4095) // 4096)
        available = mem.mem_available_kb // 1024
        required = ram_mib + reserve
        if available < required:
            wait.append(f"RAM insuficiente após o pico estimado (faltam {required - available} MiB, "
                        f"{available} disponíveis de {required} necessários, reserva de {reserve} MiB)")
    if any(b < a for a, b in zip(before, after)):
        unknown.append("Contadores de swap descontínuos")
    elif after != before:
        wait.append(SWAP_WAIT)
    for name, monitor, threshold in (("CPU", snapshot.pressure_cpu, 20),
                                     ("I/O", snapshot.pressure_io, 5),
                                     ("RAM", snapshot.pressure_memory, HealthThresholds().psi_memory_yellow)):
        if monitor is None:
            unknown.append(f"Pressão de {name} indisponível")
        elif max(monitor.some_avg10, monitor.some_avg60) >= threshold:
            wait.append(f"Espera elevada por {name}")
    thermal = thermal_guard(snapshot.temperature_c, snapshot.thermal_passive_c, jupiter=deck)
    if (snapshot.temperature_c is None or snapshot.thermal_passive_c is None
            or (thermal and thermal["band"] == "unknown")):
        unknown.append("Temperatura ou limite passivo do sensor indisponível")
    else:
        limit = snapshot.thermal_passive_c - 10
        limit = min(90, limit) if deck else limit
        peak, problem, thermal_history = _recent_thermal_peak(snapshot)
        if problem:
            unknown.append(problem)
        if snapshot.temperature_c >= limit:
            wait.append("Margem térmica insuficiente")
        elif peak is not None and peak >= limit:
            wait.append(f"Pico térmico recente de {peak:g} °C (limite {limit:g} °C)")
        elif thermal and thermal["band"] == "hold":
            wait.append(thermal["message"])
    recovery = None
    if deck:
        from ..adapters import jupiter_recovery
        khz = frequency.get("evidence_khz")
        recovery = jupiter_recovery.observe(snapshot.boot_id, snapshot.mono,
                                             snapshot.temperature_sensor, thermal, khz)
        if recovery["state"] == "unknown":
            unknown.append(recovery["reason"])
        elif recovery["state"] == "recovering":
            remaining = recovery.get("remaining_peak_s")
            wait.append((f"Pico térmico recente. Aguarde pelo menos mais {remaining} s."
                         if remaining else jupiter_recovery.WAIT))
    tmp_root, reused = select_job_root(os.environ, mounts)
    storage_blocked = False
    # Reading up to 1024 manifests while clock-limited costs more than the
    # sampling interval. A refusal cannot launch. Always inspect before ready.
    inspect_slots = frequency is None or (frequency["state"] == "clear"
                                          and thermal["band"] in ("normal", "watch")
                                          and recovery["state"] == "clear")
    try:
        if inspect_slots:
            check_job_capacity(tmp_root, os.environ, mounts)
    except JobTempCapacityError as exc:
        storage_blocked = True
        wait.insert(0, str(exc))
    except (OSError, ValueError) as exc:
        unknown.append(f"Raiz de temporários sem verificação: {exc}")
    free = min(_free_mib(dest, mounts), _free_mib(tmp_root, mounts))
    if free < disk_mib + 10240:
        wait.append("Espaço insuficiente para saída, temporários e reserva")
    return {"decision": "unknown" if unknown else "wait" if wait else "ready", "reasons": unknown + wait,
            "previous": previous, "concurrent_work": occupied or bool(busy),
            "boot_id": snapshot.boot_id, "namespace": namespace,
            "observed_mono": snapshot.mono, "ram_reserve_mib": reserve, "disk_available_mib": free,
            "ram_available_mib": available, "ram_required_mib": required,
            "temporary_root": str(tmp_root), "temporary_root_reused": reused,
            "thermal_history": thermal_history, "frequency_guard": frequency,
            "thermal_guard": thermal, "recovery_guard": recovery,
            "temperature_sensor": snapshot.temperature_sensor,
            "job_slots_checked": inspect_slots,
            "swap_pages": {"in": after[0] - before[0], "out": after[1] - before[1]}
            if all(b >= a for a, b in zip(before, after)) else None,
            "retry_after_s": RECHECK_S if (unknown or wait) and not storage_blocked else None}, after


class RunningGuard:
    """Advisory only. A participant chooses its safe boundary before starting another batch."""
    def __init__(self, participant, dest, ram=1, disk=0):
        self.participant = participant
        self.dest, self.ram, self.disk = dest, ram, disk
        self.good = 0
        self.last = None

    def check(self):
        try:
            report, _ = _measure(self.ram, self.disk, self.dest, participant=self.participant)
            now = time.monotonic()
            if not 0 <= now - report["observed_mono"] <= HealthThresholds().stale_after_s:
                raise ValueError("Medição vencida")
            if report["decision"] == "ready":
                if self.last is None or not 15 <= now - self.last <= 35:
                    self.good = 0
                self.good += 1
                self.last = now
                if self.good < 2:
                    report.update(decision="wait", reasons=["Aguardando segunda leitura estável"],
                                  retry_after_s=RECHECK_S)
            else:
                self.good, self.last = 0, None
            return report
        except (OSError, TypeError, ValueError, KeyError, SessionError, subprocess.SubprocessError) as exc:
            self.good, self.last = 0, None
            return {"decision": "unknown", "reasons": [str(exc)], "retry_after_s": None}


def checkpoint(args):
    sid = os.getsid(0)
    record = read_object(_state())
    if not record or record.get("pid") != sid or not record.get("session_id"):
        raise ValueError("Ponto de controle exige uma sessão participante com reserva")
    guard = RunningGuard((record["session_id"], sid), args.destination, args.ram_mib, args.disk_mib)
    for attempt in range(args.rechecks + 1):
        report = guard.check()
        if report["decision"] != "wait" or not report.get("retry_after_s") or attempt == args.rechecks:
            return dict(report, rechecks_used=attempt)
        time.sleep(RECHECK_S)


def admission_details(result):
    # Some participants accept exactly the line "ready" on stdout.
    if result["decision"] == "ready":
        return []
    details = list(result["reasons"])
    if result.get("temporary_root_reused"):
        details.append(f"cadastro cheio, usando raiz padrão verificada em {result['temporary_root']}")
    if (retry := result.get("retry_after_s")) is not None:
        details.append(f"reavaliar em {retry} s")
    return details


@contextmanager
def admission(args, *, reserve=False):
    """Wait outside the lock. Yield once, before any job is prepared or released."""
    requested = getattr(args, "rechecks", None)
    limit = CONCURRENCY_RECHECKS if requested is None else requested
    settling = SETTLE_RECHECKS
    for attempt in range(limit + 1):
        with ExitStack() as stack:
            try:
                if reserve:
                    stack.enter_context(_reservation())
            except _ReservationBusy as exc:
                result = {"decision": "wait", "reasons": [str(exc)], "retry_after_s": RECHECK_S,
                          "concurrent_work": True}
            else:
                result = capacity(args.ram_mib, args.disk_mib, args.destination)
            result["rechecks_used"] = attempt
            delay = result.get("retry_after_s")
            if requested is None:
                previous = result.get("previous") or {}
                if (previous.get("state") in ("em execução", "membros após saída do líder")
                        and previous.get("pid") == os.getsid(0)):
                    # A nested invocation cannot outwait its own parent.
                    result["retry_after_s"] = delay = None
                elif not result.get("concurrent_work"):
                    # Only an initial conflict enables settling. Neither budget resets.
                    if not attempt or not settling:
                        delay = None
                    else:
                        settling -= 1
            if result["decision"] != "wait" or delay is None or attempt == limit:
                yield result
                return
        if reserve or not getattr(args, "json", False):
            print(" · ".join(admission_details(result)), file=sys.stderr)
        time.sleep(delay)


def launch(args, argv, store):
    from ..adapters.host_audit import record_admission

    with admission(args, reserve=True) as result:
        if result["decision"] != "ready":
            record_admission(result)
            raise SessionError(" · ".join(admission_details(result)))
        if (advice := result.get("thermal_guard")) and advice["band"] == "watch":
            print(advice["message"], file=sys.stderr)
        env = prepare_job_environment(expected_root=result.get("temporary_root"))
        # EOF cancels an uncommitted start. Once released, the command survives its launcher.
        env["FOLEGO_RESERVED_JOB"] = "1"
        reader, writer = os.pipe()
        child = None
        try:
            child = subprocess.Popen([sys.executable, "-I", "-m", "folego.process.job_child",
                                      "--admission-fd", str(reader), env["FOLEGO_RUN_MANIFEST"], "--", *argv], pass_fds=(reader,), start_new_session=True, env=env)
            session = store.register_child(child, project=args.project, label=args.label, keep_active=True)
            save_object(_state(), {"schema": 1, "boot_id": session.boot_id, "pid": child.pid,
                                   "starttime": session.starttime, "session_id": session.session_id,
                                   "namespace": result["namespace"]})
            _confirm_start(result)
            if time.monotonic() - result["observed_mono"] > HealthThresholds().stale_after_s:
                raise SessionError("A reserva demorou além da validade da amostra; comando preservado na origem")
            os.write(writer, b"1")
        except BaseException:
            os.close(writer)
            writer = None
            if child is not None:
                child.wait(timeout=3)
            raise
        finally:
            os.close(reader)
            if writer is not None:
                os.close(writer)
    record_admission(result)
    return child, session, env["FOLEGO_RUN_MANIFEST"]
