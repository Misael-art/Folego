"""Lazy options and live preview for the four optional system tray numbers."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QPushButton, QVBoxLayout)

from ..core.tray_metrics import LABELS, LEVELS, measure
from . import desktop_preferences
from .theme import TOKENS, on_theme_change
from .tray_indicators import metric_icon


_HELP = {
    "acpi": "Temperatura do sistema em °C. Vermelho quando falta margem térmica.",
    "cpu": "GHz ou MHz. No Deck, usa a segunda maior frequência. Vermelho na queda sustentada.",
    "memory": "Porcentagem da RAM em uso. Vermelho quando a memória disponível fica crítica.",
    "battery": "Carga em %. Vermelho na descarga com até 10% ou tensão crítica.",
}


class IndicatorOptions(QGroupBox):
    changed = Signal(object)
    preview_requested = Signal()
    test_requested = Signal()

    def __init__(self, modes):
        super().__init__("Indicadores da bandeja")
        self.modes = dict(modes)
        self.show_boxes, self.alarm_boxes, self.previews = {}, {}, {}
        self._last = {}
        self._restricted = False
        self._sound = False
        self._error = ""
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.addWidget(QLabel("Indicador"), 0, 0, 1, 2)
        center = Qt.AlignmentFlag.AlignCenter
        for col, title in enumerate(("Mostrar", "Alarme"), 2):
            grid.addWidget(QLabel(title), 0, col, center)
        for row, (key, name) in enumerate(LABELS.items(), 1):
            preview = self.previews[key] = QLabel()
            preview.setFixedSize(32, 32)
            preview.setAccessibleName(name)
            grid.addWidget(preview, row, 0)
            label = QLabel(name)
            label.setToolTip(_HELP[key])
            label.setWordWrap(True)
            grid.addWidget(label, row, 1)
            show = self.show_boxes[key] = QCheckBox()
            sound = self.alarm_boxes[key] = QCheckBox()
            show.setAccessibleName(f"Mostrar na bandeja · {name}")
            sound.setAccessibleName(f"Alarme sonoro · {name}")
            show.setToolTip(_HELP[key])
            sound.setToolTip("Tocar quando duas leituras seguidas estiverem em vermelho.")
            show.clicked.connect(lambda checked, k=key: self._save(k, "show" if checked else "off"))
            sound.clicked.connect(lambda checked, k=key: self._save(k, "alarm" if checked else "show"))
            grid.addWidget(show, row, 2, center)
            grid.addWidget(sound, row, 3, center)
        layout.addLayout(grid)
        description = QLabel("Cada escolha adiciona um ícone. O Plasma pode agrupá-los nos itens ocultos. "
                             "O alarme toca após duas leituras em vermelho, no volume atual.")
        description.setWordWrap(True)
        layout.addWidget(description)
        actions = QHBoxLayout()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        actions.addWidget(self.status, 1)
        self.test_button = QPushButton("Testar alarme")
        self.test_button.clicked.connect(self.test_requested)
        actions.addWidget(self.test_button)
        layout.addLayout(actions)
        on_theme_change(self, self._request_preview)
        self._sync()

    def permissions(self, *, sound, restricted):
        self._sound, self._restricted = sound, restricted
        self._sync()

    def _sync(self):
        for key, mode in self.modes.items():
            show = self.show_boxes[key]
            sound = self.alarm_boxes[key]
            show.setEnabled(mode is not None)
            show.setCheckState(Qt.CheckState.PartiallyChecked if mode is None else
                               Qt.CheckState.Checked if mode != "off" else Qt.CheckState.Unchecked)
            sound.setChecked(mode == "alarm")
            sound.setEnabled(mode in ("show", "alarm") and not self._restricted and self._sound)
        self.test_button.setEnabled(not self._restricted)
        if self._error:
            message = self._error
        elif None in self.modes.values():
            message = "Há uma preferência ilegível. O indicador afetado está suspenso."
        elif self._restricted:
            message = "O Modo Auditor mantém os alarmes em silêncio."
        elif not self._sound:
            message = "Para ativar alarmes, ligue os avisos sonoros abaixo."
        else:
            message = "Um aviso por episódio, com intervalo mínimo de um minuto."
        self.status.setText(message)

    def _save(self, key, mode):
        try:
            desktop_preferences.set_tray_mode(key, mode)
        except (ValueError, RuntimeError) as exc:
            self.modes[key] = None
            self._error = str(exc)
        else:
            self.modes[key] = mode
            self._error = ""
        self._sync()
        self.changed.emit(dict(self.modes))

    def showEvent(self, event):
        super().showEvent(event)
        self._request_preview()

    def _request_preview(self):
        if self.isVisible():
            self.preview_requested.emit()

    def preview(self, snapshot, thresholds, reason):
        for key, reading in measure(snapshot, LABELS, thresholds, reason=reason).items():
            if self._last.get(key) == (reading, TOKENS.key):
                continue
            image = self.previews[key]
            image.setPixmap(metric_icon(reading).pixmap(image.size(), image.devicePixelRatioF()))
            detail = f"{reading.tooltip}\n{LEVELS[reading.level]}"
            image.setAccessibleDescription(detail)
            image.setToolTip(detail)
            self._last[key] = reading, TOKENS.key
