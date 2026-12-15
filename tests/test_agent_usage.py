import json
import sqlite3
from contextlib import closing

import pytest

from folego.core.agent_usage import Agent, Interval, Reader, Tokens, parse_tokens


def test_cache_is_part_of_input_and_reasoning_is_part_of_output():
    t = parse_tokens(dict(input_tokens=100000, cached_input_tokens=90000, output_tokens=1000,
                          reasoning_output_tokens=800, total_tokens=101000), False)
    assert t.fresh == 10000
    assert t.estimate('gpt-6.3-astra') == (3.9, 3.9)
    assert t.estimate('gpt-6.2-sol') == (.975, .975)
    assert not t.estimate('chatgpt-web/light')
    assert not t.estimate('gpt-6.2-sol-instant')
    assert not parse_tokens(dict(input_tokens=100, output_tokens=4, cached_input_tokens=101), False)
    assert not parse_tokens(dict(input_tokens=100, output_tokens=4, total_tokens=90), False)
    assert not parse_tokens(dict(input_tokens=True, output_tokens=1), False)


def test_web_absent_or_default_cache_is_unknown_and_gives_scenarios():
    raw = dict(input_tokens=39946, output_tokens=84)
    for value in (raw, dict(raw, cached_input_tokens=0)):
        t = parse_tokens(value, True)
        assert t.cached is None and t.fresh is None
        assert t.estimate('chatgpt-web/gpt-6.2-sol') == pytest.approx((.120865, 2.0183))
    assert parse_tokens(dict(raw, cached_input_tokens=0), False).cached == 0
    assert parse_tokens(dict(raw, cached_input_tokens=500), True).fresh == 39446


def test_interval_never_counts_existing_history_or_mixed_models():
    def record(total, key='a', model='gpt-6.2-sol', created=1):
        return Agent(key, 'Chat', model, created, 46, total, None)
    interval = Interval()
    start = record(Tokens(100, 70, 10))
    interval.observe([start], 12)
    assert interval.delta(start) == Tokens(0, 0, 0)
    newer = record(Tokens(200, 160, 30))
    imported = record(Tokens(1000, 120, 200), 'b')
    fresh = record(Tokens(40, None, 7), 'c', created=15)
    interval.observe([newer, imported, fresh], 20)
    assert interval.delta(newer) == Tokens(100, 90, 20)
    assert interval.delta(imported) == Tokens(0, 0, 0)
    assert interval.delta(fresh) == Tokens(40, None, 7)
    switched = record(Tokens(400, 180, 70), model='gpt-6.3-astra')
    interval.observe([switched], 31)
    assert interval.delta(switched) is None
    assert Tokens(1, 1, 2).since(Tokens(10, 8, 2)) is None


def test_local_index_is_scoped_bounded_and_rejects_torn_or_redirected_samples(tmp_path):
    home = tmp_path / 'profile'
    folder = home / 'sessions'
    folder.mkdir(parents=True)
    file = folder / 'rollout-01.jsonl'
    count = dict(input_tokens=900, cached_input_tokens=700, output_tokens=100)
    event = dict(type='event_msg', timestamp=100, payload=dict(type='token_count',
                 info=dict(total_token_usage=count, last_token_usage=count)))
    file.write_text('x' * 600000 + '\n' + json.dumps(event) + '\n{"torn"')
    db = home / 'state_5.sqlite'
    with closing(sqlite3.connect(db, isolation_level=None)) as conn:
        conn.execute("CREATE TABLE threads(id,model,created_at,tokens_used,rollout_path,name,title,archived,updated_at)")
        conn.execute("INSERT INTO threads VALUES ('private-id','gpt-6.2-sol',9,1000,?,'Task','private-prompt',0,100)",
                     (str(file),))
    reader = Reader(lambda: [dict(provider='codex', account_id='native', path=str(home))])
    reader.selection = (('codex', 'native'), ('web', 'other'))
    result = reader()[2]
    assert 'web' not in result and 'private-' not in repr(result)
    agent = result['codex'][0][0]
    assert agent.name == 'Task' and agent.total == agent.last == Tokens(900, 700, 100)
    file.rename(tmp_path / 'outside')
    file.symlink_to(tmp_path / 'outside')
    reader.cache.clear()
    assert reader()[2]['codex'][0][0].total is None
    (home / 'state_6.sqlite').touch()
    assert not reader()[2]
