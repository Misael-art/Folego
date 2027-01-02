"""Read-only detection of Valve's EC driver. Absence of an RPM is not proof."""
from dataclasses import dataclass
import gzip
import os
from pathlib import Path
import re
import zlib

from . import sysfs


@dataclass(frozen=True)
class Driver:
    model: str
    release: str
    state: str
    message: str


def _text(path, limit=128):
    with path.open("rb") as src:
        data = src.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Identificação incompleta")
    return data.decode("utf-8").strip()


def _config(proc):
    with gzip.open(proc / "config.gz", "rb") as stream:
        data = stream.read(1_048_577)
    if len(data) > 1_048_576:
        raise ValueError("Configuração incompleta")
    flags = {}
    for line in data.splitlines():
        m = re.fullmatch(rb"(?:# )?CONFIG_((?:MFD|SENSORS)_STEAMDECK)(?:=([ym])| is not set)", line)
        if m:
            if m[1] in flags:
                raise ValueError("Configuração conflitante")
            flags[m[1]] = m[2] or b"n"
    return flags.get(b"MFD_STEAMDECK"), flags.get(b"SENSORS_STEAMDECK")


def _binding(root, device):
    board, _, health = sysfs.deck_board(root)
    if health == "unbound" and not os.path.lexists(device / "driver"):
        return "unbound"
    if (device / "driver").resolve(strict=True) != (root / "bus/platform/drivers/steamdeck").resolve(strict=True):
        raise ValueError("Outro driver")
    if health == "missing":
        return "missing_hwmon"
    if (not board or (board / "device").resolve(strict=True) !=
            (device / "steamdeck-hwmon").resolve(strict=True)):
        raise ValueError("Origem do monitor desconhecida")
    return "active"


def detect(root=Path("/sys"), proc=Path("/proc")):
    """Only the actual kernel configuration can justify proposing a replacement."""
    model, release = "", os.uname().release
    try:
        dmi = root / "class/dmi/id"
        name = _text(dmi / "product_name")
        if _text(dmi / "sys_vendor") != "Valve" or name not in ("Jupiter", "Galileo"):
            return Driver("", release, "unsupported", "Este equipamento não foi identificado como Steam Deck.")
        model = name
        devices = root / "bus/platform/devices"
        device = devices / "VLV0100:00"
        if (list(devices.glob("VLV0100:*")) != [device]
                or _text(device / "modalias") != "acpi:VLV0100:"
                or _text(device / "firmware_node/status") != "15"):
            raise ValueError("ACPI inconclusiva")
        state = _binding(root, device)
        if state == "active":
            return Driver(model, release, state, "Driver steamdeck e monitor steamdeck_hwmon associados. "
                          "Confira os canais disponíveis nos gráficos.")
        if any((root / "module" / mod).is_dir() for mod in
               (("steamdeck", "steamdeck_hwmon") if state == "unbound" else ("steamdeck_hwmon",))):
            return Driver(model, release, "unbound", "Módulo carregado sem associação. Revise o journal do kernel.")
        parent, hwmon = _config(proc)
        if (parent == b"n" and hwmon in (None, b"n") and state == "unbound"
                or parent in (b"m", b"y") and hwmon == b"n"):
            return Driver(model, release, "missing", "Falta suporte ao controlador VLV0100 ou ao monitor "
                          "da Valve neste kernel. O módulo hid_steam atende aos controles.")
        if parent in (b"m", b"y") and hwmon in (b"m", b"y"):
            return Driver(model, release, "unbound", "O kernel inclui os drivers, mas falta a associação. "
                          "Verifique os módulos, bloqueios e o journal antes de trocar de kernel.")
    except (OSError, EOFError, RuntimeError, ValueError, zlib.error):
        pass
    return Driver(model, release, "unknown", "Identidade, associação ou configuração inconclusiva. "
                  "A falta de uma leitura de RPM por si só não justifica instalar outro kernel.")
