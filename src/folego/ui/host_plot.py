"""Time-aligned, keyboard-readable host signals. No timers or data collection."""
from bisect import bisect_left
from datetime import datetime
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from ..core.deck_sensors import UNAVAILABLE
from ..core.diagnostic_graph import adjacent
from .theme import TOKENS, on_theme_change


def clock(at, fmt="%H:%M:%S"):
    return datetime.fromtimestamp(at).strftime(fmt)


def number(value, unit, digits=0):
    if value is None:
        return "—"
    gap = "" if unit == "%" else " "
    return f"{value:.{digits}f}{gap}{unit}".replace(".", ",")


def detail(p, mode="overview"):
    """Label magnitudes by source. Neither a battery nor an APU measures USB input."""
    source = "ACPI" if p.sensor == "acpitz" else p.sensor or "Sensor"
    online = {True: "Fonte conectada", False: "Sem fonte", None: "Fonte desconhecida"}[p.online]
    parts = [clock(p.at, "%d/%m %H:%M:%S"), online, f"CPU {number(p.mhz, 'MHz')} ({number(p.busy, '%')})"]
    if mode == "apu":
        if p.core_mhz:
            parts.append("Núcleos " + "/".join(map(str, p.core_mhz)) + " MHz")
            if not p.limits:
                parts.append("Sem sinal de restrição neste quadro")
        elif p.apu_state:
            parts.append({"deferred": "APU adiada", "timeout": "APU demorou",
                          "inactive": "GPU inativa", "unsupported": "Formato AMD desconhecido"}.get(
                              p.apu_state, "APU sem leitura válida"))
        parts.extend((f"Máx. {number(p.core_peak, '°C', 1)}", f"APU {number(p.watts, 'W', 2)}"))
    elif mode == "latency":
        parts.extend(("Sistema " + number(p.system_ms, "ms", 1), "KWin " + number(p.kwin_ms, "ms", 1),
                      "GPU/DRM " + number(p.drm_ms, "ms", 1), "Interface " + number(p.gui_ms, "ms", 1)))
    elif mode == "response":
        delivery = number(p.delivered, "%", 1)
        if p.delivery_s is not None:
            delivery += " em " + number(p.delivery_s, "s", 1)
        parts.append("CPPC " + delivery)
        parts.append("KWin " + number(p.kwin_ms, "ms", 1) + (
            f" há {number(p.kwin_age, 's', 1)}" if p.kwin_ms is not None and p.kwin_age else ""))
        parts.append("Atraso da interface " + number(p.gui_ms, "ms", 1))
    elif mode == "power":
        parts.append(p.pd_label or "USB-C sem registro")
        status = {"Charging": "carregando", "Discharging": "descarregando",
                  "Full": "cheia", "Not charging": "sem carregar"}.get(p.battery_status, "")
        pack = ["Bateria", number(p.battery, "%"), status]
        for value, unit in ((p.battery_volts, "V"), (p.battery_amps, "A"), (p.battery_watts, "W")):
            if value is not None:
                pack.append(number(value, unit, 2))
        parts.append(" ".join(filter(None, pack)))
    else:
        parts.append(f"{source} {number(p.temperature, '°C', 1)}")
        if p.rpm is not None:
            parts.append(f"Ventoinha {number(p.rpm, 'RPM')}")
        elif p.fan_status != "fault":
            reason = UNAVAILABLE.get(p.fan_status) if mode == "cooling" else None
            parts.append(f"RPM · {reason}" if reason else "RPM indisponível")
        if mode == "overview":
            parts.extend((f"GPU {number(p.gpu_mhz, 'MHz')}", f"APU {number(p.watts, 'W', 2)}"))
            if p.apu_age:
                parts.append(f"Leitura da APU há {number(p.apu_age, 's', 1)}")
        if p.battery is not None:
            parts.append(f"Bateria {p.battery:g}%")
    if mode in ("power", "cooling") and p.fan_status == "unbound":
        parts.append("Ver driver da Valve em Opções → Diagnóstico")
    guard = {"hold": "Proteção em espera", "recovering": "Recuperação em observação",
             "clear": "Espera liberada"}.get(p.guard)
    if guard:
        parts.append(guard)
    parts.extend(flag for flag in p.flags if mode != "power" or not flag.startswith("USB-C renegociada"))
    return "  ·  ".join(parts)


