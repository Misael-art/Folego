"""Small host thermal observation window, independent of diagnostic archives."""
import math
from collections import deque

from .. import paths
from ..actions.accessibility import read_object, save_object
from ..core.host_guard import JUPITER_HOLD_C
from ..core.snapshot import OK

WINDOW_S = 240
INTERVAL_S = 15
FRESH_S = 45
MAX_POINTS = 32


def _path():
    return paths.state_dir() / "thermal-window.json"


class ThermalWindow:
    def __init__(self, path=None):
        self.path = path or _path()
        self.points = deque(maxlen=MAX_POINTS)
        self.identity = None
        self.attempted = None
        self.error = ""
        self.load_failed = False

    def record(self, snapshot):
        temperature, sensor = snapshot.temperature_c, snapshot.temperature_sensor
        if (snapshot.source("temperature").status != OK or not sensor or temperature is None
                or not math.isfinite(temperature)):
            return
        identity = (snapshot.boot_id, sensor)
        if self.identity != identity:
            self.points.clear()
            self.identity = identity
            self.attempted = None
            # A new GUI process resumes a still-recent hot sample from this boot.
            try:
                self.points.extend(_points(read_object(self.path), snapshot))
                self.load_failed = False
            except (OSError, ValueError):
                self.error = "Janela térmica anterior ilegível; preservada"
                self.load_failed = True
        if self.load_failed:
            return
        if self.points and snapshot.mono <= self.points[-1][0]:
            return
        now = snapshot.mono
        hot = temperature >= min(JUPITER_HOLD_C if snapshot.jupiter else 90,
                                 (snapshot.thermal_passive_c or 100) - 10)
        if self.attempted is not None and now - self.attempted < INTERVAL_S:
            if not hot or self.error or now - self.attempted < 4 or temperature <= self.points[-1][1]:
                return
        self.attempted = now
        self.points.append((now, temperature))
        while self.points and now - self.points[0][0] > WINDOW_S:
            self.points.popleft()
        try:
            save_object(self.path, {"schema": 1, "boot_id": identity[0], "sensor": identity[1],
                                    "points": list(self.points)})
            self.error = ""
        except (OSError, ValueError) as exc:
            self.error = str(exc)


def _points(value, snapshot):
    if value is None or (value.get("boot_id"), value.get("sensor")) != (snapshot.boot_id, snapshot.temperature_sensor):
        return []
    points = value.get("points")
    if not isinstance(points, list) or len(points) > MAX_POINTS:
        raise ValueError("janela térmica excede orçamento")
    last = -1.0
    valid = []
    for point in points:
        if (not isinstance(point, list) or len(point) != 2
                or any(type(v) not in (float, int) or not math.isfinite(v) for v in point)):
            raise ValueError("ponto térmico ilegível")
        at, temperature = point
        if not last < at or at > snapshot.mono + 1:
            raise ValueError("relógio da janela térmica inconsistente")
        last = at
        if 0 <= snapshot.mono - at <= WINDOW_S:
            valid.append((at, temperature))
    return valid


def recent(snapshot):
    """Report coverage independently of the instantaneous reading."""
    try:
        points = _points(read_object(_path()), snapshot)
    except (OSError, ValueError) as exc:
        return {"quality": "unknown", "peak_c": None, "reason": str(exc), "age_s": None}
    age = round(snapshot.mono - points[-1][0], 1) if points else None
    return {"quality": "missing" if age is None else "stale" if age > FRESH_S else "ok",
            "peak_c": max((temp for _, temp in points), default=None), "age_s": age}
