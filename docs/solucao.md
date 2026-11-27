# Navegação e mapeamento do labirinto

O projeto resolve as duas partes da atividade com um cliente ROS 2 para o simulador Culling Games. Na primeira parte, o cliente recebe o mapa inteiro e calcula uma rota até o alvo. Na segunda, ele constrói seu próprio mapa com as leituras locais do robô. Ao terminar a exploração, volta à posição inicial, calcula a rota e a percorre. O comando `reproduzir` reinicia o mesmo labirinto e executa a rota salva. O [README](../README.md) traz os comandos de instalação e execução.

## Como o cliente conversa com o simulador

O simulador publica as oito células vizinhas no tópico `/culling_games/robot_sensors`. O cliente se inscreve nesse tópico e envia cada movimento pelo serviço `/move_command`. A resposta informa se o passo foi aceito e qual é a posição do robô. O serviço `/get_map` é usado somente na parte 1, pois na parte 2, consultar esse serviço daria ao cliente as paredes que ele deveria descobrir. O serviço `/reset` entra na reprodução, para começar de novo no mesmo mapa.

As posições são pares `(linha, coluna)`. Subir reduz a linha em um, ir à direita aumenta a coluna em um. Os sensores mostram diagonais, mas o serviço de movimento aceita apenas `up`, `down`, `left` e `right`. Por isso, o mapa registra as leituras diagonais sem tratá-las como passos possíveis.

## Parte 1: rota com o mapa completo

A resposta de `/get_map` vem como uma lista de células e as dimensões da grade. O código em [`core.py`](../src/maze_solver/maze_solver/core.py) reconstrói as posições, identifica o robô (`r`) e o alvo (`t`) e rejeita um mapa com dimensões inconsistentes, valores desconhecidos ou mais de uma origem ou alvo.

Cada célula transitável é um ponto de um grafo, duas células têm ligação quando compartilham um lado e uma parede (`b`) não entra na busca. A busca em largura (BFS), examina primeiro os pontos a um passo da origem, depois os pontos a dois passos e assim por diante. Como todo movimento custa um passo, a primeira chegada ao alvo dá uma rota com o menor número de movimentos. O código guarda de qual célula veio a cada visita para reconstruir o caminho. Durante a execução, compara a posição devolvida por `/move_command` com a posição esperada.

## Parte 2: posição local e mapa descoberto

O tópico de sensores não informa a coordenada inicial. O cliente chama a posição de partida de `(0, 0)` e usa essa origem para seu mapa. Após cada movimento confirmado, soma o deslocamento correspondente. Se estiver em `(2, 3)` e o sensor indicar uma parede à direita, registra a parede em `(2, 4)`. Essa atualização é uma forma de odometria discreta adequada ao simulador, que move o robô uma célula por vez.

O mapa só aceita uma leitura quando ela é consistente com as células já registradas. Uma mensagem antiga do sensor pode chegar depois da resposta de um movimento. Nesse caso, o cliente espera outra leitura antes de atualizar o mapa. Ele também não supõe que uma célula ainda desconhecida esteja livre. Isso evita planejar um trajeto através de uma região que o robô não observou.

A primeira estratégia de exploração usa busca em profundidade (DFS). Ela visita uma célula livre ainda não visitada e guarda o trajeto em uma pilha. Quando não há outra célula nova ao lado, volta pelo mesmo caminho. Ao final, está na origem. Uma célula visitada deixa de ser um novo destino de exploração, mas pode ser atravessada de novo para voltar ou chegar a outra região.

O alvo é registrado quando aparece no sensor, mas o robô não entra nele durante o mapeamento, o simulador encerra a partida quando o alvo é alcançado. Depois da exploração, a mesma BFS da parte 1 calcula uma rota no mapa construído. O arquivo JSON em `resultados/` guarda o mapa, a rota e as contagens de movimentos. O cliente percorre a rota e confere que a posição final informada pelo serviço coincide com a posição do alvo.

