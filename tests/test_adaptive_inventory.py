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


def test_adaptive_gap_keeps_process_deltas_on_real_scans():
    from dataclasses import replace
    from folego.core.snapshot import ProcInfo

    monitor = collector.MetricsCollector(ticks_per_sec=100)
    process = ProcInfo(99, "codex", "R", 1, 99, 99, 0, 0, 35, 1000, 0, 1000, ())
    assert monitor._process_deltas(procfs.ProcScan((process,)), 100)[0][0].cpu_frac is None
    assert monitor._process_deltas(None, 105) == ([], 0)
    advanced = replace(process, utime=2500)
    assert monitor._process_deltas(procfs.ProcScan((advanced,)), 125)[0][0].cpu_frac == 100
    assert monitor._process_deltas(procfs.ProcScan((advanced,)), 200)[0][0].cpu_frac is None
