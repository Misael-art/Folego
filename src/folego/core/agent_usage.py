"""Bounded local Codex accounting. No prompts, balances or credentials leave the reader."""
from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from .ai_accounts import inventory
from .ai_sessions import timestamp

# Plus/Pro Standard credits per million: uncached input, cached input, output.
# https://learn.chatgpt.com/docs/pricing?codex-pricing-plans=individual
RATE_DATE = '14/12/2026'
RATES = {
    'gpt-6.3-astra': (200, 10, 1000), 'gpt-6.2-astra': (200, 10, 1000),
    'gpt-6-astra': (250, 25, 1250), 'gpt-6.2-sol': (50, 2.5, 250),
    'gpt-6.2-sol-work': (50, 2.5, 250), 'gpt-6.1-sol': (50, 2.5, 250),
    'gpt-6.1-terra': (25, 1.25, 125), 'gpt-6-sol': (50, 5, 250),
    'gpt-6-luna': (2.5, .25, 12.5), 'gpt-5.6-sol': (125, 12.5, 750),
    'gpt-5.6-terra': (50, 5, 300), 'gpt-5.6-luna': (5, .5, 30),
}
MAX_THREADS = 32
MAX_TAIL = 512 * 1024


@dataclass(frozen=True)
class Tokens:
    incoming: int
    cached: int | None
    output: int

    @property
    def fresh(self):
        return None if self.cached is None else self.incoming - self.cached

    def since(self, previous):
        incoming = self.incoming - previous.incoming
        output = self.output - previous.output
        if min(incoming, output) < 0:
            return None
        cached = None
        if self.cached is not None and previous.cached is not None:
            cached = self.cached - previous.cached
            if not 0 <= cached <= incoming:
                return None
        return Tokens(incoming, cached, output)

    def estimate(self, model):
        rates = RATES.get(model.removeprefix('chatgpt-web/'))
        if not rates:
            return None
        new, reused, generated = rates
        # Cache-unknown range: every input reused through no reuse. Web's
        # token counts are estimates and these bounds apply only to those counts.
        def cost(cached):
            return ((self.incoming - cached) * new + cached * reused + self.output * generated) / 1_000_000
        if self.cached is None:
            return cost(self.incoming), cost(0)
        return cost(self.cached), cost(self.cached)


def parse_tokens(value, web):
    if not isinstance(value, dict):
        return None
    incoming, output = value.get('input_tokens'), value.get('output_tokens')
    if not all(type(v) is int and 0 <= v < 2**63 for v in (incoming, output)):
        return None
    # Reasoning is already included in output. Do not add it a second time.
    if value.get('total_tokens', incoming + output) != incoming + output:
        return None
    cached = value.get('cached_input_tokens')
    if cached is not None and (type(cached) is not int or not 0 <= cached <= incoming):
        return None
    # WebGPT 6.2.2 synthesizes usage without cache details. Codex then records 0.
    return Tokens(incoming, None if web and cached == 0 else cached, output)


@dataclass(frozen=True)
class Agent:
    key: str
    name: str
    model: str
    created: int
    observed: float | None
    total: Tokens | None
    last: Tokens | None


def _usage(root, path, web, expected):
    if (not path.is_relative_to(root / 'sessions') or path.resolve() != path
            or not path.name.startswith('rollout-') or path.suffix != '.jsonl'):
        return None
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, 'rb') as stream:
        meta = os.fstat(descriptor)
        if not stat.S_ISREG(meta.st_mode) or meta.st_uid != os.getuid():
            return None
        stream.seek(max(0, meta.st_size - MAX_TAIL))
        data = stream.read(MAX_TAIL)
    lines = data.split(b'\n')[:-1]  # ignore torn last records
    if meta.st_size > MAX_TAIL:
        lines = lines[1:]
    for line in reversed(lines):
        if len(line) > 16384 or b'"token_count"' not in line[:200] or b'"event_msg"' not in line[:128]:
            continue
        record = json.loads(line)
        payload = record.get('payload')
        if record.get('type') != 'event_msg' or not isinstance(payload, dict) or payload.get('type') != 'token_count':
            continue
        info = payload.get('info')
        if not isinstance(info, dict):
            continue
        total = parse_tokens(info.get('total_token_usage'), web)
        if total is None or total.incoming + total.output != expected:
            return None  # index and event out of sync, retry on next read
        return timestamp(record.get('timestamp')), total, parse_tokens(info.get('last_token_usage'), web)
    return None