def _tracks(samples, mode):
    def ceiling(field, step, minimum):
        peak = max((getattr(p, field) or 0 for p in samples), default=0)
        return max(minimum, math.ceil(peak / step) * step)

    if mode == "latency":
        for label, field, color in (("Sistema", "system_ms", TOKENS.accent),
                                    ("KWin", "kwin_ms", TOKENS.ok), ("GPU/DRM", "drm_ms", TOKENS.muted)):
            yield label, field, "ms", 0, ceiling(field, 5, 5), color
        return
    yield "CPU", "mhz", "MHz", 0, ceiling("mhz", 500, 1000), TOKENS.accent
    if mode == "power":
        yield "USB-C (PD)", "pd_watts", "W", 0, ceiling("pd_watts", 5, 10), TOKENS.ok
        yield "Carga", "battery", "%", 0, 100, TOKENS.muted
        return
    if mode == "apu":
        yield "Núcleo máx.", "core_peak", "°C", 0, ceiling("core_peak", 10, 80), TOKENS.ok
        yield "APU", "watts", "W", 0, ceiling("watts", 5, 5), TOKENS.muted
        return
    if mode == "response":
        yield "Entrega", "delivered", "%", 0, ceiling("delivered", 25, 100), TOKENS.ok
        yield "KWin", "kwin_ms", "ms", 0, ceiling("kwin_ms", 10, 20), TOKENS.muted
        return
    temperatures = [p.temperature for p in samples if p.temperature is not None]
    floor = math.floor(min(temperatures, default=40) / 10)*10 - 10
    ceil = max(floor+30, math.ceil(max(temperatures, default=60)/10)*10+5)
    yield "Temperatura", "temperature", "°C", floor, ceil, TOKENS.ok
    if mode == "cooling":
        yield "Ventoinha", "rpm", "RPM", 0, ceiling("rpm", 500, 1000), TOKENS.muted
    else:
        yield "Uso da CPU", "busy", "%", 0, 100, TOKENS.muted


def _warning(field, sample):
    return ((field == "mhz" and sample.low) or (field == "temperature" and sample.hot)
            or (field in ("watts", "core_peak", "delivered") and bool(sample.limits))
            or (field == "rpm" and (sample.fan_flag or sample.zero_hot or sample.fan_status == "fault")))


