"""Main window: resource, accessibility and session options with bounded workers.

The window owns the poller, the orphan tracker and the three child-process layers
(tunings, the disk plan and the tmpfs plan); every tab receives plain data and
calls back here when the user confirms an act. The Reaper stays lazy and the
tunings tab is never consulted on its own. Resource effects remain manual;
the production entrypoint separately synchronizes the session-start preference.
"""
import os
import subprocess
import time
import json
import sys
from collections import deque
from concurrent.futures import Future

from PySide6.QtGui import QGuiApplication, QKeySequence, QPainter, QPainterPath, QShortcut
from PySide6.QtCore import QEvent, QRectF, QSize, QTimer, Qt, Signal
from PySide6.QtWidgets import (QMainWindow, QStyle, QStyleOptionTab, QStylePainter, QTabBar,
                              QTabWidget, QFrame, QHBoxLayout, QLabel, QPushButton,
                              QToolButton, QMenu)

from .deck_selector import DeckButton
from . import desktop_caps, title_signal
from .compact import CompactWindow
from .desktop_preferences import TASKBAR_VIEW, TRAY_VIEW, startup_view
from .view_menu import ThemeMenu, background_actions, widget_actions
from .dashboard_tab import DashboardTab
from .disk_tab import DiskTab, plan_argv
from .orphans_panel import OrphansPanel
from .performance_tab import CLOSE_TIMEOUT_MS, PerformanceTab, argv_for as performance_argv
from .tmpfs_tab import TmpfsTab, argv_for
from .tray import Tray
from .tune_jobs import TuneJobs
from .tunings_tab import TuningsTab
from .accessibility_tab import AccessibilityTab
from .audit_tab import AuditTab
from .options_tab import OptionsTab
from .custom_prompts_tab import CustomPromptsTab
from .ai_monitor import AIMonitor
from ..core import ai_tray
from .desktop_shortcuts import DesktopController
from .screen_energy import ScreenEnergy
from ..actions.power_profile_guard import PowerProfileGuard
from .. import audit_profile
from .theme import TOKENS, _background_color, on_theme_change, set_control_icon, prepare_surface
from ..core import health
from ..core.battery_alerts import (BatteryAlertTracker, ExternalPowerTracker,
                                   VoltageSagNotice, power_supply_status, voltage_level)
from ..core.host_guard import PressureAlertTracker, ThermalTracker
from ..core.agent_pressure import PressureBackend
from ..core.exclusions import ExclusionError, ExclusionList
from ..core.orphans import OrphanTracker, active_investigation, group_targets
from ..core.sessions import SessionError, SessionRegistry
from ..orchestration.config import ConfigError, ConfigStore
from ..orchestration.grants import GrantError, GrantStore
from ..orchestration.journal import Journal
from ..orchestration.history import HistoryReader

# tab title -> the attribute the dashboard's "Ir para …" jumps to
TABS = (("central", "dashboard"), ("ajustes", "tunings"),
        ("desempenho", "performance"), ("órfãos", "orphans"), ("disco", "disk"), ("temporários", "tmpfs"), ("acessibilidade", "accessibility"),
        ("auditoria", "audit"), ("prompts", "custom_prompts"), ("opções", "options"))
JUMPS = {"central": "dashboard", "opcoes": "options", "prompts": "custom_prompts",
         "memoria": "performance", "ajustes": "tunings", "orfaos": "orphans",
         "disco": "disk", "saude_host": "disk", "tmpfs": "tmpfs",
         "accessibility": "accessibility", "auditoria": "audit"}
AUDIT_TAB_TIP = ("Indisponível no Modo Auditor, que só observa o host. "
                 "Para usar, desligue o Modo Auditor em Opções.")
NOTICE_MS = 8000
DISK_TIMEOUT_MS = 120_000  # the real cache walk took 54,7 s on this Deck (M3 log)
RUNTIME_SIZE_TIMEOUT_MS = 180_000  # inclui a digitação da senha no diálogo do polkit
TMPFS_TIMEOUT_MS = 45_000  # três volumes × o prazo de varredura de 10 s, com folga


class SidebarTabBar(QTabBar):
    """Tabs on the left with horizontal, readable labels (Qt rotates West tabs by default)."""

    # QTabBar ignores presses on a disabled tab; report them so the window can explain why.
    disabled_tab_clicked = Signal(int)

    def mousePressEvent(self, event):
        index = self.tabAt(event.position().toPoint())
        if index >= 0 and not self.isTabEnabled(index):
            self.disabled_tab_clicked.emit(index)
            event.accept()
            return
        super().mousePressEvent(event)

    def tabSizeHint(self, index):
        size = super().tabSizeHint(index)
        size.transpose()
        # largura do maior rótulo, altura de um item de menu: compacto e sem rolagem
        size.setWidth(max(size.width(), self.fontMetrics().horizontalAdvance(self.tabText(index)) + 40, 150))
        size.setHeight(max(self.fontMetrics().height() + 28, 40))
        return size

    def paintEvent(self, event):
        painter = QStylePainter(self)
        option = QStyleOptionTab()
        for index in range(self.count()):
            self.initStyleOption(option, index)
            painter.drawControl(QStyle.ControlElement.CE_TabBarTabShape, option)
            # o rótulo usa o próprio retângulo da aba, desenhado como aba horizontal
            option.shape = QTabBar.Shape.RoundedNorth
            painter.drawControl(QStyle.ControlElement.CE_TabBarTabLabel, option)


class NavigationHeader(QFrame):
    """Native window dragging on the empty header, separate from its controls."""
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None and handle.startSystemMove():
                event.accept()
                return
        super().mousePressEvent(event)


