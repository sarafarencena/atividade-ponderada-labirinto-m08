"""Cliente ROS 2 para navegação com mapa e exploração por sensores."""

import argparse
import json
import time
from pathlib import Path

import rclpy
from cg_interfaces.msg import RobotSensors
from cg_interfaces.srv import GetMap, MoveCmd, Reset
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from .core import direction_between, parse_full_map, render, shortest_path


class Simulator(Node):
    def __init__(self):
        super().__init__('maze_solver')
        self.sensor = None
        self.sensor_seq = 0
        self.create_subscription(RobotSensors, '/culling_games/robot_sensors',
                                 self.on_sensor, qos_profile_sensor_data)
        self.move_client = self.create_client(MoveCmd, '/move_command')
        self.map_client = self.create_client(GetMap, '/get_map')
        self.reset_client = self.create_client(Reset, '/reset')

    def on_sensor(self, message):
        self.sensor = message
        self.sensor_seq += 1

    def wait(self, predicate, timeout=30.0):
        deadline = time.monotonic() + timeout
        while not predicate():
            if time.monotonic() >= deadline:
                raise TimeoutError('Tempo esgotado aguardando o simulador')
            rclpy.spin_once(self, timeout_sec=0.05)

    def call(self, client, request):
        if not client.wait_for_service(timeout_sec=10.0):
            raise TimeoutError(f'Serviço indisponível: {client.srv_name}')
        future = client.call_async(request)
        self.wait(lambda: future.done())
        result = future.result()
        if result is None:
            raise RuntimeError(f'Falha no serviço: {client.srv_name}')
        return result

    def fresh_sensor(self):
        old_seq = self.sensor_seq
        self.wait(lambda: self.sensor_seq > old_seq)
        return self.sensor

    def move(self, direction):
        response = self.call(self.move_client, MoveCmd.Request(direction=direction))
        if not response.success:
            raise RuntimeError(f'Movimento recusado: {direction}, posição {list(response.robot_pos)}')
        time.sleep(0.06)
        return response

    def reset(self):
        response = self.call(self.reset_client, Reset.Request(is_random=False, map_name=''))
        if not response.success:
            raise RuntimeError('O simulador recusou o reset')
        # O serviço agenda o reset; a janela o executa no próximo ciclo.
        time.sleep(0.2)
        self.fresh_sensor()
        return response.loaded_map_name


def follow_path(sim, path, start_absolute=None):
    last_response = None
    for source, destination in zip(path, path[1:]):
        last_response = sim.move(direction_between(source, destination))
        if start_absolute is not None:
            offset = (destination[0] - path[0][0], destination[1] - path[0][1])
            expected = (start_absolute[0] + offset[0], start_absolute[1] + offset[1])
            if tuple(last_response.robot_pos) != expected:
                raise RuntimeError(f'Pose inesperada: {tuple(last_response.robot_pos)} != {expected}')
    return last_response


def save_result(path, mode, cells, route, **metrics):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        'modo': mode,
        'origem': list(route[0]),
        'alvo': list(route[-1]),
        'movimentos_rota': len(route) - 1,
        'rota': [list(position) for position in route],
        'mapa': [[row, col, value] for (row, col), value in sorted(cells.items())],
        'metricas': metrics,
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Navegação no Culling Games')
    parser.add_argument('modo', choices=['parte1'])
    parser.add_argument('--saida', type=Path, default=Path('resultados/ultima_execucao.json'))
    args = parser.parse_args()
    rclpy.init()
    sim = Simulator()
    try:
        response = sim.call(sim.map_client, GetMap.Request())
        cells, start, goal = parse_full_map(response.occupancy_grid_flattened,
                                            response.occupancy_grid_shape)
        route = shortest_path(cells, start, goal)
        follow_path(sim, route, start)
        save_result(args.saida, args.modo, cells, route, celulas_conhecidas=len(cells))
        print(f'Parte 1: alvo alcançado em {len(route) - 1} movimentos.')
        print(render(cells, route))
        print(f'Resultado: {args.saida}')
    finally:
        sim.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
