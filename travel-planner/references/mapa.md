# Itinerário e mapa do site

O mapa e os passos do dia formam um só widget, o **Itinerário**: um separador por dia, com a temperatura, o mapa à esquerda e os passos à direita. As paragens têm o número da ordem do dia, no mapa e no ícone do passo. **Cada percurso** está no passo a que leva, com tempo e meio de transporte. Cada percurso do dia tem a sua cor, igual na linha do mapa e no ícone do transporte. Quando dois caminhos passam pela mesma rua, ficam lado a lado. Passar o rato num passo acende só esse caminho no mapa. Passar o rato num pino acende os passos. Abrir um passo fecha o anterior, aproxima o mapa e desenha a linha. O ícone do transporte segue à frente da linha enquanto ela se desenha, e no fim fica a meio do caminho. O avião aponta para onde vai. O botão Percorrer mostra o dia todo, percurso a percurso. O mapa fica preso ao cimo enquanto se percorrem os passos, no computador e no telemóvel ao alto. Pára no último passo e nunca tapa o esforço nem o Bom saber.

O mapa desenha-se a partir dos passos. Não há uma lista de percursos à parte: cada passo tem o seu `lugar` e o seu `caminho`, e quando a ordem muda o mapa muda com ela.

## Dados

Vai em `mapa`, no ficheiro da viagem.

```json
"mapa":{"credito":"© OpenStreetMap",
 "fundos":[{"ficheiro":"mapa/regiao.webp","escuro":"mapa/regiao-noite.webp","oeste":12.2,"norte":42.1,"escala":30.5}],
 "lugares":{"hotel":["Hotel Roma",12.4964,41.9028],"coliseu":["Coliseu",12.4922,41.8902]},
 "nomes":[["Trastevere",12.469,41.888,5,36]],
 "rotas":{"hotel|coliseu|metro":{"m":20,"c":"de metro, linha B","n":600,"p":"1249640,4190280 1249220,4189020"}}}
```

| Campo | O que é |
|---|---|
| `fundos` | Imagens da zona mais larga para a mais pequena, cada uma com a versão escura em `escuro`. `oeste` e `norte` são o canto de cima à esquerda, em graus. `escala` são metros de EPSG:3857 por píxel |
| `lugares` | Nome curto, longitude, latitude. Todos os sítios do catálogo, os hotéis e os aeroportos. |
| `nomes` | Bairros e cidades escritos no mapa: nome, longitude, latitude, escala mínima e máxima em que aparecem. Esconde-se quando uma paragem do dia tem o mesmo nome |
| `rotas` | Biblioteca de caminhos, com a chave `de\|para\|modo`. Serve nos dois sentidos |

Numa rota: `m` são os minutos porta a porta, `c` é o texto depois do tempo, `n` são os metros a pé até à paragem e depois dela, e `p` é o desenho, em longitude e latitude vezes 100 000. Os modos são `voo`, `carro`, `metro`, `comboio`, `autocarro`, `pe`, `bicicleta` e `barco`. Um voo não precisa de desenho: faz um arco.

Sem rota, a página traça uma linha direita e estima os minutos pela distância. Por isso, prepara as rotas entre sítios que costumam seguir-se: hotel e cada sítio, vizinhos a pé, aeroportos e parques. Quando mudares a ordem, volta a escolher o modo: a pé até 30 minutos, transporte acima disso.

As cores saem sozinhas, pela ordem do dia. São oito, em `assets/mapa.css`, com versão clara e escura. Não troques a ordem: separa as cores seguidas também para quem as confunde.

## Percursos

- A pé e de carro: `https://routing.openstreetmap.de/routed-foot/route/v1/driving/LON,LAT;LON,LAT?overview=full&geometries=geojson` (ou `routed-car`). Simplifica a linha a cerca de 5 metros. Este serviço dá também o tempo.
- Metro e comboio: liga as estações por onde passa. Junta a caminhada até à estação e a partir dela.
- O tempo é porta a porta e bate com as horas do roteiro. Só o de um voo é exato. Diz isto na conversa, não no site.

## Imagens de fundo

Usa OpenFreeMap, com dados do OpenStreetMap. O crédito fica visível no canto do mapa: a licença obriga. Não uses imagens do Google Maps.

A página publicada não carrega mapas de fora, por isso as imagens vão lá dentro. Cinco ou seis zonas chegam, e juntas, com as versões escuras, ficam abaixo de 2500 KB:

| Zona | `escala` | Capturas |
|---|---|---|
| Voo, com origem e destino | 2208 | 2, uma por cima da outra |
| Arredores | 160 | 1 |
| Região, com os aeroportos | 30 a 45 | 4. Tem de caber o aeroporto e todas as paragens desse dia |
| Cidade | 6 | 4 a 6 |
| Centro ou parque, com muitas paragens juntas | 2 a 2,6 | 4 |

1. Abre `https://tiles.openfreemap.org/styles/positron` no navegador. Se a linha de comandos chegar lá, usa o Playwright.
2. Carrega `https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js` e cria o mapa em ecrã inteiro com a fonte `https://tiles.openfreemap.org/planet`.
3. Usa estas cores. Claro: terra `#ececef`, ruas `#ffffff`, água `#9fd0f2`, verde `#cfe6c4`, edifícios `#dedee3`, carris `#cfcfd6`. Escuro: terra `#1f1f22`, ruas `#3d3d43`, água `#1b4568`, verde `#223a2a`, edifícios `#27272b`, carris `#333338`. Captura tudo duas vezes, uma em cada. Converter as cores depois deixa contornos sujos. Sem textos: os nomes vêm de `nomes`. Esconde o que passa em túnel. Na zona do voo, só terra, água e fronteiras.
4. Para cada captura, com `X = lon × π/180 × 6378137` e `Y = 6378137 × ln(tan(π/4 + lat × π/360))`, o centro é `X(oeste) + (coluna + 0,5) × largura × escala` e `Y(norte) − (linha + 0,5) × altura × escala`. O zoom é `log2(40075016,686 ÷ 512 ÷ escala)`. Espera pelo evento `idle`. Tira o rato do quadro.
5. `python3 scripts/monta_mapa.py mapa/cidade.webp COLUNAS captura1.jpg …`, da esquerda para a direita e de cima para baixo. Na zona do voo junta `--sem-margem`.
6. Gera o site e corre `qa_site.py`. Vê as imagens `*-mapa.png`, no claro e no escuro. Confirma que as linhas seguem o rio, as ruas e a linha do comboio.
