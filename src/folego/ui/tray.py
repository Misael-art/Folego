"""M3 tray: the title-bar signal outside the window, when the session allows it.

Plasma on BigLinux can hide status-notifier items by policy and Wayland gives no
way to prove an icon is actually painted. So the tray is optional by design:
``install()`` reports whether the area exists, and when it does not the app says
where the user still sees the signal (window + title) instead of pretending an
icon is there. Explicit shortcuts use the same desktop controller as the widget.
Repairs always open the review page.
"""
import time

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import title_signal
from .palettes import on_color
from .theme import TOKENS
from .tray_indicators import TrayIndicators
from .view_menu import review_menu, background_actions, widget_actions
from ..adapters.desktop_notices import DesktopNotice
from ..core.battery_alerts import voltage_text


def area_available() -> bool:
    return QSystemTrayIcon.isSystemTrayAvailable()


def _default_tray(parent):
    return QSystemTrayIcon(parent)


def _indicator(level, headroom, paused):
    """Opaque medallion: readable on both light and dark desktop panels."""
    color = getattr(TOKENS, title_signal.VERDICT[level][1])
    ink = QColor(on_color(color))
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(ink, 3))
    painter.setBrush(QColor(color))
    painter.drawEllipse(QRectF(2, 2, 60, 60))
    if paused:
        for x in (20, 36):
            painter.fillRect(x, 18, 8, 28, ink)
    else:
        if headroom is not None:
            arc = QPen(ink, 4)
            arc.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(arc)
            painter.drawArc(QRectF(8, 8, 48, 48), 225 * 16, round(-270 * 16 * headroom / 100))
        glyph = {'unknown': '?', 'yellow': '!', 'red': '!!'}.get(
            level, str(headroom) if headroom is not None else '—')
        font = painter.font()
        font.setPixelSize(20 if len(glyph) == 3 else 28 if len(glyph) == 2 else 34)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
    painter.end()
    return QIcon(pixmap)


