"""Desktop options share the existing Fôlego QSettings authority."""
from PySide6.QtCore import QSettings
from ..core.tray_metrics import LABELS as METRICS
from ..core import ai_tray

SHOW_IN_CAPTURE = 'capture/show_widget'
SOUNDS = 'alerts/enabled'
RAISE_VOLUME = 'alerts/raise_volume'
STARTUP_VIEW = 'widget/startup_view'
WIDGET_VIEWS = (
    ('mini', 'Mini horizontal'),
    ('compact', 'Widget compacto'),
    ('left', 'Lateral esquerda'),
    ('right', 'Lateral direita'),
    ('top', 'Barra superior'),
)
TASKBAR_VIEW = ('taskbar', 'Barra de tarefas')
TRAY_VIEW = ('tray', 'Bandeja do sistema')
STARTUP_VIEWS = (TRAY_VIEW, ('central', 'Central do Fôlego'), *WIDGET_VIEWS, TASKBAR_VIEW)


def startup_view():
    store = QSettings('folego', 'folego')
    value = store.value(STARTUP_VIEW, TRAY_VIEW[0])
    # Missing means first launch. Keep an unreadable or unknown choice visible.
    if store.status() != QSettings.Status.NoError:
        return 'central'
    return value if isinstance(value, str) and value in dict(STARTUP_VIEWS) else 'central'


def set_startup_view(mode):
    if mode not in dict(STARTUP_VIEWS):
        raise ValueError('Modo de abertura desconhecido')
    _save(STARTUP_VIEW, mode)


def enabled(key, store=None):
    value = (store or QSettings('folego', 'folego')).value(key, True)
    if type(value) is bool: return value
    if value == 'true': return True
    if value == 'false': return False
    raise ValueError('Preferência do desktop desconhecida; confira a aba opções')


def set_enabled(key, value):
    _save(key, bool(value))


def tray_modes(store=None):
    """One atomic choice per metric. Missing preferences leave the classic tray alone."""
    store = store or QSettings('folego', 'folego')
    modes = {}
    for key in (*METRICS, *ai_tray.KEYS):
        # An unset AI option preserves the original global quota alerts.
        if key in ai_tray.KEYS and not store.contains(f"tray/{key}"):
            continue
        value = store.value(f"tray/{key}", "off")
        modes[key] = value if _valid_mode(key, value) else None
    if store.status() != QSettings.Status.NoError:
        return dict.fromkeys((*METRICS, *ai_tray.KEYS))
    return modes


def _valid_mode(key, mode):
    return (key in METRICS or key in ai_tray.KEYS) and (
        mode in ('off', 'show') or (mode == 'alarm' and key != 'ai_dot' and key not in ai_tray.BASE))


def set_tray_mode(key, mode):
    if not _valid_mode(key, mode):
        raise ValueError("Indicador ou opção de bandeja desconhecida")
    _save(f"tray/{key}", mode)
    if tray_modes()[key] != mode:
        raise RuntimeError("O Fôlego não conseguiu confirmar a opção da bandeja.")


def _save(key, value):
    store = QSettings('folego', 'folego')
    store.setValue(key, value)
    store.sync()
    if store.status() != QSettings.Status.NoError:
        raise RuntimeError('Preferência não foi salva; confira as permissões da configuração')