def _threads(root):
    paths = list(root.glob('state_*.sqlite'))
    if len(paths) != 1 or paths[0].resolve() != paths[0] or not paths[0].is_file():
        raise ValueError('índice indisponível')
    db = paths[0]
    if any(Path(str(db) + suffix).is_symlink() for suffix in ('-shm', '-wal', '-journal')):
        raise ValueError('índice redirecionado')
    with closing(sqlite3.connect(db.as_uri() + '?mode=ro', uri=True, timeout=.1)) as connection:
        connection.execute('PRAGMA trusted_schema=OFF')
        deadline = time.monotonic() + .5
        connection.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
        columns = {r[1] for r in connection.execute('pragma table_info(threads)')}
        # title and first_user_message may contain the entire original prompt.
        optional = ', '.join(f'substr({key},1,90)' if key in columns else 'NULL'
                             for key in ('name', 'agent_nickname'))
        return connection.execute(
            f'SELECT id, model, created_at, tokens_used, rollout_path, {optional} FROM threads '
            'WHERE archived=0 AND tokens_used>0 ORDER BY updated_at DESC, id LIMIT ?',
            (MAX_THREADS + 1,)).fetchall()


class Reader:
    """Private to one open dialog. A new account selection never inherits another's sample."""
    def __init__(self, discover=inventory):
        self.discover = discover
        self.selection = ()
        self.cache = {}

    def __call__(self):
        selection = self.selection
        accounts = {(a['provider'], a['account_id']): Path(a['path']) for a in self.discover()}
        results, cache = {}, {}
        for provider, account in selection:
            root = accounts.get((provider, account))
            if provider not in ('codex', 'web') or not root or list(accounts.values()).count(root) != 1:
                continue
            try:
                rows = _threads(root)
                agents = []
                for ident, model, created, count, path, name, nickname in rows[:MAX_THREADS]:
                    key = sha256(ident.encode()).hexdigest()
                    label = ' · '.join(dict.fromkeys(' '.join(s.split()) for s in (nickname, name)
                                                      if isinstance(s, str) and s.strip()))
                    fingerprint = (provider, account, key, path, count)
                    numbers = self.cache.get(fingerprint)
                    if numbers is None:
                        try:
                            numbers = _usage(root, Path(path), provider == 'web', count)
                        except (OSError, ValueError, AttributeError, TypeError, RuntimeError, RecursionError):
                            numbers = None
                    if numbers:
                        cache[fingerprint] = numbers
                    agents.append(Agent(key, label or 'Conversa ' + key[:6], model or '', created,
                                        *(numbers or (None, None, None))))
                results[provider] = (agents, len(rows) > MAX_THREADS)
            except (OSError, ValueError, sqlite3.Error, TypeError, AttributeError, RuntimeError):
                continue
        self.cache = cache
        return selection, time.time(), results


class Interval:
    """Keep independent, in-memory baselines for one account. Never bill old history."""
    def __init__(self):
        self.start = None
        self.baseline = {}

    def observe(self, agents, now):
        first = self.start is None
        if first:
            self.start = now
        for agent in agents:
            if agent.total is None:
                continue
            if agent.key not in self.baseline:
                initial = agent.total
                if not first and isinstance(agent.created, int) and agent.created >= int(self.start):
                    initial = Tokens(0, 0, 0)
                self.baseline[agent.key] = (agent.model, initial)
            else:
                model, initial = self.baseline[agent.key]
                if model != agent.model or agent.total.since(initial) is None:
                    # A single price cannot describe a mixture of models.
                    self.baseline[agent.key] = (None, initial)

    def delta(self, agent):
        model, initial = self.baseline.get(agent.key, (None, None))
        if not agent.total or not initial or model != agent.model:
            return None
        return agent.total.since(initial)
