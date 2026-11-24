# Navegação autônoma em labirinto

Solução das duas partes da ponderada com o simulador [Culling Games](https://github.com/rmnicola/culling_games). O robô anda uma célula por comando. A parte 1 usa o mapa completo e busca em largura (BFS). A parte 2 constrói um mapa com sensores locais, volta à origem e usa BFS no mapa descoberto. A rota é salva para reprodução no mesmo labirinto.

## Preparação

Ambiente testado: Ubuntu com ROS 2 Jazzy, Python 3.12, `colcon`, `python3-venv` e acesso ao GitHub. Na raiz do projeto:

```bash
./instalar.sh
```

O script clona o simulador na pasta `.simulator`, cria `.venv` para o Pygame e compila os pacotes. O clone e os arquivos de compilação ficam fora do Git. O script acrescenta uma pausa de 16 ms ao laço gráfico do clone local. Isso permite que a thread ROS atenda os serviços sem alterar o mapa nem as regras de movimento. Em cada terminal novo, execute:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

Abra o simulador em um terminal. O mapa pequeno ajuda a acompanhar cada passo:

```bash
.venv/bin/python install/cg/lib/cg/maze --map mini_validacao.csv
```

Em outro terminal, rode **uma** das opções abaixo. Para repetir uma experiência, reinicie o simulador antes de usar `parte1` ou `explorar`:

```bash
ros2 run maze_solver maze_solver parte1 --saida resultados/parte1.json
ros2 run maze_solver maze_solver explorar --saida resultados/exploracao.json
ros2 run maze_solver maze_solver reproduzir --saida resultados/exploracao.json
```

`reproduzir` reinicia o mesmo mapa pelo serviço `/reset` e executa a rota salva pela exploração. Para experimentar um labirinto original, troque `mini_validacao.csv` por `1.csv` a `10.csv` ou `test.csv` no comando do simulador. A exploração desses mapas maiores leva mais tempo porque visita todas as células livres alcançáveis antes de chegar ao alvo.

## Como funciona

O referencial do mapa é linha e coluna. `up` diminui a linha; `right` aumenta a coluna. Na parte 2, a pose inicial local é `(0, 0)` e cada movimento confirmado atualiza essa pose. As oito leituras são projetadas no mapa local. Uma busca em profundidade (DFS) visita células livres ainda não percorridas e usa o caminho de volta para retornar à origem. O alvo não é atravessado durante o mapeamento, porque o simulador encerra a partida ao alcançá-lo. Em seguida, BFS encontra a rota com o menor número de movimentos no mapa descoberto.

BFS é apropriada porque cada passo tem o mesmo custo. A rota da parte 2 é ótima entre as células alcançáveis: a DFS cobre todas as células livres acessíveis sem passar pelo alvo. Nenhum caminho até o alvo precisa atravessar o alvo antes do último passo. A busca não permite diagonais, mesmo que o sensor as observe, pois o serviço de movimento só aceita quatro direções.

O arquivo JSON em `resultados/` registra mapa, rota e métricas. `#` representa parede, `?` desconhecido, `S` origem, `T` alvo e `.` a rota na saída textual. O mapa construído é suficiente para reproduzir a rota após o reset, sem consultar `/get_map` na parte 2.

## Estrutura

- `src/maze_solver/maze_solver/core.py`: mapa, pose e BFS.
- `src/maze_solver/maze_solver/cli.py`: comunicação ROS, exploração e reprodução.
- `mapas/mini_validacao.csv`: labirinto pequeno para demonstração.
- `explicacao/`: guia de estudo e evidências locais, ignorados pelo Git.

O simulador pertence ao [projeto original](https://github.com/rmnicola/culling_games), publicado sob licença MIT. Nenhum arquivo dele foi copiado para o código versionável desta solução.
