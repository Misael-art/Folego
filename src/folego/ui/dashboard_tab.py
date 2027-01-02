"""M3 dashboard: the title-bar numbers, the reasons behind them, and a way out.

Layout follows the usual maintenance-dashboard pattern: a health gauge with the
verdict and one primary action at the top, one card per resource, the
recommendations, then recent activity. The gauge shows the smallest headroom
among the measured resources. The heading presents the verdict from the same
health report as the title.

Plain data in (Snapshot plus the counts the window already computed), jump
requests out. This widget measures nothing and mutates nothing on purpose: the
rules live in ``core.suggestions``, so the same verdicts are testable without a
display and reusable by the tray tooltip.
"""
import re
from dataclasses import replace

from PySide6.QtCore import QEasingCurve, QRectF, Qt, Slot, QVariantAnimation
from PySide6.QtGui import QColor, QGuiApplication, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import title_signal
from .desktop_preferences import TASKBAR_VIEW, TRAY_VIEW, WIDGET_VIEWS
from .title_signal import VERDICT, headroom_pct
from .theme import TOKENS
from ..core import health
from ..core.snapshot import ERROR, MISSING, PARTIAL
from ..core.suggestions import suggest

LEVEL_EMOJI = {"critico": "🔴", "alto": "🟠", "medio": "🟡"}
TARGET_LABEL = {"memoria": "desempenho", "ajustes": "ajustes",
                "orfaos": "órfãos", "disco": "disco", "tmpfs": "temporários"}
OPERATION_LABEL = {
    "performance.close": "Encerramento de aplicativo",
    "disk.quarantine": "Movimentação para quarentena",
    "disk.restore": "Restauração do disco",
    "disk.purge": "Exclusão definitiva",
    "tmpfs.release": "Liberação de temporários",
    "tmpfs.restore": "Restauração de temporários",
    "tmpfs.expire": "Expiração de temporários retidos",
}
HISTORY_STAMP = re.compile(r"\d{2}/\d{2} \d{2}:\d{2}:\d{2}|data inválida")


def usage_level(used_frac: float, *, warning: float, critical: float) -> str:
    return "crítico" if used_frac >= critical else "atenção" if used_frac >= warning else "ok"


class HealthGauge(QWidget):
    """Animate only the arc. The reading and its severity always change immediately."""

    def __init__(self, parent=None, *, compact: bool = False):
        super().__init__(parent)
        self._compact = compact
        self.setMinimumSize(*((72, 72) if compact else (136, 136)))
        self.value: int | None = None
        self._arc = 0.0
        self._transition = QVariantAnimation(self)
        self._transition.setDuration(240)
        self._transition.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._transition.valueChanged.connect(self._draw_value)
        self.verdict, self._color_role = VERDICT[health.UNKNOWN]
        self.setAccessibleName("Folga dos recursos")
        self._sync_accessible()

    def set_state(self, value: int | None, level: str) -> None:
        verdict, role = VERDICT.get(level, VERDICT[health.UNKNOWN])
        if (self.value, self.verdict) == (value, verdict):
            return
        self._transition.stop()
        if self.isVisible() and self.value is not None and value is not None and self.value != value:
            self._transition.setStartValue(self._arc)
            self._transition.setEndValue(float(value))
            self._transition.start()
        else:
            self._arc = float(value or 0)
        self.value = value
        self.verdict, self._color_role = verdict, role
        self._sync_accessible()
        self.update()

    def _draw_value(self, value):
        self._arc = value
        self.update()

    def hideEvent(self, event):
        self._transition.stop()
        self._arc = float(self.value or 0)
        super().hideEvent(event)

    @property
    def color(self):
        return getattr(TOKENS, self._color_role) if self._compact else TOKENS.accent

    def _sync_accessible(self):
        amount = "sem dados" if self.value is None else f"{self.value}% de folga"
        self.setAccessibleDescription(f"{self.verdict}, {amount}" if self._compact else amount)
        self.setToolTip("Menor folga entre memória, swap e temporários")

    def paintEvent(self, event):
        side = min(self.width(), self.height()) - (8 if self._compact else 16)
        ring = 7 if self._compact else 12
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QPen(QColor(TOKENS.surface_alt), ring)
        track.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track)
        painter.drawArc(rect, 225 * 16, -270 * 16)
        if self.value is not None:
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0, QColor(self.color))
            gradient.setColorAt(1, QColor(getattr(TOKENS, self._color_role)))
            arc = QPen(gradient, ring)
            arc.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc)
            sweep = int(-270 * 16 * self._arc / 100)
            painter.drawArc(rect, 225 * 16, sweep)
            painter.save()
            painter.translate(rect.center())
            painter.rotate(-225 - sweep / 16)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(TOKENS.surface))
            painter.drawEllipse(QRectF(side / 2 - ring / 4, -ring / 4, ring / 2, ring / 2))
            painter.restore()
        painter.setPen(QColor(TOKENS.text))
        font = painter.font()
        scale = 1.2 if self._compact else 2
        font.setPointSizeF(font.pointSizeF() * scale)
        font.setBold(True)
        painter.setFont(font)
        number = rect.adjusted(0, -side * 0.08, 0, -side * 0.08)
        painter.drawText(number, Qt.AlignmentFlag.AlignCenter, "—" if self.value is None else f"{self.value}%")
        font.setPointSizeF(font.pointSizeF() / scale)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(QColor(TOKENS.text))
        if self._compact:
            font.setPointSizeF(font.pointSizeF() * .8)
            painter.setFont(font)
        painter.drawText(rect.adjusted(0, side * .22, 0, side * .22), Qt.AlignmentFlag.AlignCenter,
                         "folga")
        painter.end()


