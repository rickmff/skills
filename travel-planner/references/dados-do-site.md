# Dados do site

O site faz-se de um JSON. O gerador põe tudo no modelo e recusa dados errados.

    python3 scripts/gera_site.py viagem.json site.html
    python3 scripts/qa_site.py site.html --out imagens

Precisa de Python 3.12 ou mais recente. Se `python3` for mais antigo, usa por exemplo `python3.13`.

Nunca edites o HTML à mão. Muda o JSON e gera outra vez.

## Design aprovado

**Este design é o padrão de todas as viagens.** Não o redesenhes, não troques o modelo e não juntes widgets. Muda só os dados. Se a pessoa pedir uma mudança, altera `assets/` e esta secção, e volta a correr os testes.

**Ordem da página, sempre igual**
1. Título, sozinho.
2. Viagem: dias que faltam, datas, quem vai e noites.
3. Orçamento, que abre para os detalhes: total e, só quando há gastos, a barra com Gasto, Falta e Hoje numa linha, sem caixas. Nunca o mesmo valor duas vezes: Hoje esconde-se se for igual ao Gasto.
4. Itinerário: separadores dos dias com o tempo, mapa à esquerda, passos à direita. Por baixo, a toda a largura, o esforço e depois "Bom saber".
5. Sugestões: Restaurantes e Lugares.
6. Preparar: Reservar e Não esquecer.

**Aspeto**
- Estilo da Apple: letra Inter, branco, cinza e preto. Só os ícones Lucide e os caminhos do mapa têm cor.
- Sete tamanhos de letra: título 38 a 60, números do topo 36 a 52, secções 24 a 30, números de um cartão 24, títulos de tema e de dia 20, texto e passos 17, apoio 15. No mapa, 12 e 13. Não cries outros.
- Página até 1280 píxeis. O itinerário aparece no primeiro ecrã, no computador e no telemóvel.
- Um widget por linha. Cartões da mesma secção com a mesma altura.
- Pouco texto à vista. O resto abre em **acordeões, no sítio. Nunca em janelas**.
- **O valor está sempre no cabeçalho** do acordeão: preço, "Grátis" ou "Incluído".
- Movimento suave ao abrir, fechar e passar o rato.
- O mapa fica preso enquanto se percorrem os passos. Pára no último e nunca tapa o que vem a seguir.

**O que fica de fora**
- Widget de clima, lista de dias à parte e aba de transportes.
- A linha "A seguir".
- Letras grandes.
- Avisos sobre a média de 10 anos.
- Linhas a separar as categorias do orçamento e caixas de Gasto, Falta e Hoje.
- Janelas por cima da página.
- Edição do itinerário na página.
- No orçamento, os tipos Económico, Central e Prudente, a margem e as linhas "Fora do total", "valor certo e estimativa" e "por pessoa e por dia". O valor de cada um já está no topo do cartão. Diz o resto na conversa, quando deres o total.

## O itinerário muda-se na conversa

**A página só mostra.** Não tem botão de editar, formulários nem nada para arrastar. A pessoa pede as mudanças na conversa e tu fazes:

1. Muda os passos em `dias[].passos`, no ficheiro da viagem. Um passo com `"cat":"louvre"` herda o que está no catálogo: basta juntar a `hora` e o `caminho`.
2. Acerta as horas dos passos seguintes: fim do anterior mais o caminho.
3. Gera o site. O gerador avisa se um sítio está fechado, se a hora é curta para o caminho ou se a visita acaba depois do fecho. Resolve os avisos ou di-los.
4. Corre o teste e atualiza a página.
5. Diz-lhe o que mudou, a hora, e o total antes e depois.

Cada passo soma sozinho à linha do orçamento da sua `conta`. O total do topo, o do dia e o de cada pessoa acompanham.

Junta só o que a pessoa pedir ou aprovar. O que preparaste e ela ainda não aprovou fica em `propostas`: não aparece na página. Para veres como fica, gera uma prova com `--proposta` e testa-a.

**Permissões.** Antes de publicar, declara `{"db":{}}`: serve para os vistos e os gastos. Os passos vão dentro da página, por isso qualquer pessoa com a ligação os vê, mesmo sem conta. Diz isto antes de partilharem.

