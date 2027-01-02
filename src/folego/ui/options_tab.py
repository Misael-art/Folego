"""Session startup preference; all system/file operations run in a worker."""
import sys
from PySide6.QtCore import Qt, Signal, QSignalBlocker, QTimer
from PySide6.QtWidgets import (QCheckBox, QComboBox, QLineEdit, QLabel, QPushButton,
                              QVBoxLayout, QHBoxLayout, QScrollArea, QGroupBox, QWidget, QSlider,
                              QTabWidget, QLayout)
from .tune_jobs import TuneJobs
from .desktop_preferences import STARTUP_VIEWS, ai_visibility, set_startup_view, startup_view, tray_modes
from .theme import TOKENS, THEMES, choose_theme, on_theme_change, choose_transparency, apply_theme, theme_swatch


def options_argv(action, target, confirm):
    if action.startswith("downloads-"):
        args = [sys.executable, "-m", "folego", "downloads", action.removeprefix("downloads-")]
        if target:
            args.append(target)
        if confirm:
            args.append("--confirmar")
        return [*args, "--json"]
    if action.startswith("audit-"):
        return [sys.executable, "-m", "folego", "audit", action.removeprefix("audit-"), "--json"]
    if action.startswith('agent-care-'):
        argv = [sys.executable, '-m', 'folego', 'ai', action.removeprefix('agent-'), '--json']
        if confirm: argv.append('--confirmar')
        return argv
    if action.startswith('codex-render-'):
        argv = [sys.executable, '-m', 'folego', 'ai', action.removeprefix('codex-'), '--json']
        if confirm: argv.append('--confirmar')
        return argv
    if action.startswith("jobs-"):
        argv = [sys.executable, "-m", "folego", "jobs", action.removeprefix("jobs-"), "--json"]
        if action == "jobs-recover": argv.append(target)
        if confirm: argv.append("--confirmar")
        return argv
    argv = [sys.executable, "-m", "folego", "startup", action.removeprefix("startup-"), "--json"]
    if confirm:
        argv.append("--confirmar")
    return argv


