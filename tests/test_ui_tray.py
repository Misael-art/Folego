"""M3 tray: live signal in the KDE notification area, or an honest fallback.

Plasma/BigLinux can hide SNI icons by policy, and Wayland gives no way to prove
the icon is actually visible from here. So the tray is optional by design: the
window keeps working, and when the area is unavailable the app says which one it
fell back to instead of pretending.
"""
from dataclasses import replace
import time

import pytest

from folego.core.snapshot import BatteryInfo, MemInfo, Pressure, Snapshot, SourceQuality
from folego.core.tmpfs import TmpfsVolume
from folego.ui.tray import Tray

pytest.importorskip("PySide6")


@pytest.fixture(autouse=True)
def _app(qapp):
    """Menus and icons are widgets: the tray tests need the offscreen app."""
    return qapp


def snap(available_kb=5_000_000, total_kb=14_374_304, psi10=0.0, tmpfs=()):
    return Snapshot(ts=0.0, mem=MemInfo(total_kb, available_kb),
                    swap_used_kb=0, swap_total_kb=0,
                    pressure_memory=Pressure(psi10, psi10, psi10, 0),
                    pressure_io=None, pressure_cpu=None, load=None,
                    apps=(), self_rss_kb=90_000, tmpfs=tmpfs)


class StubSignal:
    def __init__(self):
        self.handlers = []

    def connect(self, handler):
        self.handlers.append(handler)


class FakeTray:
    """The QSystemTrayIcon surface the Tray uses."""

    def __init__(self, parent=None):
        self.tooltips = []
        self.visible = False
        self.messages = []
        self.menu_items = []
        self.icon = None
        self.icon_changes = self.shows = 0
        self.activated = StubSignal()

    def setToolTip(self, text):
        self.tooltips.append(text)

    def setIcon(self, icon):
        self.icon = icon
        self.icon_changes += 1

    def show(self):
        self.visible = True
        self.shows += 1

    def setVisible(self, value):
        self.visible = bool(value)

    def isVisible(self):
        return self.visible

    def showMessage(self, title, body, *a, **kw):
        self.messages.append((title, body))

    def setContextMenu(self, menu):
        self.menu_items = [action.text() for action in menu.actions()]


class FakeWindow:
    def __init__(self):
        self.raise_calls = 0
        self.quits = 0
        self.hides = 0
        self.pauses = 0
        self.compacts = 0

    def raise_to_user(self):
        self.raise_calls += 1

    def show_widget_view(self, mode):
        assert mode == 'compact'
        self.compacts += 1

    def hide_window(self):
        self.hides += 1
        return True

    def toggle_pause(self):
        self.pauses += 1
        return bool(self.pauses % 2)

    def quit(self):
        self.quits += 1


def build(available=True, window=None):
    window = window or FakeWindow()
    tray = Tray(window, available_fn=lambda: available, tray_factory=FakeTray)
    return tray, window


def test_the_tray_is_not_installed_when_the_area_is_absent():
    tray, window = build(available=False)
    assert tray.install() is False
    assert tray.tray is None
    assert "bandeja indisponível" in tray.fallback


def test_the_fallback_names_where_the_user_still_sees_the_signal():
    tray, _ = build(available=False)
    tray.install()
    assert "janela" in tray.fallback and "título" in tray.fallback


def test_a_live_tray_shows_the_same_signal_as_the_title():
    tray, window = build()
    tray.install()
    tray.show_snapshot(snap(psi10=13.0))
    assert "🔴" in tray.tray.tooltips[-1]
    assert tray.tray.visible is True


def test_tray_route_exists_before_the_first_collection_arrives():
    tray, _ = build()
    tray.install()
    assert tray.tray.visible
    assert "aguardando primeira leitura" in tray.tray.tooltips[-1]


