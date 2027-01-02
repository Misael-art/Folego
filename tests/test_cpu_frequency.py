from folego.core.cpu_frequency import FrequencyTracker


def test_sustained_frequency_drop_compares_same_power_and_boot():
    tracker = FrequencyTracker()

    def observe(now, frequency, *, online=True, busy=.9):
        return tracker.observe(boot="boot", now=now, online=online, busy=busy,
                               frequencies=(frequency,) * 8 if frequency else None)

    assert observe(30, 2800000) == "learning"
    assert observe(35, 1600000) == "observing"
    assert observe(45, 1600000) == "observing"
    assert observe(50, 1600000) == "low"
    assert observe(55, 1600000, online=False) == "learning"
    assert observe(60, 800000, online=False, busy=.05) == "idle"
    assert observe(65, None) is None
    assert observe(80, 1800000) == "learning"


def test_jupiter_floor_survives_cold_start_and_never_becomes_reference():
    tracker = FrequencyTracker()

    def observe(now, busy=.37, khz=400000, boot="boot", power=True):
        return tracker.observe(boot=boot, now=now, online=power, busy=busy,
                               frequencies=(khz,) * 8 if khz else None, jupiter=True)

    assert observe(1, None) == "floor"
    assert observe(6, .88) == "observing"
    assert observe(11, .84, 399940) == "observing"
    assert observe(21, .13, 401510) == "low"
    assert observe(26, .05) == "low"
    assert observe(31, power=False) == "low"
    assert observe(36, khz=None) is None
    assert observe(40, .9, 2800000) == "recovering"
    assert observe(45) == "low"
    for now in range(50, 315, 5):
        assert observe(now, .96) == "low"
    assert tracker.reference is None
    assert observe(315, khz=1400000) == "recovering"
    assert observe(335, khz=1400000) == "recovering"
    assert observe(355, khz=1400000) == "idle"
    assert observe(360, .84, 2800000) == "learning"
    assert observe(365, boot="next") == "observing"


def test_jupiter_floor_needs_demand_continuity_and_complete_valid_readings():
    tracker = FrequencyTracker()

    def observe(now, busy=.05, khz=400000, boot="boot", power=True):
        return tracker.observe(boot=boot, now=now, online=power, busy=busy,
                               frequencies=(khz,) * 8, jupiter=True)

    assert {observe(n) for n in (1, 10, 20, 30)} == {"floor"}
    assert observe(35, .8) == observe(50, .8) == "observing"
    assert observe(95, .8) == "observing"  # gap
    assert observe(100, .8, boot="new") == "observing"
    assert observe(110, .8, boot="new", power=False) == "observing"
    assert observe(115, .8, boot="new", power=False) == "observing"
    assert observe(120, .8, 0) is None
    assert observe(125, .8, 2800000) == "learning"
    assert observe(130, .8, 400000) == "observing"
    assert observe(135, .8, 2800000) == "normal"
    assert observe(140, .9, 400000, power=None) == "observing"
    assert observe(150, .9, 400000, power=None) == "observing"
    assert observe(155, .9, 400000, power=None) == "low"


def test_non_jupiter_frequency_is_relative_even_at_400_mhz():
    t = FrequencyTracker()
    assert [t.observe(boot="boot", now=n, online=False, busy=.9,
                      frequencies=(400000,) * 2) for n in (5, 15, 25)] == [
                          "learning", "normal", "normal"]


def test_real_collector_path_on_a_simulated_jupiter_after_reboot(tmp_path):
    from fixtures_proc import build_proc
    from folego.core.collector import MetricsCollector
    proc = build_proc(tmp_path / 'proc')
    boot = proc / 'sys/kernel/random/boot_id'
    boot.parent.mkdir(parents=True)
    boot.write_text("boot")
    sys = tmp_path / 'sys'
    model = sys / 'class/dmi/id/product_name'
    model.parent.mkdir(parents=True)
    model.write_text('Jupiter\n')
    for i in range(8):
        path = sys / f'devices/system/cpu/cpu{i}/cpufreq/scaling_cur_freq'
        path.parent.mkdir(parents=True)
        path.write_text(str(399980 + i))
    collector = MetricsCollector(proc_root=proc, sys_root=sys, cpu_count=8, clock=lambda: now)
    observed = []
    for now in (1, 6, 11, 16, 21):
        (proc / 'stat').write_text(f'cpu  {30 * now} 0 0 {70 * now} 0 0 0 0 0 0\n')
        observed.append(collector.collect().cpu_frequency_state)
    assert observed == ['floor', 'observing', 'observing', 'observing', 'low']


def test_jupiter_one_fast_thread_is_not_recovery_or_a_new_reference():
    tracker = FrequencyTracker()
    def sample(now, clocks):
        return tracker.observe(boot="same", now=now, online=True, busy=.41,
                               frequencies=clocks, jupiter=True)
    # 30 Dec, 05:30. Seven readings stayed close to 400 MHz while one rose to 1.70 GHz.
    spike = (399992, 399971, 399917, 399820, 399974, 399993, 399890, 1702569)
    for at, expected in ((1, "observing"), (10, "observing"), (21, "low"),
                         (40, "low"), (60, "low"), (80, "low")):
        assert sample(at, spike) == expected
    assert tracker.reference is None
    for at in (100, 120):
        assert sample(at, (1400000,) * 8) == "recovering"
    assert sample(140, spike) == "low"
