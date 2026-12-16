"""Local, on-demand cache breakdown for the existing Codex account cards."""
import datetime as dt
from html import escape

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from ..core.agent_usage import Interval, MAX_THREADS, RATE_DATE, Reader
from .theme import TOKENS as T, themed_style
from .workers import Poller


def number(n):
    return '—' if n is None else f'{n:,}'.replace(',', '.')


def credits(estimate):
    if estimate is None:
        return '—'

    def show(n):
        return '<0,001' if 0 < n < .001 else f'{n:,.3f}'.translate(str.maketrans(',.', '.,'))

    lo, hi = estimate
    return show(lo) if lo == hi else f'{show(lo)} – {show(hi)}'


def stamp(seconds):
    try:
        return dt.datetime.fromtimestamp(seconds).strftime('%d/%m %H:%M:%S') if seconds else '—'
    except (ValueError, OverflowError, OSError):
        return '—'


class Source:
    def __init__(self, layout, provider):
        self.provider = provider
        self.interval = Interval()
        self.data = None
        bar = QHBoxLayout()
        title = 'Codex Web' if provider == 'web' else 'Codex instalado'
        label = QLabel(title)
        themed_style(label, lambda: f'font-weight:700;font-size:11pt;padding-left:7px;'
                     f'border-left:4px solid {T.warning if provider == "web" else T.accent};')
        bar.addWidget(label)
        self.account = QComboBox()
        self.account.setAccessibleName('Conta · ' + title)
        self.account.setMaximumWidth(195)
        bar.addWidget(self.account)
        self.status = QLabel('Lendo dados locais…')
        self.status.setWordWrap(True)
        bar.addWidget(self.status, 1)
        layout.addLayout(bar)
        table = self.table = QTableWidget(0, 9)
        table.setAccessibleName(title + ' · consumo por conversa')
        table.setHorizontalHeaderLabels(['Agente / conversa', 'Modelo', 'Entrada', 'Nova', 'Cache', 'Saída',
                                         'Créditos est.', 'Parcela', 'Último registro'])
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(max(32, table.fontMetrics().height() + 12))
        header = table.horizontalHeader()
        header.setMinimumSectionSize(82)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for col, sample in enumerate(('gpt-6.3-astra', '999.999.999', '99.999.999', '999.999.999',
                                      '9.999.999', '999,999 – 999,999', '100,0%', '00/00 00:00:00'), 1):
            table.setColumnWidth(col, table.fontMetrics().horizontalAdvance(sample) + 22)
        layout.addWidget(table, 1)

    def load_accounts(self, items, selected=None):
        if self.account.count():
            return False
        accounts = [i for i in items if i['provider'] == self.provider and i.get('account_id')]
        if not accounts:
            return False
        self.account.blockSignals(True)
        for item in accounts:
            self.account.addItem(item['label'], item['account_id'])
        default = next((i['account_id'] for i in accounts if i.get('default')), '')
        self.account.setCurrentIndex(max(0, self.account.findData(selected or default)))
        self.account.blockSignals(False)
        return True

    def render(self, mode, hidden):
        table = self.table
        old = table.item(table.currentRow(), 0)
        selected = old.data(Qt.UserRole) if old else None
        scroll = table.verticalScrollBar().value()
        table.setRowCount(0)
        table.setColumnHidden(7, True)
        if self.data is None:
            self.status.setText('Leitura indisponível. Confira a conta ou atualize.')
            return
        agents, limited = self.data
        rows, missing, unrouted = [], 0, 0
        for agent in agents:
            # A Web profile can also contain older conversations using native models.
            if not agent.model or agent.model.startswith('chatgpt-web/') != (self.provider == 'web'):
                unrouted += 1
                continue
            tokens = agent.last if mode == 'last' else agent.total if mode == 'total' else self.interval.delta(agent)
            if not tokens:
                missing += 1
                continue
            if mode == 'live' and tokens.incoming + tokens.output == 0:
                continue
            cost = tokens.estimate(agent.model)
            rows.append((agent, tokens, cost))
        if mode == 'last':
            rows.sort(key=lambda r: r[0].observed or 0, reverse=True)
        else:
            rows.sort(key=lambda r: r[2][1] if r[2] else -1, reverse=True)
        # Share of comparable estimates in this table, never a share of the subscription.
        subtotal = 0
        if mode == 'live' and rows and all(cost and cost[0] == cost[1] for _, _, cost in rows):
            subtotal = sum(cost[0] for _, _, cost in rows)
        table.setColumnHidden(7, not subtotal)
        table.setRowCount(len(rows))
        for i, (agent, tokens, cost) in enumerate(rows):
            name = 'Conversa ' + agent.key[:6] if hidden else agent.name
            model = agent.model.removeprefix('chatgpt-web/') or '—'
            share = f'{cost[0] / subtotal:.1%}'.replace('.', ',') if subtotal else ''
            values = (name, model, number(tokens.incoming), number(tokens.fresh), number(tokens.cached),
                      number(tokens.output), credits(cost), share, stamp(agent.observed))
            message = ' · '.join([name, agent.model, values[8], agent.key[:6]])
            if not cost:
                message += ' · modelo sem tarifa confirmada'
            if tokens.cached is None:
                message += ' · cache não discriminado'
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setData(Qt.UserRole, agent.key)
                if 2 <= col <= 7:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if col == 6:
                    font = item.font()
                    font.setBold(True)
                    item.setFont(font)
                item.setToolTip('<qt>' + escape(message) + '</qt>')
                table.setItem(i, col, item)
            if agent.key == selected:
                table.selectRow(i)
        table.verticalScrollBar().setValue(scroll)
        details = []
        if mode == 'live':
            details.append('Desde ' + stamp(self.interval.start)[-8:])
            if rows:
                priced = [cost for _, _, cost in rows if cost is not None]
                if priced:
                    total = sum(c[0] for c in priced), sum(c[1] for c in priced)
                    details.append(credits(total) + ' cr. estimados')
                if len(priced) < len(rows):
                    details.append(f'{len(rows) - len(priced)} sem tarifa')
            else:
                details.append('Sem novos tokens observados')
        else:
            details.append(f'{len(rows)} conversas' if rows else 'Sem registros completos')
        if missing:
            details.append(f'{missing} sem dados comparáveis')
        if unrouted:
            details.append(f'{unrouted} sem rota confirmada')
        if limited:
            details.append(f'parcial · {MAX_THREADS} mais recentes')
        self.status.setText(' · '.join(details))


