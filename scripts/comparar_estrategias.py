"""Compara as explorações nos mapas originais sem abrir a janela ROS."""

import csv
from pathlib import Path
from types import SimpleNamespace

from maze_solver.cli import explore, explore_frontiers
from maze_solver.core import SENSOR_OFFSETS, parse_full_map, shortest_path, step


class SimulatorOffline:
    """Fornece ao algoritmo apenas movimentos e sensores locais."""

    def __init__(self, grid):
        self.grid = grid
        self.origin = next((r, c) for r, row in enumerate(grid)
                           for c, value in enumerate(row) if value == 'r')
        self.position = self.origin

    def fresh_sensor(self):
        row, col = self.position
        return SimpleNamespace(**{
            name: self.grid[row + dr][col + dc]
            for name, (dr, dc) in SENSOR_OFFSETS.items()
        })

    def move(self, direction):
        destination = step(self.position, direction)
        if self.grid[destination[0]][destination[1]] not in {'f', 'r'}:
            raise RuntimeError(f'Movimento inválido: {direction}, {destination}')
        self.position = destination
        return SimpleNamespace(success=True)


def main():
    root = Path(__file__).resolve().parents[1]
    maps_dir = root / '.simulator/src/cg/maps'
    if not maps_dir.is_dir():
        raise SystemExit('Simulador ausente. Execute ./instalar.sh primeiro.')

    print('Mapa         DFS  Fronteiras  Rota ótima')
    total_dfs = total_frontiers = 0
    for filename in [*(f'{number}.csv' for number in range(1, 11)), 'test.csv']:
        with (maps_dir / filename).open(newline='') as file:
            grid = list(csv.reader(file))
        flat = [value for row in grid for value in row]
        complete, start, goal = parse_full_map(flat, (len(grid), len(grid[0])))
        optimal = len(shortest_path(complete, start, goal)) - 1

        dfs_robot = SimulatorOffline(grid)
        _, dfs_route, dfs_steps, _ = explore(dfs_robot)
        frontier_robot = SimulatorOffline(grid)
        _, frontier_route, frontier_steps, _ = explore_frontiers(frontier_robot)
        if (dfs_robot.position != start or frontier_robot.position != start or
                len(dfs_route) - 1 != optimal or len(frontier_route) - 1 != optimal):
            raise RuntimeError(f'Resultado inconsistente em {filename}')
        total_dfs += dfs_steps
        total_frontiers += frontier_steps
        print(f'{filename:12} {dfs_steps:4} {frontier_steps:10} {optimal:11}')

    reduction = 100 * (total_dfs - total_frontiers) / total_dfs
    print(f'Total        {total_dfs:4} {total_frontiers:10}')
    print(f'Redução total de movimentos de exploração: {reduction:.1f}%')
    print('Todas as rotas finais têm comprimento ótimo.')


if __name__ == '__main__':
    main()