O mapa pode conservar células desconhecidas, marcadas com `?` na saída textual. Isso inclui regiões inacessíveis e lugares que só poderiam ser vistos depois de passar pelo alvo. Para calcular a menor rota **até** o alvo, basta conhecer as células livres alcançáveis antes dele, de modo que qualquer rota termina quando chega à célula `t`.

## Segunda estratégia de exploração

A opção `explorar_rapido` troca a escolha do próximo destino. Uma BFS procura, entre as células livres já conhecidas, a que ainda não foi visitada e está mais perto da posição atual. O robô segue até ela, observa os arredores e repete o processo. Ao terminar, calcula um caminho de volta à origem sem atravessar o alvo. O cálculo da rota final continua igual ao da primeira estratégia.

Essa mudança reduz deslocamentos desnecessários quando há caminhos alternativos. Nos mapas `1.csv` a `10.csv`, as duas estratégias fizeram 780 movimentos de exploração em cada mapa. Esses mapas têm corredores em árvore, então cobrir todos os ramos e voltar à origem exige percorrer as ligações na ida e na volta. No mapa aberto `test.csv`, a DFS fez 1454 movimentos e a estratégia por fronteiras fez 786, uma redução de cerca de 46%. O custo é calcular uma nova BFS durante a exploração. O [script de comparação](../scripts/comparar_estrategias.py) reproduz esses números.

## Reprodução e verificação

Depois de `explorar` ou `explorar_rapido`, o comando `reproduzir` lê a rota salva, chama `/reset` e a executa no mesmo labirinto. No mapa pequeno `mini_validacao.csv`, as duas partes encontraram uma rota de seis movimentos, após colocar as coordenadas no mesmo referencial, as rotas foram idênticas. A reprodução também chegou ao alvo em seis movimentos.

No arquivo [`mini_validacao.csv`](../mapas/mini_validacao.csv), o robô começa em `(1, 1)` e o alvo está em `(3, 5)`. A parte 1 encontra a sequência `direita, direita, baixo, baixo, direita, direita`. Na parte 2, a mesma sequência vai de `(0, 0)` a `(2, 4)`, porque a posição inicial foi definida como origem local. Somar `(1, 1)` às posições da segunda rota faz as duas coincidirem. Esse exemplo permite conferir a relação entre posição, mapa e planejamento sem depender apenas do número final de movimentos.

A comunicação com o ROS e os três modos de execução estão em [`cli.py`](../src/maze_solver/maze_solver/cli.py). A conversão do mapa, a projeção dos sensores e as buscas ficam em [`core.py`](../src/maze_solver/maze_solver/core.py).

Os [testes](../tests/test_solver.py) verificam as duas estratégias nos dez mapas numerados, em `test.csv` e no mapa pequeno. Eles fornecem aos algoritmos de exploração apenas sensores locais e movimentos. O mapa completo é usado separadamente para calcular a referência de menor caminho. Os 25 casos cobrem o retorno à origem, o comprimento da rota, a contagem de passos da DFS e o caso de alvo inacessível. Esses testes são rápidos e não abrem a janela do jogo. A execução com os serviços ROS foi verificada à parte no simulador, como descrito acima.

## Limites da implementação

A solução pressupõe paredes fixas e um único cliente movendo o robô. Se outro processo mudar sua posição, o mapa local pode deixar de corresponder ao simulador. Uma chamada de movimento recusada interrompe a execução, não há replanejamento para obstáculos que apareçam durante a partida.

As mensagens do sensor não trazem posição nem carimbo de tempo. A espera por uma leitura nova e a checagem de consistência reduziram erros observados nos testes com ROS, mas uma mensagem antiga pode parecer válida em um corredor com vizinhança igual. Em um robô físico, também haveria erro acumulado de movimento e seria necessário acrescentar uma forma de corrigir a pose com as medições do ambiente.

O laço gráfico do simulador consumia tempo da thread que responde aos serviços ROS neste ambiente. O [`instalar.sh`](../instalar.sh) acrescenta uma pausa de 16 ms ao clone local do simulador. A alteração não muda as células, as leituras nem as regras de movimento.
