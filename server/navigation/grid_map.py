"""server/navigation/grid_map.py

Hand-drawn text map -> grid. '#' = obstacle, anything else = free floor.
Origin is the top-left corner, x grows right, y grows DOWN (same as the screen).

WHAT IT DOES
  Turns the hand-drawn text map into a grid (`#` = obstacle, anything else = floor, one character = one square). Answers: is this square free? which square is this point in? how many obstacles lie between two points?

HOW IT CONNECTS TO THE REST
  - Reads: config/map_room1.txt (through config.py)
  - Used by: navigation/astar.py, ingest/simulator.py (wall losses), survey/collector.py (where to survey), ui/, scripts/
"""

from __future__ import annotations
import math
from pathlib import Path


class GridMap:
    def __init__(self, rows, cell_size=0.5):
        rows = [r.rstrip("\n") for r in rows if r.strip()]
        if not rows:
            raise ValueError("map is empty")
        w = max(len(r) for r in rows)
        self.rows = [r.ljust(w, "#") for r in rows]     # short rows are padded with walls
        self.cell = cell_size
        self.n_rows, self.n_cols = len(self.rows), w
        self.width_m, self.height_m = w * cell_size, len(self.rows) * cell_size

    @classmethod
    def from_file(cls, path, cell_size=0.5):
        return cls(Path(path).read_text(encoding="utf-8").splitlines(), cell_size)

    def in_bounds(self, r, c):
        return 0 <= r < self.n_rows and 0 <= c < self.n_cols

    def is_free(self, r, c):
        return self.in_bounds(r, c) and self.rows[r][c] != "#"

    def world_to_cell(self, x, y):
        r = min(max(int(y // self.cell), 0), self.n_rows - 1)
        c = min(max(int(x // self.cell), 0), self.n_cols - 1)
        return r, c

    def cell_to_world(self, r, c):
        return (c + 0.5) * self.cell, (r + 0.5) * self.cell

    def nearest_free(self, r, c, max_radius=10):
        if self.is_free(r, c):
            return r, c
        for rad in range(1, max_radius + 1):
            best = None
            for dr in range(-rad, rad + 1):
                for dc in range(-rad, rad + 1):
                    if max(abs(dr), abs(dc)) == rad and self.is_free(r + dr, c + dc):
                        dist = math.hypot(dr, dc)
                        if best is None or dist < best[0]:
                            best = (dist, r + dr, c + dc)
            if best:
                return best[1], best[2]
        return None

    def obstacles_between(self, p0, p1) -> int:
        """Number of distinct obstacle cells the straight line p0->p1 passes through."""
        dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        steps = max(int(dist / (self.cell / 4)), 1)
        hit = set()
        for i in range(steps + 1):
            t = i / steps
            x, y = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
            r, c = int(y // self.cell), int(x // self.cell)
            if not self.is_free(r, c):
                hit.add((r, c))
        return len(hit)

    def free_cells(self):
        return [(r, c) for r in range(self.n_rows) for c in range(self.n_cols) if self.is_free(r, c)]