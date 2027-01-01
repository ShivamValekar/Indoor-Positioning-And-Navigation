"""server/navigation/astar.py

A* shortest path on the grid (8-directional, no corner cutting).

WHAT IT DOES
  Finds the shortest route around obstacles with A*, then removes unnecessary turns.

HOW IT CONNECTS TO THE REST
  - Uses: grid_map.py
  - Used by: ui/app.py and ui/app_tk.py (route to the clicked destination), scripts/poster_experiments.py, scripts/table62_experiment.py, tests/test_navigation.py
"""

from __future__ import annotations
import heapq
import math

_DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def _h(a, b):   # octile distance
    dr, dc = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dr + dc) + (math.sqrt(2) - 2) * min(dr, dc)


def find_path(grid, start_xy, goal_xy, simplify=True):
    """Returns a list of (x, y) metre waypoints from start to goal, or None if unreachable."""
    s = grid.nearest_free(*grid.world_to_cell(*start_xy))
    g = grid.nearest_free(*grid.world_to_cell(*goal_xy))
    if s is None or g is None:
        return None
    openq, counter = [(_h(s, g), 0, s)], 0
    cost, came, closed = {s: 0.0}, {}, set()
    while openq:
        _, _, cur = heapq.heappop(openq)
        if cur in closed:
            continue
        if cur == g:
            cells = [cur]
            while cur in came:
                cur = came[cur]
                cells.append(cur)
            cells.reverse()
            pts = [grid.cell_to_world(*c) for c in cells]
            pts[0] = tuple(start_xy)
            return _simplify(grid, pts) if simplify else pts
        closed.add(cur)
        for dr, dc in _DIRS:
            nr, nc = cur[0] + dr, cur[1] + dc
            if not grid.is_free(nr, nc):
                continue
            if dr and dc and not (grid.is_free(cur[0] + dr, cur[1]) and grid.is_free(cur[0], cur[1] + dc)):
                continue
            ncost = cost[cur] + (math.sqrt(2) if dr and dc else 1.0)
            if ncost < cost.get((nr, nc), 1e18):
                cost[(nr, nc)] = ncost
                came[(nr, nc)] = cur
                counter += 1
                heapq.heappush(openq, (ncost + _h((nr, nc), g), counter, (nr, nc)))
    return None


def _simplify(grid, pts):
    """Greedy line-of-sight shortcut: drop waypoints you can walk straight past."""
    out, i = [pts[0]], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and grid.obstacles_between(pts[i], pts[j]) > 0:
            j -= 1
        out.append(pts[j])
        i = j
    return out