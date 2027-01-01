"""server/config.py

Loads settings.yaml, anchors.yaml and the map into one Context object.

WHAT IT DOES
  Reads config/settings.yaml, config/anchors.yaml and config/map_room1.txt and returns them as ONE `Context` object (settings, beacons, Wi-Fi routers, grid map). Also defines the `Anchor` (BLE beacon) and `WifiAP` (router) records.

HOW IT CONNECTS TO THE REST
  - Reads: config/settings.yaml, config/anchors.yaml, config/map_room1.txt
  - Uses: navigation/grid_map.py (to build the map)
  - Used by: pipeline.py, ingest/__init__.py, simulator.py, positioning (anchors), ui/, scripts/, tests/
"""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def resolve(p) -> Path:
    p = Path(p)
    return p if p.is_absolute() else ROOT / p


@dataclass
class Anchor:
    id: str
    mac: str
    x: float
    y: float
    floor: int = 0
    tx_power_1m: float = -59.0

    @property
    def key(self) -> str:
        return f"ble:{self.mac.strip().upper()}"


@dataclass
class WifiAP:
    id: str
    bssid: str
    x: float
    y: float
    floor: int = 0
    tx_power_1m: float = -40.0
    channel: int = 1

    @property
    def key(self) -> str:
        return f"wifi:{self.bssid.strip().upper()}"


@dataclass
class Context:
    settings: dict
    ble_anchors: list
    wifi_aps: list
    grid: "object"      # GridMap

    @property
    def db_path(self) -> Path:
        return resolve(self.settings["paths"]["db"])


def load_settings(path=None) -> dict:
    with open(resolve(path or "config/settings.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_anchors(path):
    with open(resolve(path), encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return ([Anchor(**a) for a in d.get("ble_anchors", [])],
            [WifiAP(**w) for w in d.get("wifi_aps", [])])


def load_context(settings_path=None) -> Context:
    from server.navigation.grid_map import GridMap   # local import avoids cycles
    s = load_settings(settings_path)
    ble, wifi = load_anchors(s["paths"]["anchors"])
    grid = GridMap.from_file(resolve(s["paths"]["map"]), s["map"]["cell_size_m"])
    return Context(s, ble, wifi, grid)