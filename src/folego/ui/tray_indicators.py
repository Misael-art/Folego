"""Optional numerical tray items. The main tray owns their lifetime and cadence."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from ..core.tray_metrics import AlarmGate, LABELS, LEVELS, measure, unavailable
from ..core import ai_tray
from .palettes import on_color
from .theme import TOKENS
from .title_signal import VERDICT


def metric_icon(reading):
    """Two high-contrast lines on an opaque background, even on a translucent panel."""
    fill = getattr(TOKENS, VERDICT[reading.level][1])
    ink = QColor(on_color(fill))
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(ink, 2))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(QRectF(1, 1, 62, 62), 10, 10)
        font = painter.font()
        font.setBold(True)
        caption = reading.caption + ("!" if reading.critical else "")
        for text, top, height, size in ((caption, 1, 23, 20), (reading.number, 21, 41, 38)):
            font.setPixelSize(size)
            painter.setFont(font)
            width = painter.fontMetrics().horizontalAdvance(text)
            if width > 59:
                font.setPixelSize(max(1, size * 59 // width))
                painter.setFont(font)
            painter.drawText(QRectF(1, top, 62, height), Qt.AlignmentFlag.AlignCenter, text)
    finally:
        painter.end()
    return QIcon(pixmap)


class TrayIndicators:
    def __init__(self, window, factory, activated, thresholds, alarm):
        self.window = window
        self.factory = factory
        self.activated = activated
        self.thresholds = thresholds
        self.alarm = alarm
        self.gate = AlarmGate()
        self.items = {}
        self.menus = {}
        self.last = {}
        self.armed = set()
        self.ai_keys = ()
        self.accounts = {}

    def configure(self, modes):
        selected = [key for key in (*LABELS, *ai_tray.KEYS) if modes.get(key) in ("show", "alarm")]
        self.ai_keys = tuple(k for k in selected if k in ai_tray.KEYS)
        armed = {key for key in selected if key in LABELS and modes[key] == "alarm"}
        if self.armed != armed:
            self.gate.interrupt(armed)
            self.armed = armed
        for key in self.items.keys() - set(selected):
            item = self.items.pop(key)
            item.hide()
            item.deleteLater()
            if menu := self.menus.pop(key, None):
                menu.deleteLater()
            self.last.pop(key, None)
            self.accounts.pop(key, None)
        for key in selected:
            if key in self.items:
                continue
            item = self.factory(self.window)
            ai = key in self.ai_keys
            if ai and hasattr(self.window, 'open_ai_limits'):
                item.activated.connect(lambda reason=None, k=key: self._open_ai(k, reason))
            else:
                item.activated.connect(self.activated)
            configure = getattr(self.window, "open_tray_indicators", None)
            if configure:
                menu = QMenu()
                if ai and hasattr(self.window, 'open_ai_limits'):
                    menu.addAction("Contas e cotas de IA", lambda checked=False, k=key: self._open_ai(k))
                menu.addAction("Abrir Fôlego", self.window.raise_to_user)
                menu.addAction("Configurar indicadores…", configure)
                item.setContextMenu(menu)
                self.menus[key] = menu
            self.items[key] = item
            self._render(key, ai_tray.unavailable(key) if ai else unavailable(key, "Aguardando leitura"))
            item.show()

    def _open_ai(self, key, reason=None):
        if key in self.items and reason in (None, QSystemTrayIcon.ActivationReason.Trigger,
                                             QSystemTrayIcon.ActivationReason.DoubleClick):
            self.window.open_ai_limits(ai_tray.provider(key), self.accounts.get(key))

    def present_ai(self, values):
        for key in self.ai_keys:
            reading, account = values[key]
            self.accounts[key] = account
            self._render(key, reading)

    def _render(self, key, reading):
        previous, theme = self.last.get(key, (None, None))
        if reading == previous and theme == TOKENS.key:
            return
        if (theme != TOKENS.key or previous is None or reading.number != previous.number
                or reading.caption != previous.caption or reading.level != previous.level):
            self.items[key].setIcon(metric_icon(reading))
        if reading != previous:
            self.items[key].setToolTip(f"{reading.tooltip}\n{LEVELS[reading.level]} · Fôlego")
        self.last[key] = reading, TOKENS.key

    def refresh_theme(self):
        for key in self.items:
            self._render(key, self.last[key][0])

    def present(self, snapshot, reason, *, observe=True):
        if not self.items:
            return
        readings = measure(snapshot, self.items.keys() & LABELS.keys(), self.thresholds, reason=reason)
        for key, reading in readings.items():
            self._render(key, reading)
        if observe and self.armed and self.alarm:
            due = self.gate.observe(snapshot, readings, self.armed)
            if due and self.alarm() is not False:
                self.gate.acknowledged(due)
