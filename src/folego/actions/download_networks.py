"""Download policy for participating agents, keyed by NetworkManager profile."""
import json
import os
import subprocess
from uuid import UUID

from .. import audit_profile, paths
from ..adapters.accessibility import ProbeError, bounded_command
from ..orchestration import Coordinator
from .accessibility import read_object, save_object

LIMIT_BYTES = 70_000_000
MAX_PROFILES = 256
TYPES = {"802-11-wireless": "Wi-Fi", "802-3-ethernet": "Ethernet", "gsm": "Móvel"}


def _query(*args):
    try:
        result = bounded_command(args, timeout=2, env={**os.environ, "LC_ALL": "C"})
        result.check_returncode()
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("Consulta de rede indisponível") from exc
    if "\ufffd" in result.stdout:
        raise ValueError("Identificação de rede ilegível")
    return result.stdout


def _uuid(value):
    if not isinstance(value, str) or str(UUID(value)) != value:
        raise ValueError("UUID de rede inválido")
    return value


def _connections():
    # NetworkManager keeps the last successful activation time across reboots.
    # Read only display metadata. Names are last so colons remain unambiguous.
    output = _query("nmcli", "--terse", "--escape", "no", "--fields",
                    "UUID,TYPE,TIMESTAMP,ACTIVE,DEVICE,NAME", "connection", "show")
    profiles = {}
    tunnel = False
    for line in output.splitlines():
        key, kind, timestamp, active, device, name = line.split(":", 5)
        if kind in ("vpn", "tun", "wireguard", "ip-tunnel") and active == "yes":
            tunnel = True
        if kind not in TYPES:
            continue
        if active not in ("yes", "no") or not timestamp.isdecimal():
            raise ValueError("Estado do perfil de rede desconhecido")
        if not int(timestamp) and active == "no":
            continue
        if not name or not name.isprintable() or len(name) > 256 or key in profiles:
            raise ValueError("Perfil de rede ambíguo")
        profiles[_uuid(key)] = dict(uuid=key, name=name, kind=TYPES[kind],
                                    device=device if active == "yes" else "")
        if len(profiles) > MAX_PROFILES:
            raise ValueError("Inventário excede 256 perfis")
    if tunnel:
        for row in profiles.values():
            row["device"] = ""
    return profiles


def _current(profiles):
    devices = set()
    for family in ("-4", "-6"):
        routes = json.loads(_query("ip", "-j", family, "route", "show", "default"))
        if not isinstance(routes, list):
            return None
        for route in routes:
            if not isinstance(route, dict) or not isinstance(route.get("dev"), str) or not route["dev"]:
                return None
            devices.add(route["dev"])
    matches = [key for key, row in profiles.items() if row["device"] in devices]
    if len(devices) == 1 and len(matches) == 1:
        return matches[0]
    return None


def _path():
    return paths.config_dir() / "download-networks.json"


def _exceptions():
    try:
        value = read_object(_path())
    except ProbeError as exc:
        raise ValueError("Preferências de rede excedem o limite") from exc
    if value is None:
        return set()
    ids = value.get("exceptions")
    if (set(value) != {"schema", "exceptions"} or not isinstance(ids, list)
            or len(ids) > MAX_PROFILES or len({_uuid(key) for key in ids}) != len(ids)):
        raise ValueError("Preferências de rede inválidas, arquivo preservado")
    return set(ids)


def status():
    exceptions = _exceptions()
    profiles = _connections()
    current = _current(profiles)
    exempt = False
    if current in exceptions and audit_profile.normal():
        # A network transition during observation must not grant an exception.
        confirmed = _connections()
        exempt = (confirmed.get(current) == profiles[current] and _current(confirmed) == current
                  and current in _exceptions())
    rows = [dict(uuid=key, name=row["name"], kind=row["kind"], current=key == current,
                 exempt=key in exceptions) for key, row in profiles.items()]
    for key in sorted(exceptions - profiles.keys()):
        rows.append(dict(uuid=key, name="Perfil indisponível", kind="", current=False, exempt=True))
    message = "Acima de 70 MB, o download é manual."
    if exempt:
        message = "Exceção ativa para downloads dos agentes."
    elif not current:
        message = "Rede de saída incerta. " + message
    return dict(ok=True, networks=rows, exempt=exempt, manual_above_bytes=None if exempt else LIMIT_BYTES,
                message=message)


def configure(key, exempt):
    _uuid(key)
    if type(exempt) is not bool:
        raise ValueError("Preferência de rede inválida")
    with audit_profile.normal_effects() as allowed:
        if not allowed:
            raise ValueError("Modo Auditor protege as preferências de rede")
        with Coordinator().lock(wait=1):
            exceptions = _exceptions()
            if exempt:
                if key not in _connections():
                    raise ValueError("Perfil não reconhecido pelo NetworkManager")
                exceptions.add(key)
            else:
                exceptions.discard(key)
            if len(exceptions) > MAX_PROFILES:
                raise ValueError("Limite de exceções alcançado")
            save_object(_path(), {"schema": 1, "exceptions": sorted(exceptions)})
            if _exceptions() != exceptions:
                raise ValueError("Confira as preferências de rede antes de repetir")
    return status()