class OptionsTab(QWidget):
    operation_verified = Signal(object)
    sound_preview = Signal(str)
    indicators_changed = Signal(object)
    indicator_preview_requested = Signal()
    screen_energy_requested = Signal(str)
    power_guard_requested = Signal(str)
    crash_evidence_requested = Signal(str)
    audit_changed = Signal()
    audit_history_requested = Signal()
    def __init__(self, *, jobs=None):
        super().__init__()
        self._stopped = False
        self.kernel_dialog = None
        self._audit_restricted = False
        self._audit_pending = False
        self._audit_groups = []
        self._care_sync_on_start = False
        self._care_generation = 0
        self._care_poller = None
        self._care_timer = QTimer(self)
        self._care_timer.setInterval(180000)
        self._care_timer.timeout.connect(self.sync_agent_care)
        self._desktop_options = False
        self.indicator_modes = tray_modes()
        self.ai_visibility = ai_visibility()
        self.indicator_panel = None
        self._screen_energy_state = {'enabled': False, 'message': 'Verificando o Plasma.'}
        self._power_guard_state = {'enabled': False, 'unavailable': True,
                                   'message': 'Verificando o perfil de energia.'}
        self._evidence_state = {'enabled': False, 'unavailable': True,
                                'message': 'Verificando a configuração do journal e do boot.'}
        self._cooperative_message = 'Pedido cooperativo: aguardando leitura térmica.'
        self._sound_message = 'Sons distintos por agente; alerta em 20%, fim da franquia e reposição confirmada.'
        self.jobs = jobs or TuneJobs(parent=self, argv_factory=options_argv, timeout_ms=30000)
        self.choice = QCheckBox("Iniciar Fôlego automaticamente com a sessão")
        self.choice.setChecked(True)
        self.choice.setAccessibleName("Iniciar automaticamente com a sessão, ligado por padrão")
        self.choice.clicked.connect(self.changed)
        self.status = QLabel("Ligado por padrão; aguardando verificação da configuração efetiva.")
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.verify = QPushButton("Verificar configuração")
        self.verify.clicked.connect(lambda: self.start())
        self.basic_choice = QCheckBox('Iniciar o Plasma com o básico funcional e o Fôlego')
        self.basic_choice.setChecked(True)
        self.basic_choice.setAccessibleName('Sessão básica do Plasma, ligada por padrão')
        self.basic_choice.clicked.connect(self.change_basic_session)
        self.basic_status = QLabel('Ligado por padrão; aguardando verificação.')
        self.basic_status.setTextFormat(Qt.TextFormat.PlainText)
        self.basic_status.setWordWrap(True)
        self.basic_verify = QPushButton('Verificar sessão básica')
        self.basic_verify.clicked.connect(lambda: self.jobs.run(
            'startup-basic-reconcile', '', done=self.show_basic_session))
        basic_text = QLabel('Preserva Plasma, entrada nativa, rede, áudio, energia e o Fôlego. '
                            'Adia aplicativos e serviços opcionais reconhecidos. '
                            'Widgets opcionais conhecidos mudam no próximo início do Plasma. '
                            'Desligar restaura a configuração anterior.')
        basic_text.setWordWrap(True)
        self.render_status = QLabel('Verificando a configuração de abertura do Codex.')
        self.render_status.setTextFormat(Qt.TextFormat.PlainText)
        self.render_status.setWordWrap(True)
        self.render_software = QPushButton('Usar renderização por software nas próximas aberturas')
        self.render_restore = QPushButton('Restaurar configuração anterior do Codex')
        self.render_software.setEnabled(False)
        self.render_restore.setEnabled(False)
        self.render_software.clicked.connect(lambda: self.change_rendering('software'))
        self.render_restore.clicked.connect(lambda: self.change_rendering('restore'))
        self.care_choice = QCheckBox('Orientar agentes a usar o host com cuidado')
        self.care_choice.setAccessibleName('Orientação de cuidado nos IDEs e CLIs dos agentes')
        self.care_choice.clicked.connect(self.change_agent_care)
        self.care_status = QLabel('Verificando a orientação dos agentes.')
        self.care_status.setTextFormat(Qt.TextFormat.PlainText)
        self.care_status.setWordWrap(True)
        self.care_verify = QPushButton('Verificar orientação dos agentes')
        self.care_verify.clicked.connect(lambda: self.jobs.run(
            'agent-care-reconcile', '', done=self.show_agent_care))
        care_text = QLabel('Quando ligada, procura agentes compatíveis a cada três minutos enquanto '
                          'o Fôlego está aberto e acrescenta a orientação de cuidado. Desligar retira '
                          'somente o bloco do Fôlego e preserva as demais diretrizes. Novas sessões '
                          'recebem a orientação; ela não limita recursos pelo sistema.')
        care_text.setWordWrap(True)
        self.pending = QComboBox()
        self.pending.setAccessibleName("Operações com resultado pendente")
        self.operation_id = QLineEdit()
        self.operation_id.setPlaceholderText("Cole o código da operação para consultar sem repetir")
        self.operation_id.setAccessibleName("Código da operação a verificar")
        self.operation_id.textChanged.connect(lambda text: self.reconcile.setEnabled(bool(text or self.pending.currentData())))
        self.reconcile = QPushButton("Verificar operação pendente sem repetir")
        self.reconcile.clicked.connect(self.check_operation)
        self.cancel = QPushButton("Cancelar revisão ainda não iniciada")
        self.cancel.clicked.connect(self.cancel_review)
        self.operation_status = QLabel("Nenhuma recuperação solicitada.")
        self.operation_status.setWordWrap(True)
        self.operation_status.setTextFormat(Qt.TextFormat.PlainText)
        self.retention = QLabel("Temporários próprios: ainda não consultados.")
        self.retention.setWordWrap(True)
        self.retention.setTextFormat(Qt.TextFormat.PlainText)
        self.retain = QPushButton("Reter temporários concluídos preservando conteúdo")
        self.retain.clicked.connect(lambda: self.jobs.run("jobs-retain", "", confirm=True, done=self.retained))
        self.retained_runs = QComboBox()
        self.retained_runs.setAccessibleName("Temporário retido a recuperar")
        self.recover_run_button = QPushButton("Localizar conteúdo retido para recuperação")
        self.recover_run_button.setEnabled(False)
        self.recover_run_button.clicked.connect(self.recover_run)
        self.retained_runs.currentIndexChanged.connect(
            lambda: self.recover_run_button.setEnabled(bool(self.retained_runs.currentData())))
        text = QLabel("A opção inicia o Fôlego e o monitor com seu login gráfico. "
                      "Não amplia permissões de reparo ou limpeza. Desligar impede o próximo início "
                      "e para a unit própria do monitor de entrada; o Fôlego aberto continua na tela.")
        text.setWordWrap(True)
        outer = QVBoxLayout(self)
        self.sections = QTabWidget()
        self.sections.setAccessibleName("Categorias de opções")
        self._section_layouts = {}
        for title in ("Aparência", "Sessão", "Agentes", "Energia", "Diagnóstico"):
            area = QScrollArea()
            area.setAccessibleName(title)
            area.setWidgetResizable(True)
            area.setFrameShape(QScrollArea.Shape.NoFrame)
            content = QWidget()
            layout = QVBoxLayout(content)
            layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            area.setWidget(content)
            self.sections.addTab(area, title)
            self._section_layouts[title] = layout
            if title == "Diagnóstico":
                self._diagnostics_area = area
        outer.addWidget(self.sections)

        audit_group = QGroupBox("Modo Auditor")
        audit_layout = QVBoxLayout(audit_group)
        self.audit_choice = QCheckBox("Ativar o Modo Auditor")
        self.audit_choice.clicked.connect(self.change_audit_profile)
        self.audit_status = QLabel("Guarda métricas, mudanças e falhas do host. Mantém teclado, atalhos e controle.")
        self.audit_status.setTextFormat(Qt.TextFormat.PlainText)
        self.audit_status.setWordWrap(True)
        self.audit_history = QPushButton("Abrir linha do tempo")
        self.audit_history.clicked.connect(self.audit_history_requested.emit)
        self.host_graphs = QPushButton("Gráficos do host · ao vivo e registros críticos")
        # Recording only observes: it can continue in the normal profile, where the tabs act.
        self.history_choice = QCheckBox("Manter o histórico do host também fora do Modo Auditor")
        self.history_choice.setToolTip("Grava a cada minuto RAM, swap, pressão, temperatura, disco, "
                                       "mudanças do sistema e as instâncias de cada agente (Codex, Claude). "
                                       "Não executa nenhuma ação; limite de 64 MiB.")
        self.history_choice.clicked.connect(self.change_history)
        self.history_status = QLabel()
        self.history_status.setTextFormat(Qt.TextFormat.PlainText)
        self.history_status.setWordWrap(True)
        for control in (self.audit_choice, self.audit_status, self.history_choice, self.history_status,
                        self.audit_history, self.host_graphs):
            audit_layout.addWidget(control)
        self.show_history()
        self._section_layouts["Diagnóstico"].addWidget(audit_group)
        self.kernel_button = QPushButton("Steam Deck · driver da Valve e kernel")
        self.kernel_button.setToolTip("Consultar os sensores e revisar uma mudança opcional no BigLinux")
        self.kernel_button.clicked.connect(self.show_kernel)
        self._section_layouts["Diagnóstico"].addWidget(self.kernel_button)
        self.build_theme_options()
        self.network_list = QComboBox()
        self.network_list.setAccessibleName("Redes conectadas anteriormente")
        self.network_list.currentIndexChanged.connect(self._select_network)
        self.network_exempt = QCheckBox("Dispensar o limite de 70 MB nesta rede para os agentes")
        self.network_exempt.setEnabled(False)
        self.network_exempt.clicked.connect(self._change_network)
        self.network_status = QLabel("O limite vale por padrão em todas as redes.")
        self.network_status.setTextFormat(Qt.TextFormat.PlainText)
        self.network_status.setWordWrap(True)
        self.network_refresh = QPushButton("Atualizar redes")
        self.network_refresh.clicked.connect(self._refresh_networks)
        self.startup_view_choice = QComboBox()
        self.startup_view_choice.setAccessibleName('Modo de abertura do Fôlego')
        for mode, label in STARTUP_VIEWS:
            self.startup_view_choice.addItem(label, mode)
        self._startup_view = startup_view()
        self.startup_view_choice.setCurrentIndex(self.startup_view_choice.findData(self._startup_view))
        self.startup_view_choice.currentIndexChanged.connect(self._save_startup_view)
        self.startup_view_status = QLabel(
            'O Fôlego abre na bandeja por padrão. Se ela estiver indisponível, a Central será exibida. '
            'A escolha vale na próxima abertura.')
        self.startup_view_status.setTextFormat(Qt.TextFormat.PlainText)
        self.startup_view_status.setWordWrap(True)
        for section, title, controls in (
            ("Sessão", 'Modo de abertura', (self.startup_view_choice, self.startup_view_status)),
            ("Sessão", "Início com a sessão", (self.choice, text, self.status, self.verify)),
            ("Sessão", 'Sessão básica do Plasma', (self.basic_choice, basic_text,
                                         self.basic_status, self.basic_verify)),
            ("Agentes", 'Abertura do Codex Desktop', (self.render_status, self.render_software,
                                                self.render_restore)),
            ("Agentes", 'Cuidado do host pelos agentes', (self.care_choice, care_text,
                                                self.care_status, self.care_verify)),
            ("Agentes", "Downloads dos agentes por rede", (self.network_list, self.network_exempt,
                                                self.network_status, self.network_refresh)),
            ("Diagnóstico", "Operações pendentes", (self.pending, self.operation_id, self.reconcile, self.cancel,
                                     self.operation_status)),
            ("Diagnóstico", "Temporários do Fôlego", (self.retention, self.retain, self.retained_runs,
                                       self.recover_run_button)),
        ):
            group = QGroupBox(title)
            group_layout = QVBoxLayout(group)
            for widget in controls:
                group_layout.addWidget(widget)
            self._section_layouts[section].addWidget(group)
            if controls[0] not in (self.startup_view_choice, self.choice):
                self._audit_groups.append(group)

    def show_kernel(self):
        if not self._stopped:
            if self.kernel_dialog is None:
                from .deck_kernel_dialog import DeckKernelDialog
                self.kernel_dialog = DeckKernelDialog(self)
            self.kernel_dialog.display()

    def show_audit_options(self):
        self.sections.setCurrentWidget(self._diagnostics_area)
        self._diagnostics_area.verticalScrollBar().setValue(0)

    def show_history(self):
        from ..audit_profile import history_status
        result = history_status()
        self.history_choice.setChecked(result["enabled"] is True)
        self.history_choice.setEnabled(result["ok"])
        self.history_status.setText(
            result.get("reason") or ("Histórico contínuo ligado: a linha do tempo segue gravando nos dois perfis."
                                     if result["enabled"] else
                                     "Desligado: o histórico por minuto só é gravado no Modo Auditor."))

    def change_history(self, checked):
        from ..audit_profile import configure_history
        result = configure_history(bool(checked))
        self.show_history()
        if not result["ok"]:
            self.history_status.setText(result.get("reason") or "Preferência não confirmada.")

    def change_audit_profile(self, checked):
        self._audit_pending = True
        self.audit_choice.setEnabled(False)
        self.jobs.run("audit-enable" if checked else "audit-disable", "", done=self._audit_saved)

    def _audit_saved(self, result):
        from ..audit_profile import status
        self._audit_pending = False
        self.show_audit_profile(status())
        if not (result or {}).get("ok"):
            self.audit_status.setText((result or {}).get("reason") or "Alteração sem confirmação. Confira a opção salva.")
        self.audit_changed.emit()

    def show_audit_profile(self, result):
        enabled = result["enabled"]
        self._audit_restricted = enabled is not False
        if not self._audit_pending:
            self.audit_choice.setTristate(enabled is None)
            self.audit_choice.setCheckState(Qt.CheckState.PartiallyChecked if enabled is None else
                                            Qt.CheckState.Checked if enabled else Qt.CheckState.Unchecked)
            self.audit_choice.setEnabled(enabled is not None)
            if result.get("reason"):
                self.audit_status.setText(result["reason"])
            if enabled is True:
                self.audit_status.setText("Perfil ativo. Teclado, atalhos e controle continuam disponíveis.")
            elif enabled is False:
                self.audit_status.setText("Guarda métricas, mudanças e falhas do host. Mantém teclado, atalhos e controle.")
        for group in self._audit_groups:
            group.setEnabled(not self._audit_restricted)
        self._indicator_permissions()
        if self._audit_restricted:
            self._care_timer.stop()
        elif self.care_choice.isChecked() and self.care_choice.isEnabled():
            self._care_timer.start()

    def _save_startup_view(self):
        mode = self.startup_view_choice.currentData()
        try:
            set_startup_view(mode)
        except (RuntimeError, ValueError) as error:
            with QSignalBlocker(self.startup_view_choice):
                self.startup_view_choice.setCurrentIndex(self.startup_view_choice.findData(self._startup_view))
            self.startup_view_status.setText(str(error))
            return
        self._startup_view = mode
        self.startup_view_status.setText('Preferência salva para a próxima abertura do Fôlego.')

    def build_theme_options(self):
        group = QGroupBox('Aparência · consoles clássicos')
        layout = QVBoxLayout(group)
        self.theme_choice = QComboBox()
        self.theme_choice.setAccessibleName('Tema de cores de todo o Fôlego')
        self.theme_choice.setToolTip('Aplica agora na central, widget, menus, painéis e teclado; mantém a escolha ao reabrir')
        for key, theme in THEMES.items():
            self.theme_choice.addItem(theme_swatch(theme), theme.name, key)
        self.theme_description = QLabel()
        self.theme_description.setWordWrap(True)
        self.theme_status = QLabel()
        self.theme_status.setTextFormat(Qt.TextFormat.PlainText)
        self.theme_status.setWordWrap(True)
        self.background_label = QLabel()
        self.background_slider = QSlider(Qt.Orientation.Horizontal)
        self.background_slider.setRange(0, 100)
        self.background_slider.setSingleStep(1)
        self.background_slider.setPageStep(10)
        self.background_slider.setAccessibleName('Transparência do fundo de todo o Fôlego')
        self.background_slider.setToolTip('0%: fundo opaco · 100%: sem fundo. Textos, ícones e contornos continuam visíveis.')
        self._transparency_origin = TOKENS.transparency
        self.background_slider.sliderPressed.connect(self._transparency_pressed)
        self.background_slider.sliderReleased.connect(self._transparency_released)
        self.background_slider.valueChanged.connect(self._transparency_changed)
        hint = QLabel('Uma escolha para todas as telas. As cores de alerta mantêm o significado: '
                      'verde disponível, âmbar atenção e vermelho crítico, acompanhadas de texto.')
        hint.setWordWrap(True)
        opacity_hint = QLabel('0% opaco · 100% sem fundo. Mantém textos, ícones, teclas e indicadores; ajuste ao fundo da sua tela.')
        opacity_hint.setWordWrap(True)
        for widget in (self.theme_choice, self.theme_description, self.background_label,
                       self.background_slider, opacity_hint, hint, self.theme_status): layout.addWidget(widget)
        self._section_layouts["Aparência"].addWidget(group)
        self.sync_theme()
        on_theme_change(self, self.sync_theme)
        self.theme_choice.currentIndexChanged.connect(self.change_theme)

    def sync_theme(self):
        with QSignalBlocker(self.theme_choice):
            self.theme_choice.setCurrentIndex(self.theme_choice.findData(TOKENS.key))
        with QSignalBlocker(self.background_slider):
            self.background_slider.setValue(TOKENS.transparency)
        self.background_label.setText(f'Transparência do fundo · {TOKENS.transparency}%')
        self.theme_description.setText(THEMES[TOKENS.key].description)
        from PySide6.QtWidgets import QApplication
        self.theme_status.setText(QApplication.instance().property('folego_theme_error') or
                                 'Aplicado em todas as telas · escolha salva ao selecionar.')

    def change_theme(self, index):
        if self._stopped: return
        try:
            choose_theme(self.theme_choice.itemData(index))
        except (ValueError, RuntimeError) as exc:
            self.sync_theme()
            self.theme_status.setText(str(exc))

    def _transparency_pressed(self):
        self._transparency_origin = TOKENS.transparency

    def _transparency_changed(self, value):
        if self._stopped: return
        if self.background_slider.isSliderDown():
            # Drag previews contain no configuration I/O. Save once on release.
            apply_theme(theme_id=TOKENS.key, transparency=value)
        else:
            self._transparency_origin = TOKENS.transparency
            self._transparency_released()

    def _transparency_released(self):
        if self._stopped: return
        try:
            choose_transparency(self.background_slider.value())
        except (ValueError, RuntimeError) as exc:
            apply_theme(theme_id=TOKENS.key, transparency=self._transparency_origin)
            self.sync_theme()
            self.theme_status.setText(str(exc))

    def showEvent(self, event):
        super().showEvent(event)
        self.build_desktop_options()
        self._refresh_networks()

    def _refresh_networks(self):
        if not self._stopped and self.network_refresh.isEnabled():
            self._network_request("status")

    def _select_network(self):
        row = self.network_list.currentData()
        self.network_exempt.setEnabled(bool(row))
        self.network_exempt.setChecked(bool(row and row["exempt"]))

    def _change_network(self, checked):
        row = self.network_list.currentData()
        if row and not self._stopped and not self._audit_restricted:
            self._network_request("exempt" if checked else "restrict", row["uuid"])

    def _network_request(self, action, key=""):
        for control in (self.network_list, self.network_exempt, self.network_refresh):
            control.setEnabled(False)
        self.network_status.setText("Consultando redes…")
        self.jobs.run("downloads-" + action, key, confirm=bool(key), done=self._show_networks)

    def _show_networks(self, result):
        if self._stopped:
            return
        result = result or {}
        selected = (self.network_list.currentData() or {}).get("uuid")
        with QSignalBlocker(self.network_list):
            self.network_list.clear()
            for row in sorted(result.get("networks", []), key=lambda r: not r["current"]):
                label = f"{row['name']} · {row['kind']} · {row['uuid'][:8]}"
                if row["current"]:
                    label += " · atual"
                if row["exempt"]:
                    label += " · exceção"
                self.network_list.addItem(label, row)
                if row["uuid"] == selected:
                    self.network_list.setCurrentIndex(self.network_list.count() - 1)
        self.network_list.setEnabled(bool(self.network_list.count()))
        self.network_refresh.setEnabled(True)
        self._select_network()
        self.network_status.setText(result.get("message") or result.get("reason") or
                                    "Consulta inconclusiva. Atualize antes de repetir.")

    def _indicator_permissions(self):
        if self.indicator_panel is not None:
            self.indicator_panel.permissions(
                sound=self.sound_choice.checkState() == Qt.CheckState.Checked,
                restricted=self._audit_restricted)

    def _indicators_changed(self, modes):
        if not self._stopped:
            self.indicator_modes = modes
            self.ai_visibility = self.indicator_panel.visibility
            self.indicators_changed.emit(modes)

    def show_indicators(self):
        self.build_desktop_options()
        area = self.sections.widget(0)
        self.sections.setCurrentWidget(area)
        area.ensureWidgetVisible(self.indicator_panel, 0, 6)

    def build_desktop_options(self):
        if self._desktop_options: return
        from .desktop_preferences import enabled, set_enabled, SHOW_IN_CAPTURE, SOUNDS, RAISE_VOLUME
        from .indicator_options import IndicatorOptions
        self._desktop_options = True
        group = QGroupBox('Captura e avisos sonoros')
        layout = QVBoxLayout(group)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.capture_choice = QCheckBox('Incluir widget flutuante no print')
        self.sound_choice = QCheckBox('Avisos sonoros de agentes, franquia, bateria e bandeja')
        self.volume_choice = QCheckBox('Elevar o volume a 85% ou mais, exceto nos alarmes da bandeja')
        self.sound_status = QLabel(self._sound_message)
        self.sound_status.setTextFormat(Qt.TextFormat.PlainText)
        self.sound_status.setWordWrap(True)
        def changed(key, checked):
            try: set_enabled(key, checked)
            except RuntimeError as exc:
                self.sound_feedback(str(exc))
                if key == SOUNDS:
                    self.sound_choice.setCheckState(Qt.CheckState.PartiallyChecked)
            if key == SOUNDS:
                self._indicator_permissions()
        for control, key in ((self.capture_choice, SHOW_IN_CAPTURE), (self.sound_choice, SOUNDS), (self.volume_choice, RAISE_VOLUME)):
            try: control.setChecked(enabled(key))
            except ValueError as exc:
                control.setTristate(True); control.setCheckState(Qt.CheckState.PartiallyChecked)
                self.sound_feedback(str(exc))
            control.clicked.connect(lambda checked=False, k=key: changed(k, checked))
            layout.addWidget(control)
        hint = QLabel('Desmarque a opção de print para ocultar o widget ao capturar pelo Fôlego. '
                      'Ele retorna quando você fecha o Spectacle. Alterações de volume feitas por você durante um som são preservadas.')
        hint.setWordWrap(True); layout.addWidget(hint)
        preview = QHBoxLayout()
        self.sound_kind = QComboBox()
        for key, text in (('codex', 'Codex · entrega concluída'), ('web', 'Codex Web · entrega concluída'),
                          ('claude', 'Claude · entrega concluída'), ('grok', 'Grok · entrega concluída'),
                          ('low', 'Atenção · 20% restantes'), ('empty', 'Franquia esgotada'), ('restored', 'Franquia disponível novamente'),
                          ('reset', 'Reset disponível ou perto de vencer'),
                          ('battery-75', 'Bateria · 75%'), ('battery-50', 'Bateria · 50%'),
                          ('battery-25', 'Bateria · 25%'), ('battery-10', 'Bateria · 10%')):
            self.sound_kind.addItem(text, key)
        self.sound_kind.setAccessibleName('Som para testar')
        self.test_sound = QPushButton('Testar som')
        self.test_sound.clicked.connect(lambda: self.sound_preview.emit(self.sound_kind.currentData()))
        preview.addWidget(self.sound_kind, 1); preview.addWidget(self.test_sound)
        layout.addLayout(preview); layout.addWidget(self.sound_status)
        self.indicator_panel = IndicatorOptions(self.indicator_modes, self.ai_visibility)
        self.indicator_panel.changed.connect(self._indicators_changed)
        self.indicator_panel.preview_requested.connect(self.indicator_preview_requested)
        self.indicator_panel.test_requested.connect(lambda: self.sound_preview.emit("indicator"))
        self._indicator_permissions()
        self._section_layouts["Aparência"].addWidget(self.indicator_panel)
        self._section_layouts["Aparência"].addWidget(group)
        screen_group = QGroupBox('Economia da tela · Steam Deck')
        screen_layout = QVBoxLayout(screen_group)
        self.screen_energy_choice = QCheckBox('Apagar a tela interna após inatividade')
        self.screen_energy_choice.setAccessibleName('Economia da tela interna, desligada até ativar')
        self.screen_energy_choice.setEnabled(False)
        self.screen_energy_choice.clicked.connect(
            lambda checked: self.screen_energy_requested.emit('enable' if checked else 'disable'))
        self.screen_energy_status = QLabel('Verificando o Plasma; economia desligada até ativar.')
        self.screen_energy_status.setTextFormat(Qt.TextFormat.PlainText)
        self.screen_energy_status.setWordWrap(True)
        screen_hint = QLabel('Na bateria: 2 minutos. Na tomada sem dock: 3 minutos. '
                             'Movimento, uma entrega confirmada ou alerta térmico reacende a tela. '
                             'Jogo em tela cheia pausa a economia. Com monitor externo ativo, '
                             'o Plasma desloca as janelas e o Fôlego desativa só a tela interna. '
                             'O Plasma pode manter '
                             'a tela acesa quando outro aplicativo inibe a ociosidade.')
        screen_hint.setWordWrap(True)
        screen_layout.addWidget(self.screen_energy_choice)
        screen_layout.addWidget(self.screen_energy_status)
        screen_layout.addWidget(screen_hint)
        self._section_layouts["Energia"].addWidget(screen_group)
        power_group = QGroupBox('Bateria · perfil de energia')
        power_layout = QVBoxLayout(power_group)
        self.power_guard_choice = QCheckBox('Reduzir o perfil de energia quando a voltagem cair')
        self.power_guard_choice.setAccessibleName('Guarda de perfil de energia por voltagem')
        self.power_guard_choice.setEnabled(False)
        self.power_guard_choice.clicked.connect(
            lambda checked: self.power_guard_requested.emit('enable' if checked else 'disable'))
        self.power_guard_status = QLabel('Verificando o perfil de energia.')
        self.power_guard_status.setTextFormat(Qt.TextFormat.PlainText)
        self.power_guard_status.setWordWrap(True)
        power_hint = QLabel('Na descarga: voltagem em atenção pede o perfil equilibrado; crítica pede '
                            'economia. O perfil anterior volta quando o carregador é conectado, se '
                            'você não o tiver trocado. Nenhum aplicativo é fechado.')
        power_hint.setWordWrap(True)
        for widget in (self.power_guard_choice, self.power_guard_status, power_hint):
            power_layout.addWidget(widget)
        self._section_layouts["Energia"].addWidget(power_group)
        evidence_group = QGroupBox('Evidência de cortes · diagnóstico')
        evidence_layout = QVBoxLayout(evidence_group)
        self.evidence_choice = QCheckBox('Guardar evidência de cortes abruptos')
        self.evidence_choice.setAccessibleName('Evidência de cortes: journal maior e kernel com diagnóstico')
        self.evidence_choice.setEnabled(False)
        self.evidence_choice.clicked.connect(
            lambda checked: self._request_evidence('enable' if checked else 'disable'))
        self.evidence_status = QLabel('Verificando a configuração do journal e do boot.')
        self.evidence_status.setTextFormat(Qt.TextFormat.PlainText)
        self.evidence_status.setWordWrap(True)
        evidence_hint = QLabel('Mantém até 500 MB de journal gravado a cada 15 s e inicia o kernel '
                               'sem nomce, nowatchdog, nosoftlockup e tsc=nowatchdog, para que um '
                               'corte deixe erro de máquina ou travamento registrado. Pede a senha de '
                               'administrador, reinicia o journald e regenera o GRUB; o kernel muda '
                               'no próximo boot. Desligar remove os dois arquivos do Fôlego.')
        evidence_hint.setWordWrap(True)
        for widget in (self.evidence_choice, self.evidence_status, evidence_hint):
            evidence_layout.addWidget(widget)
        self._section_layouts["Diagnóstico"].insertWidget(1, evidence_group)
        for effect_group in (screen_group, power_group, evidence_group, group):
            self._audit_groups.append(effect_group)
            effect_group.setEnabled(not self._audit_restricted)
        self.show_power_guard(self._power_guard_state)
        self.show_screen_energy(self._screen_energy_state)
        self.show_crash_evidence(self._evidence_state)
        self.cooperative_status = QLabel(self._cooperative_message)
        self.cooperative_status.setTextFormat(Qt.TextFormat.PlainText)
        self.cooperative_status.setWordWrap(True)
        screen_layout.addWidget(self.cooperative_status)

    def show_power_guard(self, state):
        self._power_guard_state = state
        if self._stopped or not self._desktop_options: return
        from PySide6.QtCore import QSignalBlocker
        with QSignalBlocker(self.power_guard_choice):
            self.power_guard_choice.setChecked(bool(state.get('enabled')))
        self.power_guard_choice.setEnabled(not state.get('unavailable', False))
        self.power_guard_status.setText(state.get('message', 'Estado do perfil desconhecido'))

    def _request_evidence(self, action):
        self.evidence_choice.setEnabled(False)
        self.evidence_status.setText('Aguardando a senha de administrador e a confirmação dos arquivos.')
        self.crash_evidence_requested.emit(action)

    def show_crash_evidence(self, state):
        self._evidence_state = state
        if self._stopped or not self._desktop_options: return
        from PySide6.QtCore import QSignalBlocker
        with QSignalBlocker(self.evidence_choice):
            self.evidence_choice.setChecked(bool(state.get('enabled')))
        self.evidence_choice.setEnabled(not state.get('unavailable', False))
        self.evidence_status.setText(state.get('message', 'Estado desconhecido'))

    def crash_evidence_error(self, message):
        self._evidence_state = {'enabled': False, 'unavailable': True, 'message': message}
        if self._stopped or not self._desktop_options: return
        self.evidence_choice.setEnabled(False)
        self.evidence_status.setText(message)

    def show_screen_energy(self, state):
        self._screen_energy_state = state
        if self._stopped or not self._desktop_options: return
        from PySide6.QtCore import QSignalBlocker
        with QSignalBlocker(self.screen_energy_choice):
            self.screen_energy_choice.setChecked(bool(state.get('enabled')))
        self.screen_energy_choice.setEnabled(bool(state.get('enabled')) or not state.get('unknown', False))
        self.screen_energy_status.setText(state.get('message', 'Estado da tela desconhecido'))

    def screen_energy_error(self, message):
        self._screen_energy_state = {'enabled': False, 'unknown': True, 'message': message}
        if self._stopped or not self._desktop_options: return
        self.screen_energy_choice.setEnabled(False)
        self.screen_energy_status.setText(message)

    def show_cooperative_state(self, state):
        self._cooperative_message = state.get('message', 'Pedido cooperativo sem confirmação')
        if self._desktop_options: self.cooperative_status.setText(self._cooperative_message)

    def cooperative_error(self, message):
        self._cooperative_message = 'Pedido cooperativo indisponível: ' + message
        if self._desktop_options: self.cooperative_status.setText(self._cooperative_message)

    def sound_feedback(self, message):
        if self._stopped: return
        self._sound_message = message
        if self._desktop_options: self.sound_status.setText(message)

    def start(self, *, sync=False):
        if self._stopped: return
        if self._audit_restricted:
            self.choice.setEnabled(False)
            self.jobs.run("startup-status", "", done=self.done)
            return
        self._care_sync_on_start = sync
        self.jobs.run('agent-care-status', '', done=self.show_agent_care)
        self.choice.setEnabled(False)
        self.jobs.run("startup-sync" if sync else "startup-status", "", done=self.done)
        if sync:
            self.basic_choice.setEnabled(False)
        else:
            self.jobs.run('startup-basic-status', '', done=self.show_basic_session)
        self.jobs.run("review-pending", "", done=self.show_pending)
        self.jobs.run("jobs-status", "", done=self.show_retention)
        self.jobs.run('codex-render-status', '', done=self.show_rendering)

    def change_rendering(self, mode):
        self.render_software.setEnabled(False)
        self.render_restore.setEnabled(False)
        self.jobs.run('codex-render-' + mode, '', confirm=True, done=self.show_rendering)

    def change_basic_session(self, checked):
        self.basic_choice.setEnabled(False)
        self.jobs.run('startup-basic-enable' if checked else 'startup-basic-disable',
                      '', confirm=True, done=self.show_basic_session)

    def show_basic_session(self, payload):
        if self._stopped: return
        payload = payload or {}
        known = type(payload.get('enabled')) is bool
        if known:
            with QSignalBlocker(self.basic_choice):
                self.basic_choice.setChecked(payload['enabled'])
        self.basic_choice.setEnabled(known and payload.get('state') not in ('unknown', 'conflict'))
        text = payload.get('message') or payload.get('reason') or 'Configuração desconhecida; preservada.'
        if payload.get('targets'):
            text += '\nItens adiados: ' + ', '.join(payload['targets'])
        if payload.get('preserved'):
            text += '\nItens sem classificação, preservados: ' + ', '.join(payload['preserved'])
        if payload.get('kept'):
            text += '\nMantidos ligados por escolha sua: ' + ', '.join(payload['kept'])
        widgets = payload.get('widgets') or {}
        if widgets.get('message'):
            text += '\n' + widgets['message']
        if widgets.get('targets'):
            text += ' ' + ', '.join(widgets['targets'])
        if payload.get('operation_id'):
            text += '\nOperação: ' + payload['operation_id']
        self.basic_status.setText(text)

    def show_rendering(self, payload):
        if self._stopped: return
        payload = payload or {}
        state = payload.get('state')
        self.render_status.setText(payload.get('message') or payload.get('reason')
                                   or 'Configuração indisponível; arquivo preservado.')
        self.render_status.setText(self.render_status.text() + '\n'
                                  + 'Vale nas próximas aberturas pelo launcher do Codex Desktop; '
                                    'o launcher Web separado não é alterado. Aplicativos e tarefas continuam abertos.')
        if payload.get('operation_id'):
            self.render_status.setText(self.render_status.text() + '\nOperação: '
                                       + str(payload['operation_id']))
        self.render_software.setEnabled(state in ('unchanged', 'software')
                                       and payload.get('can_apply') is True)
        self.render_restore.setEnabled(state in ('software', 'pending')
                                      and payload.get('can_restore') is True
                                      and bool(payload.get('operation_id')))

    def show_pending(self, payload):
        if self._stopped: return
        self.pending.clear()
        rows = (payload or {}).get("pending")
        if not isinstance(rows, list):
            self.pending.addItem("Consulta de operações indisponível", None)
            self.reconcile.setEnabled(False)
            self.cancel.setEnabled(False)
            return
        for row in rows:
            self.pending.addItem(row["action"] + " · " + row["operation_id"], row["operation_id"])
        self.reconcile.setEnabled(bool(rows or self.operation_id.text().strip()))
        self.cancel.setEnabled(bool(rows))
        if not rows:
            self.pending.addItem("Nenhuma revisão/operação pendente", None)

    def check_operation(self):
        key = self.operation_id.text().strip() or self.pending.currentData()
        if key:
            self.jobs.run("review-reconcile", key, done=lambda result: self.operation_result(key, result))

    def cancel_review(self):
        key = self.pending.currentData()
        if key:
            self.jobs.run("review-cancel", key, confirm=True, done=lambda result: self.operation_result(key, result))

    def operation_result(self, key, payload):
        if not payload or payload.get("operation_id") != key:
            payload = {"outcome": "desconhecido", "operation_id": key,
                       "reason": "resposta ausente ou de outro código; não repetir a operação"}
        self.retained(payload)

    def show_retention(self, payload):
        if self._stopped: return
        value = payload or {}
        self.retained_runs.clear()
        for row in value.get("retained_runs", []):
            self.retained_runs.addItem(row["name"] + " · " + row["state"],
                                      row["name"] if row["state"] == "complete" else None)
        self.recover_run_button.setEnabled(bool(self.retained_runs.currentData()))
        if "runs" in value:
            self.retention.setText(f"Temporários próprios: {value['runs']}/{value['limit']} ativos · "
                                   f"{value.get('retained_count', 0)} retidos · " + str(value.get("archive", "")))
        else:
            self.retention.setText("Retenção desconhecida: " + str(value.get("reason", "resposta ausente")))

    def recover_run(self):
        run_id = self.retained_runs.currentData()
        if run_id:
            self.jobs.run("jobs-recover", run_id, done=self.retained)

    def retained(self, payload):
        if self._stopped: return
        self.operation_status.setText(str((payload or {}).get("outcome", "")) + " · " +
                                     str((payload or {}).get("path") or
                                         (payload or {}).get("reason", "resultado desconhecido; verificar novamente")))
        if (payload or {}).get("operation_id"):
            if payload.get("outcome") in ("sucesso", "recusa", "cancelamento"):
                self.operation_verified.emit(payload)
            self.jobs.run("review-pending", "", done=self.show_pending)
        if "archived" in (payload or {}):
            self.jobs.run("jobs-status", "", done=self.show_retention)

    def sync_agent_care(self):
        if self._stopped or getattr(self.jobs, 'in_flight', 0): return
        if self._care_poller is None:
            from .workers import Poller
            from ..actions.agent_guidelines import AgentGuidelines
            self._care_poller = Poller(lambda: AgentGuidelines().configure(),
                                       parent=self, offload=True)
            self._care_poller.snapshot_ready.connect(self._care_auto_done)
            self._care_poller.error.connect(self._care_auto_failed)
        if self._care_poller._inflight: return
        self._care_poll_generation = self._care_generation
        self._care_poller.request()

    def _care_auto_done(self, payload):
        self._care_poller.pause()
        if not self._stopped and self._care_poll_generation == self._care_generation:
            self.show_agent_care(payload)

    def _care_auto_failed(self, message):
        self._care_poller.pause()
        if self._stopped or self._care_poll_generation != self._care_generation: return
        self.care_status.setText(message + '\nOrientação preservada; verificar antes de repetir.')
        if not message.startswith('CoordinatorBusy:'):
            self._care_timer.stop()

    def change_agent_care(self, checked):
        if self._stopped: return
        self._care_generation += 1
        self.care_choice.setEnabled(False)
        self.jobs.run('agent-care-enable' if checked else 'agent-care-disable',
                      '', confirm=True, done=self.show_agent_care)

    def show_agent_care(self, payload):
        if self._stopped: return
        payload = payload or {}
        enabled = payload.get('enabled')
        if type(enabled) is bool:
            self.care_choice.setTristate(False)
            self.care_choice.setChecked(enabled)
        else:
            self.care_choice.setTristate(True)
            self.care_choice.setCheckState(Qt.CheckState.PartiallyChecked)
        self.care_choice.setEnabled(type(enabled) is bool)
        self.care_status.setText(payload.get('message') or payload.get('reason') or
                                 'Resultado desconhecido; diretrizes preservadas.')
        if payload.get('operation_id'):
            self.care_status.setText(self.care_status.text() + '\nOperação: ' + str(payload['operation_id']))
        if enabled is True and not self._audit_restricted and payload.get('state') not in ('pending', 'conflict'):
            self._care_timer.start()
        else:
            self._care_timer.stop()

    def changed(self, checked):
        if self._stopped: return
        self.choice.setEnabled(False)
        self.jobs.run("startup-enable" if checked else "startup-disable", "", confirm=True, done=self.done)

    def done(self, payload):
        if self._stopped: return
        if isinstance((payload or {}).get('basic_session'), dict):
            self.show_basic_session(payload['basic_session'])
        self._start_agent_care()
        self.choice.setEnabled(True)
        if type((payload or {}).get("enabled")) is bool:
            self.choice.setTristate(False)
            self.choice.setChecked(payload["enabled"])
        else:
            self.choice.setTristate(True)
            self.choice.setCheckState(Qt.CheckState.PartiallyChecked)
            self.choice.setEnabled(False)
        if payload and "effective" in payload:
            self.status.setText("Preferência: " + ("ligada" if payload["enabled"] else "desligada") +
                                " · autostart: " + ("configurado" if payload["configured"] else "ainda não configurado") +
                                " · monitor: " + str(payload.get("service", {}).get("state", "desconhecido")) +
                                " · monitor no login: " + ("ligado" if payload.get("service", {}).get("enabled") else "não comprovado/desligado") +
                                (" · " + payload["reason"] if payload.get("reason") else ""))
        else:
            self.status.setText(str((payload or {}).get("outcome", "desconhecido")) + " · " +
                                str((payload or {}).get("reason", "resposta não comprovada; verificar novamente")))

    def _start_agent_care(self):
        if self._care_sync_on_start:
            self._care_sync_on_start = False
            self.sync_agent_care()

    def stop(self):
        if self.kernel_dialog is not None:
            self.kernel_dialog.stop()
        self._care_timer.stop()
        self._care_generation += 1
        if self._care_poller is not None:
            self._care_poller.stop()
        self._stopped = True
        self.jobs.shutdown()

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)