def test_indicator_changes_with_risk_and_never_reuses_old_figures_on_pause_or_expiry():
    tray, _ = build()
    tray.install()
    icon = tray.tray
    sample = replace(snap(), mono=time.monotonic(), cpu_busy_frac=.73, cpu_count=8,
                     temperature_sensor='acpitz', temperature_c=59, thermal_passive_c=100,
                     battery=BatteryInfo(58, 'Discharging', voltage_uv=7_580_000),
                     sources=tuple(SourceQuality(name, 'ok') for name in
                                   ('meminfo', 'processes', 'swaps', 'temperature', 'battery',
                                    'cpu', 'pressure_memory', 'self_rss', 'tmpfs')))
    tray.show_snapshot(sample)
    assert 'Folga dos recursos:' in icon.tooltips[-1]
    healthy = icon.icon.pixmap(22, 22).toImage()
    count = icon.icon_changes
    for value in ('CPU 73%', 'ACPI 59 °C', '58%', '7,58 V', 'psi/memória'):
        assert value in icon.tooltips[-1]
    tray.show_snapshot(sample)
    assert icon.icon_changes == count and icon.shows == 1
    tray.show_snapshot(replace(sample, temperature_c=101))
    hot = icon.icon.pixmap(22, 22).toImage()
    assert hot != healthy and 'limite passivo' in icon.tooltips[-1]
    tray.set_paused(True)
    paused = icon.icon.pixmap(22, 22).toImage()
    assert paused not in (healthy, hot) and 'pausado' in icon.tooltips[-1]
    tray.show_snapshot(sample)
    assert icon.icon.pixmap(22, 22).toImage() == paused
    tray.set_paused(False)
    assert 'aguardando' in icon.tooltips[-1]
    tray.show_snapshot(replace(sample, mono=sample.mono - 30))
    assert 'antiga' in icon.tooltips[-1]
    assert icon.icon.pixmap(22, 22).toImage() not in (healthy, hot, paused)
    for text in [*icon.tooltips[-3:], *(a.text() for a in tray._context_menu.actions())]:
        assert not any(unit in text for unit in ('%', '°C', ' V', 'psi/', ' GB', ' MB'))


def test_opening_the_tray_context_menu_does_not_also_raise_the_window():
    from PySide6.QtWidgets import QSystemTrayIcon
    tray, window = build()
    tray.install()
    activation, = tray.tray.activated.handlers
    activation(QSystemTrayIcon.ActivationReason.Context)
    assert window.raise_calls == 0
    activation(QSystemTrayIcon.ActivationReason.Trigger)
    assert window.raise_calls == 1


