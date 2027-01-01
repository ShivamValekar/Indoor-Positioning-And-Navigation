# config/

WHAT THIS FOLDER MUST HOLD: everything you edit to adapt the system to a room or a tag, with no code change.

| File | Purpose | Read by |
|---|---|---|
| settings.yaml | which tag source (sim / serial / udp), tuning numbers, paths of the other files | server/config.py |
| anchors.yaml | beacons (address, x/y position, strength at 1 m) and Wi-Fi routers | server/config.py |
| map_room1.txt | the room drawn in text. `#` = obstacle, any other character = free floor, one character = `map.cell_size_m` metres. Origin = top-left corner, x right, y down. **This file cannot contain comment lines: every character is part of the map.** | server/navigation/grid_map.py |

Dependencies: beacon ids in anchors.yaml must equal the `id` your tag sends (docs/data-format.md). Beacon coordinates must lie inside the map.
