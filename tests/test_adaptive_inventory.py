from folego.core import collector, procfs


def test_adaptive_inventory_reports_skips_and_resumes(monkeypatch, tmp_path):
    times = iter([0, .6, .6, .7] * 2 + [0, .1, .1, .2] * 2)
    monkeypatch.setattr(collector.time, "perf_counter", lambda: next(times))
    monkeypatch.setattr(procfs, "scan_processes", lambda *_a, **_kw: procfs.ProcScan())
    monitor = collector.MetricsCollector(adaptive=True, tmpfs_fn=lambda _: ())
    observed = {}

    def inventory(now):
        observed.clear()
        return monitor._inventory(tmp_path, now, lambda key, value, *_: observed.update({key: value}), [])

    assert inventory(100)[1] == 600
    assert inventory(105)[1] == 600
    assert inventory(110) == (None, None, (), None)
    assert observed == {"processes": "missing", "tmpfs": "missing"}
    assert inventory(130)[1] == 100
    assert inventory(135)[1] == 100