class HostPlot(QWidget):
    """Every dot is an observation. Empty time and missing values stay blank."""

    inspected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(340, 252)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.mode = "overview"
        self.setAccessibleName("CPU, refrigeração, USB-C, bateria, APU e resposta do KDE")
        self.setToolTip("Clique para consultar uma leitura. Use ← e → para navegar e End para voltar à última.")
        self.samples = ()
        self.cursor = self.marker = None
        self.start, self.end = 0, 1
        on_theme_change(self, self.update)

    def set_mode(self, mode):
        self.mode = mode
        self._describe()

    def set_data(self, samples, start, end, marker=None):
        self.samples = samples
        self.start, self.end = start, max(start + 1, end)
        if marker != self.marker:
            self.cursor = None
        self.marker = marker
        if self.cursor is not None and self.cursor not in samples:
            self.cursor = None
        self._describe()

    def _focus_point(self):
        if self.cursor or not self.samples:
            return self.cursor
        if self.marker is None:
            return self.samples[-1]
        return min(self.samples, key=lambda p: abs(p.at - self.marker.at))

    def _describe(self):
        sample = self._focus_point()
        if sample is None:
            text = "Não há leituras comprovadas neste intervalo."
        else:
            text = detail(sample, self.mode)
            if self.marker and not self.cursor:
                text = "Leitura mais próxima  ·  " + text
        self.setAccessibleDescription(text)
        self.inspected.emit(text)
        self.update()

    @property
    def _left(self):
        return min(max(148, self.fontMetrics().horizontalAdvance("Temperatura") + 68), self.width() * .42)

    def _x(self, at):
        return self._left + (self.width() - 40 - self._left) * (at - self.start) / (self.end - self.start)

    def mousePressEvent(self, event):
        if self.samples and event.button() == Qt.MouseButton.LeftButton:
            self.cursor = min(self.samples, key=lambda p: abs(self._x(p.at) - event.position().x()))
            self._describe()
        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        key = event.key()
        if self.samples and key in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Home, Qt.Key.Key_End):
            i = bisect_left(self.samples, self._focus_point().at, key=lambda p: p.at)
            if key == Qt.Key.Key_End:
                self.cursor = None if not self.marker else self.samples[-1]
            elif key == Qt.Key.Key_Home:
                self.cursor = self.samples[0]
            else:
                i += 1 if key == Qt.Key.Key_Right else -1
                self.cursor = self.samples[max(0, min(i, len(self.samples)-1))]
            self._describe()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            self._draw(painter)
        finally:
            painter.end()

    def _draw(self, qp):
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        qp.fillRect(self.rect(), QColor(TOKENS.surface))
        qp.setPen(QPen(QColor(TOKENS.focus if self.hasFocus() else TOKENS.border), 2 if self.hasFocus() else 1))
        qp.drawRect(self.rect().adjusted(1, 1, -1, -1))
        qp.setPen(QColor(TOKENS.text))
        if not self.samples:
            qp.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Sem amostras neste intervalo")
            return
        sample = self._focus_point()
        left, right = self._left, self.width()-40
        scale = (right - left) / (self.end - self.start)
        xs = [left + (p.at - self.start) * scale for p in self.samples]
        line_height = self.fontMetrics().height()
        step = (self.height() - 2*line_height - 26) / 3
        base_font = qp.font()
        nums = qp.font()
        nums.setBold(True)
        nums.setPointSizeF(max(12, base_font.pointSizeF() + 3))
        for i, (name, field, unit, low, high, ink) in enumerate(_tracks(self.samples, self.mode)):
            top, bottom = 10 + step*i, step*(i+1)-7
            if field == "mhz":
                # The guard is an observation, never a statement about free
                # capacity. Leave discontinuities and unverified spans blank.
                shade = QColor(TOKENS.ok)
                shade.setAlpha(42)
                for index in range(1, len(self.samples)):
                    a, b = self.samples[index-1], self.samples[index]
                    if a.guard == b.guard == "clear" and a.sensor == b.sensor and adjacent(a, b):
                        qp.fillRect(QRectF(xs[index-1], top, xs[index]-xs[index-1], bottom-top), shade)
            qp.setPen(QColor(TOKENS.muted))
            qp.drawText(QPointF(12, top+line_height), name)
            qp.setFont(nums)
            qp.setPen(QColor(TOKENS.danger if _warning(field, sample) else TOKENS.text))
            value = getattr(sample, field)
            label = number(value, unit, 1 if unit in ("W", "ms") else 0)
            if qp.fontMetrics().horizontalAdvance(label) > left - 52:
                qp.setFont(base_font)
            qp.drawText(QPointF(12, top+line_height*2+3), label)
            qp.setFont(base_font)
            for y, value in ((top, high), (bottom, low)):
                qp.setPen(QColor(TOKENS.border))
                qp.drawLine(QPointF(left, y), QPointF(right, y))
                qp.setPen(QColor(TOKENS.muted))
                qp.drawText(QRectF(left-54, y-line_height/2, 47, line_height),
                            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(value))
            points, alerts = QPolygonF(), QPolygonF()
            for x, p in zip(xs, self.samples):
                value = getattr(p, field)
                if value is not None:
                    dots = alerts if _warning(field, p) else points
                    dots.append(QPointF(x, bottom - (bottom-top)*(value-low)/(high-low)))
                elif field == "rpm" and p.fan_status == "fault":
                    # An explicit EC fault is a tick, never a fictitious zero.
                    qp.setPen(QPen(QColor(TOKENS.danger), 2))
                    qp.drawLine(QPointF(x, top), QPointF(x, top+8))
            if not points and not alerts:
                qp.setPen(QColor(TOKENS.muted))
                message = {"rpm": "Sem leitura de RPM", "pd_watts": "Sem contrato USB-C confirmado"}.get(
                    field, "Sem leitura")
                qp.drawText(QRectF(left, top, right-left, bottom-top), Qt.AlignmentFlag.AlignCenter,
                            qp.fontMetrics().elidedText(message, Qt.TextElideMode.ElideRight, int(right-left)))
            for dots, color, width in ((points, ink, 4), (alerts, TOKENS.danger, 6)):
                if dots:
                    qp.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    qp.drawPoints(dots)

        band = 3 * step + 13
        for i, (label, color) in enumerate((("Fonte", TOKENS.accent), ("Bateria", TOKENS.warning))):
            y = band + i*line_height
            qp.fillRect(QRectF(12, y-4, 12, 8), QColor(color))
            qp.setPen(QColor(TOKENS.text))
            qp.drawText(QPointF(30, y+4), label)
        for i, p in enumerate(self.samples):
            if p.online is None:
                continue
            x, finish = xs[i], xs[i]+2
            if i+1 < len(self.samples):
                other = self.samples[i+1]
                if p.online == other.online and adjacent(p, other):
                    finish = xs[i+1]
            qp.fillRect(QRectF(x-1, band-4, max(finish-x+1, 2), 8),
                        QColor(TOKENS.accent if p.online else TOKENS.warning))
        if self.marker is not None or self.cursor is not None:
            at = self.cursor.at if self.cursor else self.marker.at
            x = self._x(at)
            qp.setPen(QPen(QColor(TOKENS.text), 1.5, Qt.PenStyle.DashLine))
            qp.drawLine(QPointF(x, 8), QPointF(x, band+5))
        qp.setPen(QColor(TOKENS.muted))
        divisions = max(1, int((right-left) // (self.fontMetrics().horizontalAdvance("00:00:00")+36)))
        for index in range(divisions+1):
            at = self.start + index*(self.end-self.start)/divisions
            qp.drawText(QRectF(self._x(at)-42, band+9, 84, line_height),
                        Qt.AlignmentFlag.AlignCenter, clock(at))
