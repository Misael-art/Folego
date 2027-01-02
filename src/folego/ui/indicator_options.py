"""Lazy options and live previews for host and AI indicators."""
from PySide6.QtCore import Qt, Signal, QSignalBlocker
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QPushButton, QVBoxLayout)

from ..core.tray_metrics import LABELS, LEVELS, measure
from ..core import ai_tray
from . import desktop_preferences
from .theme import TOKENS, on_theme_change
from .tray_indicators import metric_icon


_HELP = {
    "acpi": "Temperatura do sistema em °C. Vermelho quando falta margem térmica.",
    "cpu": "GHz ou MHz. No Deck, usa a segunda maior frequência. Vermelho na queda sustentada.",
    "memory": "Porcentagem da RAM em uso. Vermelho quando a memória disponível fica crítica.",
    "battery": "Carga em %. Vermelho na descarga com até 10% ou tensão crítica.",
    "ai_codex": "CDX · Saldo da janela mais restrita da conta. Inclui o limite individual informado.",
    "ai_extra": "CX+ · Modelos e recursos adicionais. ! indica indisponibilidade e OK indica acesso sem percentual.",
    "ai_tickets": "TKT · Tickets de reset do Codex aplicáveis na conta indicada.",
    "ai_claude": "CLD · Saldo mínimo entre a sessão, a semana e os limites por modelo.",
    "ai_grok": "GRK · Percentual livre no período informado pelo cliente Grok.",
    "ai_web": "WEB · OK indica cliente aberto. O prazo usa apenas o seu lembrete de limite.",
    "ai_dot": "DOT · ON indica tela aberta ou sessão local recente no app ChatGPT. Sem sinal, aparece um traço.",
}


