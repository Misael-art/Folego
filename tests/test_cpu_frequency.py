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
