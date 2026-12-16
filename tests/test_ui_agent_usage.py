import time

from PySide6.QtWidgets import QPushButton

from folego.core.agent_usage import Agent, Tokens
from folego.ui.agent_usage import AgentUsageDialog, credits
from folego.ui.ai_account_panel import AccountPanel
from folego.ui.ai_strip import AIStrip


def items():
    return [dict(provider=key, account_id=i, default=i != 'b', label=i, windows=[])
            for key, i in [('codex', 'a'), ('codex', 'b'), ('web', 'w')]]


class StubReader:
    selection = ()

    def __call__(self):
        return self.selection, time.time(), {}


def test_selected_accounts_and_modes_in_usage_dialog(qapp):
    dialog = AgentUsageDialog(items(), 'codex', 'b', reader=StubReader())
    dialog.resize(760, 510)
    dialog.show()
    dialog.poller.pause()
    native, web = dialog.sources.values()
    assert native.account.currentData() == 'b' and web.account.currentData() == 'w'
    first = dialog.reader.selection
    def sample(n):
        native_tokens = Tokens(100 + n, 30 + n, 10)
        estimate = Tokens(39946, None, 84)
        return dict(codex=([Agent('abcdef123', 'Private', 'gpt-6.3-astra', 3, 12, native_tokens, native_tokens)], False),
                    web=([Agent('web-id', 'Web', 'chatgpt-web/gpt-6.2-sol', 3, 13, estimate, estimate),
                          Agent('old', 'Old', 'gpt-6-luna', 3, 14, estimate, estimate)], False))
    dialog.received((first, 10, sample(0)))
    assert native.table.item(0, 3).text() == '70'
    assert web.table.rowCount() == 1 and '1 sem rota confirmada' in web.status.text()
    assert web.table.item(0, 4).text() == '—'
    assert web.table.item(0, 6).text() == '0,121 – 2,018'
    dialog.hide_names.click()
    assert 'Private' not in native.table.item(0, 0).toolTip()
    dialog.mode.setCurrentIndex(1)
    dialog.received((first, 20, sample(1000)))
    assert native.table.item(0, 6).text() == '0,010'
    assert not native.table.isColumnHidden(7)
    assert native.table.item(0, 7).text() == '100,0%'
    assert web.table.rowCount() == 0 and web.table.isColumnHidden(7)
    dialog.restart.click()
    dialog.received((first, 30, sample(3000)))
    assert native.data is None
    dialog.received((dialog.reader.selection, 31, sample(3100)))
    assert native.table.rowCount() == 0
    native.account.setCurrentIndex(0)
    dialog.received((first, 40, sample(5000)))
    assert native.data is None
    assert web.interval.start == 31
    assert credits(None) == '—'
    dialog.close()
    assert dialog.poller._stop.is_set()


def test_accounts_expose_usage_only_for_supported_sources(qapp, monkeypatch):
    strip = AIStrip(collect_fn=lambda: [])
    strip.set_items(items())
    monkeypatch.setattr('folego.ui.agent_usage.Reader', StubReader)
    for provider, key in (('codex', 'b'), ('web', 'w')):
        strip.details(provider)
        panel = strip.account_panel
        panel.select(key)
        panel.findChild(QPushButton, 'agentUsageButton').click()
        assert strip.usage_dialog.isVisible()
        assert strip.usage_dialog.sources[provider].account.currentData() == key
        strip.usage_dialog.close()
        assert strip.usage_dialog is None
    assert not AccountPanel('grok', []).findChild(QPushButton, 'agentUsageButton')
    strip.shutdown()


def test_usage_opened_before_first_account_refresh_recovers(qapp):
    dialog = AgentUsageDialog([], 'web', None, reader=StubReader())
    dialog.poller.pause()
    dialog.accounts_ready(items())
    assert dialog.reader.selection == (('codex', 'a'), ('web', 'w'))
    selection = dialog.reader.selection
    dialog.accounts_ready(items())
    assert selection is dialog.reader.selection
    dialog.close()