## Formato

```json
{"titulo":"Roma","nome":"Roma 2027","grupo":"Ana e Rui. Três noites.","inicio":"2027-04-02","fim":"2027-04-05",
 "clima":{"anos":10,
   "dias":[{"data":"2027-04-02","min":8,"max":18,"chuva":3,"emin":3,"emax":24,"nasce":"6h50","poe":"19h35","se":"Trocar o Fórum pelos museus."}]},
 "dias":[{"data":"2027-04-02","titulo":"Chegada","resumo":"Aterram às 9h10","vista":[12.44,41.92,12.52,41.87],"dicas":["…"],"passos":[]}],
 "catalogo":[{"id":"coliseu","tipo":"ver","icone":"landmark","titulo":"Coliseu","custo":36,"conta":"entradas","dur":120,"lugar":"coliseu",
   "horas":{"t":["8h30","16h30"]},"fecha":[],"nota":"…","sugestoes":["…"],"ligacoes":[["Comprar","https://…"]],
   "foto":{"ficheiro":"fotos/p00.jpg","alt":"…","credito":"Autor, CC BY 4.0"},
   "esforco":3,"porque":"Duas horas de pé, com escadas.","avaliacoes":[["Rick Steves","https://…"]]}],
 "propostas":[{"dia":"2027-04-02","hora":"14h00","cat":"coliseu","caminho":[{"modo":"metro"}]}],
 "ritmo":{"limite":9,"cedo":2,"descanso":2,"km_por_ponto":1.5},
 "temas":[{"icone":"utensils","titulo":"Restaurantes","resumo":"Seis casas típicas","valor":"40 a 90 €","seccao":"Sugestões","blocos":[]},{"icone":"calendar-check","titulo":"Reservar","resumo":"Por esta ordem","contar":true,"blocos":[]}],
 "mapa":{"…":"ver mapa.md"}}
```

`clima.dias` e `dias` têm uma linha por cada dia, pela mesma ordem. `vista` é a zona que o mapa mostra num dia vazio: oeste, norte, leste, sul.

**Campos de um passo.** São os mesmos no itinerário, no catálogo e nas propostas.

| Campo | O que é |
|---|---|
| `titulo`, `icone`, `hora`, `dia` | Hora como `9h05`. No catálogo não há hora nem dia |
| `custo` | Número, para o grupo. Grátis não leva custo. `rotulo` troca "Grátis" por "Incluído" |
| `conta` | Linha do orçamento a que soma. `fixo` só quando o orçamento já traz esse valor à partida: aparece no dia e não soma outra vez |
| `estimativa` | `true` se o preço não foi visto |
| `dur` | Duração em minutos |
| `lugar` | Chave em `mapa.lugares`. Um sítio só deste passo leva `{n, lo, la}` |
| `caminho` | Como chegam lá: `[{"modo":"metro"}]`. Os minutos, a linha e o desenho vêm de `mapa.rotas`, ou estimam-se pela distância. `dentro` marca uma caminhada que faz parte da visita |
| `fixa` | Hora marcada: não a mudes quando acertares as horas |
| `opcional`, `troca` | Fica à vista, não soma e diz o que fazer em vez disso |
| `esforco`, `porque`, `avaliacoes`, `descanso` | Ver `ritmo.md` |
| `fuso` | Num voo, a hora do destino face a casa |
| `nota`, `sugestoes`, `ligacoes`, `foto` | O que aparece ao abrir |

Só no catálogo: `id`, `tipo` (`ver`, `museus`, `comer`, `passear`, `ir`, `disney`, `extra` para mala e dinheiro de bolso), `horas` (abertura e fecho por dia da semana, 0 é domingo, `t` é todos), `fecha` (dias da semana em que fecha) e `pref` (hora a que faz sentido, como `19h30`).

**O catálogo é teu.** Não aparece na página: serve para montares os dias depressa. Um bom catálogo tem entre 40 e 70 entradas: todos os desejos de quem viaja, os sítios perto, os restaurantes, refeições simples, voos, comboios, hotéis e descansos. Num parque temático, uma entrada por atração. Confirma horários e dias de fecho na fonte oficial.

