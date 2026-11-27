import csv
from types import SimpleNamespace

import pytest

from maze_solver.cli import explore, explore_frontiers
from maze_solver.core import (SENSOR_OFFSETS, direction_between, parse_full_map,
                              shortest_path, step)


class FakeSimulator:
    def __init__(self, grid):
        self.grid = grid
        self.start = next((r, c) for r, row in enumerate(grid)
                          for c, value in enumerate(row) if value == 'r')
        self.pos = self.start

    def fresh_sensor(self):
        r, c = self.pos
        return SimpleNamespace(**{
            name: self.grid[r + dr][c + dc]
            for name, (dr, dc) in SENSOR_OFFSETS.items()
        })

    def move(self, direction):
        next_pos = step(self.pos, direction)
        assert self.grid[next_pos[0]][next_pos[1]] in {'f', 'r'}
        self.pos = next_pos
        return SimpleNamespace(success=True)


MAP_FILES = [f'.simulator/src/cg/maps/{name}.csv'
             for name in [*(f'{number}' for number in range(1, 11)),
                          'test', 'mini_validacao']]


@pytest.mark.parametrize('filename', MAP_FILES)
def test_exploration_finds_global_shortest_route(filename):
    with open(filename, newline='') as file:
        grid = list(csv.reader(file))
    sim = FakeSimulator(grid)
    cells, route, steps, visited = explore(sim)
    flat = [value for row in grid for value in row]
    full_cells, start, goal = parse_full_map(flat, (len(grid), len(grid[0])))
    expected = shortest_path(full_cells, start, goal)
    assert sim.pos == sim.start
    assert len(route) == len(expected)
    assert route[0] == (0, 0)
    assert steps == 2 * (visited - 1)
    assert all(cells[position] in {'f', 'r', 't'} for position in route)
    assert all(direction_between(a, b) for a, b in zip(route, route[1:]))


def test_unreachable_target_raises():
    with pytest.raises(ValueError, match='inacessível'):
        shortest_path({(0, 0): 'r', (0, 1): 'b', (0, 2): 't'},
                      (0, 0), (0, 2))


@pytest.mark.parametrize('filename', MAP_FILES)
def test_frontier_strategy_keeps_shortest_route(filename):
    with open(filename, newline='') as file:
        grid = list(csv.reader(file))
    sim = FakeSimulator(grid)
    cells, route, steps, visited = explore_frontiers(sim)
    full_cells, start, goal = parse_full_map(
        [value for row in grid for value in row], (len(grid), len(grid[0])))
    assert sim.pos == sim.start
    assert len(route) == len(shortest_path(full_cells, start, goal))
    assert visited >= 1
    assert steps >= visited - 1
    assert all(cells[position] in {'f', 'r', 't'} for position in route)