class MainWindow(QMainWindow):
    def _startup_mark(self, name):
        if name not in self.startup_ms:
            self.startup_ms = {**self.startup_ms, name: round((time.monotonic() - self._created) * 1000, 1)}

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5),
                            TOKENS.radius * 2, TOKENS.radius * 2)
        painter.fillPath(path, _background_color(TOKENS.background))
        painter.end()
        super().paintEvent(event)
        self._startup_mark("first_paint")

    def __init__(self, collector_factory=None,
                 thresholds: title_signal.Thresholds | None = None,
                 *, tracker: OrphanTracker | None = None, reaper_factory=None,
                 confirm_fn=None, jobs=None, disk_jobs=None, tmpfs_jobs=None,
                 sessions: SessionRegistry | None = None,
                 exclusions: ExclusionList | None = None, journal=None,
                 config_store=None, grant_store=None, compact_factory=None, process_jobs=None,
                 accessibility_factory=None, startup_defaults=False,
                 host_guard_factory=None, power_guard=None, audit_recorder=None,
                 crash_evidence=None):
        started = time.monotonic()
        super().__init__()
        self._created = started
        self.startup_ms = {}
        self._wayland_taskbar = False
        self.setObjectName('mainWindow')
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        prepare_surface(self)
        # Keep the tab's scrollbar clear of the rounded bottom-right window edge.
        self.setContentsMargins(0, 0, TOKENS.radius * 2, TOKENS.radius * 2)
        self._thresholds = thresholds or title_signal.Thresholds()
        self._journal = journal or Journal()
        self._history_reader = HistoryReader(self._journal)
        self._history_poller = None
        self._host_guard_poller = None
        self._host_guard_factory = host_guard_factory
        self._thermal_tracker = ThermalTracker()
        self._pressure_alert_tracker = PressureAlertTracker()
        self._history_text = "aguardando leitura do histórico"
        self._config_store = config_store or ConfigStore()
        self._grant_store = grant_store or GrantStore()
        self._health = health.HealthEngine(thresholds=self._thresholds)
        self.setWindowTitle("Fôlego · aguardando primeira leitura")
        self.resize(900, 620)
        self._sessions = sessions or SessionRegistry()
        self._exclusions = exclusions or ExclusionList()
        self._protect_ready = False
        self._protect_default = None
        self._protect_sessions: dict[tuple[int, int], str] = {}
        self._protect_projects: dict[tuple[int, int], str] = {}
        self._protect_session_ids: dict[tuple[int, int], str] = {}
        self._protect_exclusions = ()
        self._sessions_view = ()
        self._exclusions_view = ()
        self._tracker = tracker or OrphanTracker(
            protected_fn=self._protection_reason)
        self._reaper_factory = reaper_factory
        self._reaper = None
        self._collector_factory = collector_factory
        self._poller = None
        self._quitting = False
        self._tray_note = ""
        self._compact = None
        self._compact_factory = compact_factory or (
            lambda view, caps: CompactWindow(view, caps=caps))
        self._automation_view = {}
        self._caps = None
        self._paused = False
        self._last_snapshot = None
        self._profile = None
        self._audit_poller = None
        self._audit_recorder = audit_recorder
        self._started = False
        self._last_signal = None
        self._collection_error = ""
        self._pending_central = False
        self._process_reading_valid = False
        self._last_candidates = ()
        self._awaiting_resume = False
        self.ai_monitor = AIMonitor(self)
        self._battery_alerts = BatteryAlertTracker()
        self._voltage_notice = VoltageSagNotice()
        self._external_power_tracker = ExternalPowerTracker()
        self._power_state = {'pending': True, 'message': 'Verificando proteção de energia.'}
        self._power_warning_at = None
        self._jobs = jobs if jobs is not None else TuneJobs(parent=self)
        self._disk_jobs = disk_jobs if disk_jobs is not None else TuneJobs(
            parent=self, argv_factory=plan_argv, timeout_ms=DISK_TIMEOUT_MS)
        self._tmpfs_jobs = tmpfs_jobs if tmpfs_jobs is not None else TuneJobs(
            parent=self, argv_factory=argv_for, timeout_ms=TMPFS_TIMEOUT_MS)
        self._process_jobs = process_jobs if process_jobs is not None else TuneJobs(
            parent=self, argv_factory=process_argv, timeout_ms=20_000)
        self._process_group = ""

        self.dashboard = DashboardTab(on_jump=self.jump_to, thresholds=self._thresholds,
                                      on_widget=self.enter_widget_mode,
                                      on_mini=lambda: self.show_widget_view('mini'),
                                      on_taskbar=self.show_taskbar,
                                      on_tray=self.show_tray_only)
        self._widget_confirm = confirm_fn or self._ask_widget_rule
        self._show_automation_state()
        self.tunings = TuningsTab(jobs=self._jobs, confirm_fn=confirm_fn)
        self.orphans = OrphansPanel(confirm_fn=confirm_fn,
                                    on_terminate=self._terminate,
                                    on_force=self._force,
                                    on_group=self._group)
        self.disk = DiskTab(jobs=self._disk_jobs, confirm_fn=confirm_fn)
        self.disk.host_refresh_requested.connect(self._request_host_guard)
        self._performance_jobs = TuneJobs(parent=self, argv_factory=performance_argv,
                                          timeout_ms=CLOSE_TIMEOUT_MS)
        self.performance = PerformanceTab(jobs=self._performance_jobs, confirm_fn=confirm_fn)
        # a autenticação do polkit pode levar minutos; não herda o prazo de varredura
        self._runtime_jobs = TuneJobs(parent=self, argv_factory=argv_for, timeout_ms=RUNTIME_SIZE_TIMEOUT_MS)
        self.tmpfs = TmpfsTab(jobs=self._tmpfs_jobs, confirm_fn=confirm_fn, runtime_jobs=self._runtime_jobs)
        self._accessibility_factory = accessibility_factory
        input_observer = accessibility_factory() if accessibility_factory else None
        self.accessibility = AccessibilityTab(
            inspect_fn=input_observer.inspect if input_observer is not None else None,
            overview_fn=getattr(input_observer, "resident_overview", None), confirm_fn=confirm_fn)
        self.accessibility.report_ready.connect(self._show_accessibility)
        self.accessibility.keyboard_requested.connect(self._open_fallback_keyboard)
        self.options = OptionsTab()
        self.audit = AuditTab(jobs=self.options.jobs)
        self._diagnostics = None
        self.disk.host_health.graph_button.clicked.connect(self._open_diagnostics)
        self.options.host_graphs.clicked.connect(self._open_diagnostics)
        self.audit.graph_button.clicked.connect(
            lambda: self._open_diagnostics(event=self.audit.selected_record()))
        self.options.audit_changed.connect(self._refresh_profile)
        self.options.audit_history_requested.connect(lambda: self.tabs.setCurrentWidget(self.audit))
        self.options.sound_preview.connect(self.ai_monitor.alerts.preview)
        self.ai_monitor.alerts.feedback.connect(self.options.sound_feedback)
        self._screen_controller = DesktopController(self, backend=ScreenEnergy())
        self._screen_controller.payload.connect(self._screen_result)
        self._screen_controller.failed.connect(self._screen_error)
        self._screen_controller.busy_changed.connect(self._screen_after_busy)
        self._power_controller = DesktopController(
            self, backend=power_guard if power_guard is not None else PowerProfileGuard())
        self._power_controller.payload.connect(self._power_result)
        self._power_controller.failed.connect(self._power_error)
        self._power_key = self._power_pending = None
        self._reset_power_observation = False
        self._power_asked_at = 0.0
        self._power_timer = QTimer(self)
        self._power_timer.setInterval(60_000)
        self._power_timer.timeout.connect(lambda: self._power_request('status'))
        self._power_timer.start()
        self.options.power_guard_requested.connect(self._power_request)
        QTimer.singleShot(0, self, lambda: self._power_request('status'))
        from ..actions.crash_evidence import CrashEvidence
        self._evidence_controller = DesktopController(
            self, backend=crash_evidence if crash_evidence is not None else CrashEvidence())
        self._evidence_controller.payload.connect(self.options.show_crash_evidence)
        self._evidence_controller.failed.connect(self.options.crash_evidence_error)
        self.options.crash_evidence_requested.connect(self._evidence_request)
        QTimer.singleShot(0, self, lambda: self._evidence_request('status'))
        self._pressure_controller = DesktopController(self, backend=PressureBackend())
        self._pressure_controller.payload.connect(self.options.show_cooperative_state)
        self._pressure_controller.failed.connect(self.options.cooperative_error)
        self._pressure_controller.busy_changed.connect(self._pressure_after_busy)
        self._pressure_next = None
        self._pressure_last_sent = 0.0
        self._pressure_last_status = 0.0
        self._pressure_seen = False
        self._relief_level = 0
        self.options.screen_energy_requested.connect(self._screen_energy_request)
        self.ai_monitor.deliveries_ready.connect(self._screen_delivery_attention)
        self.ai_monitor.web_mcp_reported.connect(self._web_mcp_reported)
        self.ai_monitor.web_capacity_reported.connect(self._web_capacity_reported)
        self.ai_monitor.codex_state_reported.connect(self._codex_state_reported)
        self._screen_delivery_ids = set()
        self._web_mcp_note = ''
        self._screen_thermal_level = 0
        self._screen_wake_pending = False
        self._screen_reconcile_pending = False
        self._screen_attention_id = None
        self._screen_tick_count = 0
        self._screen_timer = QTimer(self)
        self._screen_timer.setInterval(5_000)
        self._screen_timer.timeout.connect(self._screen_energy_tick)
        QGuiApplication.instance().screenAdded.connect(self._screen_change)
        QGuiApplication.instance().screenRemoved.connect(self._screen_change)
        self.custom_prompts = CustomPromptsTab()
        self.options.operation_verified.connect(self._operation_verified)
        self._startup_defaults = startup_defaults

        self.tabs = QTabWidget()
        self.tabs.setTabBar(SidebarTabBar())
        self.tabs.tabBar().setObjectName("navigationTabs")
        self.tabs.tabBar().setAccessibleName("Navegação principal do Fôlego")
        self.tabs.tabBar().disabled_tab_clicked.connect(
            lambda index: self._explain_unavailable(self.tabs.tabText(index)))
        # navegação lateral, como no padrão de painéis de manutenção; os títulos continuam os mesmos
        self.tabs.setObjectName("sidebar")
        self.tabs.setTabPosition(QTabWidget.TabPosition.West)
        for title, attribute in TABS:
            self.tabs.addTab(getattr(self, attribute), title.capitalize())
        self.setCentralWidget(self.tabs)
        self.navigation_header = NavigationHeader()
        header = QHBoxLayout(self.navigation_header)
        header.setContentsMargins(12, 8, 12, 8)
        self.brand = QLabel('FÔLEGO')
        self.brand.setObjectName('section')
        header.addWidget(self.brand)
        # Why a tab or "Ir para" did nothing; a click opens Options, where the profile is changed.
        self.restriction_notice = QPushButton()
        self.restriction_notice.setObjectName('restrictionNotice')
        self.restriction_notice.setFlat(True)
        self.restriction_notice.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restriction_notice.hide()
        self.restriction_notice.clicked.connect(self._open_options_from_notice)
        self._notice_timer = QTimer(self)
        self._notice_timer.setSingleShot(True)
        self._notice_timer.setInterval(NOTICE_MS)
        self._notice_timer.timeout.connect(self._hide_notice)
        header.addWidget(self.restriction_notice)
        header.addStretch(1)
        self.status_button = QToolButton()
        self.status_button.setObjectName("liveStatus")
        self.status_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.status_button.setIconSize(QSize(22, 22))
        self.status_button.setText('Aguardando leitura')
        self.status_button.setAccessibleName('Ver saúde dos recursos na Central')
        self.status_button.setToolTip('Abrir a Central')
        self.status_button.clicked.connect(lambda: self.jump_to('central'))
        self.windowIconChanged.connect(self.status_button.setIcon)
        header.addWidget(self.status_button)
        self.control_button = QToolButton()
        self.control_button.setObjectName('windowControls')
        self.control_button.setFixedSize(32, 32)
        self.control_button.setIconSize(QSize(18, 18))
        set_control_icon(self.control_button, 'application-menu', QStyle.StandardPixmap.SP_TitleBarMenuButton)
        self.control_button.setAccessibleName('Controles do Fôlego')
        self.control_button.setToolTip('Controles do Fôlego')
        self.control_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.control_menu = QMenu(self.control_button)
        self.widget_position_menu = self.control_menu.addMenu('Visualizações')
        widget_actions(self.widget_position_menu, self.show_widget_view)
        background_actions(self.control_menu, self)
        self.theme_menu = ThemeMenu(self.control_menu, self._show_notice)
        self.control_menu.addMenu(self.theme_menu)
        self.pause_action = self.control_menu.addAction('Pausar monitoramento', self.toggle_pause)
        self.control_menu.addSeparator()
        self.control_menu.addAction('Sair do Fôlego', self.quit)
        self.control_button.setMenu(self.control_menu)
        self.deck_button = DeckButton(self)
        header.addWidget(self.deck_button)
        header.addWidget(self.control_button)
        self.setMenuWidget(self.navigation_header)
        self.accessibility.options_requested.connect(self._open_options)

        from .desktop_notices import DesktopNotices
        self._desktop_notices = DesktopNotices(self)
        self.tray = Tray(self, thresholds=self._thresholds, send_notice=self._desktop_notices.send,
                         indicator_alarm=self._indicator_alarm)
        self.tray.configure_indicators(self._display_modes())
        self._ai_view = None
        self.ai_monitor.quotas_ready.connect(self._update_ai_indicators)
        self.options.indicators_changed.connect(self._configure_indicators)
        self.options.indicator_preview_requested.connect(self._preview_indicators)
        on_theme_change(self, self.tray.refresh_theme)
        self.ai_monitor.alerts.deliveries_observed.connect(self.tray.show_agent_deliveries)
        self.ai_monitor.alerts.accounts_observed.connect(self.tray.show_account_events)
        # atalhos locais da aplicação (não dependem de portal global do Wayland)
        self._compact_shortcut = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        self._compact_shortcut.activated.connect(self.show_compact)
        self._pause_shortcut = QShortcut(QKeySequence("Ctrl+Shift+P"), self)
        self._pause_shortcut.activated.connect(self.toggle_pause)
        self._freshness_timer = QTimer(self)
        self.gui_pulse = None
        self._last_gui_tick = time.monotonic()
        self._gui_tick_delay_ms = None
        self._gui_delay_samples = deque(maxlen=64)
        self._gui_delay_peak_ms = None
        self._freshness_timer.setInterval(1000)
        self._freshness_timer.timeout.connect(self._freshness_tick)
        self._freshness_timer.start()
        self._profile_timer = QTimer(self)
        self._profile_timer.setInterval(2000)
        self._profile_timer.timeout.connect(self._refresh_profile)
        self._refresh_profile()
        self._profile_timer.start()
        self._startup_mark("window")

    # -------------------------------------------------------------------- polling

    def _start_background(self, *, from_now=False):
        if self._quitting or self._audit_restricted:
            return
        if self._paused:
            self.ai_monitor.start_background(from_now=from_now)
        else:
            self.ai_monitor.start(from_now=from_now)
        self._screen_controller.request('reconcile')
        self._screen_timer.start()

    def _after_open(self, delay, action):
        if self._startup_defaults:
            QTimer.singleShot(delay, self, lambda: None if self._quitting else action())
        else:
            action()

    def start(self):
        self._started = True
        # Keep the first inventory and power guard immediate. Stagger secondary
        # readers so they don't all compete with the first paint or tray setup.
        self._after_open(400, self._start_background)
        if self._audit_recorder is not None and self._audit_poller is None:
            from .workers import Poller
            self._audit_poller = Poller(self._record_audit, parent=self, offload=True)
            self._audit_poller.snapshot_ready.connect(self.audit.show_record_error)
            self._audit_poller.error.connect(self.audit.show_record_error)
        self._after_open(150, self._request_history)
        if self._accessibility_factory:
            self._after_open(700, self.accessibility.start)
        self._after_open(250, self._start_host_guard)
        if self._startup_defaults:
            self._after_open(1200, lambda: self.options.start(sync=True))
            self._startup_defaults = False
        if self._collector_factory is None or self._poller is not None:
            return
        self._startup_mark("tray_begin")
        if not self.tray.install():
            self._tray_note = self.tray.fallback
        self._startup_mark("tray_end")
        self._caps = desktop_caps.detect(
            session_type=os.environ.get("XDG_SESSION_TYPE"),
            platform=QGuiApplication.platformName(),
            tray=self.tray.tray is not None)
        from .workers import Poller
        collector = self._collector_factory()
        collect_fn = getattr(collector, "collect", None) or collector
        # Host scans can take seconds under concurrent builds. Keep the UI
        # responsive and leave idle time between scans; the incident recorder
        # still writes at its own 15 s cadence.
        def collect():
            snapshot = collect_fn()
            # Session/exclusion stores can wait on file locks. Read alongside the
            # scan, never in a paint/navigation callback, and publish one result.
            protection = None
            if not self._audit_restricted and snapshot.processes_known:
                protection = self._read_protection()
            return snapshot, protection

        self._poller = Poller(collect_fn=collect, interval_s=5.0, offload=True, discard_on_pause=True)
        self._poller.snapshot_ready.connect(self._collected)
        self._poller.error.connect(self.show_error)
        if not self._paused:
            self._poller.resume()

    def _collected(self, result):
        snapshot, protection = result
        if self._paused or self._quitting:
            return
        if protection is None and not self._audit_restricted and snapshot.processes_known:
            self._poller.request()
            return
        self.apply_snapshot(snapshot, protection=protection)

    def _record_audit(self):
        from dataclasses import replace
        snapshot = self._last_snapshot
        self._audit_recorder.record(replace(snapshot, gui_tick_delay_ms=self._gui_tick_delay_ms,
                                            gui_delay_peak_ms=self._gui_delay_peak_ms))
        return self._audit_recorder.error

    def _refresh_profile(self):
        result = audit_profile.status()
        if self._profile == result:
            return
        previously_restricted = self._profile is not None and self._audit_restricted
        self._profile = result
        self._audit_restricted = result["enabled"] is not False
        self._configure_quota_alerts()
        if self._audit_restricted:
            self._invalidate_processes()
        self.brand.setText("FÔLEGO · AUDITOR" if result["enabled"] is True else "FÔLEGO")
        self.options.show_audit_profile(result)
        self.audit.show_profile(result)
        self.accessibility.set_audit_restricted(self._audit_restricted)
        unavailable = (self.tunings, self.performance, self.orphans, self.disk, self.tmpfs)
        if self._audit_restricted and self.tabs.currentWidget() in unavailable:
            self.tabs.setCurrentWidget(self.audit)
        for page in unavailable:
            self.tabs.setTabEnabled(self.tabs.indexOf(page), not self._audit_restricted)
            self.tabs.setTabToolTip(self.tabs.indexOf(page), AUDIT_TAB_TIP if self._audit_restricted else "")
        if not self._audit_restricted:
            self._notice_timer.stop()
            self._hide_notice()
        if not self._started:
            return
        if self._audit_restricted:
            self.ai_monitor.pause(clear_quotas=True)
            self._screen_timer.stop()
            self._power_pending = None
            self._pressure_next = None
            if not previously_restricted:
                self._pressure_request("clear")
                self._relief_level = 0
        elif previously_restricted:
            self._start_background(from_now=True)
            self._power_key = None
            self._reset_power_observation = True
            if self.tabs.currentWidget() is self.options:
                self.options.start()
            if self._audit_poller is not None and self._last_snapshot is not None:
                self._audit_poller.request()  # Reset persisted-sample cadence after a profile switch.

    def _evidence_request(self, action):
        if self._quitting or self._audit_restricted and action != 'status': return
        if self._evidence_controller.future is None:
            self._evidence_controller.request(action)

    def _power_request(self, action, value=None):
        if self._quitting or self._audit_restricted and action != 'status': return
        if self._power_controller.future is None:
            self._power_controller.request(action, value)
        elif action != 'observe' and (action != 'status' or self._power_pending is None):
            self._power_pending = action  # a user choice is never dropped behind a sample

    def _observe_power_profile(self, battery, external_power=None):
        """Hand sustained sag, or the return of external power, to the profile guard."""
        if self._audit_restricted or self._power_controller.future is not None:
            return
        if self._reset_power_observation:
            self._reset_power_observation = False
            self._power_request('observe', None)
            return
        key = None
        if battery is not None:
            level = voltage_level(battery)
            if level in ('attention', 'critical'):
                key = level
            elif external_power is True and battery.status in ('Charging', 'Full', 'Not charging'):
                key = 'external'
        now = time.monotonic()
        # Sagging samples are re-sent at a slow pace; the charger only on its edge.
        due = (key != self._power_key if key == 'external' or key is None
               else key != self._power_key or now - self._power_asked_at >= 15)
        if not due: return
        self._power_key, self._power_asked_at = key, now
        self._power_request('observe', key)

    def _power_result(self, result):
        if result.get('changed'):
            self.tray.show_power_profile(result['changed'])
        if 'enabled' in result:
            self._power_state = result
            self.options.show_power_guard(result)
            self._show_power_status()
            self._notify_power_guard()
        pending, self._power_pending = self._power_pending, None
        if pending:
            QTimer.singleShot(0, self, lambda: self._power_request(pending))

    def _power_error(self, message):
        self._power_pending = None
        self._power_state = {**self._power_state, 'pending': False,
                             'unavailable': True, 'message': message}
        self.options.show_power_guard(self._power_state)
        self._show_power_status()
        self._notify_power_guard()

    def _notify_power_guard(self):
        state = self._power_state
        if state.get('enabled') is False and not state.get('blocked'):
            return
        if not (state.get('unavailable') or state.get('blocked')):
            return
        now = time.monotonic()
        if self._power_warning_at is not None and now - self._power_warning_at < 300:
            return
        self._power_warning_at = now
        self.tray.show_power_warning({
            'title': 'Alimentação · proteção de energia indisponível',
            'message': state['message'] + '. Confira Bateria · perfil de energia em Opções.'})

    def _show_power_status(self, *, now_mono=None):
        report = (power_supply_status(self._last_snapshot, now_mono=now_mono)
                  if self._last_snapshot is not None else
                  {'state': 'unknown', 'message': 'Alimentação aguardando leitura.'})
        if self._paused or self._collection_error or self._awaiting_resume:
            report = {'state': 'unknown',
                      'message': 'Alimentação desconhecida · monitoramento pausado ou coleta indisponível.'}
        state = self._power_state
        if state.get('enabled') is False and not state.get('blocked'):
            guard = 'Proteção de energia desligada · ' + state['message']
        elif state.get('unavailable') or state.get('blocked'):
            guard = 'Proteção de energia indisponível · ' + state['message']
        elif state.get('pending'):
            guard = state['message']
        else:
            guard = 'Proteção de energia · ' + state['message']
        report = {**report, 'guard': state, 'message': report['message'] + '\n' + guard}
        self.dashboard.show_power_status(report)
        self.disk.host_health.show_power_status(report)

    def _screen_energy_request(self, action):
        self.options.screen_energy_choice.setEnabled(False)
        if not self._screen_controller.request(action):
            self.options.screen_energy_error('Operação de tela em curso; consulte o estado antes de repetir')

    def _screen_energy_tick(self):
        if self._screen_controller.future is not None or not self.options._screen_energy_state.get('enabled'):
            return
        self._screen_tick_count += 1
        self._screen_controller.request('reconcile' if self._screen_tick_count % 6 == 0 else 'attention')

    def _screen_change(self, *_):
        if self._quitting or self._audit_restricted or not self.options._screen_energy_state.get('enabled'): return
        if self._screen_controller.future is None:
            self._screen_controller.request('reconcile')
        else:
            self._screen_reconcile_pending = True

    def _screen_result(self, result):
        if 'enabled' in result:
            self.options.show_screen_energy(result)
        attention_id = result.get('attention_id')
        if attention_id and attention_id != self._screen_attention_id:
            self._screen_attention_id = attention_id
            self._wake_screen()

    def _screen_error(self, message):
        self.options.screen_energy_error(message)
        if self._screen_controller.action != 'status':
            QTimer.singleShot(0, self, lambda: self._screen_controller.request('status'))

    def _wake_screen(self):
        if self._audit_restricted or not self.options._screen_energy_state.get('enabled'): return
        if self._screen_controller.future is None:
            self._screen_controller.request('wake')
        else:
            self._screen_wake_pending = True

    def _screen_after_busy(self, busy):
        if busy or self._audit_restricted: return
        if self._screen_reconcile_pending:
            self._screen_reconcile_pending = False
            self._screen_controller.request('reconcile')
        elif self._screen_wake_pending:
            self._screen_wake_pending = False
            self._wake_screen()

    def _screen_delivery_attention(self, rows):
        self._web_mcp_note = ('Codex Web: agente relatou sessão MCP encerrada; verifique o cliente.'
                              if any(row.get('provider') == 'web' and
                                     any(item.get('reported_web_mcp_error')
                                         for item in row.get('pending', ()))
                                     for row in rows) else '')
        if any(row.get('provider') == 'web' and any(p.get('web_capacity_error') for p in row.get('pending', ()))
               for row in rows):
            self._web_mcp_note = 'Codex Web: erro de capacidade; confira a recuperação no painel da conta.'
        ids = {(item.get('session'), item.get('event'))
               for row in rows if isinstance(row, dict)
               for item in row.get('pending', ()) if isinstance(item, dict)
               and item.get('session') and item.get('event')}
        if ids - self._screen_delivery_ids:
            self._wake_screen()
        self._screen_delivery_ids = ids

    def _web_mcp_reported(self, _receipt):
        self.tray.show_web_mcp_report()
        if self._compact is not None:
            self._compact._shortcut_result('Codex Web: agente relatou sessão MCP encerrada; verifique o cliente.')
        self._wake_screen()

    def _web_capacity_reported(self, receipt):
        detail = receipt.get('web_recovery', {}).get('detail', 'Confira o diagnóstico no painel da conta Web')
        self.tray.show_web_capacity_error(detail)
        if self._compact is not None:
            self._compact._shortcut_result('Codex Web: ' + detail)
        self._wake_screen()

    def _codex_state_reported(self, report):
        self.tray.show_codex_state(report.get('outcome') == 'sucesso', report.get('detail') or '')
        if self._compact is not None:
            self._compact._shortcut_result('Codex: ' + (report.get('detail') or ''))
        self._wake_screen()

    def _pressure_request(self, action, value=None):
        if action == "publish":
            value = value, self._last_snapshot
        elif action == "status":
            value = self._last_snapshot
        if self._pressure_controller.future is None:
            self._pressure_controller.request(action, value)
        else:
            self._pressure_next = (action, value)

    def _pressure_after_busy(self, busy):
        if not busy and self._pressure_next is not None:
            action, value = self._pressure_next
            self._pressure_next = None
            self._pressure_controller.request(action, value)

    def _observe_cooperative_pressure(self, level):
        now = time.monotonic()
        if level:
            if level != self._relief_level or now - self._pressure_last_sent >= 75:
                self._pressure_request('publish', 'critical' if level == 2 else 'danger')
                self._pressure_last_sent = now
                self._pressure_last_status = now
            elif now - self._pressure_last_status >= 15:
                self._pressure_request('status')
                self._pressure_last_status = now
        elif self._relief_level or not self._pressure_seen:
            self._pressure_request('clear')
        self._pressure_seen = True
        self._relief_level = level

    def _open_diagnostics(self, *, event=None):
        if self._quitting:
            return
        if self._diagnostics is None:
            from .diagnostic_dialog import DiagnosticDialog
            self._diagnostics = DiagnosticDialog(self)
        report = self.disk.host_health._report or {}
        boots = report.get("boots", {}).get("items", ())
        issue = self._last_signal.unavailable_label if self._last_signal and not self._last_signal.readable else ""
        if not self._diagnostics.display(self._last_snapshot, boots, event=event, issue=issue):
            self._show_notice("Não foi possível localizar o horário ou a inicialização deste registro.")

    def _start_host_guard(self):
        if self._host_guard_factory is None or self._host_guard_poller is not None:
            return
        from .workers import Poller
        observer = self._host_guard_factory()
        self._host_guard_poller = Poller(observer.observe, interval_s=300,
                                         offload=True, parent=self, discard_on_pause=True)
        self._host_guard_poller.snapshot_ready.connect(self._show_host_report)
        self._host_guard_poller.error.connect(self._show_host_error)
        if not self._paused:
            self._host_guard_poller.resume()

    def _request_host_guard(self):
        if self._paused:
            self.disk.show_host_error("monitoramento pausado")
        elif self._host_guard_poller is None:
            self.disk.show_host_error("observador não iniciado")
        else:
            self._host_guard_poller.request()

    def _show_host_report(self, report: dict):
        if self._paused:
            return
        self.disk.show_host_report(report)
        self.dashboard.show_host_report(report)

    def _show_host_error(self, message: str):
        self.disk.show_host_error(message)
        self.dashboard.show_host_error(message)

    def _show_accessibility(self, report):
        words = {"observed": "configuração observada", "degraded": "revisão necessária",
                 "waiting": "aguardando responsável", "unknown": "desconhecida"}
        detail = "; ".join(report.get("blockers", []))
        self.dashboard.input_status.setText("Entrada: " + words.get(report.get("state"), "desconhecida")
                                           + (" · " + detail if detail else " · funcionamento físico não testado"))
        self.tray.show_accessibility(report)

    def _open_options(self):
        self.tabs.setCurrentWidget(self.options)
        self.options.start()

    def open_tray_indicators(self):
        self.raise_to_user()
        self.tabs.setCurrentWidget(self.options)
        self.options.show_indicators()

    def open_ai_limits(self, provider, account=None):
        if self._quitting:
            return
        if self._audit_restricted or self._paused:
            self.open_tray_indicators()
            return
        self._ensure_compact()
        self._compact.ai_strip.details(provider, anchor=self, account=account, from_tray=True)

    def _configure_quota_alerts(self):
        self.ai_monitor.alerts.configure_quotas(
            self.options.indicator_modes, paused=self._paused or self._audit_restricted)
        self._update_ai_indicators()

    def _display_modes(self, active=()):
        modes = self.options.indicator_modes
        if self.options.ai_visibility == 'manual':
            return modes
        host = {k: v for k, v in modes.items() if k not in ai_tray.KEYS}
        if self.options.ai_visibility == 'active':
            host.update(dict.fromkeys(active, 'show'))
        return host

    def _update_ai_indicators(self, *_, force=True):
        """Reuse the GUI freshness pulse. No writes, I/O, or alarm replay here."""
        indicators = self.tray.indicators
        panel = self.options.indicator_panel
        preview = panel is not None and panel.isVisible()
        installed = self.tray.tray is not None
        auto = self.options.ai_visibility == 'active'
        if self._quitting or (not preview and not (indicators.ai_keys or (auto and installed))):
            return
        now = time.time()
        view = (self.options.ai_visibility, installed, preview, self._paused, self._audit_restricted)
        if not force and view == self._ai_view and self._ai_last <= now < self._ai_due:
            return
        reason = ('Modo Auditor' if self._audit_restricted else 'Monitoramento pausado' if self._paused else None)
        if self.options.ai_visibility is None:
            reason = 'Exibição de IA suspensa'
        rows = self.ai_monitor.items
        if auto:
            values = {} if reason else ai_tray.project_active(rows, now=now)
            if installed and values.keys() != set(indicators.ai_keys):
                self.tray.configure_indicators(self._display_modes(values), self._last_snapshot, self._last_signal)
            if preview:
                for key in ai_tray.LABELS.keys() - values.keys():
                    values[key] = ai_tray.unavailable(key, reason or 'Sem sinal local ou leitura disponível'), None
        else:
            keys = set(indicators.ai_keys)
            if preview:
                keys.update(ai_tray.LABELS)
            values = ai_tray.project(rows, keys, now=now, reason=reason)
        indicators.present_ai(values)
        if preview:
            panel.preview_ai(values)
        self._ai_view, self._ai_last = view, now
        self._ai_due = ai_tray.next_update(rows, now)

    def _configure_indicators(self, modes):
        self.tray.configure_indicators(self._display_modes(self.tray.indicators.ai_keys),
                                       self._last_snapshot, self._last_signal)
        self._configure_quota_alerts()
        if self.tray.tray is None and (self.options.ai_visibility == 'active'
                                      or any(mode in ("show", "alarm") for mode in modes.values())):
            self._show_notice("Bandeja indisponível. As escolhas ficam salvas para a próxima abertura.")

    def _preview_indicators(self):
        panel = self.options.indicator_panel
        if panel is None or not panel.isVisible():
            return
        signal = self._last_signal
        panel.preview(self._last_snapshot if signal and signal.readable else None, self._thresholds,
                      signal.unavailable_label if signal else "Aguardando leitura")
        self._update_ai_indicators(force=False)

    def _indicator_alarm(self):
        if not (self._audit_restricted or self._paused or self._quitting):
            return self.ai_monitor.alerts.indicator_alarm()

    def open_custom_prompts(self):
        self.tabs.setCurrentWidget(self.custom_prompts)
        self.raise_to_user()

    def _operation_verified(self, payload):
        if payload.get("outcome") not in ("sucesso", "recusa", "cancelamento"):
            return
        for panel in (self.tunings, self.tmpfs, self.disk):
            panel.resolve_operation(payload)
        if payload.get("operation_id") == self.accessibility._pending:
            self.accessibility.completed(payload)

    def _show_automation_state(self) -> None:
        """Read-only F6 state; no control here can create or widen a grant."""
        try:
            config = self._config_store.read()
            grants = self._grant_store.for_action("tmpfs.release")
        except (ConfigError, GrantError) as exc:
            self._apply_automation_view(
                mode="desconhecido", preset="desconhecido", paused=True,
                active_grants=0, error=str(exc))
            return
        self._apply_automation_view(
            mode=config.mode, preset=config.preset, paused=config.paused,
            active_grants=len(grants))

    def _apply_automation_view(self, *, mode: str, preset: str, paused: bool,
                               active_grants: int, error: str = "") -> None:
        self._automation_view = {
            "mode": mode, "preset": preset, "paused": paused,
            "active_grants": active_grants, "error": error,
        }
        self.dashboard.show_automation(
            mode=mode, preset=preset, paused=paused,
            active_grants=active_grants, error=error)
        if self._compact is not None:
            self._compact.set_automation(
                mode=mode, preset=preset, active_grants=active_grants,
                error=error)

    def show_error(self, message: str):
        if self._paused or self._quitting:
            return
        self._collection_error = message or "causa desconhecida"
        self._refresh_freshness()

    def _freshness_tick(self):
        now = time.monotonic()
        interval = self._freshness_timer.interval()
        self._gui_tick_delay_ms = round(max(0, (now - self._last_gui_tick) * 1000 - interval), 1)
        self._startup_mark("first_tick")
        self.gui_pulse = (now, self._gui_tick_delay_ms)
        self._last_gui_tick = now
        self._gui_delay_samples.append((now, self._gui_tick_delay_ms))
        while now - self._gui_delay_samples[0][0] > 60:
            self._gui_delay_samples.popleft()
        self._gui_delay_peak_ms = max(value for _, value in self._gui_delay_samples)
        self._refresh_freshness(now)
        self._update_ai_indicators(force=False)

    def _refresh_freshness(self, now_mono=None):
        """Invalidate old health without collecting or reading the journal.

        This timer never counts a repeated sample towards recovery hysteresis.
        Only a new snapshot can restore the health indicator.
        """
        snapshot = self._last_snapshot
        self._show_power_status(now_mono=now_mono)
        now = time.monotonic() if now_mono is None else now_mono
        if self._paused or self._collection_error:
            reason = ("monitoramento pausado; saúde não comprovada" if self._paused
                      else f"falha de coleta: {self._collection_error}")
            label = "Monitoramento pausado" if self._paused else "Coleta indisponível"
            signal = title_signal.unavailable(label, reason)
        elif self._awaiting_resume:
            signal = title_signal.unavailable("Aguardando leitura", "aguardando nova leitura")
        elif (snapshot is not None and snapshot.mono > 0
              and snapshot.age_s(now) > self._thresholds.stale_after_s):
            if self._last_signal and self._last_signal.report and self._last_signal.report.stale:
                return
            signal = title_signal.compute(snapshot, self._thresholds, now_mono=now)
        else:
            return
        if signal == self._last_signal:
            return
        self._pending_central = False
        self._present_signal(signal)
        self.disk.show_thermal({"state": "unknown", "reason": signal.unavailable_label})
        self.dashboard.invalidate_health(signal)

    def _invalidate_processes(self):
        self._process_reading_valid = False
        self._last_candidates = ()
        self._tracker.reset()
        self.orphans.invalidate_reading()

    def _present_signal(self, signal):
        if self._diagnostics is not None and self._diagnostics.isVisible():
            if signal.readable:
                self._diagnostics.observe(self._last_snapshot)
            else:
                self._diagnostics.unavailable(signal.unavailable_label)
        if not signal.readable:
            self._invalidate_processes()
            self.tmpfs.invalidate_volumes(signal.unavailable_label)
        self._last_signal = signal
        self._update_title()
        self.tray.show_snapshot(self._last_snapshot, signal=signal)
        self._preview_indicators()
        label = signal.unavailable_label or title_signal.VERDICT[signal.level][0]
        text = f"{label}  ·  {signal.summary}" if signal.summary else label
        self.status_button.setText(self.status_button.fontMetrics().elidedText(
            text, Qt.TextElideMode.ElideRight, 390))
        self.status_button.setAccessibleDescription(text)
        self.status_button.setToolTip('\n'.join((signal.text, *signal.notices, 'Abrir a Central')))
        if self._compact is not None and self._compact.isVisible():
            self._compact.show_snapshot(self._last_snapshot, signal=signal)

    def _update_title(self):
        if self._last_signal is not None:
            self.setWindowTitle(self._last_signal.panel_title if self._in_taskbar()
                                else self._last_signal.text)

    def _in_taskbar(self):
        # xdg-toplevel has a minimize request but no matching minimized state.
        # Qt can report WindowNoState while KWin still shows only the task entry.
        return self._wayland_taskbar or self.isMinimized()

    def apply_snapshot(self, snapshot, *, protection=None):
        if self._paused or self._quitting:
            return
        self._request_history()
        if self._collection_error:
            self.dashboard.status.clear()
        self._collection_error = ""
        self._awaiting_resume = False
        battery = (snapshot.battery if not snapshot.is_stale(self._thresholds.stale_after_s)
                   and snapshot.source('battery').status == 'ok' else None)
        cue = self._battery_alerts.observe(battery)
        # The optional tray alarm owns a critical battery episode only while installed.
        # The other charge thresholds and the independent voltage notice stay intact.
        if cue and not self._audit_restricted and not (
                cue == "battery-10" and snapshot.boot_id and "battery" in self.tray.indicators.armed):
            self.ai_monitor.alerts.battery_cue(cue)
        if self._voltage_notice.observe(battery):
            self.tray.show_battery_voltage(battery)
        online = (snapshot.external_power_online
                  if snapshot.source('external_power').status == 'ok' else None)
        self._observe_power_profile(battery, online)
        power_notice = self._external_power_tracker.observe(snapshot)
        if power_notice:
            self.tray.show_power_warning(power_notice)
        self._last_snapshot = snapshot
        if (self._audit_poller is not None
                and (self._profile["enabled"] is True or audit_profile.history_status()["enabled"] is True)):
            self._audit_poller.request()
        self._show_power_status()
        thermal = self._thermal_tracker.observe(snapshot)
        thermal["frequency_low"] = thermal.get("cpu_frequency_state") == "low"
        thermal["frequency_recovering"] = thermal.get("cpu_frequency_state") == "recovering"
        self.disk.show_thermal(thermal)
        self.tray.show_thermal(thermal)
        pressure_alert = self._pressure_alert_tracker.observe(snapshot)
        if pressure_alert:
            self.tray.show_pressure_alert(pressure_alert)
        signal = title_signal.compute(snapshot, self._thresholds, engine=self._health,
                                      pressure_status=self._pressure_alert_tracker.visible_status())
        level = {'danger': 1, 'critical': 2}.get(thermal.get('state'), 0)
        if not self._audit_restricted:
            # The request anticipates the cut from the held recent peak.
            relief = {'danger': 1, 'critical': 2}.get(thermal.get('relief'), 0)
            self._observe_cooperative_pressure(max(
                relief, int(thermal["frequency_low"] or thermal["frequency_recovering"])))
        if level > self._screen_thermal_level:
            self._wake_screen()
        self._screen_thermal_level = level
        self._present_signal(signal)
        if signal.readable:
            self.tmpfs.observe_volumes(snapshot.tmpfs, snapshot.ts)
            if not self._audit_restricted and snapshot.processes_known:
                self._build_protection(protection)
                self._last_candidates = self._tracker.observe(snapshot)
                self._process_reading_valid = True
            else:
                self._invalidate_processes()
        self._pending_central = True
        if not self._in_taskbar() and (self.isVisible() or not self._started
                                       and self.tray.tray is None and self._compact is None):
            self._render_central()

    def _render_central(self):
        """Render the newest observation once; restoring a window is not a new poll."""
        if not self._pending_central or self._quitting:
            return
        self._pending_central = False
        snapshot = self._last_snapshot
        if self._last_signal.readable:
            self.tmpfs.render_volumes(snapshot.tmpfs, snapshot.ts,
                                      quality=snapshot.source("tmpfs").status)
        if self._process_reading_valid:
            self.orphans.show_candidates(self._last_candidates)
            self.orphans.show_groups(group_targets(
                snapshot.procs, protected_fn=self._protection_reason))
            self.orphans.show_investigation(active_investigation(
                snapshot, protected_fn=self._protection_reason))
            self.orphans.show_protections(self._sessions_view, self._exclusions_view,
                                          error=self._protect_default or "")
        notes = tuple(note for note in (self._tray_note, self._web_mcp_note) if note)
        self.dashboard.show_snapshot(
            snapshot, orphan_count=len(self._last_candidates),
            thumbnails_kb=self.disk.thumbnails_kb, extra_notes=notes,
            signal=self._last_signal, last_operation=self._last_operation_text())

    def _restore_reading(self):
        if self._in_taskbar() or not self.isVisible() or self._quitting:
            return
        self._refresh_freshness()
        self._render_central()

    def showEvent(self, event):
        super().showEvent(event)
        self._restore_reading()

    def changeEvent(self, event):
        super().changeEvent(event)
        if (event.type() == QEvent.Type.ActivationChange and self._wayland_taskbar
                and self.isActiveWindow() and not self.isMinimized()):
            self._wayland_taskbar = False
        elif event.type() != QEvent.Type.WindowStateChange:
            return
        self._update_title()
        self._restore_reading()

    def hideEvent(self, event):
        super().hideEvent(event)
        if self._diagnostics is not None:
            self._diagnostics.hide()
        if self.isHidden() and self._wayland_taskbar:
            self._wayland_taskbar = False
            self._update_title()

    def _last_operation_text(self) -> str:
        """Only cached text: widget updates never open or parse the journal."""
        return self._history_text

    def _request_history(self):
        if self._history_poller is None:
            from .workers import Poller
            self._history_poller = Poller(self._history_reader.refresh, offload=True,
                                          parent=self, interval_s=2.0)
            self._history_poller.snapshot_ready.connect(self._apply_history)
            self._history_poller.error.connect(self._history_error)
            self._history_poller.start()
        self._history_poller.request()

    def _history_error(self, message):
        self._apply_history(f"histórico ilegível ({message}) — mutações não comprovadas")

    def _apply_history(self, text):
        if self._history_text == text:
            return
        self._history_text = text
        self.dashboard.show_operation(text)
        if self._compact is not None and self._compact.isVisible():
            self._compact.set_operation(text)

    # ---------------------------------------------------------------- protection

    def _read_protection(self):
        try:
            read = getattr(self._sessions, "active_for_display", self._sessions.snapshot)
            sessions = tuple(read())
        except SessionError as exc:
            return (), (), f"registro de sessões ilegível: {exc}"
        try:
            return sessions, tuple(self._exclusions.list()), None
        except ExclusionError as exc:
            return sessions, (), f"exclusões ilegíveis: {exc}"

    def _build_protection(self, protection=None):
        """Share the same read-only protection inventory across all processes."""
        self._protect_sessions = {}
        self._protect_projects = {}
        self._protect_session_ids = {}
        self._protect_ready = True
        self._sessions_view, self._exclusions_view, self._protect_default = (
            self._read_protection() if protection is None else protection)
        self._protect_exclusions = self._exclusions_view
        for session in self._sessions_view:
            key = (session.pid, session.starttime)
            if session.ended:
                continue
            self._protect_session_ids[key] = session.session_id
            if session.keep_active:
                self._protect_sessions[key] = (
                    f"sessão {session.session_id} marcada como manter ativo "
                    f"({session.state})")
            if session.project:
                self._protect_projects[key] = session.project

    def _protection_reason(self, proc):
        if not self._protect_ready:
            self._build_protection()
        if self._protect_default:
            return self._protect_default
        key = (proc.pid, proc.starttime)
        reason = self._protect_sessions.get(key)
        if reason:
            return reason
        session_id = self._protect_session_ids.get(key, "")
        project = self._protect_projects.get(key, "")
        for item in self._protect_exclusions:
            if ExclusionList._match(item, proc, project, session_id):
                suffix = " (manter ativo)" if item.keep_active else ""
                return f"exclusão {item.kind}:{item.value}{suffix}"
        return None

    # ------------------------------------------------------- navigation and lifetime

    def jump_to(self, target: str):
        attribute = JUMPS.get(target)
        if attribute is None:
            return
        index = self.tabs.indexOf(getattr(self, attribute))
        if self.tabs.isTabEnabled(index):
            if attribute == "disk":
                self.disk.show_section(analysis=target == "disco")
            self.tabs.setCurrentWidget(getattr(self, attribute))
        else:
            self._explain_unavailable(self.tabs.tabText(index))

    def _explain_unavailable(self, title: str):
        """A blocked tab never fails silently: say why and offer the way out."""
        if self._audit_restricted:
            text = f"{title}: indisponível no Modo Auditor · toque para abrir Opções e desligá-lo"
        else:
            text = f"{title}: indisponível agora · toque para abrir Opções"
        self._show_notice(text)

    def _show_notice(self, text):
        self.status_button.hide()
        self.restriction_notice.setText(text)
        self.restriction_notice.setToolTip(AUDIT_TAB_TIP if self._audit_restricted else "")
        self.restriction_notice.show()
        self._notice_timer.start()

    def _hide_notice(self):
        self.restriction_notice.hide()
        self.status_button.show()

    def _open_options_from_notice(self):
        self._notice_timer.stop()
        self._hide_notice()
        self._open_options()
        if self._audit_restricted:
            self.options.show_audit_options()

    def raise_to_user(self):
        if self._wayland_taskbar:
            # A tray activation may carry no Wayland activation token. Remap
            # only our window on an explicit return; preserve its widgets/tab.
            self.hide()
            self.showNormal()
        elif self.isMinimized():
            self.showNormal()
        elif not self.isVisible():
            self.show()
        self.raise_()
        self.activateWindow()

    def open_page(self, target):
        self.raise_to_user()
        self.jump_to(target)
        if self._compact is not None and self._compact.isVisible():
            self._compact.hide()

    def tray_shortcut(self, action, value=None):
        if self._quitting:
            return
        if action in ('accessibility', 'prompts'):
            self.open_page(action)
            return
        self._ensure_compact()
        shortcuts = self._compact.shortcut_tabs
        if shortcuts.controller.future is not None:
            self.tray.shortcut_error('Aguarde o atalho em andamento. Nenhuma ação foi enfileirada.')
            return
        if action == 'prompt-copy':
            shortcuts.copy_prompt(value)
        elif action == 'custom-use':
            shortcuts.controller.request(action, value)
        elif action in ('copy', 'paste', 'keyboard'):
            shortcuts.activate(action)

    def show_tray_only(self):
        if not self.tray.install() or not self.tray.can_restore():
            self.raise_to_user()
            self._show_notice("Bandeja indisponível. A Central continua aberta.")
            return
        self.hide()
        if self._compact is not None:
            self._compact.hide()

    def show_taskbar(self):
        """Keep the real window and its tab reachable even on desktops without a tray."""
        self._refresh_freshness()
        self.showMinimized()
        self._wayland_taskbar = QGuiApplication.platformName().startswith("wayland")
        self._update_title()
        if self._compact is not None and self._compact.isVisible():
            self._compact.hide()

    def _ensure_compact(self):
        if self._compact is None:
            caps = self._caps or desktop_caps.detect(
                session_type=os.environ.get("XDG_SESSION_TYPE"),
                platform=QGuiApplication.platformName(),
                tray=self.tray.tray is not None)
            self._compact = self._compact_factory(self, caps)
            if hasattr(self._compact, 'shortcut_tabs'):
                self._compact.shortcut_tabs.controller.failed.connect(self._shortcut_error)

    def _shortcut_error(self, message):
        if self._quitting or self._compact.isVisible():
            return
        if self._compact.shortcut_tabs.controller.action in ('copy', 'paste', 'custom-use', 'keyboard-prepare'):
            self.tray.shortcut_error(message)

    def _open_fallback_keyboard(self):
        self._ensure_compact()
        self._compact.shortcut_tabs.open_keyboard("bottom")
        self.accessibility.status.setText("Toque no campo onde deseja digitar com o teclado do Fôlego.")

    def show_compact(self, mode=None):
        # QAction.triggered may pass its checked bool.
        if isinstance(mode, bool):
            mode = None
        self._refresh_freshness()
        self._request_history()
        self._ensure_compact()
        view = self._automation_view
        if view:
            self._compact.set_automation(
                mode=view["mode"], preset=view["preset"],
                active_grants=view["active_grants"], error=view["error"])
        self._compact.set_operation(self._last_operation_text())
        self._compact.set_paused(self._paused)
        if self._last_signal is not None:
            self._compact.show_snapshot(self._last_snapshot,
                                        signal=self._last_signal)
        self._compact.show_compact(desired_mode=mode)

    def show_widget_view(self, mode):
        self.show_compact(mode=mode)
        return self._compact.isVisible() and self.hide_window()

    def show_startup_view(self):
        mode = startup_view()
        if mode == TRAY_VIEW[0]:
            self.show_tray_only()
        elif mode == TASKBAR_VIEW[0]:
            self.show_taskbar()
        elif mode == 'central' or not self.show_widget_view(mode):
            self.show()

    def enter_widget_mode(self) -> bool:
        """Modo widget: abre o widget flutuante e recolhe a janela central para a bandeja."""
        self.show_compact(mode='compact')
        if not self._audit_restricted:
            self._offer_kwin_rule()
        return self.hide_window()

    def _offer_kwin_rule(self) -> None:
        """No Wayland do Plasma, só uma regra do KWin mantém o widget por cima; pergunta uma vez."""
        from . import kwin_rule
        caps = self._caps or desktop_caps.detect(session_type=os.environ.get("XDG_SESSION_TYPE"),
                                                 platform=QGuiApplication.platformName())
        if caps.keep_above or "KDE" not in os.environ.get("XDG_CURRENT_DESKTOP", "").upper():
            return
        settings = self._widget_settings()
        if settings.value("widget/kwin_rule_declined", False) in (True, "true"):
            return
        try:
            if kwin_rule.installed():
                return
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            self._tray_note = f"regras do KWin indisponíveis: {exc}"
            return
        if not self._widget_confirm(
                "Manter o widget em primeiro plano",
                "No Plasma com Wayland, um aplicativo não pode se manter sobre as outras janelas sozinho. "
                "Posso criar uma regra do KWin só para o widget do Fôlego: fica acima das janelas, sem "
                "borda, fora da barra de tarefas e do Alt+Tab, nunca recebe o foco e abre no canto inferior "
                "direito. Outras regras não são alteradas e esta pode ser removida com "
                "`folego widget-rule --remover`."):
            settings.setValue("widget/kwin_rule_declined", True)
            return
        screen = QGuiApplication.primaryScreen()
        area = screen.availableGeometry() if screen is not None else None
        compact = self._compact
        x = (area.x() + area.width() - compact.width() - 24) if area else 0
        y = (area.y() + area.height() - compact.sizeHint().height() - 24) if area else 0
        try:
            kwin_rule.install(compact.windowTitle(), x, y, confirmed=True)
        except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
            self._tray_note = f"regra do KWin não criada: {exc}"
            return
        # a regra vale no mapeamento da janela: reabre o widget para aplicá-la já
        compact.hide()
        compact.show_compact()

    def _widget_settings(self):
        from PySide6.QtCore import QSettings
        return QSettings("folego", "folego")

    def _ask_widget_rule(self, title: str, text: str) -> bool:
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setText(text)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        box.setDefaultButton(QMessageBox.StandardButton.No)
        return box.exec() == QMessageBox.StandardButton.Yes

    def hide_window(self) -> bool:
        """Hide, never stop: a way back must exist (tray or compact control)."""
        if self.tray.tray is None and (self._compact is None or not self._compact.isVisible()):
            self._tray_note = ("bandeja indisponível e controle compacto fechado: "
                              "a janela não será ocultada sem um caminho de volta")
            return False
        self.hide()
        return True

    def pause_watching(self):
        if self._paused:
            return
        self._paused = True
        self._configure_quota_alerts()
        self.ai_monitor.pause_quotas()
        self.pause_action.setText("Retomar monitoramento")
        if self._profile["enabled"] is True:
            self.audit.show_record_error("Monitoramento pausado.")
        if self._poller is not None:
            self._poller.pause()
        if self._host_guard_poller is not None:
            self._host_guard_poller.pause()
        self._show_host_error("monitoramento pausado; última verificação não é atual")
        if self._compact is not None:
            self._compact.set_paused(True)
        self.tray.set_paused(True)
        self._refresh_freshness()

    def resume_watching(self):
        if not self._paused:
            return
        self._paused = False
        self._configure_quota_alerts()
        if self._started and not self._audit_restricted:
            self.ai_monitor.resume_quotas()
        self._collection_error = ""
        self._awaiting_resume = True
        self.pause_action.setText("Pausar monitoramento")
        self.audit.show_record_error("")
        if self._compact is not None:
            self._compact.set_paused(False)
        self.tray.set_paused(False)
        self._refresh_freshness()
        if self._poller is not None:
            self._poller.resume()
        if self._host_guard_poller is not None:
            self._host_guard_poller.resume()

    def toggle_pause(self) -> bool:
        if self._paused:
            self.resume_watching()
        else:
            self.pause_watching()
        return self._paused

    @property
    def paused(self) -> bool:
        return self._paused

    def quit(self):
        """The tray menu's way out: stop watching, take the children down."""
        self._quitting = True
        if self._compact is not None:
            self._compact.force_close()
        set_visible = getattr(self.tray.tray, "setVisible", None)
        if set_visible is not None:
            set_visible(False)
        self.close()
        # A hidden central window and a Tool widget do not emit lastWindowClosed.
        # Quit must end the event loop explicitly after the normal shutdown path.
        app = QGuiApplication.instance()
        if app is not None:
            app.quit()

    # ----------------------------------------------------------------------- acts

    def _reaper_or_new(self):
        if self._reaper is None:
            if self._reaper_factory is None:
                from ..core.process_protection import ProcessProtection
                self._reaper = _default_reaper(ProcessProtection())
            else:
                self._reaper = self._reaper_factory()
        return self._reaper

    def _terminate(self, candidates):
        if self._reaper_factory is None:
            return self._queue_process(candidates)
        reaper = self._reaper_or_new()
        return [reaper.terminate(c) for c in candidates]

    def _force(self, candidates, confirm=False, require_orphan=True):
        if not confirm:
            result = Future()
            result.set_result({"outcome": "recusa", "reason": "SIGKILL exige confirmação separada"})
            return result
        if self._reaper_factory is None:
            return self._queue_process(candidates, force=True, require_orphan=require_orphan,
                                       group=self._process_group if not require_orphan else "")
        reaper = self._reaper_or_new()
        return [reaper.force(c, confirm=confirm, require_orphan=require_orphan)
                for c in candidates]

    def _group(self, target, confirm=False):
        if not confirm:
            result = Future()
            result.set_result({"outcome": "recusa", "reason": "encerramento de grupo exige confirmação"})
            return result
        self._process_group = target.group
        if self._reaper_factory is None:
            return self._queue_process(target.members, require_orphan=False, group=target.group)
        return self._reaper_or_new().terminate_group(target)

    def _queue_process(self, targets, *, force=False, require_orphan=True, group=""):
        from ..actions.orphans.coordinated import plan_for
        if (not self._process_reading_valid or self._last_snapshot is None
                or not self._last_snapshot.boot_id or self._paused
                or self._awaiting_resume or self._audit_restricted
                or self._collection_error or self._last_snapshot.is_stale(15.0)):
            result = Future()
            result.set_result({"outcome": "recusa", "reason": "análise de processos antiga/pausada ou boot desconhecido; reanalise"})
            return result
        boot = self._last_snapshot.boot_id
        plan = plan_for(targets, boot_id=boot, force=force, require_orphan=require_orphan, group=group)
        future = Future()
        def complete(payload):
            if payload.get("operation_id") not in (None, plan.operation_id):
                payload = {"outcome": "desconhecido", "reason": "ID do filho difere do plano; consulte a operação"}
            future.set_result({**payload, "operation_id": plan.operation_id})
        self._process_jobs.run("signal", json.dumps(plan.to_dict()), confirm=True, done=complete)
        return future

    def closeEvent(self, event):
        if (not self._quitting and self.tray.tray is None and self._compact is not None
                and self._compact.isVisible()):
            event.ignore()
            self.hide()
            return
        if self._quitting or self.tray.tray is None:
            self._desktop_notices.close()
            self._freshness_timer.stop()
            self._profile_timer.stop()
            self._screen_timer.stop()
            self._power_timer.stop()
            self._screen_controller.close()
            self._power_controller.close()
            self._evidence_controller.close()
            self._pressure_controller.close()
            if self._poller is not None:
                self._poller.stop()
            if self._history_poller is not None:
                self._history_poller.stop()
            if self._audit_poller is not None:
                self._audit_poller.stop()
            self.audit.stop()
            self.disk.host_health.stop_comparison()
            if self._diagnostics is not None:
                self._diagnostics.stop()
            if self._host_guard_poller is not None:
                self._host_guard_poller.stop()
            self.performance.shutdown()
            self._performance_jobs.shutdown()
            self._jobs.shutdown()
            self._disk_jobs.shutdown()
            self._tmpfs_jobs.shutdown()
            self._process_jobs.shutdown()
            self.accessibility.stop()
            self.options.stop()
            self.ai_monitor.shutdown()
            self.tray.close_shortcuts()
            self.custom_prompts.shutdown()
            super().closeEvent(event)
            return
        # a live icon means the signal is resident: hide the window, keep watching
        event.ignore()
        self.hide()


def _default_reaper(protected_fn=None):
    from ..actions.orphans.reaper import Reaper
    from ..safely.audit import AuditLog
    # a GUI não pode congelar: meio segundo cobre a saída normal do SIGTERM; o
    # que não sair nesse prazo é nomeado sobrevivente e o Forçar é decisão manual
    return Reaper(audit=AuditLog(), follow_up_s=0.5, protected_fn=protected_fn)


def process_argv(action, serialized, confirm):
    from ..orchestration.models import ActionPlan
    plan = ActionPlan.from_dict(json.loads(serialized))
    argv = [sys.executable, "-m", "folego", "process", "--plan", serialized, "--json"]
    if confirm:
        argv.append("--confirmar")
        if plan.params["signal"] == 9:
            argv.append("--forcar")
    return argv
