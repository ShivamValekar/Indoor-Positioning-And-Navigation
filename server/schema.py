"""server/schema.py

The ONE message format every tag (nRF52833 / ESP32 / phone) must send. See docs/data-format.md.

WHAT IT DOES
  Defines the ONE message format every tag (nRF52833, ESP32, phone) must send, and checks incoming messages (wrong types, impossible signal values, missing fields are rejected). `TagMessage.features()` flattens a message into {signal name: strength}.

HOW IT CONNECTS TO THE REST
  - Used by: ingest/serial_reader.py and ingest/udp_listener.py (parse real tag data), ingest/simulator.py (builds fake messages), storage/db.py (saves/replays raw messages), survey/collector.py, pipeline.py
  - Format described in: docs/data-format.md
"""

from __future__ import annotations
import json
from dataclasses import dataclass, field
from typing import Any, Optional

SCHEMA_VERSION = 1
SOURCES = {"nrf52833", "esp32", "phone", "sim"}
RSSI_MIN, RSSI_MAX = -127.0, 20.0


class SchemaError(ValueError):
    pass


@dataclass
class TagMessage:
    tag_id: str
    source: str
    seq: int = 0
    ble: dict = field(default_factory=dict)         # beacon id (MAC) -> rssi
    wifi: dict = field(default_factory=dict)        # BSSID -> rssi
    rf_energy: dict = field(default_factory=dict)   # wifi channel number -> rssi (nRF energy scan)
    ts: Optional[float] = None                      # stamped by the laptop on arrival

    def features(self) -> dict:
        """Flat {key: rssi} used by smoothing / KNN. Keys: ble:<id>, wifi:<bssid>, rf:<ch>."""
        f = {f"ble:{k}": v for k, v in self.ble.items()}
        f.update({f"wifi:{k}": v for k, v in self.wifi.items()})
        f.update({f"rf:{k}": v for k, v in self.rf_energy.items()})
        return f

    def to_dict(self) -> dict:
        return {
            "v": SCHEMA_VERSION, "tag_id": self.tag_id, "source": self.source, "seq": self.seq,
            "ble": [{"id": k, "rssi": v} for k, v in self.ble.items()],
            "wifi": [{"bssid": k, "rssi": v} for k, v in self.wifi.items()],
            "rf_energy": [{"ch": k, "rssi": v} for k, v in self.rf_energy.items()],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(",", ":"))


def _readings(items: Any, key: str, name: str, key_type=str) -> dict:
    if items is None:
        return {}
    if not isinstance(items, list):
        raise SchemaError(f"'{name}' must be a list")
    out: dict = {}
    for it in items:
        if not isinstance(it, dict) or key not in it or "rssi" not in it:
            raise SchemaError(f"each '{name}' item needs '{key}' and 'rssi'")
        rssi = it["rssi"]
        if isinstance(rssi, bool) or not isinstance(rssi, (int, float)):
            raise SchemaError(f"'{name}' rssi must be a number")
        if not (RSSI_MIN <= rssi <= RSSI_MAX):
            raise SchemaError(f"'{name}' rssi {rssi} out of range")
        k = it[key]
        if key_type is int:
            if isinstance(k, bool) or not isinstance(k, int):
                raise SchemaError(f"'{name}.{key}' must be an integer")
        else:
            k = str(k).strip().upper()
            if not k or len(k) > 64:
                raise SchemaError(f"'{name}.{key}' must be a non-empty string (<=64 chars)")
        out[k] = max(out.get(k, RSSI_MIN), float(rssi))   # duplicate in one message -> keep strongest
    return out


def parse_message(raw) -> TagMessage:
    """Validate and convert JSON text / bytes / dict into a TagMessage. Raises SchemaError."""
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError as e:
            raise SchemaError(f"not UTF-8: {e}")
    if isinstance(raw, str):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as e:
            raise SchemaError(f"bad JSON: {e}")
    else:
        obj = raw
    if not isinstance(obj, dict):
        raise SchemaError("message must be a JSON object")
    if obj.get("v", SCHEMA_VERSION) != SCHEMA_VERSION:
        raise SchemaError(f"unsupported schema version {obj.get('v')}")
    tag_id = obj.get("tag_id")
    if not isinstance(tag_id, str) or not tag_id:
        raise SchemaError("'tag_id' must be a non-empty string")
    source = obj.get("source")
    if source not in SOURCES:
        raise SchemaError(f"'source' must be one of {sorted(SOURCES)}")
    seq = obj.get("seq", 0)
    if isinstance(seq, bool) or not isinstance(seq, int):
        raise SchemaError("'seq' must be an integer")
    return TagMessage(
        tag_id=tag_id, source=source, seq=seq,
        ble=_readings(obj.get("ble"), "id", "ble"),
        wifi=_readings(obj.get("wifi"), "bssid", "wifi"),
        rf_energy=_readings(obj.get("rf_energy"), "ch", "rf_energy", key_type=int),
    )