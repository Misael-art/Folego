import copy
import time

from folego.ui.accessibility_tab import AccessibilityTab, access_argv
from folego.orchestration.models import ActionPlan, ResourceIdentity


def sample():
    plan = ActionPlan("accessibility.enable-input", ResourceIdentity.entry("device"),
                      {"name": "USB Keyboard"}).to_dict()
    return {"schema": 1, "mono": time.monotonic(), "backend": "kwin", "policy": {"enabled": False},
            "cards": [{"key": "keyboard", "state": "degraded", "detail": "desabilitado"}],
            "plans": [plan], "pending_operations": [], "blockers": []}


class Jobs:
    def __init__(self, response=None):
        self.calls = []
        self.response = response
    def run(self, action, target, *, confirm=False, done):
        self.calls.append((action, target, confirm))
        if self.response is not None:
            done(self.response)
    def shutdown(self):
        pass


def test_panel_explains_capabilities_and_unknown_sources_without_green_defaults(qapp):
    view = AccessibilityTab(jobs=Jobs())
    view.show_report(sample())
    assert "Revisão necessária" in view.cards["keyboard"].text()
    assert "Desconhecido" in view.cards["touch"].text()
    view.show_error("compositor absent")
    assert not view.repair_button.isEnabled()
    assert all("Desconhecido" in label.text() for label in view.cards.values())


def test_profile_fault_is_shown_separately_from_old_input_blocker(qapp):
    view = AccessibilityTab(jobs=Jobs())
    value = sample()
    value.update(cards=[{"key": "touchpad", "state": "degraded",
                         "detail": "Steam: perfil Gamepad no desktop; recuperação automática após nova confirmação"},
                        {"key": "microphone", "state": "degraded",
                         "detail": "Pro Audio ativo; preferência do responsável externo diverge"}],
                 desktop_profiles={"touchpad": {"state": "fault"}, "microphone": {"state": "fault"}},
                 plans=[], blockers=["operação antiga de toque incerta"])
    view.show_report(value)
    assert "perfil Gamepad" in view.cards["touchpad"].text()
    assert "preferência do responsável" in view.cards["microphone"].text()
    assert "Entrada KWin aguardando" in view.providers.text()
    assert "Steam/microfone têm guarda independente" in view.providers.text()
    view.stop()


def test_parent_retains_plan_id_after_timeout_and_refresh_cannot_allow_repeat(qapp):
    jobs = Jobs({"outcome": "desconhecido", "reason": "timeout"})
    value = sample()
    view = AccessibilityTab(jobs=jobs, inspect_fn=lambda: value, confirm_fn=lambda *a: True)
    view.show_report(value)
    view.repair_selected()
    assert view._pending == value["plans"][0]["operation_id"]
    assert "não repetir" in view.status.text()
    view.show_report(value)
    assert not view.repair_button.isEnabled() and view.reconcile_button.isEnabled()
    view.repair_selected()
    assert len(jobs.calls) == 1
    view.stop()


def test_stale_cards_invalidate_repair_and_keep_last_result_visible(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *a: True)
    value = sample(); value["mono"] -= 30
    view.show_report(value)
    view.repair_selected()
    assert not jobs.calls and "antiga" in view.status.text()
    assert not view.repair_button.isEnabled()


def test_manual_cancel_and_waiting_owner_never_issue_mutation(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *a: False)
    view.show_report(sample()); view.repair_selected()
    assert not jobs.calls
    value = sample(); value.update(plans=[], blockers=["Other app repairing"])
    view.show_report(value)
    assert not view.repair_button.isEnabled() and "Other app" in view.providers.text()


def test_reconciliation_uses_same_id_and_explicit_settings_are_separate(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *a: True)
    view._pending = "original"
    view.reconcile()
    assert jobs.calls == [("accessibility-reconcile", "original", False)]
    assert access_argv("accessibility-repair", '{"operation_id":"original"}', True)[-3:] == [
        "--plan", '{"operation_id":"original"}', "--confirmar"]


def test_unknown_protocol_or_wrong_operation_never_clears_pending_id(qapp):
    view = AccessibilityTab(jobs=Jobs())
    view._pending = "original"
    view.completed({"operation_id": "other", "outcome": "sucesso"})
    assert view._pending == "original" and "desconhecido" in view.status.text()
    view.completed({"unexpected": "legacy"})
    assert view._pending == "original"


