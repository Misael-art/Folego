"""Recent, local evidence from the running ChatGPT desktop. No chat or account state."""
import datetime as dt
import itertools
import os
from pathlib import Path
import re
import stat

from .ai_limits import timestamp


MAX_AGE = 120
MAX_TAIL = 128 * 1024
_LOG = re.compile(r'\d{4}/\d{2}/\d{2}/codex-desktop-[a-zA-Z0-9-]+-t0-[a-zA-Z0-9-]+\.log')
_EVENT = re.compile(rb'^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?Z) info '
                    rb'\[electron-message-handler\] (Dot feed performance|Orbit messaging stage) ')
_FLAG = re.compile(rb' (roomKind|sessionActive|documentVisible|rendererWindowVisible|outcome|feed|stage)=(\S+)')


def current(observation, now):
    if not isinstance(observation, dict):
        return None
    at = timestamp(observation.get('observed_at'))
    if not at or not 0 <= now - at <= MAX_AGE:
        return None
    state = observation.get('state')
    return state if state in ('open', 'session') else None


def describe(observation, now):
    state = current(observation, now)
    seen = timestamp(observation.get('observed_at')) if isinstance(observation, dict) else None
    status = {'open': 'tela aberta neste computador', 'session': 'sessão local ativa'}.get(
        state, 'sem confirmação recente neste computador')
    when = dt.datetime.fromtimestamp(seen).strftime('%d/%m %H:%M') if seen and 0 <= now - seen < 86400 else ''
    return 'Dot · ' + status + (' · último sinal em ' + when if when else '')


def _event(raw, now, started):
    """Only completed, structured status lines. Absence never means disconnected."""
    for line in reversed(raw[:raw.rfind(b'\n') + 1].split(b'\n')):
        if not line or len(line) > 4096:
            continue
        match = _EVENT.match(line)
        if not match:
            continue
        at = timestamp(match[1].decode('ascii'))
        if not at or at < started or not 0 <= now - at < 86400:
            continue
        flags = _FLAG.findall(line)
        data = dict(flags)
        if len(data) != len(flags):
            continue
        if match[2] == b'Dot feed performance':
            if data.get(b'feed') != b'room' or data.get(b'stage') != b'visible':
                continue
            state = 'open' if data.get(b'rendererWindowVisible') == b'true' else None
        else:
            if data.get(b'roomKind') != b'dot' or data.get(b'outcome') != b'success':
                continue
            if data.get(b'sessionActive') == b'true':
                state = 'session'
            elif data.get(b'documentVisible') == data.get(b'rendererWindowVisible') == b'true':
                state = 'open'
            else:
                state = None
        return dict(state=state if state and now - at <= MAX_AGE else 'unknown', observed_at=at)
    return None


def _tail(path, link):
    # Read a regular, owned file at the declared path only if it is the very
    # file the current desktop process has open. Never follow a log symlink.
    if path.resolve() != path:
        raise ValueError('log redirecionado')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o022 or info.st_nlink != 1
                or not os.path.samestat(info, link.stat())):
            raise ValueError('log sem identidade')
        offset = max(0, info.st_size - MAX_TAIL)
        raw = os.pread(fd, MAX_TAIL, offset)
        if not os.path.samestat(info, link.stat()):
            raise ValueError('log trocado')
        return raw.partition(b'\n')[2] if offset else raw
    finally:
        os.close(fd)


def observe(desktops, env, now, *, proc=Path('/proc')):
    """Reuse the agent inventory. Inspect at most two main processes and three open logs."""
    from .agent_deliveries import identity
    unknown = dict(state='unknown')
    if not desktops or len(desktops) > 2:
        return unknown
    try:
        base = Path(env.get('XDG_STATE_HOME') or Path(env['HOME']) / '.local/state') / 'codex/logs'
        if not base.is_absolute() or not base.is_relative_to(Path(env.get('HOME') or Path.home())):
            return unknown
        uptime = float((proc / 'uptime').read_text().split()[0])
        events = []
        budget = 3
        for token in desktops:
            pid, _, ticks = token
            directory = proc / str(pid)
            if identity(pid, proc) != token or (directory / 'exe').readlink().name != 'ChatGPT':
                return unknown
            started = now - uptime + ticks / os.sysconf('SC_CLK_TCK')
            with os.scandir(directory / 'fd') as entries:
                for i, entry in enumerate(itertools.islice(entries, 1025)):
                    if i == 1024:
                        return unknown
                    try:
                        target = os.readlink(entry.path)
                    except FileNotFoundError:
                        continue
                    if not target.startswith(str(base) + '/') or not _LOG.fullmatch(target[len(str(base)) + 1:]):
                        continue
                    if not budget:
                        return unknown
                    budget -= 1
                    event = _event(_tail(Path(target), Path(entry.path)), now, started)
                    if event:
                        events.append(event)
            if identity(pid, proc) != token or (directory / 'exe').readlink().name != 'ChatGPT':
                return unknown
        return max(events, key=lambda e: e['observed_at'], default=unknown)
    except (OSError, RuntimeError, TypeError, ValueError, IndexError, KeyError):
        return unknown
