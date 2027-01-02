"""Read-only review of the QA workspaces kept by ``tools/dev_session.py``.

Each suite run keeps ``.scratch/dev-tests/run-*`` with a ``run.json`` receipt.
Workspaces that still serve as evidence are kept: active, unknown, cited in the
repository, the newest run per profile and a failure not yet superseded by a
newer passing run. Superseded runs can be reviewed for separate preservation.
Unknown never becomes abandoned.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess

MAX_RETAINED = 20
BUDGET_BYTES = 4 * 1024**3
PRESSURE_COUNT = 15
PRESSURE_BYTES = 3 * 1024**3
_NAME = re.compile(r'run-[A-Za-z0-9_]{8}\Z')
_STATUSES = ('passed', 'failed', 'interrupted', 'running')


class WorkspaceError(RuntimeError):
    pass


def _size(path: Path, budget: int = 50_000) -> int:
    total = 0
    for current, dirs, files in os.walk(path, followlinks=False):
        budget -= len(dirs) + len(files)
        if budget < 0:
            raise WorkspaceError(f'{path.name}: árvore acima do orçamento de inventário')
        for name in files:
            try:
                total += os.lstat(os.path.join(current, name)).st_blocks * 512
            except FileNotFoundError:
                continue
    return total


def _receipt(run: Path) -> dict:
    path = run / 'run.json'
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_size > 16384:
        raise WorkspaceError('recibo ausente ou não confiável')
    data = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or data.get('profile') not in ('gui', 'headless')
            or data.get('status') not in _STATUSES or data.get('uid') != os.getuid()
            or data.get('workspace') != str(run) or type(data.get('runner_pid')) is not int
            or data['runner_pid'] <= 0
            or type(data.get('started')) not in (int, float) or not math.isfinite(data['started'])
            or (data['status'] == 'passed' and data.get('exit_code') != 0)
            or (data['status'] == 'failed'
                and (type(data.get('exit_code')) is not int or data['exit_code'] == 0))):
        raise WorkspaceError('recibo com schema desconhecido')
    return data


def _runner_alive(pid: int, proc_root: Path) -> bool | None:
    try:
        argv = (proc_root / str(pid) / 'cmdline').read_bytes().split(b'\0')
    except FileNotFoundError:
        return False
    except OSError:
        return None
    return any(arg.endswith(b'dev_session.py') for arg in argv)


def _cited(root: Path, names: list[str]) -> set[str]:
    """Names mentioned in tracked files (handoff, validation receipts)."""
    if not names:
        return set()
    try:
        found = subprocess.run(['git', '-C', str(root), 'grep', '-I', '-o', '-h', '-E',
                                'run-[A-Za-z0-9_]{8}'], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise WorkspaceError(f'referências no repositório não confirmadas: {exc}') from exc
    if found.returncode not in (0, 1):
        raise WorkspaceError('referências no repositório não confirmadas')
    return set(found.stdout.split()) & set(names)


def inventory(root: Path, *, proc_root: str = '/proc') -> dict:
    base = root / '.scratch/dev-tests'
    if base.parent.is_symlink():
        raise WorkspaceError('raiz de QA com caminho simbólico')
    try:
        info = base.lstat()
    except FileNotFoundError:
        return dict(base=str(base), runs=[], count=0, bytes=0, partial=False, pressure=False,
                    releasable=[], releasable_bytes=0)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise WorkspaceError('pasta de QA sem propriedade comprovada')
    with os.scandir(base) as entries:
        children = [e for _, e in zip(range(257), entries)]
    if len(children) > 256:
        raise WorkspaceError('inventário excedeu o limite de 256 entradas de QA')
    runs = []
    for entry in children:
        run = Path(entry.path)
        row = dict(name=entry.name, path=str(run), keep=True)
        try:
            meta = run.lstat()
            row.update(dev=meta.st_dev, ino=meta.st_ino)
            if not _NAME.fullmatch(entry.name) or not stat.S_ISDIR(meta.st_mode) or meta.st_uid != os.getuid():
                raise WorkspaceError('entrada que o wrapper não cria')
            receipt = _receipt(run)
            row.update(profile=receipt['profile'], status=receipt['status'],
                       started=float(receipt['started']), exit_code=receipt.get('exit_code'))
            row['bytes'] = _size(run)
            if receipt['status'] == 'running':
                alive = _runner_alive(receipt['runner_pid'], Path(proc_root))
                if alive is None:
                    raise WorkspaceError('estado do executor desconhecido')
                row['status'] = 'running' if alive else 'interrupted'
        except (OSError, ValueError, WorkspaceError) as exc:
            row.update(state='desconhecido', reason=str(exc), bytes=row.get('bytes'))
        runs.append(row)
    known = [r for r in runs if 'state' not in r]
    cited = _cited(root, [r['name'] for r in known])
    for profile in ('gui', 'headless'):
        mine = sorted((r for r in known if r['profile'] == profile), key=lambda r: r['started'], reverse=True)
        finished = [r for r in mine if r['status'] in ('passed', 'failed')]
        newest_pass = next((r for r in mine if r['status'] == 'passed'), None)
        for r in mine:
            if r['status'] == 'running':
                r.update(state='ativo', reason='executor em andamento')
            elif r['name'] in cited:
                r.update(state='referenciado', reason='citado em arquivo versionado')
            elif finished and r is finished[0]:
                r.update(state='mais-recente', reason=f'última execução concluída ({r["status"]})')
            elif r is newest_pass:
                r.update(state='aprovada-mais-recente', reason='última execução aprovada do perfil')
            elif r['status'] == 'failed' and (newest_pass is None or r['started'] > newest_pass['started']):
                r.update(state='falha-atual', reason='falha ainda não superada por execução aprovada')
            elif r['status'] in ('passed', 'failed') and any(f['started'] > r['started'] for f in finished):
                r.update(state='superado', keep=False,
                         reason=f'execução {r["status"]} superada por outra concluída do mesmo perfil')
            else:
                r.update(state='pendente', reason='sem execução concluída posterior')
    total = sum(r.get('bytes') or 0 for r in runs)
    return dict(base=str(base), runs=sorted(runs, key=lambda r: r.get('started', 0)), count=len(runs),
                bytes=total, releasable=[r['name'] for r in runs if not r['keep']],
                releasable_bytes=sum(r['bytes'] for r in runs if not r['keep']),
                partial=any(r['state'] == 'desconhecido' for r in runs),
                pressure=len(runs) >= PRESSURE_COUNT or total >= PRESSURE_BYTES)
