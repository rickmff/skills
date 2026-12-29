# Ritmo: não encher os dias

Lê isto antes de fechar o roteiro. Um plano cabe no relógio e mesmo assim não cabe nas pernas. O teu papel é ser crítico: dá uma nota de esforço a cada paragem, soma o dia e corta o que está a mais.

A ideia vem da investigação sobre roteiros. Cada paragem gasta energia, o descanso recupera e cada pessoa tem o seu limite ([Ko e outros, Universidade de Quioto, 2019](https://www.jstage.jst.go.jp/article/easts/13/0/13_1233/_article)). Num estudo com 1.530 pessoas, só uma viagem muito descansada as deixou mais felizes depois do regresso ([Nawijn e outros, 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2837207/)). Os números desta página são uma régua prática, não uma medida médica.

## 1. Nota de cada paragem

| Nota | O que é | Exemplo |
|---|---|---|
| 0 | Sentados | Refeição, comboio, cruzeiro |
| 1 | Leve | Meia hora de pé, praça, fila curta |
| 2 | Moderado | Uma a duas horas de pé, ou uma espera longa |
| 3 | Puxado | Duas a quatro horas de pé, muitas subidas, ou 4 km seguidos |
| 4 | Duro | Museu enorme, com três horas de pé e escadas |
| 5 | Esgotante | Trilho de montanha, ou um dia inteiro sem parar |

Um ponto vale cerca de 2.000 passos, ou 1,5 km a pé.

**A nota vem das avaliações, não da tua impressão.** Procura o nome do sítio com "cansativo", "exhausting", "stairs", "how long" e "queue". Lê pelo menos duas fontes independentes para notas de 2 ou mais. Prefere quem lá foi: fóruns, avaliações recentes, relatos com passos contados. Guarda a razão numa frase curta e as ligações. Se as fontes discordam, usa a nota mais alta. Se não encontraste nada, di-lo e estima pela duração e pelos degraus.

Dá a nota à visita que está no plano. Um arco visto por fora não leva a nota da subida.

## 2. Prioridade de cada paragem

| Prioridade | Quando |
|---|---|
| `fixa` | Inegociável, já paga ou com hora marcada. Nunca sai |
| `alta` | Um dos desejos de quem viaja |
| `media` | Encaixa bem, mas ninguém a pediu |
| `baixa` | Entrou para encher uma tarde, ou há outra parecida noutro dia |

Se não sabes o que preferem, pergunta uma vez. Não ponhas tudo em `alta`.

## 3. Limite do dia

- Limite normal: **9 pontos**. Quem anda 15 mil passos por dia numa cidade queixa-se dos pés ao fim de poucos dias. Aos 22 mil fala em exaustão.
- Se acordam antes das 6h: menos 2.
- Um descanso de hora e meia no hotel devolve 2 pontos.
- As caminhadas entre paragens somam sozinhas, a partir do mapa.
- Crianças pequenas, gravidez, mais de 65 anos ou mobilidade reduzida: baixa o limite para 6 e pergunta. Quem treina ou caminha muito pode ter 11.

O limite de quem viaja está em `perfil.md`. Corrige-o depois de cada viagem com o que contarem.

## 4. Cortar

Na proposta que preparas, enquanto o dia passar do limite, marca como **opcional** a paragem com menos prioridade. Entre duas iguais, sai a mais cansativa. A escolha é de quem viaja: quando um dia passa do limite, diz-lho na conversa e propõe a troca.

Opcional não é apagado. Continua no roteiro, com a etiqueta, e diz sempre **o que fazer em vez disso**: um café, um transporte, ir dormir mais cedo. O dinheiro que já conta no total mantém-se.

Antes de cortar, tenta por esta ordem:
1. Trocar uma caminhada por transporte. Vê se há autocarro grátis do hotel ou do parque.
2. Juntar um descanso a meio do dia, sobretudo em parques e com jantar tarde.
3. Passar a paragem para um dia leve.
4. Só depois, opcional.

## 5. Olhar crítico à viagem inteira

- Dois dias cheios seguidos: o segundo começa mais tarde, ou di-lo com clareza.
- O dia mais importante, como um aniversário, não vem depois do mais cansativo.
- A paragem mais dura fica de manhã ou depois de uma refeição sentada.
- Um museu grande por dia. Ao fim de duas horas e meia a atenção cai.
- Dia de chegada muito cedo: nada obrigatório à noite.
- Um dia leve pode ficar leve. Não o enchas.

Diz o resultado numa linha por dia: pontos, limite, o que ficou opcional e porquê. Mostra também o que a conta não sabe: calor, chuva, malas às costas, dor num pé.

## Dados no site

```json
"ritmo":{"limite":9,"cedo":2,"descanso":2,"km_por_ponto":1.5}
```

Se o primeiro passo do dia for antes das 6h, o limite desce sozinho. Cada passo leva:

| Campo | O que é |
|---|---|
| `esforco` | 0 a 5. Sem ele conta 0. As caminhadas somam à parte: um passeio a pé leva só 1 |
| `porque` | A razão da nota, numa frase curta |
| `avaliacoes` | Ligações das avaliações: `[["Rick Steves","https://…"]]`. Obrigatórias a partir de 2 |
| `opcional` e `troca` | Fica à vista, não soma, e `troca` diz o que fazer em vez disso |
| `descanso` | `true` num descanso |

Os metros a pé até às paragens vêm de `mapa.rotas`, no campo `n`.

O site mostra um **gráfico em cada dia**: a largura é o tempo, a altura é o esforço. Riscado é opcional. Verde é descanso. O valor do dia fica no cabeçalho, com o limite.
