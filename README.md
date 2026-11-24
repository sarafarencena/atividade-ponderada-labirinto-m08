# Navegação autônoma em labirinto

Solução das duas partes da ponderada com o simulador [Culling Games](https://github.com/rmnicola/culling_games). O robô anda uma célula por comando. A parte 1 usa o mapa completo e busca em largura (BFS). A parte 2 constrói um mapa com sensores locais, volta à origem e usa BFS no mapa descoberto. A rota é salva para reprodução no mesmo labirinto.

## Preparação

Ambiente testado: Ubuntu com ROS 2 Jazzy, Python 3.12, `git`, `colcon`, `python3-venv`, `python3-pip` e acesso ao GitHub e ao PyPI. O ROS 2 e o `colcon` precisam estar instalados antes. Na raiz do projeto:

```bash
./instalar.sh
```

O script clona o simulador na pasta `.simulator` na revisão `a6c182a`, instala Pygame 2.6.1 em `.venv` e compila os pacotes. Se já existir uma pasta `.simulator` de outra revisão, o script para e pede que você confira essa pasta; renomeie-a e rode o script novamente para baixar a revisão testada. O clone e os arquivos de compilação ficam fora do Git. O script acrescenta uma pausa de 16 ms ao laço gráfico do clone local. Isso permite que a thread ROS atenda os serviços sem alterar o mapa nem as regras de movimento. Em cada terminal novo, execute:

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

## Arquivos gerados e ignorados

Tudo o que o programa precisa para ser executado está no repositório ou é criado por `./instalar.sh`. O PDF do enunciado e o guia pessoal de estudo não são necessários para executar a solução.

| Caminho ignorado | Como é obtido | Precisa antes de executar? |
| --- | --- | --- |
| `.simulator/` | Clone do Culling Games na revisão indicada acima, criado pelo script | Sim; o script baixa automaticamente. É necessário acesso ao GitHub na primeira instalação. |
| `.venv/` | Ambiente Python criado pelo script com Pygame | Sim; o script cria automaticamente. É necessário acesso ao PyPI na primeira instalação. |
| `build/`, `install/`, `log/` | Saídas do `colcon build` executado pelo script | `install/` é necessário para os comandos ROS, mas é gerado na instalação. |
| `resultados/` | Mapas, rotas e métricas gerados ao executar o solucionador | Não; é criado na primeira execução. |
| `tests/`, `explicacao/` | Testes e guia de estudo locais | Não; o funcionamento e os comandos de avaliação estão neste README. |
| PDF do enunciado, `__pycache__/`, `.pytest_cache/` | Material da atividade e arquivos temporários | Não. |

O mapa de demonstração `mapas/mini_validacao.csv`, o código do robô e o script de instalação **estão versionados**. Para avaliar, execute `./instalar.sh`, abra o simulador no primeiro terminal e rode `explorar_rapido` e `reproduzir` no segundo. A saída informa células visitadas, movimentos de exploração e comprimento da rota.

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

## Exploração por fronteiras

A opção `explorar_rapido` escolhe, com BFS, a célula livre ainda não visitada mais próxima. O robô continua mapeando antes de entrar no alvo e retorna à origem para calcular a rota final:

```bash
ros2 run maze_solver maze_solver explorar_rapido --saida resultados/fronteiras.json
ros2 run maze_solver maze_solver reproduzir --saida resultados/fronteiras.json
```

Em uma comparação com os mapas originais, a rota final manteve o mesmo comprimento em todos os 11 casos. Nos mapas `1.csv` a `10.csv`, que têm corredores em árvore, ambas as estratégias gastaram 780 movimentos de exploração. No `test.csv`, com muitos caminhos alternativos, a escolha por fronteiras reduziu os movimentos de 1454 para 786, cerca de 46%. Esses números contam apenas a exploração e o retorno à origem; a rota final é medida à parte.
