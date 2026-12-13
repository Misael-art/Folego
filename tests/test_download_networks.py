import json

import pytest

from folego import cli
from folego.actions import download_networks as networks

HOME_NET = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"


@pytest.fixture
def network(fake_home, monkeypatch):
    state = {"active": HOME_NET, "routes": ["wifi0"]}

    def query(*args):
        if args[0] == "ip":
            return json.dumps([{"dev": dev} for dev in state["routes"]])
        rows = []
        for key in (HOME_NET, OTHER):
            current = "yes:wifi0" if key == state["active"] else "no:"
            rows.append(f"{key}:802-11-wireless:123:{current}:Rede: escritório")
        return "\n".join([*rows, "unused:802-11-wireless:0:no::Nova", "loop:loopback:1:yes:lo:lo"])

    monkeypatch.setattr(networks, "_query", query)
    return state


def test_profile_exceptions_are_private_explicit_and_reversible(network, capsys):
    report = networks.status()
    assert len(report["networks"]) == 2 and report["manual_above_bytes"] == 70_000_000
    assert not networks._path().exists()
    assert cli.main(["downloads", "exempt", HOME_NET, "--json"]) != 0
    assert not networks._path().exists()
    capsys.readouterr()
    assert cli.main(["downloads", "exempt", HOME_NET, "--confirmar", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["exempt"] is True
    assert cli.main(["downloads", "check", "--json"]) == 0
    check = json.loads(capsys.readouterr().out)
    assert check["exempt"] and "networks" not in check
    assert networks._path().stat().st_mode & 0o777 == 0o600
    assert "escritório" not in networks._path().read_text()
    network["active"] = OTHER
    assert networks.status()["exempt"] is False
    network["active"] = HOME_NET
    assert networks.status()["manual_above_bytes"] is None
    for routes in ([], ["wifi0", "eth0"], ["tun0"]):
        network["routes"] = routes
        assert networks.status()["exempt"] is False
    network["routes"] = ["wifi0"]
    assert not networks.configure(HOME_NET, False)["exempt"]


def test_transition_and_damaged_preferences_fail_closed(network, monkeypatch, capsys):
    networks.configure(HOME_NET, True)
    routes = iter([HOME_NET, OTHER])
    monkeypatch.setattr(networks, "_current", lambda profiles: next(routes))
    assert not networks.status()["exempt"]
    networks._path().write_text('{"schema":2}')
    assert cli.main(["downloads", "status", "--json"]) != 0
    assert json.loads(capsys.readouterr().out)["exempt"] is False
    with pytest.raises(ValueError):
        networks.configure(HOME_NET, False)
    assert networks._path().read_text() == '{"schema":2}'


def test_auditor_protects_exceptions(network):
    networks.configure(HOME_NET, True)
    networks.audit_profile.configure(True)
    assert networks.status()["exempt"] is False
    with pytest.raises(ValueError, match="Auditor"):
        networks.configure(OTHER, True)


def test_active_tunnel_keeps_manual_rule(network, monkeypatch):
    networks.configure(HOME_NET, True)
    query = networks._query

    def with_tunnel(*args):
        output = query(*args)
        return output + "\nid:wireguard:123:yes:wg0:tunnel" if args[0] == "nmcli" else output

    monkeypatch.setattr(networks, "_query", with_tunnel)
    assert not networks.status()["exempt"]
