"""Compact manual desktop controls; workers own all native I/O."""
import json
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QObject, Qt, QTimer, Signal, Slot, ClassInfo, QPoint, QRectF, QSize
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPen, QColor, QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QStyle,
                              QVBoxLayout, QWidget, QMenu, QWidgetAction, QSizePolicy)

from ..adapters.desktop_tools import DesktopTools
from .theme import background, themed_style, TOKENS, set_control_icon, on_theme_change, shortcut_style, prepare_surface, paint_surface


def keyboard_icon():
    """A small vector keyboard that keeps the same outline in every icon theme."""
    pixmap = QPixmap(24, 24)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(TOKENS.text), 1.6))
    painter.drawRoundedRect(QRectF(2.5, 5, 19, 14), 2.5, 2.5)
    for x in (6, 10, 14, 18):
        for y in (9, 12):
            painter.drawPoint(x, y)
    painter.drawLine(7, 16, 17, 16)
    painter.end()
    return QIcon(pixmap)


def _show_desktop_request():
    """Worker-side I/O on the GUI's process-long session bus connection."""
    from PySide6.QtDBus import QDBusConnection, QDBusMessage
    message = QDBusMessage.createMethodCall('org.kde.KWin', '/KWin', 'org.kde.KWin', 'showDesktop')
    message.setArguments([True])
    reply = QDBusConnection.sessionBus().call(message, timeout=2000)
    if reply.type() == QDBusMessage.MessageType.ErrorMessage:
        raise RuntimeError('Pedido ao desktop não confirmado; não houve repetição')


class DesktopController(QObject):
    result = Signal(str)
    payload = Signal(object)
    failed = Signal(str)
    feedback = Signal(str)
    busy_changed = Signal(bool)

    def __init__(self, parent=None, *, backend=None):
        super().__init__(parent)
        self.backend = backend or DesktopTools(desktop_show=_show_desktop_request)
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="folego-input")
        self.future = None
        self.closed = False
        self.action = ""
        self.timer = QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self._drain)
        QGuiApplication.instance().aboutToQuit.connect(self.close)
        pool, backend = self.pool, self.backend
        self._disposed = [False]
        disposed = self._disposed
        def dispose():
            if not disposed[0]:
                disposed[0] = True
                try:
                    pool.submit(backend.close)
                except RuntimeError:
                    backend.close()  # interpreter teardown after the executor joined
                pool.shutdown(wait=False, cancel_futures=False)
        self._dispose = dispose
        self.destroyed.connect(dispose)

    def request(self, action, value=None):
        if self.closed or self.future is not None:
            message = 'Aguarde a solicitação atual; nenhuma tecla ficou na fila'
            self.feedback.emit(message)
            self.result.emit(message)
            return False
        self.future = self.pool.submit(self.backend.perform, action, value)
        self.action = action
        self.busy_changed.emit(True)
        self.timer.start()
        return True

    def _drain(self):
        if self.future is None or not self.future.done():
            return
        self.timer.stop()
        future, self.future = self.future, None
        try:
            message = future.result()
            if isinstance(message, dict):
                self.payload.emit(message)
                message = message.get('message', '')
            if message and self.action not in ("key", "position"):
                self.feedback.emit(message)
        except Exception as exc:
            # Native diagnostics never include key contents or stderr.
            message = str(exc) if isinstance(exc, (RuntimeError, ValueError)) else "Solicitação não confirmada; confira o desktop"
            self.failed.emit(message)
            self.feedback.emit(message)
        self.busy_changed.emit(False)
        if message:
            self.result.emit(message)

    def close(self):
        if not self.closed:
            self.closed = True
            self.timer.stop()
            # Runs after the sole in-flight task. No UI access from this worker.
            self._dispose()


