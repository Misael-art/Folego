"""On-demand, read-only diagnostic graphs fed by the Central's own snapshots."""
from collections import deque
from datetime import datetime
from uuid import UUID

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QSizePolicy, QVBoxLayout)

from ..adapters.diagnostic_graph import History, live_point, read_graph
from ..core.diagnostic_graph import Marker, correlations, floor_report, floor_text, markers
from .host_plot import HostPlot, clock
from .workers import Poller


def _boot(value):
    try:
        return str(UUID(value)) if isinstance(value, str) else None
    except ValueError:
        return None


def _combo(name):
    combo = QComboBox()
    combo.setAccessibleName(name)
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(8)
    return combo


def _line(name):
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setAccessibleName(name)
    label.setWordWrap(True)
    # Minimum would reserve every line of the unconstrained size hint, even
    # when the selected event already fits in two lines on the Deck.
    policy = label.sizePolicy()
    policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
    policy.setVerticalPolicy(QSizePolicy.Policy.Preferred)
    policy.setHeightForWidth(True)
    label.setSizePolicy(policy)
    return label


class DiagnosticDialog(QDialog):
    """Only explicit open, boot change or reload reads history. No sensor polling."""

    def __init__(self, parent=None, *, reader=read_graph):
        super().__init__(parent)
        self.setWindowTitle("Fôlego · Gráficos do diagnóstico")
        area = self.screen().availableGeometry()
        self.resize(min(900, area.width()-48), min(575, area.height()-48))
        self._reader = reader
        self._worker = None
        self._query = None
        self._generation = 0
        self._recent = deque(maxlen=1440)
        self._held = False
        self._marker = None
        self._active = None
        self._issue = ""
        self._history = None
        self._loading = False
        self._choices = ()
        self.boots = _combo("Escolher inicialização")
        self.period = _combo("Intervalo visível")
        for text, seconds in (("15 minutos", 900), ("1 hora", 3600), ("2 horas", 7200),
                              ("Tudo disponível", 0)):
            self.period.addItem(text, seconds)
        self.view = _combo("Escolher sinais do gráfico")
        self.view.addItem("Visão geral", "overview")
        self.view.addItem("Refrigeração", "cooling")
        self.view.addItem("USB-C e bateria", "power")
        self.view.addItem("APU e núcleos", "apu")
        self.view.addItem("Resposta do KDE", "response")
        self.view.addItem("Sistema, KWin e GPU", "latency")
        self.view.setMinimumContentsLength(14)
        self.events = _combo("Registros críticos e marcadores")
        self.events.setToolTip("Escolha um registro para ver cinco minutos antes e depois, na mesma inicialização.")
        self.reload = QPushButton("Atualizar")
        self.back = QPushButton("Fixar gráfico")
        self.back.setToolTip("Fixar a visualização não interrompe a coleta do Fôlego.")
        close = QPushButton("Fechar")
        for button in (self.reload, self.back, close):
            button.setAutoDefault(False)
        self.state = _line("Estado e cobertura dos gráficos")
        self.plot = HostPlot()
        self.details = _line("Valores da leitura em foco")
        self.hint = _line("Como interpretar o gráfico")
        self.hint.setObjectName("quality")
        self._view()
        layout = QVBoxLayout(self)
        first, second = QHBoxLayout(), QHBoxLayout()
        first.addWidget(self.boots, 2)
        first.addWidget(self.period, 1)
        first.addWidget(self.reload)
        first.addWidget(self.back)
        second.addWidget(self.view)
        second.addWidget(self.events, 1)
        second.addWidget(close)
        layout.addLayout(first)
        layout.addLayout(second)
        layout.addWidget(self.state)
        layout.addWidget(self.plot, 1)
        layout.addWidget(self.details)
        layout.addWidget(self.hint)
        self.plot.inspected.connect(self.details.setText)
        self.boots.currentIndexChanged.connect(self._switch)
        self.period.currentIndexChanged.connect(self._period)
        self.events.currentIndexChanged.connect(self._select)
        self.view.currentIndexChanged.connect(self._view)
        self.reload.clicked.connect(self._load)
        self.back.clicked.connect(self._toggle)
        close.clicked.connect(self.reject)

    def _view(self):
        # A view switch must also respect a frozen plot and the keyboard cursor.
        mode = self.view.currentData()
        self.plot.set_mode(mode)
        self.hint.setText({
            "overview": ("Em 8 CPUs lógicas, usamos a segunda maior frequência. Pontos grandes indicam "
                         "CPU baixa ou calor. Fundo destacado indica espera liberada. Clique ou use ← →."),
            "cooling": ("Traços no topo indicam falha da ventoinha. 0 RPM é normal em repouso e pede atenção sob calor. "
                        "A proximidade dos eventos no tempo não comprova a causa. Clique ou use ← →."),
            "apu": ("Temperatura do núcleo mais quente e potência média da APU. Os avisos da AMD "
                    "valem para a leitura. A série não mede a potência do carregador."),
            "response": ("Entrega CPPC em relação ao desempenho nominal. KWin mede a resposta pelo D-Bus. "
                         "Os pontos podem ser esparsos. Clique ou use ← →."),
            "latency": ("Tempos de leitura do sistema (/proc), do compositor (D-Bus) e dos sensores "
                        "gráficos (DRM). Uma demora isolada não comprova travamento."),
            "power": ("USB-C mostra a potência negociada. O consumo pode variar. A carga e os valores "
                      "da bateria vêm de outro sensor. Clique ou use ← → para consultar."),
        }[mode])

    def display(self, snapshot, boots, *, event=None, issue=""):
        active = _boot(snapshot.boot_id) if snapshot else None
        chosen = active
        marker = None
        if event is not None:
            chosen = _boot(event.get("boot_id"))
            try:
                stamp = datetime.fromisoformat(event["at"])
                if not chosen or stamp.tzinfo is None:
                    raise ValueError
                marker = Marker(stamp.astimezone().timestamp(), "Registro da auditoria")
            except (KeyError, ValueError, TypeError, OSError, OverflowError):
                return False
        self._active = active
        self._recent.clear()
        self._issue = issue
        self._held = False
        self._marker = marker
        with QSignalBlocker(self.boots), QSignalBlocker(self.period):
            self.boots.clear()
            self.boots.addItem("Inicialização atual", self._active)
            for item in reversed(boots):
                boot = _boot(item.get("boot_id"))
                if boot and self.boots.findData(boot) < 0:
                    label = "Incidente" if (item.get("incident") or {}).get("state") == "saved" else "Anterior"
                    self.boots.addItem(f"{label} · {boot[:8]}", boot)
            if chosen and self.boots.findData(chosen) < 0:
                self.boots.addItem("Registro · " + chosen[:8], chosen)
            self.boots.setCurrentIndex(self.boots.findData(chosen) if chosen else 0)
            self.period.setCurrentIndex(0 if self.boots.currentIndex() == 0 else 3)
        self.plot.cursor = None
        if snapshot and self._active and not issue:
            if sample := live_point(snapshot):
                self._recent.append(sample)
        self.show()
        self._load()
        return True

    def _switch(self):
        self._marker = None
        self._held = False
        self.plot.cursor = None
        with QSignalBlocker(self.period):
            self.period.setCurrentIndex(3 if self.boots.currentIndex() else 0)
        self._load()

    def _load(self):
        self._generation += 1
        self._loading = True
        self._history = None
        self._held = False
        self._query = (self._generation, self.boots.currentData(), self._active,
                       self._marker.at if self._marker else None)
        self._render()
        if self._worker is None:
            self._worker = Poller(self._read, offload=True, parent=self)
            self._worker.snapshot_ready.connect(self._loaded)
        # A one-shot request, without starting the periodic timer.
        self._worker.request()

    def _read(self):
        token, boot, active, anchor = self._query
        try:
            result = self._reader(boot, active=active, anchor=anchor)
        except Exception:
            # An unreadable request must carry its own generation back to Qt.
            result = History(boot, (), (), ("Histórico indisponível",))
        return token, result

    def _loaded(self, response):
        token, result = response
        if self.isVisible() and token != self._generation:
            self._worker.request()
            return
        self._worker.stop()
        self._worker.deleteLater()
        self._worker = None
        if not self.isVisible():
            return
        self._loading = False
        self._history = result
        if self.boots.currentIndex() == 0 and self._active is None:
            self._active = result.boot
            self.boots.setItemData(0, self._active)
        self._render()

    def observe(self, snapshot):
        if not self.isVisible():
            return
        active = _boot(snapshot.boot_id)
        if not active or not (sample := live_point(snapshot)):
            self.unavailable("Leitura sem identificação")
            return
        changed = self._active != active
        if changed:
            self._active = active
            self._recent.clear()
            self.boots.setItemData(0, active)
        self._issue = ""
        if not self._recent or sample.mono_ns > self._recent[-1].mono_ns:
            self._recent.append(sample)
        if self.boots.currentIndex() == 0:
            if changed:
                self._switch()
            elif not self._held and not self._marker:
                self._render()

    def unavailable(self, reason):
        if self.isVisible() and self._issue != reason:
            self._issue = reason
            if self.boots.currentIndex() == 0 and not self._held and not self._marker:
                self._render()

    def _period(self):
        self._marker = None
        self.plot.cursor = None
        if self._query[-1] is not None:
            self._load()
        else:
            self._held = False
            self._render()

    def _select(self, index):
        self._marker = self.events.itemData(index)
        if self._marker is None:
            self._period()
        else:
            self._held = False
            self._render()

    def _toggle(self):
        if self.boots.currentIndex() != 0:
            self.boots.setCurrentIndex(0)
        elif self._held or self._marker:
            self._period()
        else:
            self._held = True
            self._render()

    def _render(self):
        history = self._history
        current = self.boots.currentIndex() == 0
        live = current and not self._held and not self._marker
        rows = {p.mono_ns: p for p in history.points} if history else {}
        if current and self._query[-1] is None:
            for p in self._recent:
                rows.setdefault(p.mono_ns, p)
        points = sorted(rows.values(), key=lambda p: (p.at, p.mono_ns))
        entries = set(markers(points))
        entries.update(correlations(points))
        if history:
            entries.update(history.incidents)
        if self._marker:
            entries.add(self._marker)
        choices = tuple(sorted(entries, reverse=True))
        if choices != self._choices or self.events.count() == 0:
            self._choices = choices
            with QSignalBlocker(self.events):
                self.events.clear()
                self.events.addItem(f"Registros críticos e marcadores  ·  {len(choices)}", None)
                for m in choices:
                    self.events.addItem(f"{clock(m.at, '%d/%m %H:%M:%S')}  ·  {m.label}", m)
        with QSignalBlocker(self.events):
            self.events.setCurrentIndex(choices.index(self._marker)+1 if self._marker else 0)
        self.events.setToolTip(self.events.currentText() if self._marker else
                               "Escolha um registro para ver cinco minutos antes e depois.")
        self.events.setEnabled(bool(choices) and not self._loading)
        self.back.setText("Fixar gráfico" if live else "Voltar ao vivo")
        self.back.setEnabled(not self._loading and (not live or bool(points)))
        self.reload.setEnabled(not self._loading)
        self.period.setVisible(self._marker is None)
        if self._marker:
            start, end = self._marker.at - 300, self._marker.at + 300
            state = "Registro · 5 min antes e depois"
        else:
            end = points[-1].at if points else 0
            start = points[0].at if points else end - 60
            if duration := self.period.currentData():
                start = max(start, end - duration)
            state = ("Histórico" if not current else "Gráfico fixado" if self._held else
                     self._issue or ("Ao vivo" if self._recent else "Aguardando leitura ao vivo"))
        visible = [p for p in points if start <= p.at <= end]
        stamp = f"Até {clock(visible[-1].at, '%d/%m %H:%M:%S')}" if visible else ""
        notes = ("Lendo histórico…",) if self._loading else history.notes if history else ()
        count = "1 leitura" if len(visible) == 1 else f"{len(visible)} leituras"
        summary = floor_text(floor_report(visible))
        self.state.setText("  ·  ".join(filter(None, (state, stamp, count, summary, *notes))))
        self.plot.set_data(visible, start, end, self._marker)

    def stop(self):
        self.hide()
        if self._worker:
            self._worker.stop()
