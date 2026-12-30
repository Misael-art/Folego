"""Compare like-for-like CPU clocks and recognise Jupiter's all-core floor."""
from statistics import median


# Observational thresholds for the LCD Deck. Never program a hardware limit.
FLOOR_KHZ = 450_000
RECOVERY_KHZ = 1_000_000
RECOVERY_S = 40
MAX_GAP_S = 35


def valid_clocks(values, expected=None):
    return (isinstance(values, (list, tuple)) and 0 < len(values) <= 32
            and (expected is None or len(values) == expected)
            and all(type(v) is int and 0 < v <= 20_000_000 for v in values))


def jupiter_khz(clocks):
    """Ignore one isolated spike on an eight-thread Deck. Keep raw maxima for diagnosis."""
    return sorted(clocks, reverse=True)[1] if len(clocks) == 8 else max(clocks)


def jupiter_floor(clocks):
    return valid_clocks(clocks, 8) and jupiter_khz(clocks) <= FLOOR_KHZ


class FrequencyTracker:
    def __init__(self):
        self.context = None
        self.last = 0
        self.reference = self.low_since = None
        self.limited = False
        self._restart_window()

    def _restart_window(self):
        self.floor_since = self.recovered_since = None
        self.floor_count = self.recovered_count = 0

    def _jupiter(self, now, busy, frequencies):
        # A power transition, a pause or loss of load does not prove recovery.
        # An isolated sample at the floor does not prove a fault either.
        khz = jupiter_khz(frequencies)
        if khz <= FLOOR_KHZ:
            self.recovered_since = None
            self.recovered_count = 0
            if self.limited:
                return "low"
            if type(busy) not in (float, int) or not .10 <= busy <= 1:
                self._restart_window()
                return "floor"
            if self.floor_since is None:
                self.floor_since = now
            self.floor_count += 1
            if self.floor_count >= 3 and now - self.floor_since >= 15:
                self.limited = True
                return "low"
            return "observing"
        self.floor_since = None
        self.floor_count = 0
        if self.limited:
            if khz < RECOVERY_KHZ:
                self._restart_window()
                return "recovering"
            if self.recovered_since is None:
                self.recovered_since = now
            self.recovered_count += 1
            if self.recovered_count < 3 or now - self.recovered_since < RECOVERY_S:
                return "recovering"
            self.limited = False
            self._restart_window()
            self.reference = None
        return None

    def observe(self, *, boot, now, online, busy, frequencies, jupiter=False):
        valid = valid_clocks(frequencies)
        context = (boot, online, len(frequencies) if valid else 0, jupiter)
        if not self.context or self.context[0] != boot or not jupiter:
            self.limited = False
        if (not boot or not valid or context != self.context
                or not 0 < now - self.last <= MAX_GAP_S):
            self.reference = self.low_since = None
            self._restart_window()
        self.context, self.last = context, now
        if not boot or not valid:
            return None
        if jupiter:
            if state := self._jupiter(now, busy, frequencies):
                self.low_since = None
                return state
        if online is None or busy is None:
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
