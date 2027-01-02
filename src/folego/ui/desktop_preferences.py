"""Desktop options share the existing Fôlego QSettings authority."""
from PySide6.QtCore import QSettings
from ..core.tray_metrics import LABELS as METRICS
from ..core import ai_tray

SHOW_IN_CAPTURE = 'capture/show_widget'
SOUNDS = 'alerts/enabled'
RAISE_VOLUME = 'alerts/raise_volume'
STARTUP_VIEW = 'widget/startup_view'
AI_VISIBILITY = 'tray/ai_visibility'
AI_VISIBILITY_MODES = (('active', 'Somente ativos (padrão)'), ('manual', 'Escolha manual'))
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


def ai_visibility(store=None):
    """Keep pre-selector choices, even an explicit all-off profile. Never write on read."""
    store = store or QSettings('folego', 'folego')
    if store.contains(AI_VISIBILITY):
        value = store.value(AI_VISIBILITY)
    else:
        value = 'manual' if any(store.contains(f'tray/{key}') for key in ai_tray.KEYS) else 'active'
    if store.status() == QSettings.Status.NoError and isinstance(value, str) and value in dict(AI_VISIBILITY_MODES):
        return value
    return None


def set_ai_visibility(mode):
    if mode not in dict(AI_VISIBILITY_MODES):
        raise ValueError('Exibição de IA desconhecida')
    _save(AI_VISIBILITY, mode)
    if ai_visibility() != mode:
        raise RuntimeError('O Fôlego não conseguiu confirmar a opção de exibição de IA.')


def tray_modes(store=None):
    """The saved manual selection and sound choices, independent of live presence."""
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
    if key in ai_tray.KEYS:
        # Commit the choice and the switch together, without a second config write.
        _save(f"tray/{key}", mode, manual=True)
    else:
        _save(f"tray/{key}", mode)
    if tray_modes().get(key) != mode or (key in ai_tray.KEYS and ai_visibility() != 'manual'):
        raise RuntimeError("O Fôlego não conseguiu confirmar a opção da bandeja.")


def _save(key, value, *, manual=False):
    store = QSettings('folego', 'folego')
    store.setValue(key, value)
    if manual:
        store.setValue(AI_VISIBILITY, 'manual')
    store.sync()
    if store.status() != QSettings.Status.NoError:
        raise RuntimeError('Preferência não foi salva; confira as permissões da configuração')
