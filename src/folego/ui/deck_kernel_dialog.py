"""One-shot driver inspection and explicit kernel review outside the Qt thread."""
from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QVBoxLayout)

from .workers import Poller


def _run(action, key):
    from ..actions.deck_kernel import execute
    return execute(action, key)


class DeckKernelDialog(QDialog):
    def __init__(self, parent=None, *, run=_run):
        super().__init__(parent)
        self.setWindowTitle("Fôlego · Driver da Valve e kernel")
        area = self.screen().availableGeometry()
        self.resize(min(684, area.width()-40), min(470, area.height()-40))
        self._run = run
        self._worker = self._offer = self._pending = None
        self._expires = QTimer(self)
        self._expires.setSingleShot(True)
        self._expires.timeout.connect(self._expired)
        self.title = QLabel()
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setWordWrap(True)
        self.report = QPlainTextEdit()
        self.report.setReadOnly(True)
        self.report.setAccessibleName("Diagnóstico da Valve, revisão e recibo")
        self.consent = QCheckBox("Salvei o trabalho e autorizo somente a operação descrita acima.")
        self.consent.toggled.connect(self._enable)
        self.refresh = QPushButton("Consultar")
        self.review = QPushButton("Revisar kernel")
        self.restore = QPushButton("Revisar retorno")
        self.verify = QPushButton("Conferir com Polkit")
        self.verify.setToolTip("Verificar o resultado preservado sem repetir a instalação ou alterar o GRUB")
        self.apply = QPushButton()
        self.dismiss = QPushButton("Fechar")
        self.refresh.clicked.connect(lambda: self._request("status"))
        self.review.clicked.connect(lambda: self._request("plan"))
        self.restore.clicked.connect(lambda: self._request("plan-restore"))
        self.verify.clicked.connect(lambda: self._request("reconcile", self._pending))
        self.apply.clicked.connect(self._apply)
        self.dismiss.clicked.connect(self.reject)
        controls = QHBoxLayout()
        for button in (self.refresh, self.review, self.restore, self.verify, self.apply, self.dismiss):
            button.setAutoDefault(False)
            controls.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.report, 1)
        layout.addWidget(self.consent)
        layout.addLayout(controls)
        self._clear()

    def display(self):
        if not self.isVisible() and not self._worker:
            self._request("status")
        self.show()
        self.raise_()
        self.activateWindow()

    def _clear(self):
        self._expires.stop()
        self._offer = self._pending = None
        self.consent.setChecked(False)
        self.apply.setEnabled(False)
        for control in (self.review, self.restore, self.verify, self.apply, self.consent):
            control.hide()

    def _enable(self, checked):
        self.apply.setEnabled(bool(checked and self._offer and not self._worker))

    def _expired(self):
        self._clear()
        self.title.setText("Revisão vencida. Consulte o estado novamente.")

    def _apply(self):
        if self._offer and self.consent.isChecked() and self._expires.isActive():
            self._request("apply", self._offer)

    def _request(self, action, key=None):
        if self._worker:
            return
        self._clear()
        self.refresh.setEnabled(False)
        self.dismiss.setEnabled(action not in ("apply", "reconcile"))
        if action in ("apply", "reconcile"):
            self.title.setText("Aguarde a conferência do host e as solicitações do Polkit. Não desligue.")
            self.report.setPlainText(f"Operação {key}\nA verificação pode levar alguns minutos. "
                                     "Se a janela fechar, consulte o recibo antes de prosseguir.")
        else:
            self.title.setText("Consultando o host sem alterar o kernel ou o GRUB…")
            self.report.clear()
        worker = self._worker = Poller(partial(self._run, action, key), offload=True, parent=self,
                                       drain_ms=125 if key else 50)
        worker.snapshot_ready.connect(partial(self._show, action))
        worker.error.connect(lambda _: self._show(action, None))
        worker.request()

    def _show(self, action, data):
        self.stop()
        self.dismiss.setEnabled(True)
        self.refresh.setEnabled(True)
        if not isinstance(data, dict) or not data.get("message"):
            data = {"message": "Resposta incompleta. Consulte o recibo antes de tentar novamente."}
        self.report.setPlainText(data["message"])
        if data.get("ok") is not True:
            self.title.setText("Operação sem confirmação")
            return
        if action == "status":
            self.title.setText("Driver da Valve · diagnóstico somente de leitura")
            self.review.setVisible(data.get("can_plan") is True)
            self.restore.setVisible(data.get("can_restore") is True)
            if data.get("pending") and data.get("receipt"):
                self._pending = data["receipt"]["id"]
                self.verify.show()
        elif action in ("plan", "plan-restore"):
            labels = {"install": "Instalar e definir padrão", "restore": "Restaurar padrão",
                      "select": "Definir padrão"}
            if data.get("id") and data.get("operation") in labels:
                self.title.setText("Revise a mudança de inicialização · válida por 10 minutos")
                self._offer = data["id"]
                self.consent.show()
                self.apply.setText(labels[data["operation"]])
                self.apply.show()
                self._expires.start(600_000)
        else:
            self.title.setText("Resultado da operação")
            self.report.appendPlainText("\nRecibo · " + data["id"])

    def stop(self):
        self._clear()
        if self._worker:
            self._worker.stop()
            self._worker.deleteLater()
            self._worker = None

    def reject(self):
        if self.dismiss.isEnabled():
            self.stop()
            super().reject()