class ResourceCard(QFrame):
    """One resource: big number, bar and a state word (colour is never the only signal)."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.title = QLabel(title)
        self.title.setObjectName("cardTitle")
        self.value = QLabel("—")
        self.value.setObjectName("cardValue")
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        self.detail = QLabel("aguardando amostra")
        self.detail.setObjectName("why")
        self.detail.setWordWrap(True)
        self.detail.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.setAccessibleName(title)
        layout = QVBoxLayout(self)
        layout.setSpacing(6)
        for widget in (self.title, self.value, self.bar):
            layout.addWidget(widget)
        layout.addWidget(self.detail, 1)

    def set_value(self, used_frac: float | None, level: str, detail: str) -> None:
        if used_frac is None:
            self.value.setText("—")
            self.bar.setValue(0)
            role = "unknown"
        else:
            self.value.setText(f"{used_frac * 100:.0f}%")
            self.bar.setValue(round(used_frac * 100))
            role = {"ok": "ok", "atenção": "warning", "crítico": "danger"}[level]
        self.detail.setText(detail)
        self.setAccessibleDescription(f"{self.value.text()} · {detail}")
        if self.property("level") != role:
            for widget in (self, self.bar):
                widget.setProperty("level", role)
                widget.style().unpolish(widget)
                widget.style().polish(widget)
                widget.update()


class SuggestionRow(QWidget):
    def __init__(self, suggestion, on_jump, parent=None):
        super().__init__(parent)
        self.suggestion = suggestion
        self.target = suggestion.target
        self._on_jump = on_jump
        self.text_label = QLabel()
        self.text_label.setWordWrap(True)
        self.why_label = QLabel()
        self.why_label.setWordWrap(True)
        self.why_label.setObjectName("why")
        self.jump_button = QPushButton()
        self.jump_button.clicked.connect(self._jump_requested)
        self.update_suggestion(suggestion)

        left = QVBoxLayout()
        left.setSpacing(2)
        left.addWidget(self.text_label)
        left.addWidget(self.why_label)
        layout = QHBoxLayout(self)
        layout.addLayout(left, 1)
        layout.addWidget(self.jump_button, 0)

    @Slot()
    def _jump_requested(self):
        self._on_jump(self.target)

    def update_suggestion(self, suggestion):
        """Atualiza no lugar: um poll igual não recria botões nem perde foco."""
        self.suggestion = suggestion
        self.target = suggestion.target
        self.text_label.setText(
            f"{LEVEL_EMOJI.get(suggestion.level, '·')} {suggestion.text}")
        self.why_label.setText(suggestion.why)
        self.jump_button.setText(
            f"Ir para {TARGET_LABEL.get(suggestion.target, 'aba')}")


class DashboardTab(QWidget):
    def __init__(self, *, on_jump=None, thresholds: title_signal.Thresholds | None = None,
                 on_widget=None, on_mini=None, on_taskbar=None, on_tray=None, parent=None):
        super().__init__(parent)
        self._jump = on_jump or (lambda target: None)
        self._on_widget = on_widget
        # the same thresholds the title uses: two signals, one verdict
        self._thresholds = thresholds or title_signal.Thresholds()
        self.rows: list[SuggestionRow] = []

        self.headline = QLabel("Aguardando primeira leitura…")
        self.headline.setObjectName("headline")
        self.headline.setWordWrap(True)
        self.summary_values = {}
        summary = QGridLayout()
        summary.setContentsMargins(0, 0, 0, 0)
        summary.setHorizontalSpacing(12)
        summary.setVerticalSpacing(4)
        for row, (key, caption) in enumerate((('available', 'Disponível'),
                                              ('used', 'Em uso'),
                                              ('application', 'Aplicativo'))):
            label = QLabel(caption)
            label.setObjectName('why')
            value = QLabel('—')
            value.setObjectName('summaryValue')
            value.setWordWrap(True)
            value.setAccessibleName(caption)
            self.summary_values[key] = value
            summary.addWidget(label, row, 0)
            summary.addWidget(value, row, 1)
        summary.setColumnStretch(1, 1)
        self.hero_alert = QLabel('')
        self.hero_alert.setObjectName('why')
        self.hero_alert.setTextFormat(Qt.TextFormat.PlainText)
        self.hero_alert.setWordWrap(True)
        self.hero_alert.hide()
        self.details = QLabel("")
        self.details.setWordWrap(True)
        self.resources = QLabel("saúde por recurso: aguardando a primeira amostra.")
        self.resources.setObjectName("quality")
        self.resources.setWordWrap(True)
        self.resources.setAccessibleName("Saúde e qualidade da coleta")
        self.last_operation = QLabel("última operação: ainda não consultada.")
        self.last_operation.setObjectName("quality")
        self.last_operation.setWordWrap(True)
        self.last_operation.setTextFormat(Qt.TextFormat.PlainText)
        self.last_operation.setAccessibleName("Última operação registrada")
        self.operation_title = QLabel("Última operação")
        self.operation_title.setObjectName("section")
        self.operation_meta = QLabel("Aguardando leitura do histórico.")
        self.operation_reason = QLabel()
        for label in (self.operation_title, self.operation_meta, self.operation_reason):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)
        self.automation_status = QLabel(
            "automação: estado ainda não lido; execução real desligada.")
        self.automation_status.setObjectName("quality")
        self.automation_status.setWordWrap(True)
        self.automation_status.setAccessibleName(
            "Modo da automação, preset e grants; somente leitura nesta versão")
        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.input_status = QLabel("Entrada: aguardando verificação de acessibilidade.")
        self.input_status.setTextFormat(Qt.TextFormat.PlainText)
        self.input_status.setWordWrap(True)
        self.input_status.setAccessibleName("Estado da entrada e acessibilidade")
        self.input_button = QPushButton("Ver entradas")
        self.input_button.setAccessibleName("Abrir monitor de entrada e reparo de acessibilidade")
        self.input_button.clicked.connect(lambda: self._jump("accessibility"))
        self.host_status = QLabel("Saúde do host: aguardando verificação.")
        self.host_status.setTextFormat(Qt.TextFormat.PlainText)
        self.host_status.setWordWrap(True)
        self.host_status.setAccessibleName("Saúde do host e integridade dos volumes")
        self.power_status = QLabel('Alimentação aguardando leitura.')
        self.power_status.setTextFormat(Qt.TextFormat.PlainText)
        self.power_status.setWordWrap(True)
        self.power_status.setAccessibleName('Alimentação e proteção de energia')
        self.host_button = QPushButton("Ver saúde")
        self.host_button.setAccessibleName("Abrir os detalhes de saúde do host na aba Disco")
        self.host_button.clicked.connect(lambda: self._jump("saude_host"))
        self.copy_button = QPushButton("Copiar diagnóstico")
        self.copy_button.setAccessibleName(
            "Copiar um diagnóstico legível, sem comandos nem credenciais")
        self.copy_button.clicked.connect(self.copy_diagnostic)

        self.list_box = QVBoxLayout()
        self.list_box.setSpacing(6)
        self._hidden_rows: list[SuggestionRow] = []
        holder = QWidget()
        holder.setLayout(self.list_box)

        # topo: medidor + veredito + uma ação principal
        self.gauge = HealthGauge()
        self.details.setObjectName("why")
        self.primary_button = QPushButton("Aguardando dados válidos")
        self.primary_button.setObjectName("primary")
        self.primary_button.setEnabled(False)
        self.primary_button.setAccessibleName("Ir para a recomendação mais urgente")
        self.primary_button.clicked.connect(self._primary_clicked)
        hero_text = QVBoxLayout()
        hero_text.setSpacing(6)
        hero_text.addStretch(1)
        hero_text.addWidget(self.headline)
        hero_text.addWidget(self.hero_alert)
        hero_text.addWidget(self.primary_button, 0, Qt.AlignmentFlag.AlignLeft)
        self.verdict_line = QLabel("")
        self.verdict_line.setObjectName("why")
        self.verdict_line.setWordWrap(True)
        hero_text.addWidget(self.verdict_line)
        hero_text.addLayout(summary)
        hero_text.addStretch(1)
        widget_labels = dict(WIDGET_VIEWS)
        self.widget_button = QPushButton(widget_labels["compact"])
        self.widget_button.setObjectName("pill")
        self.widget_button.setAccessibleName("Recolher para o widget compacto")
        self.widget_button.setToolTip("Acompanhar os recursos no widget compacto e recolher a Central")
        self.widget_button.setVisible(on_widget is not None)
        if on_widget is not None:
            self.widget_button.clicked.connect(on_widget)
        self.mini_button = QPushButton(widget_labels["mini"])
        self.mini_button.setObjectName("pill")
        self.mini_button.setAccessibleName("Recolher para o mini-widget horizontal")
        self.mini_button.setToolTip("Mostra a barra horizontal com os indicadores essenciais")
        self.mini_button.setVisible(on_mini is not None)
        if on_mini is not None:
            self.mini_button.clicked.connect(on_mini)
        self.taskbar_button = QPushButton(TASKBAR_VIEW[1])
        self.taskbar_button.setObjectName("pill")
        self.taskbar_button.setAccessibleName("Minimizar e acompanhar os recursos na barra de tarefas")
        self.taskbar_button.setToolTip(
            "Minimizar com indicador e leituras no título. Em painéis só com ícones, consulte a bandeja.")
        self.taskbar_button.setVisible(on_taskbar is not None)
        if on_taskbar is not None:
            self.taskbar_button.clicked.connect(on_taskbar)
        self.tray_button = QPushButton(TRAY_VIEW[1])
        self.tray_button.setObjectName("pill")
        self.tray_button.setAccessibleName("Recolher a Central para a bandeja do sistema")
        self.tray_button.setToolTip(
            "Ocultar a Central e o widget. Clique no ícone do Fôlego na bandeja para voltar.")
        self.tray_button.setVisible(on_tray is not None)
        if on_tray is not None:
            self.tray_button.clicked.connect(on_tray)
        widget_choices = QVBoxLayout()
        widget_choices.setSpacing(5)
        widget_choices.addWidget(self.widget_button)
        widget_choices.addWidget(self.mini_button)
        widget_choices.addWidget(self.taskbar_button)
        widget_choices.addWidget(self.tray_button)
        widget_choices.addStretch(1)
        self.hero = QFrame()
        self.hero.setObjectName("hero")
        hero_layout = QHBoxLayout(self.hero)
        hero_layout.addWidget(self.gauge, 0)
        hero_layout.addLayout(hero_text, 1)
        hero_layout.addLayout(widget_choices)

        # um cartão por recurso
        self.cards = {key: ResourceCard(title) for key, title in (
            ("memoria", "Memória"), ("cpu", "CPU"), ("swap", "Swap / zram"), ("tmpfs", "Temporários"))}
        grid = QGridLayout()
        grid.setSpacing(10)
        for index, card in enumerate(self.cards.values()):
            grid.addWidget(card, 0, index)
            grid.setColumnStretch(index, 1)

        recommendations = QLabel("Recomendações")
        recommendations.setObjectName("section")
        self.no_recommendations = QLabel("Aguardando a primeira leitura para avaliar os recursos.")
        self.no_recommendations.setObjectName("why")
        self.no_recommendations.setWordWrap(True)
        activity_title = QLabel("Atividade recente")
        activity_title.setObjectName("section")
        activity = QFrame()
        activity.setObjectName("card")
        activity_layout = QVBoxLayout(activity)
        for widget in (self.operation_title, self.operation_meta, self.operation_reason):
            activity_layout.addWidget(widget)
        self.operation_reason.hide()
        host_row = QHBoxLayout()
        host_row.addWidget(self.host_status, 1)
        host_row.addWidget(self.host_button)
        activity_layout.addLayout(host_row)
        activity_layout.addWidget(self.power_status)
        input_row = QHBoxLayout()
        input_row.addWidget(self.input_status, 1)
        input_row.addWidget(self.input_button)
        activity_layout.addLayout(input_row)
        self.technical_details = QWidget()
        detail_layout = QVBoxLayout(self.technical_details)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        for widget in (self.last_operation, self.automation_status, self.resources, self.details):
            detail_layout.addWidget(widget)
        self.technical_details.hide()
        self.details_button = QPushButton("Ver detalhes técnicos")
        self.details_button.setCheckable(True)
        self.details_button.toggled.connect(self._toggle_technical_details)
        activity_layout.addWidget(self.details_button, 0, Qt.AlignmentFlag.AlignLeft)
        activity_layout.addWidget(self.technical_details)
        footer = QHBoxLayout()
        footer.addWidget(self.status, 1)
        footer.addWidget(self.copy_button, 0)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(12)
        layout.addWidget(self.hero)
        layout.addLayout(grid)
        layout.addWidget(recommendations)
        layout.addWidget(self.no_recommendations)
        layout.addWidget(holder)
        layout.addWidget(activity_title)
        layout.addWidget(activity)
        layout.addStretch(1)
        layout.addLayout(footer)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAccessibleName("Central de recursos e estado da entrada")
        scroll.setWidget(content)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

    def show_snapshot(self, snapshot, *, orphan_count: int = 0,
                      thumbnails_kb: int | None = None,
                      extra_notes=(), pressure_status=(), signal=None,
                      last_operation: str = ""):
        signal = signal or title_signal.compute(snapshot, self._thresholds, pressure_status=pressure_status)
        if not signal.readable:
            self.invalidate_health(signal)
            if last_operation:
                self.show_operation(last_operation)
            return
        verdict, role = VERDICT.get(signal.level, VERDICT[health.UNKNOWN])
        self._set_hero_role(role)
        heading = 'Coleta indisponível' if signal.level == health.UNKNOWN else verdict
        self.headline.setText(f'FÔLEGO {signal.emoji} · {heading}')
        self.headline.setToolTip(signal.text)
        readings = title_signal.readings(snapshot)
        self._show_summary(snapshot, readings)
        reasons = signal.report.reasons if signal.report else ()
        thermal = next((reason for reason in reasons if reason.code in (
            'thermal_critical', 'thermal_high', 'thermal_near_limit')), None)
        notices = [reason.message for reason in reasons
                   if reason is thermal or reason.code in ('runtime_critical', 'tmpfs_inodes_exhausted')]
        notices.extend(signal.notices)
        if signal.level == health.UNKNOWN and not notices:
            notices.append(signal.text)
        self.hero_alert.setText('\n'.join(dict.fromkeys(notices)))
        self.hero_alert.setVisible(bool(notices))
        self.details.setText(self._details(snapshot, readings))
        headroom = headroom_pct(snapshot)
        self.gauge.set_state(headroom, signal.level)
        self.verdict_line.setText(
            "A menor folga entre memória, swap e temporários." if headroom is not None
            else "Aguardando dados de memória, swap e temporários.")
        self._show_cards(snapshot, readings)
        self.resources.setText(self._resources(snapshot, readings))
        if last_operation:
            self.show_operation(last_operation)
        suggestions = suggest(snapshot, orphan_count=orphan_count, thumbnails_kb=thumbnails_kb)
        if thermal is not None:
            suggestions = tuple(replace(item, text=thermal.message) if item.id == 'thermal' else item
                                for item in suggestions)
        self._sync_rows(suggestions)
        notes = [f"não foi possível ler: {e}" for e in snapshot.errors]
        for quality in snapshot.sources:
            if quality.status in (ERROR, PARTIAL):
                notes.append(f"{quality.name} {quality.status}: {quality.detail}")
            elif quality.status == MISSING and quality.name in ("meminfo", "processes", "swaps"):
                notes.append(f"{quality.name} missing: {quality.detail}")
        self._show_empty_state(signal, unavailable=bool(notes))
        if signal.report is not None:
            for reason in signal.report.reasons:
                if reason.code in ("snapshot_stale", "hysteresis") or \
                        reason.severity == "critico":
                    notes.append(reason.message)
        if not self.rows and not notes and signal.level == health.GREEN:
            notes.append("nada a sugerir para os recursos observados")
        notes.extend(extra_notes)
        self.status.setText(" · ".join(notes))

    def show_operation(self, text: str):
        self.last_operation.setText(f"última operação: {text}")
        fields = text.split(" · ", 2)
        if len(fields) != 3 or not HISTORY_STAMP.fullmatch(fields[0]):
            self.operation_title.setText("Última operação")
            self.operation_meta.setText(text)
            self.operation_reason.hide()
            return
        stamp, action, result = fields
        outcome, _, reason = result.partition(" — ")
        self.operation_title.setText(OPERATION_LABEL.get(action, action))
        self.operation_meta.setText(f"{outcome.capitalize()} · {stamp}")
        self.operation_reason.setText(reason)
        self.operation_reason.setVisible(bool(reason))

    def _toggle_technical_details(self, expanded: bool):
        self.technical_details.setVisible(expanded)
        self.details_button.setText("Ocultar detalhes técnicos" if expanded else "Ver detalhes técnicos")

    def _show_empty_state(self, signal, *, unavailable=False):
        if not self.rows:
            if signal.level == health.GREEN and not unavailable:
                message = "Nenhuma recomendação agora: os recursos observados estão dentro do orçamento."
                button = "Tudo dentro do orçamento"
            elif signal.level == health.UNKNOWN or unavailable:
                message = "Dados insuficientes ou antigos: aguarde uma leitura válida para avaliar os recursos."
                button = "Aguardando dados válidos"
            else:
                message = "Há alertas de saúde; consulte os detalhes dos recursos antes de escolher uma ação."
                button = "Revise os alertas dos recursos"
            self.no_recommendations.setText(message)
            self.primary_button.setText(button)

    def _set_hero_role(self, role):
        if self.hero.property("level") != role:
            self.hero.setProperty("level", role)
            self.hero.style().unpolish(self.hero)
            self.hero.style().polish(self.hero)
            self.hero.update()

    def invalidate_health(self, signal):
        self._set_hero_role("muted")
        heading = signal.unavailable_label or "Coleta indisponível"
        self.headline.setText(f'FÔLEGO ⚪ · {heading}')
        self.headline.setToolTip(signal.text)
        for value in self.summary_values.values():
            value.setText('—')
        self.hero_alert.setText(signal.text)
        self.hero_alert.show()
        self.details.clear()
        self.status.setText(signal.text)
        self.resources.setText("saúde não comprovada; aguardando nova amostra")
        self.gauge.set_state(None, health.UNKNOWN)
        self.verdict_line.setText("Saúde não comprovada; aguardando nova amostra.")
        for card in self.cards.values():
            card.set_value(None, "ok", "aguardando nova amostra")
        self._sync_rows(())
        self._show_empty_state(signal, unavailable=True)

    def _show_summary(self, snapshot, readings):
        values = self.summary_values
        rss = snapshot.measured_self_rss_kb
        values['application'].setText(f'{rss // title_signal.KB} MB' if rss is not None else '—')
        if readings.memory is None:
            values['available'].setText('—')
            values['used'].setText('—')
            return
        total, available = readings.memory.mem_total_kb, readings.memory.mem_available_kb
        gb = lambda value: title_signal.fmt1(value / title_signal.MB) + ' GB'
        values['available'].setText(gb(available))
        values['used'].setText(f'{gb(total - available)} de {gb(total)}')

    def _show_cards(self, snapshot, readings) -> None:
        cards, t = self.cards, self._thresholds
        if readings.memory is None:
            cards["memoria"].set_value(None, "ok", "sem meminfo")
        else:
            total, avail = readings.memory.mem_total_kb, readings.memory.mem_available_kb
            level = ("crítico" if avail / total < t.red_available_frac else
                     "atenção" if avail / total < t.yellow_available_frac else "ok")
            cards["memoria"].set_value(readings.memory_used, level,
                                       f"{level} · {title_signal.fmt1(avail / title_signal.MB)} GB livres "
                                       f"de {title_signal.fmt1(total / title_signal.MB)} GB")
        if readings.cpu is None:
            cards["cpu"].set_value(None, "ok", "delta ainda não disponível")
        else:
            level = usage_level(readings.cpu, warning=.75, critical=.95)
            cards["cpu"].set_value(readings.cpu, level, f"{level} · {snapshot.cpu_count} cpu(s)")
        if not snapshot.swap_known:
            quality = snapshot.source("swaps")
            cards["swap"].set_value(None, "unknown",
                                    f"inventário desconhecido: {quality.status} · {quality.detail}")
        elif snapshot.swap_total_kb:
            used = snapshot.swap_used_kb / snapshot.swap_total_kb
            level = usage_level(used, warning=.6, critical=.9)
            cards["swap"].set_value(used, level, f"{level} · {title_signal.fmt1(snapshot.swap_used_kb / title_signal.MB)} GB "
                                    f"de {title_signal.fmt1(snapshot.swap_total_kb / title_signal.MB)} GB")
        else:
            cards["swap"].set_value(None, "ok", "sem swap/zram")
        measured = [v for v in snapshot.tmpfs if v.quality == "ok" and v.total_bytes]
        if measured:
            worst = max(measured, key=lambda v: v.used_frac)
            level = usage_level(worst.used_frac, warning=t.tmpfs_yellow_frac, critical=t.tmpfs_red_frac)
            cards["tmpfs"].set_value(worst.used_frac, level, f"{level} · mais cheio: {worst.path}")
        else:
            cards["tmpfs"].set_value(None, "ok", "sem volume observado")

    @Slot()
    def _primary_clicked(self):
        if self.rows:
            self._jump(self.rows[0].target)

    def show_automation(self, *, mode: str, preset: str, paused: bool,
                        active_grants: int, error: str = "") -> None:
        """Read-only F6 state: a preset never looks like a grant.

        Execution is intentionally not offered here while the simulation gate is
        not validated; the line says that in words so a green mode is not mistaken
        for an active automation.
        """
        if error:
            self.automation_status.setText(
                f"automação: estado ilegível — fail-closed; execução desligada "
                f"({error})")
            return
        state = "pausada" if paused else "não pausada"
        grants = (f"{active_grants} grant(s) ativo(s)"
                 if active_grants else "nenhum grant ativo")
        self.automation_status.setText(
            f"automação: modo {mode} · preset {preset} · {state} · {grants} · "
            "somente leitura; execução real desligada nesta versão")

    def _resources(self, snapshot, readings) -> str:
        """One line per resource, in words; colour is never the only signal."""
        parts = []
        if readings.memory is None:
            parts.append("memória: sem dados")
        else:
            avail_frac = readings.memory.mem_available_kb / readings.memory.mem_total_kb
            if avail_frac < self._thresholds.red_available_frac:
                level = "crítico"
            elif avail_frac < self._thresholds.yellow_available_frac:
                level = "atenção"
            else:
                level = "ok"
            parts.append(f"memória: {level} ({avail_frac * 100:.0f}% livre)")
        if snapshot.swap_known and snapshot.swap_total_kb:
            used = snapshot.swap_used_kb / max(1, snapshot.swap_total_kb)
            parts.append(f"swap/zram: {used * 100:.0f}% usado")
        if snapshot.tmpfs:
            for volume in snapshot.tmpfs:
                if volume.quality != "ok":
                    parts.append(f"{volume.path}: capacidade desconhecida ({volume.error})")
                    continue
                if volume.is_runtime and (volume.used_frac >= .9 or
                        (volume.inodes_total > 0 and volume.inodes_avail == 0)):
                    parts.append("Runtime da sessão crítico — aplicativos podem não abrir")
            worst = max((v for v in snapshot.tmpfs if v.quality == "ok" and v.total_bytes),
                        key=lambda volume: volume.used_frac, default=None)
            if worst is not None:
                parts.append(f"tmpfs {worst.path}: {worst.used_frac * 100:.0f}% usado")
        else:
            parts.append("tmpfs: sem volume observado")
        if readings.cpu is None:
            parts.append("cpu: delta ainda não disponível")
        else:
            parts.append(f"cpu: {readings.cpu:.0%} em uso")
        if snapshot.procs:
            parts.append(f"processos: {len(snapshot.procs)} observados")
        qualities = snapshot.sources
        if qualities:
            counts = {}
            for quality in qualities:
                counts[quality.status] = counts.get(quality.status, 0) + 1
            summary = ", ".join(f"{name} {counts[name]}"
                                for name in ("ok", "partial", "missing", "error")
                                if name in counts)
            parts.append(f"coleta: {summary}")
        else:
            parts.append("coleta: fontes não declaradas")
        blockers = snapshot.action_blockers(required=())
        if blockers:
            parts.append("ação bloqueada: " + "; ".join(blockers))
        return "saúde por recurso · " + " · ".join(parts)

    def diagnostic_text(self) -> str:
        """Sanitized copy: verdicts and counts, never commands or credentials."""
        return "\n".join(text for text in (
            self.headline.text(),
            *(f'{label.accessibleName()}: {label.text()}' for label in self.summary_values.values()),
            self.hero_alert.text(), self.details.text(), self.resources.text(),
            self.last_operation.text(), self.automation_status.text(),
            self.host_status.text(), self.power_status.text(), self.input_status.text(),
            self.status.text()) if text)

    def show_power_status(self, report: dict):
        self.power_status.setText(report['message'])

    def show_host_report(self, report: dict):
        alerts = 0
        storage = report.get("storage", {})
        disk_alert = any(row["level"] in ("high", "critical") for row in storage.get("volumes", ()))
        if disk_alert:
            alerts += 1
        ntfs = report.get("ntfs", {})
        if ntfs.get("quality") in ("ok", "partial") and ntfs.get("count_10m", 0) > 0:
            alerts += 1
        if report.get("services", {}).get("items"):
            alerts += 1
        for disk in report.get("btrfs", []):
            delta = disk.get("recent_delta") or disk.get("delta")
            if delta and any(delta.values()):
                alerts += 1
                break
        unknown = (report.get("btrfs_quality") != "ok" or
                   report.get("baseline_quality") != "ok" or
                   ntfs.get("quality") not in ("ok", "partial") or
                   report.get("services", {}).get("quality") != "ok" or
                   (storage and storage.get("quality") != "ok"))
        if alerts:
            self.host_status.setText(f"Saúde do host: {alerts} "
                                     f"{'item para revisar' if alerts == 1 else 'itens para revisar'}."
                                     + (" Espaço em disco em atenção." if disk_alert else ""))
        elif unknown:
            self.host_status.setText("Saúde do host: leitura parcial ou desconhecida.")
        else:
            self.host_status.setText("Saúde do host: sem novos avisos nesta consulta; integridade não comprovada.")

    def show_host_error(self, message: str):
        self.host_status.setText(f"Saúde do host: verificação indisponível ({message[:120]}).")

    def copy_diagnostic(self):
        clipboard = QGuiApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(self.diagnostic_text())

    def _details(self, snapshot, readings) -> str:
        def confirmed(name):
            return not snapshot.sources or snapshot.source(name).status == 'ok'

        if readings.memory is None:
            parts = ["coleta sem meminfo"]
        else:
            total, avail = readings.memory.mem_total_kb, readings.memory.mem_available_kb
            parts = [f"usada {title_signal.fmt1((total - avail) / title_signal.MB)} GB / "
                     f"{title_signal.fmt1(total / title_signal.MB)} GB",
                     f"livre {title_signal.fmt1(avail / title_signal.MB)} GB"]
        rss = snapshot.measured_self_rss_kb
        if rss is not None:
            parts.append(f"app {rss // title_signal.KB} MB")
        if readings.battery is not None:
            from ..core.battery_alerts import remaining_text
            battery = readings.battery
            estimate = remaining_text(battery.remaining_s) if battery.status == 'Discharging' else ''
            parts.append(f"bateria {battery.percent}%" +
                         (f" · ~{estimate} restantes" if estimate else ''))
        if readings.cpu is not None:
            parts.append(f"cpu {readings.cpu:.0%} de {snapshot.cpu_count} cpu(s)")
        if snapshot.jupiter and snapshot.cpu_frequency_state == "low":
            parts.append("queda sustentada da frequência da CPU")
        if readings.temperature is not None:
            source = "ACPI" if snapshot.temperature_sensor == "acpitz" else snapshot.temperature_sensor
            parts.append(f"{source or 'sensor térmico'} {readings.temperature:g} °C")
            if snapshot.thermal_passive_c is not None:
                parts.append(f"limite passivo {snapshot.thermal_passive_c:g} °C")
        parts.append(f"cooler {snapshot.fan_rpm} RPM" if snapshot.fan_rpm is not None
                     else "cooler RPM indisponível")
        if snapshot.zram is not None and confirmed("zram"):
            parts.append("zram usado "
                         f"{title_signal.fmt1(snapshot.zram.mem_used_total_kb / title_signal.KB)} MB"
                         f" · comprimido "
                         f"{title_signal.fmt1(snapshot.zram.compr_data_kb / title_signal.KB)} MB")
        if not snapshot.swap_known:
            parts.append("zram/swap: inventário desconhecido")
        elif snapshot.swap_total_kb:
            pct = snapshot.swap_used_kb * 100 // snapshot.swap_total_kb
            parts.append(f"zram/swap {title_signal.fmt1(snapshot.swap_used_kb / title_signal.MB)} GB "
                         f"({pct}%)")
        pressure = snapshot.measured_memory_pressure
        if pressure:
            parts.append(f"psi/memória avg10 "
                         f"{pressure.some_avg10:.1f}".replace(".", ","))
            if pressure.full_avg10 is not None:
                parts.append(f"psi/full "
                             f"{pressure.full_avg10:.1f}".replace(".", ","))
        if snapshot.pressure_cpu and confirmed("pressure_cpu"):
            parts.append(f"psi/cpu avg60 {snapshot.pressure_cpu.some_avg60:.1f}".replace(".", ","))
        if snapshot.pressure_io and confirmed("pressure_io"):
            parts.append(f"psi/io avg60 {snapshot.pressure_io.some_avg60:.1f}".replace(".", ","))
        if snapshot.load and confirmed("loadavg"):
            parts.append(f"load 1m {snapshot.load.one:.2f}".replace(".", ","))
        if snapshot.processes_known and snapshot.apps:
            parts.append("top apps (RSS estimado) " + ", ".join(
                f"{a.group} {a.rss_kb // title_signal.KB} MB" for a in snapshot.apps[:5]))
        if snapshot.ts_iso:
            parts.append(f"amostra {snapshot.ts_iso}")
        return " · ".join(parts)

    def _sync_rows(self, suggestions):
        by_id = {row.suggestion.id: row for row in self.rows}
        rows = []
        for suggestion in suggestions:
            row = by_id.pop(suggestion.id, None)
            if row is None and self._hidden_rows:
                # Reaproveita uma linha oculta em vez de destruí-la: `deleteLater`
                # de um QWidget com sinal conectado a um lambda já derrubou o
                # ensaio F8 (double free no Shiboken). O pool nunca passa do
                # número de sugestões simultâneas.
                row = self._hidden_rows.pop()
                row.update_suggestion(suggestion)
            elif row is None:
                row = SuggestionRow(suggestion, self._jump)
            else:
                row.update_suggestion(suggestion)
            rows.append(row)
        for stale in by_id.values():
            # O layout devolve o espaço na hora; o widget fica oculto e vive
            # para o próximo poll, sem destruir C++/Python em pleno loop.
            self.list_box.removeWidget(stale)
            stale.hide()
            self._hidden_rows.append(stale)
        for index, row in enumerate(rows):
            item = self.list_box.itemAt(index)
            if item is None or item.widget() is not row:
                self.list_box.insertWidget(index, row)
            row.show()
        self.rows = rows
        self.no_recommendations.setVisible(not rows)
        if rows:
            top = rows[0].suggestion
            if top.id == "thermal":
                label = "Ver processos ativos"
            elif top.target == "memoria":
                label = "Dar fôlego: investigar memória"
            else:
                label = f"Abrir {TARGET_LABEL.get(top.target, 'aba')}"
            self.primary_button.setText(label)
            self.primary_button.setAccessibleName(label)
            self.primary_button.setToolTip(top.text)
            self.primary_button.setEnabled(True)
        else:
            self.primary_button.setAccessibleName("")
            self.primary_button.setToolTip("")
            self.primary_button.setEnabled(False)