def test_cards_are_buttons_and_primary_action_stays_available_with_observer(qapp):
    from PySide6.QtWidgets import QPushButton
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs)
    value = sample(); value.update(plans=[], blockers=["PhaseZero ativo"])
    view.show_report(value)
    assert all(isinstance(card, QPushButton) for card in view.cards.values())
    assert view.enable_all_button.isEnabled()
    assert not view.native_controls.isVisible(), "No unusable repair selector in the default flow"
    view.cards["touch"].click()
    assert jobs.calls[0][0] == "accessibility-activation-plan"
    assert '"touch"' in jobs.calls[0][1]
    assert view.cards["touch"].property("recovery") != "ready"


def test_click_does_not_turn_green_and_only_matching_verified_result_does(qapp):
    import json
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs)
    plan = ActionPlan("accessibility.activate", ResourceIdentity.entry("keyboard"),
                      {"capabilities":["keyboard"]}).to_dict()
    view.activate("keyboard")
    view.activation_planned("keyboard", False, {"plan":plan})
    assert view.cards["keyboard"].property("recovery") == "busy"
    view.completed({"operation_id":"wrong", "outcome":"sucesso"})
    assert view._pending == plan["operation_id"]
    assert view.cards["keyboard"].property("recovery") == "attention"
    view.completed({"operation_id":plan["operation_id"], "outcome":"sucesso", "reason":"verificado",
        "effects":{"boot_id":"boot", "service_owner":":1.2", "capabilities":[{
            "key":"keyboard", "ready":True, "outcome":"sucesso", "reason":"habilitado"}]}})
    assert view.cards["keyboard"].property("recovery") == "ready"
    assert not view._pending
    view.stop()


def test_verify_has_immediate_and_completed_summary_outside_scrolling(qapp):
    view = AccessibilityTab(jobs=Jobs(), inspect_fn=sample)
    view.refresh()
    assert "Verificando" in view.status.text()
    view.show_report(sample())
    assert "Verificado às" in view.status.text()
    assert not view.scroll.isAncestorOf(view.status)
    assert not view.scroll.isAncestorOf(view.enable_all_button)
    assert not view.scroll.isAncestorOf(view.capture_button)
    view.stop()


def test_hidden_tab_reuses_passive_overview_and_manual_request_uses_full_probe(qapp):
    overview = {"state": "waiting", "blockers": ["responsável ativo"], "alerts": []}
    view = AccessibilityTab(jobs=Jobs(), inspect_fn=sample, overview_fn=lambda: overview)
    try:
        assert view._collect() == (False, overview)
        view._full_requested.set()
        full, report = view._collect()
        assert full and report["cards"]
        assert view._collect() == (False, overview)
        view._overview_fn = lambda: None
        assert view._collect()[0]
    finally:
        view.stop()


def test_pending_hardware_does_not_disable_keyboard_escape_or_lose_original_id(qapp):
    view = AccessibilityTab(jobs=Jobs())
    value=sample(); value["pending_operations"]=["hardware-id"]
    view.show_report(value)
    assert not view.cards["touch"].isEnabled()
    assert view.cards["virtual-keyboard"].isEnabled()
    view.activate("virtual-keyboard")
    assert view.keyboard_test.isVisibleTo(view) and view._emergency_previous=="hardware-id"
    plan=ActionPlan("accessibility.activate",ResourceIdentity.entry("virtual-keyboard"),{}).to_dict()
    view.activation_planned("virtual-keyboard",False,{"plan":plan})
    view.completed({"operation_id":plan["operation_id"],"outcome":"parcial","reason":"teclado"})
    assert view._pending=="hardware-id" and view.cards["virtual-keyboard"].isEnabled()
    view.stop()


def test_scoped_input_uncertainty_keeps_audio_repair_and_diagnosis_available(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs)
    value = sample()
    value.update(pending_operations=['input-id'], pending_capabilities={'input-id': ['keyboard', 'touch']})
    view.show_report(value)
    assert not view.cards['keyboard'].isEnabled()
    assert view.cards['microphone'].isEnabled() and view.cards['audio'].isEnabled()
    assert view.enable_all_button.isEnabled()
    view.activate('microphone')
    assert jobs.calls[-1][0] == 'accessibility-activation-plan'
    assert view._emergency_previous == 'input-id'
    view.stop()