def test_thermal_alert_escalates_without_repeating_every_poll(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr("folego.ui.tray.time.monotonic", lambda: clock[0])
    tray, _ = build()
    tray.install()
    def sample(state, value):
        return {"state": state, "current_c": value, "sensor": "acpitz"}
    tray.show_thermal(sample("unknown", None))
    tray.show_thermal(sample("high", 95))
    tray.show_thermal(sample("high", 96))
    tray.show_thermal(sample("danger", 100))
    tray.show_thermal(sample("critical", 105))
    assert len(tray.tray.messages) == 3
    assert "reduza a carga" in tray.tray.messages[1][0]
    assert "limite térmico crítico" in tray.tray.messages[2][0]
    clock[0] += 60
    tray.show_thermal(sample("critical", 105))
    assert len(tray.tray.messages) == 4


def test_pressure_alert_explains_source_window_and_manual_action():
    tray, _ = build()
    tray.install()
    tray.show_pressure_alert({"kind": "cpu", "value": 31.4,
                              "sample_at": "2026-11-07T12:00:00-03:00",
                              "age_s": 0.3})
    title, body = tray.tray.messages[-1]
    assert "pressão sustentada" in title
    assert "PSI de espera em 60 s: CPU 31.4%" in body
    assert "2026-11-07T12:00:00-03:00" in body
    assert "há 0.3 s" in body
    assert "pelo aplicativo responsável" in body
    tray.show_pressure_alert({"kind": "memory", "value": 6,
                              "also": [{"kind": "io", "value": 12},
                                       {"kind": "cpu", "value": 30}],
                              "sample_at": "2026-11-07T12:01:00-03:00"})
    assert "memória 6%; disco/I/O 12%; CPU 30%" in tray.tray.messages[-1][1]


def test_web_mcp_report_names_client_action_without_claiming_local_outage():
    tray, _ = build()
    tray.install()
    tray.show_web_mcp_report()
    title, body = tray.tray.messages[-1]
    assert 'Codex Web precisa de atenção' in title
    assert 'McpServerError: Session terminated' in body
    assert 'Reconecte o Codex Native2 no ChatGPT' in body
    assert 'não confirma esse erro' in body


def test_native_notices_group_by_provider_and_keep_urgency_separate():
    from folego.adapters.desktop_notices import DesktopNotice

    sent = []
    tray = Tray(FakeWindow(), available_fn=lambda: True, tray_factory=FakeTray,
                send_notice=lambda notice: sent.append(notice) or True)
    tray.install()
    tray.show_agent_deliveries({'grok': 2})
    tray.show_accessibility({'alerts': ['Teclado <interno> & toque']})
    tray.show_thermal({'state': 'critical', 'current_c': 105})
    tray.show_web_mcp_report()
    assert not tray.tray.messages
    assert [notice.category for notice in sent] == ['agent', 'input', 'resources', 'service']
    assert [notice.urgency for notice in sent] == ['normal', 'normal', 'critical', 'normal']
    assert '2 novas entregas' in sent[0].body
    tray.show_account_events([dict(kind='expiring', provider='claude', label='Principal', count=1,
                                  expires_at=1_793_534_400.0)])
    assert sent[-1].category == 'agent' and sent[-1].title == 'Contas · Claude'
    assert 'Um reset disponível em Principal' in sent[-1].body and 'menos de 24 h' in sent[-1].body
    tray.show_account_events([dict(kind='pace', provider='claude', label='Principal', window='Semana', at=1_793_534_400.0),
                              dict(kind='limit-over', provider='web', label='Web local', at=1_793_534_400.0)])
    assert 'Semana de Principal esgota' in sent[-2].body and 'Estimativa local' in sent[-2].body
    assert sent[-1].title == 'Contas · Codex Web' and 'Confira no ChatGPT' in sent[-1].body
    assert sent[1].arguments()[-1] == 'Teclado &lt;interno&gt; &amp; toque'
    assert sent[2].icon.name == 'notice-resources-critical.svg'
    assert all(notice.icon.is_file() for notice in sent)
    assert DesktopNotice('operation', 'Desempenho', 'aviso').icon.is_file()


def test_offscreen_notice_does_not_reach_session_bus(qapp, monkeypatch):
    from folego.adapters.desktop_notices import DesktopNotice
    from folego.ui import desktop_notices

    monkeypatch.setattr(desktop_notices.QGuiApplication, 'platformName', lambda: 'offscreen')
    monkeypatch.setattr(desktop_notices.shutil, 'which',
                        lambda name: pytest.fail(f'Iniciaria {name} fora da sessão gráfica'))
    sender = desktop_notices.DesktopNotices(qapp)
    assert not sender.send(DesktopNotice('agent', 'Agente de QA', 'Entrega sintética'))
    sender.close()


def test_the_tray_menu_offers_only_viewing_actions():
    tray, window = build()
    tray.install()
    assert "Abrir Fôlego" in tray.tray.menu_items
    assert not [item for item in tray.tray.menu_items
                if any(word in item.lower() for word in
                       ("encerrar", "aplicar", "matar", "limpar"))]


def test_the_menu_keeps_hide_pause_and_quit_as_distinct_actions():
    tray, window = build()
    tray.install()

    labels = tray.tray.menu_items
    assert "Visualizações" in labels
    assert "Ocultar janela" in labels
    assert "Pausar monitoramento" in labels
    assert "Sair do Fôlego" in labels

    menu = tray._context_menu
    by_text = {action.text(): action for action in menu.actions()}
    next(action for action in by_text['Visualizações'].menu().actions()
         if action.text() == 'Widget compacto').trigger()
    by_text["Ocultar janela"].trigger()
    by_text["Pausar monitoramento"].trigger()
    by_text["Sair do Fôlego"].trigger()
    assert (window.compacts, window.hides, window.pauses, window.quits) == \
        (1, 1, 1, 1)

    tray.set_paused(True)
    assert by_text["Pausar monitoramento"].text() == "Retomar monitoramento"
    tray.set_paused(False)
    assert by_text["Pausar monitoramento"].text() == "Pausar monitoramento"


def test_clicking_the_icon_brings_the_window_and_nothing_else():
    tray, window = build()
    tray.install()
    tray.activated()
    assert window.raise_calls == 1 and window.quits == 0


def test_the_tray_never_writes_anywhere():
    """The tray is a viewer: no jobs object exists to give it a lever."""
    tray, _ = build()
    assert not hasattr(tray, "jobs")


def test_the_tooltip_shows_the_worst_watched_volume(qapp):
    """A bandeja não tem regra própria: ela herda o texto do título."""
    # 8 GiB de teto e 8_010_114_007 usados = 93,2%, que é o "93%" do exemplo da
    # spec (§8). Os bytes são literais e somam o teto porque a spec dava aquilo como
    # prosa ilustrativa e este plano o endureceu em asserção: com used+avail != total
    # o volume era incoerente e `round(used_frac*100)` dava 89%, não 93%.
    tray, _ = build()
    tray.install()
    tray.show_snapshot(snap(tmpfs=(TmpfsVolume(
        "/tmp", "tmpfs", 8 * 1024**3, 8_010_114_007, 579_820_585),)))
    assert "/tmp 93%" in tray.tray.tooltips[-1]


def test_battery_voltage_notice_states_reading_and_manual_action():
    from folego.core.snapshot import BatteryInfo
    tray, _ = build()
    tray.install()
    tray.show_battery_voltage(BatteryInfo(54, 'Discharging', voltage_uv=6_569_000,
                                          voltage_min_design_uv=7_700_000))
    title, body = tray.tray.messages[-1]
    assert "voltagem crítica" in title
    assert "6,57 V com 54% indicados" in body
    assert "Conecte o carregador" in body


def test_power_profile_notice_names_the_change_and_its_reversal():
    tray, _ = build()
    tray.install()
    tray.show_power_profile({'from': 'performance', 'to': 'power-saver',
                             'restore': False, 'level': 'critical'})
    title, body = tray.tray.messages[-1]
    assert "perfil de energia reduzido" in title
    assert "de desempenho para economia" in body and "Opções" in body
    tray.show_power_profile({'from': 'power-saver', 'to': 'performance', 'restore': True})
    title, body = tray.tray.messages[-1]
    assert "restaurado" in title and "desempenho" in body


def test_floor_notice_needs_confirmed_load_and_resets_after_recovery(monkeypatch):
    clock = [1000.]
    monkeypatch.setattr("folego.ui.tray.time.monotonic", lambda: clock[0])
    tray, _ = build()
    tray.install()
    sample = dict(state="observed", current_c=71, sensor="acpitz",
                  thermal_guard={"band": "normal"}, recovery_guard={"state": "hold"},
                  cpu_frequency_khz=[400000]*8)
    for state in ("floor", "observing", None):
        tray.show_thermal(dict(sample, cpu_frequency_state=state))
    assert not tray.tray.messages
    tray.show_thermal(dict(sample, cpu_frequency_state="low"))
    clock[0] += 600
    for state in ("low", None, "recovering", "low"):
        tray.show_thermal(dict(sample, cpu_frequency_state=state))
    assert len(tray.tray.messages) == 1
    assert "400 MHz" in tray.tray.messages[0][1]
    tray.show_thermal(dict(sample, cpu_frequency_state="normal", cpu_frequency_khz=[1800000]*8,
                           recovery_guard={"state": "clear"}))
    tray.show_thermal(dict(sample, cpu_frequency_state="low"))
    assert len(tray.tray.messages) == 2
    tray.show_thermal(dict(sample, state="critical", current_c=105))
    assert "crítico" in tray.tray.messages[-1][0]


def test_cooling_notice_is_rate_limited_and_never_masks_critical_heat(monkeypatch):
    now = [1000.]
    monkeypatch.setattr("folego.ui.tray.time.monotonic", lambda: now[0])
    tray, _ = build()
    tray.install()
    tray.show_thermal(dict(state="unknown", fan_status="unbound"))
    assert not tray.tray.messages
    fault = dict(state="unknown", cooling_notice="O sensor da ventoinha indicou falha.")
    tray.show_thermal(fault)
    tray.show_thermal(fault)
    assert len(tray.tray.messages) == 1 and "falha" in tray.tray.messages[0][1]
    critical = dict(fault, state="critical", current_c=105)
    tray.show_thermal(critical)
    assert "crítico" in tray.tray.messages[-1][0]
    now[0] += 300
    tray.show_thermal(critical)
    assert len(tray.tray.messages) == 3
    assert "crítico" in tray.tray.messages[-1][0] and "falha" in tray.tray.messages[-1][1]