class AgentUsageDialog(QDialog):
    def __init__(self, items, provider, selected, parent=None, *, reader=None):
        super().__init__(parent)
        self.setWindowTitle('Fôlego · Consumo por agente')
        self.setObjectName('agentUsage')
        self.setAttribute(Qt.WA_DeleteOnClose)
        themed_style(self, lambda: f'QDialog#agentUsage{{background:{T.background};color:{T.text};}}'
                     f'QTableWidget{{background:{T.surface};alternate-background-color:{T.surface_alt};'
                     f'color:{T.text};border:1px solid {T.border};border-radius:6px;}}'
                     f'QHeaderView::section{{padding:5px;background:{T.surface_alt};color:{T.text};border:none;}}')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(9)
        bar = QHBoxLayout()
        title = QLabel('Consumo por agente')
        title.setStyleSheet('font-size:13pt;font-weight:700;')
        bar.addWidget(title)
        bar.addStretch()
        self.mode = QComboBox()
        self.mode.setAccessibleName('Período de consumo')
        for text, key in [('Última chamada', 'last'), ('Ao vivo', 'live'), ('Total da conversa', 'total')]:
            self.mode.addItem(text, key)
        self.mode.currentIndexChanged.connect(self.render)
        bar.addWidget(self.mode)
        self.restart = QPushButton('Reiniciar medição')
        self.restart.clicked.connect(lambda: self.reset())
        bar.addWidget(self.restart)
        layout.addLayout(bar)
        self.info = QLabel('Consultando os contadores locais…')
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.sources = {}
        for key in ('codex', 'web'):
            source = Source(layout, key)
            source.load_accounts(items, selected if provider == key else None)
            self.sources[key] = source
            source.account.currentIndexChanged.connect(lambda _, p=key: self.reset((p,)))
        note = QLabel('Entrada = nova + cache. No Web, os tokens são estimados. Sem cache informado, '
                      'a faixa vai de toda a entrada reutilizada a toda a entrada nova. '
                      'Créditos equivalentes pela tarifa Plus/Pro padrão de ' + RATE_DATE +
                      '. O desconto real da cota pode variar com velocidade, plano e ferramentas.')
        note.setWordWrap(True)
        themed_style(note, lambda: f'color:{T.muted};')
        layout.addWidget(note)
        actions = QHBoxLayout()
        self.hide_names = QCheckBox('Ocultar nomes')
        self.hide_names.toggled.connect(self.render)
        actions.addWidget(self.hide_names)
        actions.addStretch()
        self.clock = QLabel()
        actions.addWidget(self.clock)
        update = QPushButton('Atualizar')
        actions.addWidget(update)
        close = QPushButton('Fechar')
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        layout.addLayout(actions)
        self.reader = reader or Reader()
        self.poller = Poller(self.reader, interval_s=10, parent=self, offload=True)
        self.poller.snapshot_ready.connect(self.received)
        self.poller.error.connect(self.failed)
        self.destroyed.connect(self.poller._stop.set)
        update.clicked.connect(self.poller.request)
        area = self.screen().availableGeometry()
        self.resize(min(1180, area.width() - 32), min(740, area.height() - 72))
        self.poller.start()
        self.reset()

    def accounts_ready(self, items):
        updated = [p for p, source in self.sources.items() if source.load_accounts(items)]
        if updated:
            self.reset(updated)

    def reset(self, providers=None):
        self.reader.selection = tuple((p, src.account.currentData()) for p, src in self.sources.items())
        for provider in providers or self.sources:
            src = self.sources[provider]
            src.interval = Interval()
            src.data = None
            src.table.setRowCount(0)
            src.status.setText('Lendo dados locais…')
        self.clock.clear()
        self.poller.request()

    def failed(self, _message):
        for src in self.sources.values():
            src.data = None
        self.clock.setText('Falha de leitura')
        self.render()

    def received(self, result):
        selection, now, data = result
        # Identity distinguishes successive resets even with identical account IDs.
        if selection is not self.reader.selection:
            self.poller.request()
            return
        for provider, source in self.sources.items():
            source.data = data.get(provider)
            if source.data is not None:
                source.interval.observe(source.data[0], now)
        self.clock.setText('Leitura ' + stamp(now)[-8:] + ' · a cada 10 s')
        self.render()

    def render(self):
        mode = self.mode.currentData()
        self.restart.setVisible(mode == 'live')
        self.info.setText({
            'last': 'Última chamada registrada em cada conversa, da mais recente para a mais antiga.',
            'live': 'Maior consumo primeiro. Parcela = % dos créditos estimados nas linhas de cada tabela, sem faixas. Não é % do plano.',
            'total': 'Simulação do histórico inteiro ao preço do último modelo. Pode incluir chamadas de outros modelos.',
        }[mode])
        for source in self.sources.values():
            source.render(mode, self.hide_names.isChecked())
        populated = any(s.table.rowCount() for s in self.sources.values())
        for source in self.sources.values():
            source.table.setVisible(not populated or source.table.rowCount() > 0)
        self.fit_columns(self.width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_columns(event.size().width())

    def fit_columns(self, width):
        for source in self.sources.values():
            # Keep all accounting fields in view. Model and date stay in the tooltip.
            table = source.table
            space = width - 58 - table.fontMetrics().horizontalAdvance('Agente ou conversa longa')
            if not table.isColumnHidden(7):
                space -= table.columnWidth(7)
            for col in (2, 3, 4, 5, 6, 1, 8):
                table.setColumnHidden(col, False)
                space -= table.columnWidth(col)
                if col in (1, 8) and space < 0:
                    table.setColumnHidden(col, True)

    def done(self, result):
        self.poller.stop()
        super().done(result)