def test_audio_reprobe_choice_is_persistent_and_cancellation_restores_display(qapp):
    view = AccessibilityTab(jobs=Jobs(), confirm_fn=lambda *args: False)
    value = sample()
    value['policy']['audio_reprobe_enabled'] = True
    view.show_report(value)
    assert view.audio_reprobe_choice.isChecked()
    view.audio_reprobe_choice.click()
    assert view.audio_reprobe_choice.isChecked()
    assert access_argv('accessibility-audio-reprobe-enable', '', True)[-4:] == [
        'accessibility', 'audio-reprobe-enable', '--json', '--confirmar']
    view.stop()


def test_profile_breaker_and_each_pending_operation_have_an_actionable_path(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *args: True)
    value = sample()
    value.update(pending_operations=['input-id', 'audio-id'],
                 pending_capabilities={'input-id': ['touch'], 'audio-id': ['microphone']},
                 profile_guard={'circuit': {'microphone': 'resultado incerto'}})
    view.show_report(value)
    assert view.pending_choice.isVisibleTo(view)
    assert view.profile_rearm_buttons['microphone'].isVisibleTo(view)
    assert not view.profile_rearm_buttons['microphone'].isEnabled()
    view.pending_choice.setCurrentIndex(1)
    view.reconcile()
    assert jobs.calls[-1] == ('accessibility-reconcile', 'audio-id', False)
    view.completed({'operation_id': 'audio-id', 'outcome': 'sucesso'})
    assert view.profile_rearm_buttons['microphone'].isEnabled()
    view._pending = 'input-id'
    view.rearm_profile('microphone')
    assert jobs.calls[-1] == ('accessibility-profile-rearm', 'microphone', True)
    view.stop()


def test_settings_result_preserves_an_unrelated_pending_operation(qapp):
    jobs = Jobs({'outcome': 'sucesso', 'audio_reprobe_enabled': True})
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *args: True)
    value = sample()
    value.update(pending_operations=['input-id'], pending_capabilities={'input-id': ['touch']})
    view.show_report(value)
    view.configure('audio-reprobe-enable')
    assert view._pending == 'input-id'
    assert 'sucesso' in view.status.text()
    assert view.cards['microphone'].isEnabled()
    view.stop()


def test_trackpad_test_reports_worker_result_without_repair(qapp):
    jobs = Jobs({"ok": True, "motion": False, "reason": "Nenhum movimento em 8 s"})
    view = AccessibilityTab(jobs=jobs)
    report = sample()
    report["devices"] = [{"deck_controller": True}]
    view.show_report(report)
    assert not view.motion_button.isHidden()
    view.motion_button.click()
    assert jobs.calls == [("accessibility-trackpad-test", "", False)]
    assert view.motion_result.text() == "Nenhum movimento em 8 s"
    assert view.motion_button.isEnabled()


def test_emergency_keyboard_and_echo_cancellation(qapp):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs, confirm_fn=lambda *_: False)
    requests = []
    view.keyboard_requested.connect(lambda: requests.append(True))
    view.fallback_keyboard.click()
    assert requests == [True] and not jobs.calls
    plan = ActionPlan("accessibility.activate", ResourceIdentity.entry("microphone"),
                      {"capabilities": ["microphone"], "audio_targets": {"microphone": {"echo": {}}}})
    view.activation_planned("microphone", False, {"plan": plan.to_dict()})
    assert not jobs.calls and not view._busy and not view._pending


def test_only_confirmed_native_failure_opens_the_other_keyboard(qapp, monkeypatch):
    jobs = Jobs()
    view = AccessibilityTab(jobs=jobs)
    monkeypatch.setattr(view, "isVisible", lambda: True)
    monkeypatch.setattr(view, "start", lambda **kwargs: None)
    requests = []
    view.keyboard_requested.connect(lambda: requests.append(True))
    for outcome in ("sucesso", "desconhecido", "parcial"):
        plan = ActionPlan("accessibility.activate", ResourceIdentity.entry("virtual-keyboard"),
                          {"capabilities": ["virtual-keyboard"]})
        jobs.response = {"operation_id": plan.operation_id, "outcome": outcome}
        view.activation_planned("virtual-keyboard", False, {"plan": plan.to_dict()})
        assert len(requests) == int(outcome == "parcial")
