"""Compact quota cells backed by the shared AI monitor; no collection or effects."""
import time

from PySide6.QtCore import Qt, QTimer, Signal, QSize
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..core import ai_sessions, ai_tray
from .ai_strip import gift_icon
from .palettes import on_color
from .theme import background, on_theme_change, themed_style, TOKENS


class MiniAIStrip(QWidget):
    details_requested = Signal(str, str, object)
    changed = Signal()

    def __init__(self, monitor, parent=None):
        super().__init__(parent)
        self.monitor = monitor
        self.buttons, self.values, self.badges, self.resets = {}, {}, {}, {}
        self.headings = {}
        self.accounts = {}
        self._signature = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        for provider, name in ai_sessions.NAMES.items():
            button = QPushButton()
            button.setObjectName('miniQuota')
            button.setFixedHeight(34)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, p=provider: self.details_requested.emit(
                p, self.accounts.get(p, ''), self.buttons[p]))
            themed_style(button, lambda:
                         f'QPushButton#miniQuota{{background:{background(TOKENS.surface_alt)};'
                         'border:0;border-radius:6px;padding:0;min-height:0;}'
                         f'QPushButton#miniQuota:hover{{background:{background(TOKENS.surface)};}}')
            cell = QVBoxLayout(button)
            cell.setContentsMargins(6, 2, 6, 2)
            cell.setSpacing(0)
            heading = QHBoxLayout()
            heading.setSpacing(3)
            title = QLabel('Web' if provider == 'web' else name)
            themed_style(title, lambda: f'background:transparent;color:{TOKENS.muted};font-size:7pt;')
            heading.addWidget(title)
            badge = QLabel()
            badge.setFixedHeight(12)
            themed_style(badge, lambda: f'background:{TOKENS.accent};color:{on_color(TOKENS.accent)};'
                         'font-size:7pt;border-radius:4px;padding:0 2px;')
            heading.addWidget(badge)
            reset = QPushButton()
            reset.setFixedHeight(12)
            reset.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            themed_style(reset, lambda: f'background:{TOKENS.ok};color:{on_color(TOKENS.ok)};'
                         'font-size:7pt;border:0;border-radius:4px;padding:0 2px;min-height:0;')
            on_theme_change(reset, lambda target=reset: target.setIcon(gift_icon()))
            reset.setIcon(gift_icon())
            reset.setIconSize(QSize(9, 9))
            heading.addWidget(reset)
            heading.addStretch(1)
            value = QLabel('—')
            for label in (title, badge, reset, value):
                label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                if isinstance(label, QLabel):
                    label.setTextFormat(Qt.TextFormat.PlainText)
            cell.addLayout(heading)
            cell.addWidget(value)
            layout.addWidget(button)
            button.hide()
            self.buttons[provider], self.values[provider] = button, value
            self.badges[provider], self.resets[provider] = badge, reset
            self.headings[provider] = heading
        self.monitor.quotas_ready.connect(self.refresh)
        self.monitor.deliveries_ready.connect(self.refresh)
        self.freshness = QTimer(self)
        self.freshness.setInterval(1000)
        self.freshness.timeout.connect(self.refresh)
        self.refresh()

    def refresh(self, *_args):
        now = time.time()
        rows = []
        for provider, name in ai_sessions.NAMES.items():
            items = [i for i in self.monitor.items if i.get('provider') == provider]
            selected = ai_tray.select(items, 'ai_' + provider, now)
            left = ai_sessions.effective(selected, now)
            reset_at = ai_sessions.session_reset_at(selected, now)
            instances = None
            if provider == 'web':
                instances = ai_sessions.web_instances(selected, now) or None
                left = None
                reset_at = None
            delivery = next((row for row in self.monitor.delivery_items
                             if row.get('provider') == provider), {})
            count = delivery.get('count')
            partial = not delivery.get('complete', True)
            credits = [ai_sessions.available_resets(item, now) for item in items
                       if not (item.get('reset_credits') or {}).get('declared')]
            tickets = sum(n for n in credits if n is not None)
            if reset_at is not None:
                # The five-hour cell is narrow. Preserve the final minute as
                # such rather than reporting a whole minute after it starts.
                seconds = round(reset_at - now)
                hours, minutes = divmod(seconds // 60, 60)
                delay = (f'{hours}h{minutes:02d}' if hours else
                         f'{minutes} min' if minutes else '<1 min')
            if instances is not None:
                text, role = 'OK', 'ok'
            elif left is not None and left > 0:
                text = f'{ai_sessions.percent(left, compact=True)}%'
                role = {'green': 'ok', 'yellow': 'warning', 'red': 'danger'}[ai_sessions.band(left)]
            elif reset_at is not None:
                text, role = f'Reset {delay}', 'danger'
            elif count:
                text, role = ('Entrega' if count == 1 and not partial else 'Entregas'), 'muted'
            elif tickets:
                text, role = 'Resgate', 'ok'
            else:
                text, role = '', 'muted'
            done = 'Entregas não verificadas' if count is None else (
                f'Pelo menos {count} entregas para revisitar' if partial else f'{count} entregas para revisitar')
            quota = ('Cota esgotada; reposição da janela de 5 h em ' + delay if reset_at is not None else
                     f'{ai_sessions.percent(left)}% de cota disponível' if left is not None else 'Cota não confirmada')
            resets_known = bool(credits) and all(n is not None for n in credits)
            resets = (f'{tickets} resets disponíveis confirmados' if tickets or resets_known
                      else 'Resets disponíveis não verificados')
            if tickets and any(n is None for n in credits):
                resets += '; outras contas não verificadas'
            detail = '\n'.join((name, selected.get('label', 'Conta não confirmada'), quota,
                                done, resets,
                                'Clique para consultar a conta'))
            if provider == 'web':
                if instances is not None:
                    status = f'{instances} instância(s) aberta(s); turno ativo não comprovado'
                elif ai_sessions.web_instances(selected, now) == 0:
                    status = 'Nenhuma instância aberta nesta conta'
                else:
                    status = 'Instâncias não verificadas'
                detail = '\n'.join((name, selected.get('label', 'Conta não confirmada'),
                                    status, 'Limite e reposição não informados', done,
                                    'Clique para consultar a conta'))
            number = (str(min(count, 19)) + ('+' if count > 19 or partial else '')) if count else ''
            rows.append((provider, bool(text), text or '—', role, number, tickets, detail,
                         selected.get('account_id', ''), left))
        signature = tuple(rows)
        if signature == self._signature:
            return
        self._signature = signature
        for provider, visible, text, role, number, tickets, detail, account, _left in rows:
            button, value = self.buttons[provider], self.values[provider]
            button.setVisible(visible)
            button.setAccessibleName(detail.replace('\n', ' · '))
            button.setToolTip(detail)
            value.setText(text)
            value.setProperty('level', role)
            themed_style(value, lambda level=role:
                         f'background:transparent;color:{getattr(TOKENS, level)};font-size:9pt;font-weight:600;')
            self.badges[provider].setText(number)
            self.badges[provider].setVisible(bool(number))
            self.resets[provider].setText(str(tickets) if tickets < 10 else '9+')
            self.resets[provider].setVisible(tickets > 0)
            self.accounts[provider] = account
            # QPushButton's own size hint ignores its caption/badge layout.
            button.ensurePolished()
            self.headings[provider].invalidate()
            button.layout().invalidate()
            button.setMinimumWidth(button.layout().minimumSize().width())
        order = sorted((row for row in rows if row[1]),
                       key=lambda row: (row[8] is None, -(row[8] or 0)))
        for index, row in enumerate(order):
            self.layout().insertWidget(index, self.buttons[row[0]])
        self.layout().invalidate()
        self.layout().activate()
        self.updateGeometry()
        self.changed.emit()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()
        self.freshness.start()

    def hideEvent(self, event):
        self.freshness.stop()
        super().hideEvent(event)
