"""Detect sustained reductions against a recent reading under comparable load."""
from statistics import median


class FrequencyTracker:
    def __init__(self):
        self.context = None
        self.last = 0
        self.reference = None
        self.low_since = None

    def observe(self, *, boot, now, online, busy, frequencies):
        context = (boot, online, len(frequencies or ()))
        if (not boot or not frequencies or online is None or context != self.context
                or not 0 < now - self.last <= 35):
            self.reference = self.low_since = None
        self.context, self.last = context, now
        if not boot or not frequencies or online is None or busy is None:
            self.low_since = None
            return None
        if busy < .8:
            self.low_since = None
            return "idle"
        current = median(frequencies)
        if self.reference is None or now - self.reference[0] > 240:
            self.reference = (now, current)
            self.low_since = None
            return "learning"
        if current >= .65 * self.reference[1]:
            if current >= self.reference[1]:
                self.reference = (now, current)
            self.low_since = None
            return "normal"
        if self.low_since is None:
            self.low_since = now
        return "low" if now - self.low_since >= 15 else "observing"
