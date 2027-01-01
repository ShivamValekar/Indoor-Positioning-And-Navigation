"""tests/test_navigation.py

WHAT IT DOES
  Checks that routes go around obstacles, never through walls, and that an unreachable goal gives no route.

HOW IT CONNECTS TO THE REST
  - Tests: server/navigation/grid_map.py, astar.py
"""

from server.navigation.astar import find_path
from server.navigation.grid_map import GridMap

ROWS = ["#######",
        "#.....#",
        "#.###.#",
        "#.#...#",
        "#.....#",
        "#######"]


def test_path_goes_around_obstacle():
    g = GridMap(ROWS, 1.0)
    path = find_path(g, (1.5, 1.5), (3.5, 3.5), simplify=False)
    assert path and all(g.is_free(*g.world_to_cell(*p)) for p in path)


def test_simplified_path_never_crosses_wall():
    g = GridMap(ROWS, 1.0)
    path = find_path(g, (1.5, 1.5), (5.5, 4.5))
    assert path and all(g.obstacles_between(a, b) == 0 for a, b in zip(path, path[1:]))


def test_unreachable():
    g = GridMap(["#####", "#.#.#", "#####"], 1.0)
    assert find_path(g, (1.5, 1.5), (3.5, 1.5)) is None