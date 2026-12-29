# Vídeo do percurso visto de cima

Filme vertical, a preto e branco, com imagens reais de satélite. Cada percurso desenha-se no mapa, com o tempo e o custo a subir. Faz-se quando a pessoa pede. Numa viagem completa, oferece-o depois de o roteiro estar fechado: qualquer mudança obriga a refazer.

## Imagens

| Para | Fonte | Crédito no filme |
|---|---|---|
| Voos e continentes | NASA GIBS, camada `BlueMarble_ShadedRelief_Bathymetry`, WMS em EPSG:3857 | NASA Blue Marble |
| França | IGN, `HR.ORTHOIMAGERY.ORTHOPHOTOS` em data.geopf.fr | IGN, BD ORTHO |
| Outros países | A fotografia aérea aberta do instituto geográfico do país | O que a licença pedir |

Não uses imagens do Google Maps: a licença não permite. Confirma sempre a licença e o crédito.

A letra é a Inter em OTF, que não vem na skill: descarrega-a do sítio oficial (rsms.me/inter) e põe o caminho da pasta em `"letras"`.

Pede cada imagem com 1080 × 840 píxeis, em EPSG:3857, lado a lado. `escala` são metros de EPSG:3857 por píxel: cerca de 950 para o voo, 14 para uma região, 4 para uma cidade, 1,6 para um parque. Uma cidade pede umas 16 imagens. Deixa margem à volta do percurso.

Se a linha de comandos não chega ao site, abre as imagens no navegador da pessoa e guarda capturas de ecrã. Se também não der, diz o que falta e pede acesso.

## Percursos

- Carro e a pé: usa um serviço aberto de rotas. Em França, `data.geopf.fr/navigation/itineraire`. Simplifica a linha para 20 a 60 pontos.
- Metro e comboio: liga as estações. É aproximado, por isso di-lo.
- Tempo: só o horário de um voo ou comboio é `"exato":true`. O resto aparece como "Tempo aproximado".
- Custos: os do orçamento, para o grupo.

## Ficheiro

```json
{"abertura":["Roma","2 a 5 de abril","O percurso visto de cima"],
 "fim":["De volta a casa.","4 dias. 9 percursos.","980 €","para os dois, tudo incluído"],
 "dias":[["Sexta","2","Chegada","180 € no dia"]],
 "mapas":{"voo":{"oeste":-11.5,"norte":50.6,"escala":950,"colunas":2,"imagens":["voo_0.jpg"],"credito":"NASA Blue Marble","longe":true}},
 "percursos":[{"dia":0,"mapa":"voo","pontos":[[-8.678,41.242],[12.25,41.8]],"curva":0.16,"icone":"plane","titulo":"Voo do Porto para Roma",
   "minutos":170,"exato":true,"custo":120,"segundos":5,"etiquetas":["Porto","Roma"],"a_pe":false,"escala":1.5}]}
```

`pontos` são [longitude, latitude]. `longe` é para mapas de continente. A `escala` do percurso é a aproximação da câmara, entre 1 e 2. Uma etiqueta `null` não aparece.

## Passos

1. `python3 scripts/filme_satelite.py filme.json mapas`
2. `… prova prova.png`. Olha para todas as imagens. Confirma que o rio, as ruas e os aeroportos batem com a linha.
3. `… filma "Nome da viagem.mp4"`. Um filme de 100 segundos leva uns três minutos.
4. Envia o ficheiro. Diz o que é aproximado.
