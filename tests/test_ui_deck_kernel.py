"""There is no polling, persisted install preference or real boot operation."""
from threading import get_ident
import time

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from folego.ui.deck_kernel_dialog import DeckKernelDialog


def wait(dialog):
    until = time.monotonic() + 4
    while dialog._worker is not None and time.monotonic() < until:
        QTest.qWait(15)
    assert dialog._worker is None


def test_review_is_one_use_off_thread_and_enter_never_accepts_it(qapp):
    calls = []
    main = get_ident()
    def run(action, key):
        calls.append((action, key, get_ident()))
        if action == "status":
            return {"ok": True, "message": "Driver ausente", "can_plan": True}
        if action == "plan":
            return {"ok": True, "message": "Revisar o kernel", "id": "a"*32, "operation": "install"}
        return {"ok": True, "message": "Concluído", "id": key}
    dialog = DeckKernelDialog(run=run)
    try:
        assert calls == []
        dialog.resize(684, 440)
        dialog.display()
        wait(dialog)
        assert dialog.review.isVisible() and not dialog.consent.isVisible()
        dialog.review.click()
        wait(dialog)
        assert not dialog.apply.isEnabled() and not dialog.consent.isChecked()
        QTest.keyClick(dialog, Qt.Key.Key_Return)
        dialog.apply.click()
        assert len(calls) == 2
        dialog.consent.click()
        assert dialog.apply.isEnabled() and dialog.width() <= 690
        dialog.apply.click()
        dialog.apply.click()
        wait(dialog)
        assert [(a, k) for a, k, _ in calls] == [("status", None), ("plan", None), ("apply", "a"*32)]
        assert all(t != main for _, _, t in calls)
        assert not dialog.consent.isChecked() and dialog.apply.isHidden()
        assert "Recibo" in dialog.report.toPlainText()
    finally:
        dialog.stop()
        dialog.close()


def test_blocked_and_uncertain_offer_only_consultation(qapp):
    calls = []
    def run(action, key):
        calls.append((action, key))
        return {"ok": True, "message": "A conferir", "receipt": {"id": "a"*32}, "pending": True}
    dialog = DeckKernelDialog(run=run)
    try:
        dialog.display()
        wait(dialog)
        assert dialog.verify.isVisible() and not dialog.apply.isEnabled()
        assert dialog.review.isHidden() and dialog.restore.isHidden()
        assert calls == [("status", None)]
        dialog._show("plan", {"ok": False, "message": "Bloqueado"})
        assert dialog.verify.isHidden() and dialog.consent.isHidden()
    finally:
        dialog.stop()
        dialog.close()


def test_no_consent_kept_across_restore_decisions(qapp):
    def run(action, key):
        if action == "status":
            return {"ok": True, "message": "Retorno disponível", "can_restore": True}
        return {"ok": True, "message": "Revisão", "id": "a"*32, "operation": "restore"}
    dialog = DeckKernelDialog(run=run)
    try:
        dialog.display()
        wait(dialog)
        dialog.restore.click()
        wait(dialog)
        assert dialog.apply.text() == "Restaurar padrão"
        dialog.consent.click()
        dialog._expired()
        assert not dialog.consent.isChecked() and not dialog.apply.isEnabled()
    finally:
        dialog.stop()
        dialog.close()
