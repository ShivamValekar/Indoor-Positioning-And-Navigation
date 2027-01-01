"""tests/test_schema.py

WHAT IT DOES
  Checks that good tag messages are accepted and bad ones are refused.

HOW IT CONNECTS TO THE REST
  - Tests: server/schema.py
"""

import pytest
from server.schema import SchemaError, parse_message

GOOD = {"v": 1, "tag_id": "t1", "source": "nrf52833", "seq": 3,
        "ble": [{"id": "aa:bb", "rssi": -60}], "wifi": [{"bssid": "x", "rssi": -50}],
        "rf_energy": [{"ch": 6, "rssi": -70}]}


def test_valid_roundtrip():
    m = parse_message(GOOD)
    assert m.ble == {"AA:BB": -60.0} and m.rf_energy == {6: -70.0}
    assert parse_message(m.to_json()).features() == m.features()


@pytest.mark.parametrize("patch", [{"source": "toaster"}, {"tag_id": ""}, {"ble": [{"id": "a", "rssi": 99}]},
                                    {"ble": "nope"}, {"v": 2}, {"rf_energy": [{"ch": "six", "rssi": -70}]}])
def test_invalid(patch):
    with pytest.raises(SchemaError):
        parse_message({**GOOD, **patch})


def test_bad_json():
    with pytest.raises(SchemaError):
        parse_message("{not json")