@ClassInfo(**{"D-Bus Interface": "org.folego.Keyboard"})
class VirtualKeyboard(QWidget):
    """A non-focusing keyboard. Main tab always bottom; separate arrow top."""
    def __init__(self, controller, parent=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        prepare_surface(self)
        self.setObjectName('virtualKeyboard')
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysShowToolTips)
        self.setWindowTitle("Fôlego — teclado " + uuid.uuid4().hex)
        self.setAccessibleName("Teclado virtual do Fôlego")
        self.controller = controller
        self.shift = False
        self._geometry = None
        self._position = "bottom"
        self.confirmed_geometry = None
        self.observed_geometry = None
        self._placement_event = threading.Event()
        self._ready = os.environ.get('XDG_SESSION_TYPE') != 'wayland'
        self._requested_screen = None
        self._opening = False
        themed_style(self, lambda: f"QWidget {{ background:transparent;color:{TOKENS.text};font-size:11pt; }}"
                           f'QWidget#virtualKeyboard{{background:{background(TOKENS.surface)};}}'
                           f"QPushButton {{ background:{background(TOKENS.surface_alt)};border:1px solid {TOKENS.border};"
                           "border-radius:5px; padding:5px; min-height:26px; }"
                           f"QPushButton:hover {{border-color:{TOKENS.accent};}}")
        layout = QVBoxLayout(self)
        header = QHBoxLayout()
        self.status = QLabel("Teclado · QWERTY · aplicativo em foco")
        self.status.setWordWrap(True)
        header.addWidget(self.status, 1)
        hide = self._button("Fechar", self.hide)
        set_control_icon(hide, 'window-close', QStyle.StandardPixmap.SP_DialogCloseButton)
        header.addWidget(hide)
        layout.addLayout(header)
        self.letters = []
        for text, codes in (("1234567890", range(2, 12)), ("qwertyuiop", range(16, 26)),
                            ("asdfghjkl", range(30, 39)), ("zxcvbnm", range(44, 51))):
            row = QHBoxLayout()
            row.setSpacing(4)
            for char, code in zip(text, codes):
                button = self._button(char.upper(), lambda checked=False, key=code: self._key(key))
                self.letters.append(button)
                row.addWidget(button)
            layout.addLayout(row)
        row = QHBoxLayout()
        shift = self._button("Shift", self._shift)
        shift.setCheckable(True)
        row.addWidget(shift)
        for text, code, stretch in (("Tab", 15, 0), ("Espaço", 57, 3),
                                     ("Apagar", 14, 0), ("Enter", 28, 0)):
            row.addWidget(self._button(text, lambda checked=False, key=code: self._key(key)), stretch)
        layout.addLayout(row)
        controller.result.connect(self.status.setText)
        controller.result.connect(self._prepared)
        self._pending_position = False
        controller.busy_changed.connect(self._after_busy)
        QGuiApplication.instance().screenRemoved.connect(self._screen_removed)
        from PySide6.QtDBus import QDBusConnection
        self.bus = QDBusConnection.sessionBus()
        self.service = f"org.folego.Keyboard.p{os.getpid()}"
        self.registered = self.bus.registerService(self.service)
        if self.registered:
            self.bus.registerObject("/keyboard", self, QDBusConnection.RegisterOption.ExportAllSlots)

    def paintEvent(self, event):
        paint_surface(self)
        super().paintEvent(event)

    def _button(self, text, callback):
        button = QPushButton(text)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(callback)
        return button

    def _shift(self):
        self.shift = not self.shift

    def _key(self, code):
        if os.environ.get('XDG_SESSION_TYPE') == 'wayland' and self.confirmed_geometry is None:
            self.status.setText('KWin ainda não confirmou o teclado. Se persistir, feche e abra novamente.')
            return
        active = QGuiApplication.focusWindow()
        if active and (active is self.windowHandle() or active.title() == "Fôlego — widget"):
            self.status.setText("Toque no campo do aplicativo antes de digitar. Nenhuma tecla enviada.")
            return
        self.controller.request("key", [42, code] if self.shift else [code])

    @Slot(str, str)
    def placed(self, caption, serialized):
        try:
            payload = tuple(json.loads(serialized))
            observed = payload[:4]
        except (ValueError, TypeError):
            return
        self.observed_geometry = observed
        # KWin's fractional logical geometry must match the same physical pixels
        # as Qt's integral coordinates, including a desktop scale such as 135%.
        ratio = self.devicePixelRatioF()
        same_pixels = (len(payload) in (4, 5) and (len(payload) == 4 or payload[4] is True)
                       and len(observed) == 4 and self._geometry is not None
                       and all(round(actual * ratio) == round(wanted * ratio)
                               for actual, wanted in zip(observed, self._geometry)))
        if caption == self.windowTitle() and same_pixels:
            self.confirmed_geometry = self._geometry
            self._placement_event.set()
            self.status.setText("Teclado aberto " + ("no topo" if self._position == "top" else "na parte inferior"))
        else:
            self.confirmed_geometry = None
            self._placement_event.clear()
            self.status.setText("Posição ou foco do teclado não confirmado pelo KWin")

    def show_at(self, position, screen=None):
        if position not in ("top", "bottom"):
            raise ValueError("posição inválida")
        screen = screen or QGuiApplication.primaryScreen()
        self._position = position
        if not self._ready:
            self._requested_screen = screen
            if not self._opening:
                app = QGuiApplication.instance()
                self._opening = self.controller.request('keyboard-prepare', app.desktopFileName() or app.applicationName())
            return
        self.confirmed_geometry = None
        self._placement_event.clear()
        if screen is None:
            self.status.setText("Tela indisponível")
            return
        area = screen.availableGeometry()
        self.resize(min(960, area.width()), min(max(220, self.sizeHint().height()), area.height()))
        x = area.x() + (area.width() - self.width()) // 2
        y = area.top() if position == "top" else area.bottom() + 1 - self.height()
        self._geometry = (x, y, self.width(), self.height())
        self.move(x, y)
        self.show()
        if os.environ.get("XDG_SESSION_TYPE") == "wayland":
            self.status.setText("Abrindo teclado na posição solicitada…")
            # Wait only for mapping of our own surface; the worker never blocks Qt.
            self._pending_position = True
            QTimer.singleShot(150, self._position_request)

    def _prepared(self, message):
        if self._opening and self.controller.action == 'keyboard-prepare':
            self._opening = False
            if message.startswith('Teclado preparado'):
                self._ready = True
                # Let KWin consume its reconfigure before mapping this surface.
                QTimer.singleShot(400, lambda: self.show_at(self._position, self._requested_screen))

    def _after_busy(self, busy):
        if not busy and self._pending_position:
            QTimer.singleShot(0, self._position_request)

    def _position_request(self):
        if self._pending_position and self.isVisible() and self.controller.future is None:
            self._pending_position = False
            self.controller.request("position", (self.windowTitle(), self._geometry,
                                                   self.service if self.registered else None,
                                                   self._placement_event))

    def _screen_removed(self, screen):
        if self.isVisible():
            self.show_at(self._position)

    def closeEvent(self, event):
        self.hide()
        event.ignore()


