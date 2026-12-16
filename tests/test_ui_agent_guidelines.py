from folego.ui.options_tab import OptionsTab, options_argv


def test_care_option_uses_worker_persists_opt_out_and_stops_discovery_timer(qapp):
    class Jobs:
        in_flight = 0
        def __init__(self): self.calls = []
        def run(self, action, target, **kw): self.calls.append((action, kw))
        def shutdown(self): pass
    jobs = Jobs(); tab = OptionsTab(jobs=jobs)
    class Poller:
        _inflight = False
        calls = 0
        def request(self): self.calls += 1
        def stop(self): pass
        def pause(self): pass
    poller = Poller(); tab._care_poller = poller
    assert not tab.care_choice.isChecked()
    tab.show_agent_care({'enabled': True, 'state': 'applied', 'managed': 4})
    assert tab._care_timer.isActive()
    tab.sync_agent_care()
    assert poller.calls == 1 and not jobs.calls
    jobs.in_flight = 1
    tab.sync_agent_care()
    assert poller.calls == 1 and not jobs.calls
    jobs.in_flight = 0
    tab.care_choice.click()
    assert jobs.calls[-1][0] == 'agent-care-disable' and jobs.calls[-1][1]['confirm']
    assert not tab.care_choice.isEnabled()
    tab.show_agent_care({'enabled': False, 'state': 'restored'})
    assert not tab.care_choice.isChecked() and not tab._care_timer.isActive()
    tab._care_auto_done({'enabled': True, 'state': 'applied'})
    assert not tab.care_choice.isChecked()  # A result from before opt-out is stale.
    assert options_argv('agent-care-enable', '', True)[-4:] == ['ai', 'care-enable', '--json', '--confirmar']
    tab.show_agent_care({'enabled': True, 'state': 'pending', 'operation_id': 'pending'})
    assert not tab._care_timer.isActive() and 'pending' in tab.care_status.text()
    tab.stop(); tab.show_agent_care({'enabled': False})
    assert not tab._care_timer.isActive()


def test_network_choice_uses_profile_uuid_and_waits_for_readback(qapp):
    calls = []

    class Jobs:
        def run(self, action, target, **kw):
            calls.append((action, target, kw))

        def shutdown(self):
            pass

    tab = OptionsTab(jobs=Jobs())
    rows = [dict(uuid=k, name="Rede", kind="Wi-Fi", current=k == "b", exempt=False) for k in "ab"]
    tab._show_networks(dict(networks=rows, message="Manual"))
    assert tab.network_list.currentData()["uuid"] == "b"
    tab.network_list.setCurrentIndex(1)
    tab.network_exempt.click()
    action, key, kw = calls.pop()
    assert options_argv(action, key, kw["confirm"])[-5:] == ["downloads", "exempt", "a", "--confirmar", "--json"]
    assert not tab.network_exempt.isEnabled()
    rows[0]["exempt"] = True
    kw["done"](dict(networks=rows, message="Manual"))
    assert tab.network_exempt.isChecked() and tab.network_exempt.isEnabled()
    tab.network_exempt.click()
    assert calls[-1][:2] == ("downloads-restrict", "a")
    calls[-1][2]["done"]({"reason": "indisponível"})
    assert not tab.network_exempt.isEnabled() and tab.network_refresh.isEnabled()
    tab.stop()
