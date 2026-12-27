"""Shared Qt navigation. These actions only select a surface or a review page."""
from PySide6.QtGui import QActionGroup
from PySide6.QtWidgets import QMenu

from .desktop_preferences import TASKBAR_VIEW, TRAY_VIEW, WIDGET_VIEWS
from .theme import THEMES, TOKENS, choose_theme, on_theme_change, theme_swatch


def widget_actions(menu, select, *, group=None):
    actions = {}
    for mode, label in WIDGET_VIEWS:
        action = menu.addAction(label, lambda checked=False, target=mode: select(target))
        action.setData(mode)
        if group is not None:
            action.setCheckable(True)
            group.addAction(action)
        actions[mode] = action
    return actions


def background_actions(menu, window):
    show = getattr(window, 'show_taskbar', None)
    if show is not None:
        menu.addAction(TASKBAR_VIEW[1], show)
    tray_only = getattr(window, 'show_tray_only', None)
    if tray_only is not None:
        menu.addAction(TRAY_VIEW[1], tray_only)


def review_menu(menu, window):
    open_page = getattr(window, 'open_page', None)
    if open_page is None:
        return
    pages = menu.addMenu('Ir para')
    for target, label in (('central', 'Central'), ('ajustes', 'Ajustes'),
                          ('memoria', 'Desempenho'), ('orfaos', 'Órfãos'),
                          ('saude_host', 'Saúde do host'), ('disco', 'Análise de disco'),
                          ('tmpfs', 'Temporários'), ('accessibility', 'Entradas e reparos'),
                          ('auditoria', 'Auditoria'), ('prompts', 'Prompts'), ('opcoes', 'Opções')):
        pages.addAction(label, lambda checked=False, key=target: open_page(key))


class ThemeMenu(QMenu):
    def __init__(self, parent, report_error):
        super().__init__('Tema de cores', parent)
        self._report_error = report_error
        self.group = QActionGroup(self)
        for key, theme in THEMES.items():
            action = self.addAction(theme_swatch(theme), theme.name)
            action.setCheckable(True)
            action.setData(key)
            self.group.addAction(action)
        self.group.triggered.connect(self._choose)
        self._sync()
        on_theme_change(self, self._sync)

    def _sync(self):
        for action in self.group.actions():
            key = action.data()
            current = key == TOKENS.key
            action.setChecked(current)
            action.setText(THEMES[key].name + (' · em uso' if current else ''))

    def _choose(self, action):
        try:
            choose_theme(action.data())
        except (RuntimeError, ValueError) as error:
            self._sync()
            self._report_error(str(error))
