"""Busca em grade e mapa construído a partir de observações locais."""

from collections import deque

DIRECTIONS = {
    'up': (-1, 0), 'down': (1, 0),
    'left': (0, -1), 'right': (0, 1),
}
SENSOR_OFFSETS = {
    **DIRECTIONS,
    'up_left': (-1, -1), 'up_right': (-1, 1),
    'down_left': (1, -1), 'down_right': (1, 1),
}
PASSABLE = {'f', 'r', 't'}


def step(position, direction):
    dr, dc = DIRECTIONS[direction]
    return position[0] + dr, position[1] + dc


def direction_between(source, destination):
    for direction in DIRECTIONS:
        if step(source, direction) == destination:
            return direction
    raise ValueError(f'Células não adjacentes: {source}, {destination}')


def shortest_path(cells, start, goal, passable=PASSABLE):
    """BFS: menor número de movimentos em uma grade sem pesos."""
    if start not in cells or goal not in cells:
        raise ValueError('Início ou alvo desconhecido no mapa')
    queue = deque([start])
    parents = {start: None}
    while queue:
        current = queue.popleft()
        if current == goal:
            path = []
            while current is not None:
                path.append(current)
                current = parents[current]
            return list(reversed(path))
        for direction in DIRECTIONS:
            neighbor = step(current, direction)
            if neighbor not in parents and cells.get(neighbor) in passable:
                parents[neighbor] = current
                queue.append(neighbor)
    raise ValueError('Alvo inacessível a partir da origem')


def nearest_unvisited_path(cells, start, visited):
    """Encontra pela BFS a célula livre ainda não visitada mais próxima."""
    queue = deque([start])
    parents = {start: None}
    while queue:
        current = queue.popleft()
        if cells.get(current) == 'f' and current not in visited:
            path = []
            while current is not None:
                path.append(current)
                current = parents[current]
            return list(reversed(path))
        for direction in DIRECTIONS:
            neighbor = step(current, direction)
            if neighbor not in parents and cells.get(neighbor) in {'f', 'r'}:
                parents[neighbor] = current
                queue.append(neighbor)
    return None


def parse_full_map(flat, shape):
    if len(shape) != 2 or shape[0] * shape[1] != len(flat):
        raise ValueError('Dimensões do mapa inconsistentes')
    cells = {}
    start = goal = None
    for index, value in enumerate(flat):
        if value not in {'b', 'f', 'r', 't'}:
            raise ValueError(f'Célula inválida: {value!r}')
        position = divmod(index, shape[1])
        cells[position] = value
        if value == 'r':
            if start is not None:
                raise ValueError('Mais de um robô no mapa')
            start = position
        elif value == 't':
            if goal is not None:
                raise ValueError('Mais de um alvo no mapa')
            goal = position
    if start is None or goal is None:
        raise ValueError('Mapa sem robô ou alvo')
    return cells, start, goal


def observe(cells, position, sensor):
    """Projeta uma leitura completa sem alterar o mapa se houver conflito."""
    pending = {position: 'r' if position == (0, 0) else 'f'}
    for name, (dr, dc) in SENSOR_OFFSETS.items():
        value = getattr(sensor, name)
        if value not in {'b', 'f', 'r', 't'}:
            raise ValueError(f'Leitura inválida em {name}: {value!r}')
        neighbor = position[0] + dr, position[1] + dc
        old = cells.get(neighbor)
        if old is not None and old != value and {old, value} != {'f', 'r'}:
            raise ValueError(f'Leituras contraditórias em {neighbor}: {old}, {value}')
        pending[neighbor] = value
    cells.update(pending)


def target_in(cells):
    targets = [position for position, value in cells.items() if value == 't']
    if len(targets) != 1:
        raise ValueError(f'Esperado um alvo observado, encontrados {len(targets)}')
    return targets[0]


def render(cells, path=(), current=None):
    positions = set(cells) | set(path)
    min_row = min(row for row, _ in positions)
    max_row = max(row for row, _ in positions)
    min_col = min(col for _, col in positions)
    max_col = max(col for _, col in positions)
    marks = {'b': '#', 'f': ' ', 'r': 'S', 't': 'T'}
    path = set(path)
    lines = []
    for row in range(min_row, max_row + 1):
        line = ''
        for col in range(min_col, max_col + 1):
            position = row, col
            char = marks.get(cells.get(position), '?')
            if position in path and char == ' ':
                char = '.'
            if position == current:
                char = 'R'
            line += char
        lines.append(line)
    return '\n'.join(lines)
