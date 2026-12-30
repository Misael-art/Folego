import gzip

import pytest

from folego.core.deck_driver import detect


@pytest.fixture
def system(tmp_path):
    root = tmp_path / "sys"
    proc = tmp_path / "proc"
    proc.mkdir()
    for path, value in {
        "class/dmi/id/product_name": "Jupiter", "class/dmi/id/sys_vendor": "Valve",
        "bus/platform/devices/VLV0100:00/modalias": "acpi:VLV0100:",
        "bus/platform/devices/VLV0100:00/firmware_node/status": "15",
        "class/hwmon/hwmon1/name": "amdgpu",
    }.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(value + "\n")
    (proc / "config.gz").write_bytes(gzip.compress(b"# CONFIG_MFD_STEAMDECK is not set\n"))
    return root, proc


def test_both_model_and_controller_are_required(system):
    root, proc = system
    assert detect(root, proc).state == "missing"
    (root / "class/dmi/id/product_name").write_text("Galileo")
    assert detect(root, proc).state == "missing"
    (root / "class/dmi/id/sys_vendor").write_text("Other")
    assert detect(root, proc).state == "unsupported"
    (root / "class/dmi/id/sys_vendor").write_text("Valve")
    (root / "bus/platform/devices/VLV0100:00/firmware_node/status").write_text("0")
    assert detect(root, proc).state == "unknown"


def test_no_blind_replacement_if_compiled_loaded_or_unknown(system):
    root, proc = system
    for raw, expected in [
        (b"CONFIG_MFD_STEAMDECK=m\nCONFIG_SENSORS_STEAMDECK=m", "unbound"),
        (b"CONFIG_MFD_STEAMDECK=y\nCONFIG_SENSORS_STEAMDECK=y", "unbound"),
        (b"CONFIG_MFD_STEAMDECK=m\n# CONFIG_SENSORS_STEAMDECK is not set", "missing"),
        (b"CONFIG_MFD_STEAMDECK=m", "unknown"),
        (b"CONFIG_MFD_STEAMDECK=y\n# CONFIG_MFD_STEAMDECK is not set", "unknown"),
        (b"", "unknown"),
    ]:
        (proc / "config.gz").write_bytes(gzip.compress(raw))
        assert detect(root, proc).state == expected
    (proc / "config.gz").write_bytes(b"bad")
    assert detect(root, proc).state == "unknown"
    (root / "module/steamdeck").mkdir(parents=True)
    assert detect(root, proc).state == "unbound"


def test_active_requires_steamdeck_hwmon_on_the_right_parent(system):
    root, proc = system
    device = root / "bus/platform/devices/VLV0100:00"
    driver = root / "bus/platform/drivers/steamdeck"
    driver.mkdir(parents=True)
    (device / "driver").symlink_to(driver)
    (device / "steamdeck-hwmon").mkdir()
    board = root / "class/hwmon/hwmon5"
    board.mkdir()
    (board / "name").write_text("steamdeck_hwmon")
    assert detect(root, proc).state == "unknown"
    (board / "device").symlink_to(device / "steamdeck-hwmon")
    assert detect(root, proc).state == "active"
    (root / "class/hwmon/hwmon1/name").write_text("steamdeck_hwmon")
    assert detect(root, proc).state == "unknown"
