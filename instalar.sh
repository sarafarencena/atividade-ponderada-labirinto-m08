#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
SIMULATOR_REVISION=a6c182a74606bcd80d24fc3a20710b55decc863a
if [ ! -d .simulator/.git ]; then
  git clone https://github.com/rmnicola/culling_games.git .simulator
  git -C .simulator checkout --detach "$SIMULATOR_REVISION"
fi
CURRENT_REVISION=$(git -C .simulator rev-parse HEAD)
if [ "$CURRENT_REVISION" != "$SIMULATOR_REVISION" ]; then
  echo "A pasta .simulator usa outra revisão. Consulte o README." >&2
  exit 1
fi
if [ ! -d .venv ]; then
  python3 -m venv --system-site-packages .venv
fi
.venv/bin/python -c 'import pygame' 2>/dev/null || .venv/bin/pip install "pygame==2.6.1"
.venv/bin/python -c 'import pytest' 2>/dev/null || .venv/bin/pip install "pytest>=7,<9"
cp mapas/mini_validacao.csv .simulator/src/cg/maps/mini_validacao.csv
# A pausa libera a thread de serviços ROS do laço gráfico do simulador.
python3 - <<'PATCH'
from pathlib import Path
source = Path('.simulator/src/cg/cg/Game.py')
content = source.read_text()
old = '            pygame.display.flip()'
new = '            pygame.display.flip()\n            pygame.time.wait(16)'
if new not in content:
    if old not in content:
        raise SystemExit('Laço gráfico do simulador não encontrado')
    source.write_text(content.replace(old, new, 1))
PATCH
set +u
source /opt/ros/jazzy/setup.bash
set -u
colcon build --base-paths src .simulator/src
