import subprocess

import pytest

from folego.adapters.desktop_tools import DesktopTools


def test_shortcuts_send_only_the_explicit_combo_and_never_replay(monkeypatch):
    calls = []
    def run(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, b"", b"")
    monkeypatch.setattr("folego.adapters.desktop_tools.shutil.which", lambda name: "/bin/" + name)
    tool = DesktopTools(env={"DISPLAY": ":private", "XDG_SESSION_TYPE": "x11"}, run=run)
    tool.perform("copy")
    tool.perform("paste")
    assert [call[-1] for call in calls] == ["ctrl+Insert", "shift+Insert"]
    assert all(call[-1] != "ctrl+c" for call in calls), "copy must not interrupt a terminal job"
    assert all("--clearmodifiers" not in call for call in calls)
    calls.clear()
    tool.run = lambda *args, **kwargs: (_ for _ in ()).throw(subprocess.TimeoutExpired("input", 5))
    with pytest.raises(subprocess.TimeoutExpired): tool.perform("copy")
    assert not calls


@pytest.mark.parametrize("codes", [[], [0], [128], [True], [30] * 9])
def test_invalid_key_combinations_refuse_before_backend(codes):
    with pytest.raises(ValueError): DesktopTools(env={}).keys(codes)


def test_close_never_signals_an_unowned_daemon():
    class Child:
        terminated = False
        def poll(self): return 0
        def terminate(self): self.terminated = True
    child = Child()
    tool = DesktopTools(env={})
    tool.daemon = child
    assert tool.close()
    assert not child.terminated and tool.daemon is None


def test_unknown_action_is_refused():
    with pytest.raises(ValueError): DesktopTools(env={}).perform("reset-input")


def test_widget_place_requires_unique_owned_window_and_confirmed_geometry(monkeypatch):
    tool = DesktopTools(env={})
    calls = []
    geometry = (12, 34, 220, 600)
    def read(argv):
        calls.append(argv)
        if argv[:2] == ['kdotool', 'search']:
            return 'owned-window'
        if argv[:2] == ['kdotool', 'getwindowgeometry']:
            return 'Position: 12,34 Geometry: 220x600'
        raise AssertionError(argv)
    monkeypatch.setattr(tool, '_call', read)
    monkeypatch.setattr(tool, 'position', lambda caption, requested, confirmation=None:
                        confirmation.wait(.1) or (_ for _ in ()).throw(AssertionError('not confirmed')))
    assert tool.perform('widget-geometry') == {'operation': 'widget-geometry', 'geometry': geometry}
    assert tool.perform('widget-place', geometry) == {'operation': 'widget-place', 'geometry': geometry}
    assert any('--pid' in argv and '^Fôlego — widget$' in argv for argv in calls)
    monkeypatch.setattr(tool, '_call', lambda argv: 'other-window\nowned-window'
                        if argv[:2] == ['kdotool', 'search'] else read(argv))
    with pytest.raises(RuntimeError, match='não identificada'):
        tool.perform('widget-geometry')
    with pytest.raises(AssertionError, match='not confirmed'):
        tool.perform('widget-place', geometry)


@pytest.mark.parametrize("changed", [False, True])
def test_private_keyboard_without_ydotool_rechecks_focus_and_releases(monkeypatch, changed):
    from folego.adapters import deck_mapper, editable_text
    focus = iter(["field", "other" if changed else "field"])
    monkeypatch.setattr(editable_text, "foreground", lambda env: next(focus))
    monkeypatch.setattr("folego.adapters.desktop_tools.shutil.which", lambda name: name if name == "kdotool" else None)
    monkeypatch.setattr("folego.adapters.desktop_tools.os.access", lambda *args: True)
    calls = []

    def create(stack, name, keys):
        stack.callback(calls.append, "closed")
        return 42, "input77"

    monkeypatch.setattr(deck_mapper, "_virtual", create)
    monkeypatch.setattr(deck_mapper, "_ready_outputs", lambda outputs, names: outputs == [(42, "input77")])
    monkeypatch.setattr(deck_mapper, "_emit", lambda outputs, events: calls.append(events))
    tool = DesktopTools(env={"XDG_SESSION_TYPE": "wayland"})
    if changed:
        with pytest.raises(RuntimeError, match="foco mudou"):
            tool.keys([42, 30])
        assert not calls
    else:
        tool.keys([42, 30])
        assert calls == [[(1, 42, 1), (1, 30, 1)], [(1, 30, 0), (1, 42, 0)]]
    tool.close()
    assert calls[-1] == "closed"


def test_position_script_lifetime_is_independent_of_job_history(tmp_path, monkeypatch):
    from folego import paths
    from folego.safely import jobtemp
    monkeypatch.setattr(paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(jobtemp, "prepare_job_environment", lambda *a, **kw: pytest.fail("job slot"))
    monkeypatch.setattr("folego.adapters.desktop_tools.shutil.which", lambda name: name)
    tool = DesktopTools(env={})
    scripts = []

    def check(binary, path, *args):
        assert path.exists() and path.stat().st_mode & 0o777 == 0o600
        scripts.append(path)
        raise RuntimeError("KWin unavailable")

    monkeypatch.setattr(tool, "_position_script", check)
    with pytest.raises(RuntimeError, match="KWin unavailable"):
        tool.position("Fôlego — widget", (1, 1, 200, 300))
    assert not scripts[0].exists()
