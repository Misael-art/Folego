import json
import os

from folego.adapters.host_guard import _FILTER_UNITS, _UNIT_STARTED, _service_churn


def test_service_churn_counts_only_verified_start_records():
    row = {"_UID": str(os.getuid()), "USER_UNIT": _FILTER_UNITS[0],
           "MESSAGE_ID": _UNIT_STARTED, "_SYSTEMD_USER_UNIT": "init.scope"}

    def report(count):
        return _service_churn(lambda *_: (0, "\n".join([json.dumps(row)] * count), ""))

    assert not report(3)["items"]
    assert report(4)["items"][0]["starts"] == 4
    assert report(65)["quality"] == "partial"
    row["_SYSTEMD_USER_UNIT"] = "unknown"
    assert report(4)["quality"] == "unknown"