**Propostas.** Uma por dia, dentro do limite de esforço e sem avisos. Mostra-a na conversa. Passa a `dias[].passos` quando a pessoa aprovar.

**Previsão real.** Quando já houver, junta a cada dia do clima `"previsao":{"min":3,"max":7,"chuva":60,"vista":"2027-03-30"}`, com `"neve":true` se for o caso. `chuva` é a probabilidade em percentagem e `vista` é o dia da consulta. Não apagues a média. O gerador recusa previsões vistas a mais de 10 dias.

## Blocos dos temas

| tipo | Campos |
|---|---|
| `texto` | `texto`: frase ou lista de frases |
| `numeros` | `itens`: titulo, valor, nota |
| `tabela` | `cabecalho`, `linhas`. No máximo três colunas curtas |
| `lista` | `itens`: titulo, valor, nota, ligacoes. Cada um abre |
| `checklist` | `itens`: titulo, nota, ligacoes, chave |
| `separadores` | `categorias`: titulo, nota, itens como os do checklist |
| `orcamento` | `pessoas`, `itens`, `reservas`. Vai sozinho para o topo. Um item com `"soma":"refeicoes"` recebe os passos dessa `conta` |
| `restaurantes` | `texto` e `itens`: titulo, foto, alt, credito, nota (de 5), avaliacoes (número), fonte, preco (o mesmo pedido para os dois em todas as casas), pratos (`[ícone, nome, preço]`), pedir, facto (uma curiosidade com fonte), saber, quando, ligacoes. Ordena do mais barato para o mais caro |
| `sugestoes` | `base` (total da viagem em número: muda-o quando o orçamento mudar), `texto`, `categorias` com `itens`: titulo, quando, preco (0 é grátis), foto, alt, credito, nota, sugestoes, ligacoes |

**Orçamento.** **Começa a zero.** Voos, hotéis, refeições, transportes, entradas, compras e extras levam só `soma` e enchem-se com os passos. Só pões um valor à partida se a pessoa o pedir. Cada item com valor leva `icone`, `titulo`, `valor` (número, para o grupo), `nota`, `poupar` e `ligacoes`. Há um só total. `reservas` liga a chave de cada reserva ao valor, para a barra subir quando a marcam.

**Gastos reais.** Cada item do orçamento, ao abrir, traz um formulário para registar ali um gasto, com valor e nota. O widget mostra o gasto, o que falta, o dia de hoje e o desvio de cada categoria. Ficam na coleção `gastos`: `{item, valor, nota, dia, em}`. O `item` sai do título da categoria: não mudes títulos depois de haver gastos. Põe o dinheiro de bolso numa linha por pessoa. Uma reserva marcada não conta como gasto. Quando perguntarem quanto já gastaram, lê a coleção e responde com os números.

**Vistos.** Dois itens com a mesma `chave` marcam-se juntos. Se mudares o título sem fixar a `chave`, o visto perde-se.

## Fotografias

- Só fotografias livres, por exemplo do Wikimedia Commons, com autor e licença em `credito`. Põe `"mostrar_creditos": true` se a página for partilhada: mostra a linha no fundo, porque as licenças CC BY pedem o autor visível. Sem isso, o gerador guarda os créditos só no código da página.
- Passos: 320 × 240 píxeis, até 60 KB. Sugestões: 800 × 500, até 200 KB.
- Vê cada uma antes de a usares. Se ilustra só o tipo de lugar, o `alt` di-lo.
- Não uses fotografias de pessoas.

## Guardar os vistos

A declaração está em "O itinerário muda-se na conversa". Sem ela, os vistos e os gastos ficam só no aparelho, e a página di-lo. Para outra pessoa registar gastos, o dono tem de partilhar a página com ela com permissão para contribuir.

## Antes de entregar

1. Corre o teste. **PASS** diz que o site está bem montado. Não diz que os preços estão certos.
2. Olha para as imagens, no computador e no telemóvel, com tudo fechado e tudo aberto. Confirma também o que o teste não vê: cada linha que abre tem o seu "+", nenhuma letra foge aos sete tamanhos e o itinerário começa no primeiro ecrã.
3. Compara os totais com a folha.
4. Abre as ligações novas.
5. Atualiza sempre o mesmo artefacto, para a ligação não mudar.