class Tray:
    def __init__(self, window, *, available_fn=area_available, tray_factory=None,
                 thresholds: title_signal.Thresholds | None = None, send_notice=None,
                 indicator_alarm=None):
        self._window = window
        self._available = available_fn
        self._factory = tray_factory or _default_tray
        self._thresholds = thresholds or title_signal.Thresholds()
        self._modes = {}
        self.indicators = TrayIndicators(window, self._factory, self._on_activated,
                                         self._thresholds, indicator_alarm)
        self._send_notice = send_notice
        self.tray = None
        self.fallback = ""
        self._context_menu = None
        self._pause_action = None
        self._status_action = None
        self._library = None
        self._paused = False
        self._icon_key = None
        self._icon = None
        self._tooltip_text = ""
        self._summary = "Fôlego · aguardando primeira leitura"
        self._input_note = ""
        self._input_alert = ("", 0)
        self._thermal_alert = (0, 0.0)
        self._cooling_last = -float("inf")
        self._floor_notified = False
        self._floor_last = -float("inf")

    # ------------------------------------------------------------------ lifecycle

    def can_restore(self):
        return self.tray is not None and self._available() and self.tray.isVisible()

    def install(self) -> bool:
        if self.tray is not None:
            return True
        if not self._available():
            self.fallback = ("bandeja indisponível nesta sessão — o sinal fica na "
                             "janela: emoji e números no título da janela")
            return False

        tray = self._factory(self._window)
        tray.setContextMenu(self._menu())
        tray.activated.connect(self._on_activated)
        self.tray = tray
        if self._icon is None:
            self._set_icon("unknown", None)
        else:
            tray.setIcon(self._icon)
        tray.setToolTip(self._tooltip_text or self._summary)
        tray.show()
        self.indicators.configure(self._modes)
        return True

    def configure_indicators(self, modes, snapshot=None, signal=None):
        self._modes = dict(modes)
        if self.tray is not None:
            self.indicators.configure(self._modes)
            valid = not self._paused and signal is not None and signal.readable
            self.indicators.present(snapshot if valid else None,
                                    (signal and signal.unavailable_label) or "Aguardando leitura",
                                    observe=False)

    def _menu(self):
        # parentless on purpose: the window here is only duck-typed, and the Tray
        # itself keeps the menu alive (a tray does not take ownership of it)
        menu = QMenu()
        self._status_action = menu.addAction(self._summary)
        self._status_action.setEnabled(False)
        menu.addSeparator()
        if hasattr(self._window, 'tray_shortcut'):
            self._shortcuts(menu)
            menu.addSeparator()
        open_action = QAction("Abrir Fôlego", menu)
        open_action.triggered.connect(self._window.raise_to_user)
        menu.addAction(open_action)
        if hasattr(self._window, "open_tray_indicators"):
            menu.addAction("Configurar indicadores…", self._window.open_tray_indicators)
        if hasattr(self._window, "open_ai_limits"):
            from ..core.ai_sessions import NAMES
            accounts = menu.addMenu("Contas e cotas de IA")
            for provider, name in NAMES.items():
                accounts.addAction(name, lambda checked=False, p=provider: self._window.open_ai_limits(p))
        background_actions(menu, self._window)
        widget_actions(menu.addMenu("Visualizações"), self._window.show_widget_view)
        review_menu(menu, self._window)
        menu.addSeparator()
        for text, method in (("Ocultar janela", "hide_window"),
                             ("Pausar monitoramento", "toggle_pause")):
            callback = getattr(self._window, method, None)
            if callback is None:
                continue
            action = QAction(text, menu)
            action.triggered.connect(callback)
            menu.addAction(action)
            if method == "toggle_pause":
                self._pause_action = action
                if self._paused:
                    action.setText("Retomar monitoramento")
        menu.addSeparator()
        quit_action = QAction("Sair do Fôlego", menu)
        quit_action.triggered.connect(self._window.quit)
        menu.addAction(quit_action)
        self._context_menu = menu
        return menu

    def _quick_action(self, menu, label, key, value=None, icon=None):
        action = menu.addAction(label.replace('&', '&&'))
        if icon:
            action.setIcon(QIcon.fromTheme(icon))
        action.triggered.connect(lambda checked=False: self._window.tray_shortcut(key, value))
        return action

    def _shortcuts(self, menu):
        from ..core.development_prompts import PROMPTS, PROMPT_CATEGORIES
        from .desktop_shortcuts import DesktopController

        for label, key, icon in (
            ('Copiar', 'copy', 'edit-copy'), ('Colar', 'paste', 'edit-paste'),
            ('Teclado', 'keyboard', 'input-keyboard'),
            ('Reparo', 'accessibility', 'tools-wizard'),
        ):
            self._quick_action(menu, label, key, icon=icon)
        menu.addSeparator()
        prompts = menu.addMenu(QIcon.fromTheme('edit-paste-text'), 'Prompts')
        titles = {p.key: p.title for p in PROMPTS}
        for _, title, keys in PROMPT_CATEGORIES:
            group = prompts.addMenu(title)
            for key in keys:
                self._quick_action(group, titles[key], 'prompt-copy', key)
        self._custom = menu.addMenu(QIcon.fromTheme('starred'), 'Custom')
        self._library = DesktopController(menu)
        self._library.payload.connect(self._populate_custom)
        self._library.failed.connect(self._custom_error)
        self._window.custom_prompts.library_changed.connect(self._populate_custom)
        self._reload_custom()

    def _reload_custom(self):
        if self._library.future is None:
            self._custom.clear()
            self._custom.addAction('Carregando…').setEnabled(False)
            self._library.request('custom-load')

    def _custom_error(self, message):
        self._custom.clear()
        self._custom.addAction('Biblioteca indisponível').setEnabled(False)
        self._custom_footer()

    def _populate_custom(self, payload):
        self._custom.clear()
        for kind, title in (('text', 'Textos'), ('macro', 'Macros')):
            rows = [item for item in payload['entries'] if item['kind'] == kind]
            if not rows:
                continue
            group = self._custom.addMenu(title)
            for item in rows:
                label = group.fontMetrics().elidedText(item['title'], Qt.TextElideMode.ElideRight, 300)
                self._quick_action(group, label, 'custom-use',
                                   dict(id=item['id'], revision=payload['revision']))
        if not payload['entries']:
            self._custom.addAction('Nenhum item cadastrado').setEnabled(False)
        self._custom_footer()

    def _custom_footer(self):
        self._custom.addSeparator()
        self._quick_action(self._custom, 'Editar textos e macros…', 'prompts', icon='document-edit')
        self._custom.addAction(QIcon.fromTheme('view-refresh'), 'Atualizar lista', self._reload_custom)

    def shortcut_error(self, message):
        self._notice('input', 'Atalho do Fôlego', message)

    def close_shortcuts(self):
        self.indicators.configure({})
        if self._library is not None:
            self._library.close()

    def set_paused(self, paused: bool):
        """Pause is not quit: the icon stays and the menu says how to resume."""
        self._paused = paused
        self.show_snapshot(None)
        action = self._pause_action
        if action is not None:
            action.setText("Retomar monitoramento" if paused
                           else "Pausar monitoramento")

    def _on_activated(self, trigger=None):
        if trigger in (None, QSystemTrayIcon.ActivationReason.Trigger,
                       QSystemTrayIcon.ActivationReason.DoubleClick):
            self.activated()

    # --------------------------------------------------------------------- reading

    def activated(self):
        """Icon clicked: bring the window. An act needs a click inside the window."""
        self._window.raise_to_user()

    def _set_icon(self, level, headroom):
        key = (level, headroom, self._paused, TOKENS.key)
        if key == self._icon_key:
            return
        self._icon_key = key
        self._icon = _indicator(level, headroom, self._paused)
        set_icon = getattr(self._window, "setWindowIcon", None)
        if set_icon is not None:
            set_icon(self._icon)
        if self.tray is not None:
            self.tray.setIcon(self._icon)

    def refresh_theme(self):
        if self._icon_key is not None:
            self._set_icon(*self._icon_key[:2])
        self.indicators.refresh_theme()

    def show_snapshot(self, snapshot, *, signal=None):
        if self._paused:
            signal = title_signal.unavailable("Monitoramento pausado", "monitoramento pausado")
        elif signal is None:
            signal = (title_signal.compute(snapshot, self._thresholds) if snapshot is not None
                      else title_signal.unavailable("Aguardando", "aguardando nova leitura"))
        valid = signal.readable and snapshot is not None
        if self.indicators.items:
            self.indicators.present(snapshot if valid else None, signal.unavailable_label)
        headroom = title_signal.headroom_pct(snapshot) if valid and signal.level != "unknown" else None
        self._set_icon(signal.level, headroom)
        self._summary = signal.panel_title if valid else signal.unavailable_label or signal.text
        if self._status_action is not None:
            self._status_action.setText(self._summary)
        tip = self._tooltip(signal, snapshot) if valid else signal.text
        if headroom is not None:
            tip += f"\nFolga dos recursos: {headroom}%"
        if self._input_note:
            tip += "\n" + self._input_note
        if tip != self._tooltip_text:
            self._tooltip_text = tip
            if self.tray is not None:
                self.tray.setToolTip(tip)

    def _tooltip(self, signal, snapshot) -> str:
        lines = [signal.text, *signal.notices]
        if signal.report:
            lines.extend(reason.message for reason in signal.report.reasons
                         if reason.severity in ("alto", "critico") and reason.message not in signal.text)
        if signal.summary:
            lines.append(signal.summary)
        if snapshot.jupiter and snapshot.cpu_frequency_state == "low":
            lines.append("Queda sustentada da frequência da CPU. Adie cargas pesadas.")
        battery = title_signal.readings(snapshot).battery
        if battery and battery.voltage_uv is not None:
            lines.append(f"Bateria · {voltage_text(battery)}")
        if snapshot.zram is not None and (not snapshot.sources or snapshot.source("zram").status == "ok"):
            lines.append(f"zram usado {title_signal.fmt1(snapshot.zram.mem_used_total_kb / title_signal.KB)} MB")
        if not snapshot.swap_known:
            lines.append("zram/swap: inventário desconhecido")
        elif snapshot.swap_total_kb:
            lines.append(
                f"zram/swap {title_signal.fmt1(snapshot.swap_used_kb / title_signal.MB)} GB de "
                f"{title_signal.fmt1(snapshot.swap_total_kb / title_signal.MB)} GB")
        pressure = snapshot.measured_memory_pressure
        if pressure:
            lines.append("psi/memória avg10 "
                         f"{title_signal.fmt1(pressure.some_avg10)}")
            if pressure.full_avg10 is not None:
                lines.append("psi/full avg10 "
                             f"{title_signal.fmt1(pressure.full_avg10)}")
        if snapshot.ts_iso:
            lines.append(f"amostra {snapshot.ts_iso}")
        return "\n".join(lines)

    def _notice(self, category, title, body, urgency='normal'):
        notice = DesktopNotice(category, title, body, urgency)
        if self._send_notice is not None and self._send_notice(notice):
            return True
        notify = getattr(self.tray, 'showMessage', None)
        if notify is None:
            return False
        notify(title, body, QIcon(str(notice.icon)))
        return True

    def show_agent_deliveries(self, deliveries):
        from ..core.ai_sessions import NAMES
        for provider, count in deliveries.items():
            title = f'Agentes · {NAMES[provider]}'
            body = ('Uma nova entrega para revisitar.' if count == 1
                    else f'{count} novas entregas para revisitar.')
            self._notice('agent', title, body)

    def show_account_events(self, events):
        from ..core.ai_sessions import NAMES, percent, stamp
        if len(events) > 3:
            # A common reset can change many account and model windows together.
            # Keep the desktop notification queue free for actual host alerts.
            counts = {}
            for event in events:
                name = NAMES[event['provider']]
                counts[name] = counts.get(name, 0) + 1
            changes = ' · '.join(f'{name} ({n})' for name, n in counts.items())
            self._notice('agent', f'{len(events)} avisos de limites de IA',
                         changes + '\nConfira os detalhes em Contas e cotas de IA.')
            return
        for event in events:
            title = f"Contas · {NAMES[event['provider']]}"
            if event['kind'] in ('model-open', 'model-closed'):
                body = event['window'] + ' · ' + event['label']
                if event['kind'] == 'model-closed' and event.get('at'):
                    body += '\nPrevisão de retorno em ' + stamp(event['at'])
                state = 'disponível' if event['kind'] == 'model-open' else 'indisponível'
                self._notice('agent', f"Modelo {state} · {NAMES[event['provider']]}", body)
                continue
            if event['kind'] in ('low', 'empty', 'restored'):
                state = {'low': 'Cota baixa', 'empty': 'Janela esgotada',
                         'restored': 'Saldo recuperado'}[event['kind']]
                body = (f"{event['label']} · {event['window']} · {percent(event['remaining'])}% disponíveis"
                        + '\nReposição prevista para ' + stamp(event['at']))
                self._notice('agent', f"{state} · {NAMES[event['provider']]}", body)
                continue
            if event['kind'] == 'pace':
                self._notice('agent', title, f"Nesse ritmo, {event['window']} de {event['label']} esgota por volta de "
                             + stamp(event['at']) + ', antes da reposição. Estimativa local.')
                continue
            if event['kind'] == 'limit-over':
                self._notice('agent', title, f"O prazo do limite que você informou para {event['label']} passou ("
                             + stamp(event['at']) + '). Confira no ChatGPT.')
                continue
            count = event['count']
            body = ('Um reset disponível' if count == 1 else f'{count} resets disponíveis') + ' em ' + event['label']
            if event['expires_at']:
                body += (' · vence em menos de 24 h (' if event['kind'] == 'expiring' else ' · vale até (') + stamp(event['expires_at']) + ')'
            self._notice('agent', title, ('Lembrete pessoal · ' if event.get('declared') else '')
                         + body + '. Confira no cliente.')

    def show_accessibility(self, report):
        alerts = report.get("alerts", [])
        note = "; ".join(alerts)[:512] if alerts else ""
        self._input_note = "Entrada: " + note if note else ""
        previous, when = self._input_alert
        now = time.monotonic()
        if note and (note != previous or now - when >= 300):
            if self._notice('input', 'Entrada · precisa de atenção', note):
                self._input_alert = (note, now)

    def _show_floor(self, thermal):
        from ..core.cpu_frequency import FLOOR_KHZ, jupiter_khz, valid_clocks
        if (thermal.get("recovery_guard") or {}).get("state") == "clear":
            self._floor_notified = False
        clocks = thermal.get("cpu_frequency_khz")
        if (self._floor_notified or thermal.get("cpu_frequency_state") != "low"
                or not thermal.get("thermal_guard") or not valid_clocks(clocks)
                or jupiter_khz(clocks) > FLOOR_KHZ):
            return
        now = time.monotonic()
        if now - self._floor_last < 300:
            return
        self._floor_last = now
        count = sum(clock <= FLOOR_KHZ for clock in clocks)
        peak = max(clock for clock in clocks if clock <= FLOOR_KHZ)
        self._floor_notified = self._notice(
            "resources", "Recursos · frequência da CPU limitada",
            f"{count} de {len(clocks)} CPUs em até {peak/1000:.0f} MHz sob carga. "
            "Adie tarefas pesadas. "
            "Consulte Saúde do host na aba Disco.")

    def show_thermal(self, thermal: dict):
        """Notify on fresh measured heat, with escalation and bounded repetition."""
        rank = {"high": 1, "danger": 2, "critical": 3}.get(thermal.get("state"), 0)
        value = thermal.get("current_c")
        previous, when = self._thermal_alert
        now = time.monotonic()
        interval = 300 if rank == 1 else 60
        cooling = thermal.get("cooling_notice") if now - self._cooling_last >= 300 else None
        if not rank or value is None or (rank <= previous and now - when < interval):
            if cooling:
                self._cooling_last = now
                self._notice("resources", "Recursos · verifique a refrigeração",
                             cooling + " Adie tarefas pesadas e consulte Saúde do host na aba Disco.")
            elif not rank:
                self._show_floor(thermal)
            return
        title = {1: "Recursos · temperatura elevada",
                 2: "Recursos · reduza a carga agora",
                 3: "Recursos · limite térmico crítico"}[rank]
        sensor = "ACPI" if thermal.get("sensor") == "acpitz" else thermal.get("sensor") or "Sensor"
        action = ("Salve o trabalho e peça aos agentes que reduzam a carga."
                  if rank >= 2 else "Revise as tarefas pesadas antes que o calor aumente.")
        if cooling:
            self._cooling_last = now
            action = cooling + " " + action
        if self._notice('resources', title, f"{sensor}: {value:g} °C. {action}",
                        'critical' if rank == 3 else 'normal'):
            self._thermal_alert = (rank, now)

    def show_pressure_alert(self, alert: dict):
        """One bounded warning prepared from fresh, sustained PSI samples."""
        labels = {"memory": "memória", "io": "disco/I/O", "cpu": "CPU"}
        value = alert.get("value")
        if value is None:
            return
        age = alert.get("age_s")
        age_text = f", há {age:g} s" if age is not None else ""
        readings = [alert, *alert.get("also", ())]
        detail = "; ".join(f"{labels.get(item.get('kind'), 'recursos')} "
                           f"{item['value']:g}%" for item in readings)
        self._notice('resources', "Recursos · pressão sustentada",
                     f"PSI de espera em 60 s: {detail} "
                     f"(amostra {alert.get('sample_at') or 'sem horário'}{age_text}). "
                     "Salve o trabalho e reduza tarefas pelo aplicativo responsável.")

    def show_battery_voltage(self, battery):
        """Sustained sag below the design reference: the gauge percent is not trustworthy."""
        volts = f"{battery.voltage_uv / 1_000_000:.2f} V".replace(".", ",")
        self._notice('resources', "Bateria · voltagem crítica",
                     f"{volts} com {battery.percent}% indicados: o equipamento pode desligar "
                     "sem aviso. Conecte o carregador agora, salve o trabalho e pause "
                     "tarefas pesadas (builds, jogos, agentes).", 'critical')

    def show_power_profile(self, change):
        """The voltage guard changed (or gave back) the power profile."""
        from ..actions.power_profile_guard import NAMES
        if change.get('restore'):
            return self._notice('resources', "Bateria · perfil de energia restaurado",
                                f"Carregador conectado: perfil de volta a {NAMES[change['to']]}.")
        return self._notice(
            'resources', "Bateria · perfil de energia reduzido",
            f"Voltagem em patamar de {'atenção' if change.get('level') == 'attention' else 'risco'}: "
            f"perfil trocado de {NAMES[change['from']]} para {NAMES[change['to']]} para aliviar a "
            "bateria. Volta ao anterior com o carregador; desligue em Opções.")

    def show_power_warning(self, notice):
        return self._notice('resources', notice['title'], notice['message'])

    def show_web_mcp_report(self):
        self._notice('service', 'Codex Web precisa de atenção',
                     'O agente relatou “McpServerError: Session terminated”. '
                     'Reconecte o Codex Native2 no ChatGPT e repita a operação após conferir o resultado anterior. '
                     'O estado do serviço local, isoladamente, não confirma esse erro.')

    def show_web_capacity_error(self, detail):
        self._notice('service', 'Codex Web · erro de capacidade', detail)

    def show_codex_state(self, repaired, detail):
        self._notice('service', 'Codex · banco de estado reparado' if repaired
                     else 'Codex · reparo do banco incerto', detail)