class ShortcutTabs(QWidget):
    customize_requested = Signal()
    def __init__(self, parent=None, *, controller=None, capture_handler=None):
        super().__init__(parent)
        self.controller = controller or DesktopController(self)
        self.capture_handler = capture_handler
        self.keyboard = None
        self.buttons = {}
        self.prompt_menu = None
        self.prompt_panel = None
        self.custom_menu = None
        self.controller.payload.connect(self._custom_result)
        self.controller.failed.connect(self._custom_failed)
        self.actions_layout = QGridLayout(self)
        self.actions_layout.setContentsMargins(3, 0, 3, 0)
        self.actions_layout.setSpacing(3)
        for index, (action, text) in enumerate((("select_all", "Selecionar tudo"),
                                    ("delete_all", "Apagar tudo"), ("prompts", "Prompts"))):
            button = QPushButton(text)
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAccessibleName(text if action == 'prompts' else text + " no campo de texto em foco")
            button.setToolTip('Prompts para copiar, atalhos padrão e personalizações' if action == 'prompts' else text + " no campo de texto editável em foco; preserva a área de transferência")
            themed_style(button, lambda slot=index: shortcut_style(slot))
            button.clicked.connect(lambda checked=False, key=action: self.activate(key))
            self.buttons[action] = button
        for index, (key, title) in enumerate((('copy', 'Copiar'), ('paste', 'Colar'), ('print', 'Print')), 3):
            button = QPushButton(title)
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setAccessibleName(title)
            button.setToolTip({'copy': 'Copiar a seleção do aplicativo em foco',
                               'paste': 'Colar no aplicativo em foco',
                               'print': 'Selecionar uma região para captura de tela'}[key])
            themed_style(button, lambda slot=index: shortcut_style(slot))
            button.clicked.connect(lambda checked=False, action=key: self.activate(action))
            self.buttons[key] = button
        desktop = QPushButton('D', self)
        desktop.setFixedWidth(32)
        desktop.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        desktop.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        desktop.setAccessibleName('Mostrar área de trabalho')
        desktop.setToolTip('Mostrar área de trabalho · recolher janelas abertas')
        desktop.setIconSize(QSize(14, 14))
        set_control_icon(desktop, 'user-desktop', QStyle.StandardPixmap.SP_DesktopIcon)
        themed_style(desktop, lambda: f'QPushButton{{background:{background(TOKENS.surface_alt)};'
                     f'color:{TOKENS.text};border:1px solid {TOKENS.border};border-radius:5px;'
                     'font-size:8pt;font-weight:600;min-height:0;padding:1px;}'
                     f'QPushButton:hover{{border-color:{TOKENS.focus};}}')
        desktop.clicked.connect(lambda: self.activate('show-desktop'))
        self.buttons['show-desktop'] = desktop
        self.set_orientation('compact')
        keyboard = QPushButton(self)
        on_theme_change(keyboard, lambda: keyboard.setIcon(keyboard_icon()))
        keyboard.setIcon(keyboard_icon())
        keyboard.setIconSize(QSize(20, 20))
        keyboard.setFixedSize(24, 24)
        keyboard.setStyleSheet('min-height:0;max-height:24px;padding:0;')
        keyboard.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        keyboard.setAccessibleName('Abrir teclado na parte inferior da tela')
        keyboard.setToolTip('Teclado · abrir embaixo')
        keyboard.clicked.connect(lambda: self.open_keyboard('bottom'))
        self.buttons['keyboard'] = keyboard
        self.top_button = QPushButton(self)
        set_control_icon(self.top_button, 'go-up', QStyle.StandardPixmap.SP_ArrowUp)
        self.top_button.setFixedSize(18, 24)
        self.top_button.setStyleSheet('min-height:0;max-height:24px;padding:0;')
        self.top_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.top_button.setAccessibleName('Abrir teclado no topo da tela')
        self.top_button.setToolTip('Abrir teclado no topo da tela')
        self.top_button.clicked.connect(lambda: self.open_keyboard('top'))

    def set_orientation(self, mode, menu_button=None, *, narrow=False, stacked=False):
        """Keep the same actions while adapting their order to the dock."""
        keys = ('select_all', 'delete_all', 'prompts', 'copy', 'paste', 'print')
        labels = ('Selecionar tudo', 'Apagar tudo', 'Prompts', 'Copiar', 'Colar', 'Print')
        compact = mode == 'compact'
        desktop = self.buttons['show-desktop']
        self.actions_layout.removeWidget(desktop)
        for key in keys:
            self.actions_layout.removeWidget(self.buttons[key])
        if menu_button is not None:
            self.actions_layout.removeWidget(menu_button)
        if mode == 'mini':
            mini_keys = ('copy', 'paste', 'prompts')
            mini_buttons = [self.buttons[key] for key in mini_keys]
            mini_buttons.insert(0, desktop)
            if menu_button is not None:
                mini_buttons.insert(0, menu_button)
            for key in keys:
                if key not in mini_keys:
                    self.buttons[key].hide()
            for column, button in enumerate(mini_buttons):
                button.setFixedHeight(24)
                self.actions_layout.addWidget(button, 0, column)
                button.show()
                self.actions_layout.setColumnStretch(column, 0)
            self.actions_layout.setColumnStretch(5, 0)
            for key in mini_keys:
                self.buttons[key].setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            return
        columns = 1 if mode in ('left', 'right') else 6 if mode == 'top' and not stacked else 3
        self.actions_layout.setVerticalSpacing(1 if columns == 1 else 2 if compact else 3)
        for index, key in enumerate(keys):
            button = self.buttons[key]
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
            button.setText('Selecionar' if index == 0 and (compact or columns == 1 or narrow)
                           else 'Apagar' if index == 1 and (columns == 1 or narrow) else labels[index])
            button.setMinimumHeight(22 if compact else 0)
            button.setMaximumHeight(22 if compact else 16777215)
            self.actions_layout.addWidget(button, index // columns, index % columns)
            button.show()
        if compact:
            self.actions_layout.addWidget(desktop, 0, 3, 2, 1)
        desktop.setMinimumHeight(0)
        desktop.setMaximumHeight(16777215)
        desktop.setVisible(compact)
        for column in range(6):
            self.actions_layout.setColumnStretch(column, 1 if column < columns else 0)

    def activate(self, action):
        if action == "keyboard":
            self.open_keyboard("bottom")
        elif action == 'prompts':
            self.show_prompts()
        elif action == 'print' and self.capture_handler is not None:
            self.capture_handler()
        else:
            self.controller.request(action)

    def show_prompts(self):
        from ..core.custom_prompts import STANDARD_SHORTCUTS
        from .prompt_panel import PromptPanel
        if self.prompt_menu is not None: self.prompt_menu.close()
        menu = QMenu(self.buttons['prompts'])
        menu.setObjectName('promptPopup')
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        themed_style(menu, lambda: f'QWidget{{background:transparent;color:{TOKENS.text};padding:0;min-height:0;'
                           'border:none;border-radius:0;}'
                           f'QMenu#promptPopup{{background:transparent;color:{TOKENS.text};'
                           f'border:1px solid {TOKENS.border};border-radius:8px;padding:0;}}')
        panel = PromptPanel(menu)
        area = self.buttons['prompts'].screen().availableGeometry()
        panel.setFixedSize(min(480, area.width() - 20) - 2, min(540, area.height() - 20) - 2)
        action = QWidgetAction(menu)
        action.setDefaultWidget(panel)
        menu.addAction(action)
        panel.prompt_selected.connect(lambda key: (menu.close(), self.copy_prompt(key)))
        for group, items in STANDARD_SHORTCUTS:
            submenu = QMenu(group, panel.footer_buttons[group])
            panel.footer_menus[group] = submenu
            self._style_prompt_submenu(submenu)
            for identity, title, shortcut in items:
                # Display the chord without registering a keyboard shortcut on
                # Fôlego itself; these actions run only when explicitly chosen.
                action = submenu.addAction(title + '\t' + shortcut)
                action.setData(identity)
                action.setToolTip(title + ' · ' + shortcut + '\nEnviado ao aplicativo em foco')
                action.triggered.connect(lambda checked=False, key=identity: self._prompt_request(menu, 'standard-macro', key))
        self.custom_menu = QMenu('Custom', panel.footer_buttons['Custom'])
        self._style_prompt_submenu(self.custom_menu)
        panel.footer_menus['Custom'] = self.custom_menu
        self.custom_menu.addAction('Carregando…').setEnabled(False)
        self.prompt_menu = menu
        self.prompt_panel = panel
        panel.footer_requested.connect(lambda key: self._prompt_footer(panel, key))
        menu.aboutToHide.connect(lambda: self._prompts_closed(menu))
        menu.popup(self.buttons['prompts'].mapToGlobal(self.buttons['prompts'].rect().bottomLeft()))
        if not self.controller.request('custom-load'):
            self._custom_failed('Aguarde e reabra o menu Custom')

    @staticmethod
    def _style_prompt_submenu(menu):
        themed_style(menu, lambda: f'QMenu{{background:{background(TOKENS.surface)};color:{TOKENS.text};'
            f'border:1px solid {TOKENS.border};padding:4px;}}'
            'QMenu::item{padding:6px 12px;}'
            f'QMenu::item:selected{{background:{TOKENS.accent};color:{TOKENS.accent_text};}}')

    @staticmethod
    def _prompt_footer(panel, key):
        button = panel.footer_buttons[key]
        panel.footer_menus[key].popup(button.mapToGlobal(QPoint(0, button.height())))

    def _prompt_request(self, menu, action, value):
        menu.close()
        self.controller.request(action, value)

    def _edit_custom(self):
        if self.prompt_menu is not None: self.prompt_menu.close()
        self.customize_requested.emit()

    def _prompts_closed(self, menu):
        if self.prompt_menu is menu:
            self.prompt_menu = None
            self.prompt_panel = None
            self.custom_menu = None
        menu.deleteLater()

    def _custom_failed(self, message):
        if self.custom_menu is not None and self.controller.action == 'custom-load':
            self.custom_menu.clear()
            self.custom_menu.addAction('Biblioteca indisponível').setEnabled(False)
            self.custom_menu.addAction('Editar textos e macros…', self._edit_custom)

    def _custom_result(self, payload):
        if payload.get('operation') == 'custom-copy':
            self._copy_text(payload['text'])
        if payload.get('operation') != 'custom-load' or self.custom_menu is None: return
        menu = self.custom_menu
        menu.clear()
        for kind, label in (('text', 'Textos'), ('macro', 'Macros')):
            menu.addSection(label)
            rows = [i for i in payload['entries'] if i['kind'] == kind]
            for item in rows:
                title = item['title']
                shown = menu.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 300)
                action = menu.addAction(shown)
                action.setToolTip(title)
                value = dict(id=item['id'], revision=payload['revision'])
                root = self.prompt_menu
                action.triggered.connect(lambda checked=False, selected=value, root=root: self._prompt_request(root, 'custom-use', selected))
            if not rows: menu.addAction('Nenhum item cadastrado').setEnabled(False)
        menu.addSeparator()
        menu.addAction('Editar textos e macros…', self._edit_custom)

    def copy_prompt(self, key):
        from ..core.development_prompts import text
        self._copy_text(text(key))

    def _copy_text(self, value):
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            self.controller.feedback.emit('Área de transferência indisponível')
            return
        clipboard.setText(value)
        self.controller.feedback.emit('Prompt copiado · cole no agente de sua escolha')

    def open_keyboard(self, position):
        if self.keyboard is None:
            self.keyboard = VirtualKeyboard(self.controller)
        self.keyboard.show_at(position, self.screen())

    def shutdown(self):
        if self.prompt_menu is not None: self.prompt_menu.close()
        if self.keyboard is not None:
            self.keyboard.hide()
            if self.keyboard.registered:
                self.keyboard.bus.unregisterObject("/keyboard")
                self.keyboard.bus.unregisterService(self.keyboard.service)
        self.controller.close()