class IndicatorOptions(QGroupBox):
    changed = Signal(object)
    preview_requested = Signal()
    test_requested = Signal()

    def __init__(self, modes, visibility):
        super().__init__("Indicadores da bandeja")
        self.modes = dict(modes)
        self.visibility = visibility
        self.show_boxes, self.alarm_boxes, self.previews = {}, {}, {}
        self._last = {}
        self._restricted = False
        self._sound = False
        self._error = ""
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(14)
        grid.addWidget(QLabel("<b>Recursos do host</b>"), 0, 0, 1, 2)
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
        self._add_ai(layout)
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

    def _add_ai(self, layout):
        selector = QHBoxLayout()
        heading = QLabel("Limites de IA")
        heading.setStyleSheet("font-weight: 600")
        selector.addWidget(heading, 1)
        self.visibility_choice = QComboBox()
        self.visibility_choice.setAccessibleName("Exibição dos limites de IA na bandeja")
        self.visibility_choice.setPlaceholderText("Escolha a exibição")
        for mode, caption in desktop_preferences.AI_VISIBILITY_MODES:
            self.visibility_choice.addItem(caption, mode)
        heading.setBuddy(self.visibility_choice)
        self.visibility_choice.currentIndexChanged.connect(self._choose_visibility)
        selector.addWidget(self.visibility_choice)
        layout.addLayout(selector)
        self.visibility_note = QLabel()
        self.visibility_note.setWordWrap(True)
        layout.addWidget(self.visibility_note)
        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        grid.setHorizontalSpacing(10)
        grid.addWidget(QLabel("Seleção manual"), 0, 0, 1, 2)
        center = Qt.AlignmentFlag.AlignCenter
        for column, caption in enumerate(('Mostrar', 'Prazo', 'Alarme'), 2):
            grid.addWidget(QLabel(caption), 0, column, center)
        for row, (key, title) in enumerate(ai_tray.LABELS.items(), 1):
            icon = self.previews[key] = QLabel()
            icon.setFixedSize(32, 32)
            icon.setAccessibleName(title)
            grid.addWidget(icon, row, 0)
            label = QLabel(title)
            label.setWordWrap(True)
            label.setToolTip(_HELP[key])
            grid.addWidget(label, row, 1)
            for column, metric in ((2, key), (3, ai_tray.DEADLINES.get(key))):
                if metric is None:
                    continue
                box = self.show_boxes[metric] = QCheckBox()
                box.setAccessibleName(('Mostrar na bandeja · ' if column == 2 else 'Prazo de reposição · ') + title)
                box.setToolTip(_HELP[key] if column == 2 else 'Adicionar um relógio separado com o prazo da janela indicada.')
                box.clicked.connect(lambda checked, k=metric: self._save(k, 'show' if checked else 'off'))
                grid.addWidget(box, row, column, center)
            if key == 'ai_dot':
                continue
            sound = self.alarm_boxes[key] = QCheckBox()
            sound.setAccessibleName('Alarme sonoro · ' + title)
            sound.setToolTip('Avisar na mudança de saldo, disponibilidade de ticket ou vencimento do lembrete.')
            sound.clicked.connect(lambda checked, k=key: self._save(k, 'alarm' if checked else 'show'))
            grid.addWidget(sound, row, 4, center)
        layout.addLayout(grid)
        note = QLabel("Prazo mostra a contagem em outro ícone. Clique na bandeja para ver a conta e os horários. "
                      "Alarme avisa quando restam 20% ou menos, quando a cota acaba e quando o saldo volta.")
        note.setWordWrap(True)
        layout.addWidget(note)

    def permissions(self, *, sound, restricted):
        self._sound, self._restricted = sound, restricted
        self._sync()

    def _sync(self):
        with QSignalBlocker(self.visibility_choice):
            self.visibility_choice.setCurrentIndex(self.visibility_choice.findData(self.visibility))
        if self.visibility == 'active':
            note = ("Aparecem apenas clientes abertos neste computador e seus prazos disponíveis. "
                    "Alterar uma caixa de IA ativa a seleção manual.")
        elif self.visibility == 'manual':
            note = "Os itens marcados ficam visíveis mesmo com o cliente fechado. Um traço indica falta de confirmação."
        else:
            note = "A exibição de IA está suspensa. Escolha um modo para retomar."
        self.visibility_note.setText(note)
        for key, show in self.show_boxes.items():
            mode = self.modes.get(key, "off")
            show.setEnabled(mode is not None)
            show.setCheckState(Qt.CheckState.PartiallyChecked if mode is None else
                               Qt.CheckState.Checked if mode != "off" else Qt.CheckState.Unchecked)
            if key not in self.alarm_boxes:
                continue
            sound = self.alarm_boxes[key]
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
            message = "O teste usa o volume atual da saída."
        self.status.setText(message)

    def _choose_visibility(self, index):
        mode = self.visibility_choice.itemData(index)
        try:
            desktop_preferences.set_ai_visibility(mode)
        except (ValueError, RuntimeError) as exc:
            self.visibility = None
            self._error = str(exc)
        else:
            self.visibility = mode
            self._error = ""
        self._sync()
        self.changed.emit(dict(self.modes))

    def _save(self, key, mode):
        try:
            desktop_preferences.set_tray_mode(key, mode)
        except (ValueError, RuntimeError) as exc:
            self.modes[key] = None
            if key in ai_tray.KEYS:
                self.visibility = None
            self._error = str(exc)
        else:
            self.modes[key] = mode
            if key in ai_tray.KEYS:
                self.visibility = 'manual'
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
        self._preview(measure(snapshot, LABELS, thresholds, reason=reason))

    def preview_ai(self, values):
        self._preview({key: values[key][0] for key in ai_tray.LABELS})

    def _preview(self, readings):
        for key, reading in readings.items():
            if self._last.get(key) == (reading, TOKENS.key):
                continue
            image = self.previews[key]
            image.setPixmap(metric_icon(reading).pixmap(image.size(), image.devicePixelRatioF()))
            detail = f"{reading.tooltip}\n{LEVELS[reading.level]}"
            image.setAccessibleDescription(detail)
            image.setToolTip(detail)
            self._last[key] = reading, TOKENS.key
