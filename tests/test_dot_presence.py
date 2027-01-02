"""Synthetic status lines and a disposable proc tree. No live conversations in tests."""
import datetime as dt
import json
import time

import pytest

from folego.core import dot_presence as dot
from folego.core.agent_deliveries import running_agents

NOW = 1_793_534_400
OPEN = b'Dot feed performance feed=room rendererWindowVisible=true stage=visible'
SESSION = (b'Orbit messaging stage documentVisible=true outcome=success rendererWindowVisible=true '
           b'roomKind=dot sessionActive=true')


def record(body, at=NOW):
    stamp = dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat().replace('+00:00', 'Z')
    return stamp.encode() + b' info [electron-message-handler] ' + body + b'\n'


def test_dot_requires_recent_specific_evidence():
    signal = dot._event(record(OPEN), NOW, 0)
    assert dot.current(signal, NOW + 120) == 'open'
    assert dot.current(signal, NOW + 121) is None
    assert dot.current(signal, NOW - 1) is None
    assert 'último sinal' in dot.describe(signal, NOW + 130)
    assert 'ativa' not in dot.describe(dot._event(record(SESSION), NOW + 130, 0), NOW + 130)
    assert dot._event(record(SESSION, NOW - 1), NOW, NOW) is None
    assert dot._event(record(SESSION, NOW + 1), NOW, 0) is None
    paused = SESSION.replace(b'=true', b'=false')
    assert not dot.current(dot._event(record(SESSION) + record(paused), NOW, 0), NOW)


@pytest.mark.parametrize('raw', [
    record(SESSION.replace(b'roomKind=dot', b'roomKind=chat')),
    record(SESSION.replace(b'success', b'aborted')),
    record(SESSION + b' sessionActive=false'),
    record(SESSION)[:-1], record(b'Dot connected'),
    record(b'generic log ' + OPEN), record(OPEN.replace(b'room', b'other')),
    record(b'desktop-notification kind=dot'), record(SESSION + b'X' * 4096),
])
def test_chatgpt_or_an_unconfirmed_event_cannot_turn_on_dot(raw):
    assert dot.current(dot._event(raw, NOW, 0), NOW) is None


def test_dot_uses_only_owned_open_main_log_and_live_process(tmp_path):
    proc = tmp_path / 'proc'
    path = tmp_path / '.local/state/codex/logs/2026/11/01/codex-desktop-test-t0-i1-current-0.log'
    path.parent.mkdir(parents=True)
    path.write_bytes(record(SESSION + b' roomId=private-fixture'))
    (proc / '1/fd').mkdir(parents=True)
    (proc / 'uptime').write_text('100.0 50.0')
    env = {'HOME': str(tmp_path)}
    for pid in (1, 2):
        d = proc / str(pid)
        d.mkdir(exist_ok=True)
        (d / 'exe').symlink_to('/usr/lib/chatgpt/ChatGPT')
        (d / 'cmdline').write_bytes(b'ChatGPT\0' if pid == 1 else b'ChatGPT --type=renderer\0')
        (d / 'stat').write_text(f'{pid} (ChatGPT) S 1 ' + '0 ' * 17 + '10')
    desktops = []
    assert running_agents(proc, desktops=desktops) == [] and len(desktops) == 1
    assert dot.current(dot.observe(desktops, env, NOW, proc=proc), NOW) is None
    link = proc / '1/fd/7'
    link.symlink_to(path)
    assert dot.observe(desktops, env, NOW, proc=proc) == dict(state='session', observed_at=NOW)
    path.chmod(0o666)
    assert dot.current(dot.observe(desktops, env, NOW, proc=proc), NOW) is None
    path.chmod(0o600)
    other = path.with_suffix('.old')
    path.rename(other)
    path.symlink_to(other)
    assert dot.current(dot.observe(desktops, env, NOW, proc=proc), NOW) is None
    path.unlink()
    other.rename(path)
    (proc/'1/stat').write_text('1 (ChatGPT) S 1 ' + '0 ' * 17 + '99')
    assert dot.current(dot.observe(desktops, env, NOW, proc=proc), NOW) is None


def test_cli_observes_device_once_without_turning_dot_into_an_account(tmp_path, monkeypatch, capsys):
    from folego import cli
    from folego.core import agent_deliveries, ai_accounts, ai_sessions

    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'config'))
    seen = []

    def processes(*, desktops):
        desktops.append((7, 1, 10))
        return []

    def observe(desktops, env, now):
        assert desktops == [(7, 1, 10)]
        seen.append(now)
        return dict(state='open', observed_at=now)

    def inventory(*_, **__):
        return [dict(provider='codex', account_id=k, default=k == 'main', label=k,
                     path=str(tmp_path / k)) for k in ('alt', 'main')]

    monkeypatch.setattr(agent_deliveries, 'running_agents', processes)
    monkeypatch.setattr(ai_accounts, 'inventory', inventory)
    monkeypatch.setattr(dot, 'observe', observe)
    assert cli.main(['ai', 'status', '--json']) == 0
    rows = json.loads(capsys.readouterr().out)['meters']
    assert len(rows) == 2 and len(seen) == 1
    assert 'dot' not in rows[0] and rows[1]['dot'] == {'state': 'open', 'observed_at': seen[0]}
    assert 'tela aberta' in ai_sessions.describe(rows[1], time.time())
    assert all(row['remaining'] is None for row in rows)
    isolated = ai_sessions.collect(dict(HOME=str(tmp_path)))
    assert isolated[1]['dot']['state'] == 'unknown' and len(seen) == 1
