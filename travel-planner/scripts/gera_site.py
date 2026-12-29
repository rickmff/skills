#!/usr/bin/env python3
"""Cria o site do roteiro a partir de um ficheiro de dados.

    python3 scripts/gera_site.py viagem.json site.html
    python3 scripts/gera_site.py viagem.json prova.html --proposta   (enche os dias vazios com as propostas, só para testar)

Formato dos dados: references/dados-do-site.md. Só usa a biblioteca padrão do Python.
O site sai num ficheiro só, com a letra Inter e os ícones Lucide lá dentro.
Os vistos das listas guardam-se na base de dados do artefacto, se a página a declarar
(capacidade "db"); senão ficam só no navegador.
"""
import base64, datetime as dt, html, json, math, pathlib, re, sys, unicodedata
RAIZ = pathlib.Path(__file__).resolve().parent.parent / "assets"
ICO = json.loads((RAIZ / "lucide.json").read_text(encoding="utf-8"))
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()

def erro(m): sys.exit("ERRO nos dados: " + m)
def e(x): return re.sub(r"(\d) (€|£|\$|¥|°C|%|min\b|km\b)", "\\1\u00a0\\2", html.escape(str(x), quote=True))
def slug(x): return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in unicodedata.normalize("NFD", str(x).lower()) if not unicodedata.combining(c))).strip("-")
COR = {n: c for c, l in {
    "laranja": "beef cooking-pot activity utensils coffee croissant sandwich soup pizza beer chef-hat fish hand-platter flame sun sunrise sunset fuel lightbulb triangle-alert construction",
    "roxo": "church landmark university ticket drama music palette book-open sparkles moon tent globe languages compass telescope binoculars camera image",
    "rosa": "castle cake ice-cream-cone gift party-popper ferris-wheel heart heart-pulse star wine rat baby stethoscope pill hospital",
    "verde": "wallet coins credit-card banknote receipt trees tree-palm mountain footprints route map list-checks circle-check calendar-check clipboard-list shield-check leaf",
    "indigo": "bed-double bed hotel house key-round building building-2 bath luggage backpack umbrella",
    "ciano": "ship sailboat anchor waves cloud cloud-rain snowflake droplets wind thermometer mountain-snow phone smartphone wifi battery-charging plug bird",
    "castanho": "cat dog paw-print shopping-bag shopping-basket trophy flag badge-check id-card file-text",
}.items() for n in l.split()}
def foto(cam, alt, cred, limite=200_000, c=""):
    """fotografia dentro da página, com autor e licença"""
    f = AQUI / cam
    if not f.is_file(): erro(f"falta a fotografia {f}")
    if f.stat().st_size > limite: erro(f"fotografia pesada, reduz: {f}")
    if not alt or not cred: erro(f"fotografia sem descrição ou sem autor e licença: {cam}")
    return f'<img class="{c}" src="data:image/{"png" if f.suffix == ".png" else "jpeg"};base64,{base64.b64encode(f.read_bytes()).decode()}" alt="{e(alt)}" width="320" height="240">'
CRED = []
def ico(n, c="ic"):
    if n not in ICO: erro(f"ícone '{n}' não existe em assets/lucide.json")
    return f'<svg class="{c} {COR.get(n, "azul")}" viewBox="0 0 24 24" aria-hidden="true">{ICO[n]}</svg>'
SETA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7h10v10M7 17 17 7"/></svg>'
MAIS = '<i class="mais" aria-hidden="true"></i>'
def ligs(l, de=""):
    s = ""
    for t, u in l or []:
        if not re.fullmatch(r"https?://[^\s\"'<>]+", u): erro(f"ligação inválida: {u}")
        s += f'<a href="{html.escape(u, quote=True)}" target="_blank" rel="noopener" aria-label="{e(t)}: {e(de)}">{e(t)}{SETA}</a>'
    return f'<p class="lk">{s}</p>' if s else ""
N = [0]
def abre(cab, corpo, classe):
    """acordeão: sem JavaScript fica aberto"""
    N[0] += 1; i = f"a{N[0]}"
    return f'<div class="ac {classe}"><button type="button" class="cab" aria-expanded="true" aria-controls="{i}" id="b{i}">{cab}{MAIS}</button><div class="dobra" id="{i}" role="region" aria-labelledby="b{i}"><div class="dentro">{corpo}</div></div></div>'
def linhas(l): return "".join(f"<li>{e(x)}</li>" for x in l or [])
def item(cat, x, chaves):
    k = x.get("chave") or slug(f"{cat} {x['titulo']}"); idp = k; n = 2
    while idp in chaves: idp = f"{k}-{n}"; n += 1
    chaves.add(idp)
    return f'<li><label><input type="checkbox" id="{idp}" data-k="{k}"><span><b>{e(x["titulo"])}</b>{"<small>"+e(x["nota"])+"</small>" if x.get("nota") else ""}</span></label>{ligs(x.get("ligacoes"), x["titulo"])}</li>'
def formgasto(t, m):
    return (f'<form class="reg" autocomplete="off" data-item="{slug(t)}" aria-label="{e(t)}: registar um gasto"><p class="h">Registar um gasto</p><label><span>Valor, em {e(m)}</span><input name="valor" inputmode="decimal" placeholder="0,00" required></label>'
            '<label><span>Nota, se quiseres</span><input name="nota" maxlength="60"></label><button type="submit">Juntar</button><p class="av" role="status"></p></form>')
CH = set(); CONTAS = []; PROPOSTA = False
def bloco(b):
    t = b["tipo"]
    if t == "texto": return "".join(f'<p class="n">{e(x)}</p>' for x in ([b["texto"]] if isinstance(b["texto"], str) else b["texto"]))
    if t == "numeros": return '<div class="nums">' + "".join(f'<div><span>{e(x["titulo"])}</span><strong>{e(x["valor"])}</strong>{"<small>"+e(x["nota"])+"</small>" if x.get("nota") else ""}</div>' for x in b["itens"]) + "</div>"
    if t == "tabela":
        for l in b["linhas"]:
            if len(l) != len(b["cabecalho"]): erro(f"tabela com linha de tamanho errado: {l}")
        return '<div class="tb"><table><thead><tr>' + "".join(f"<th>{e(x)}</th>" for x in b["cabecalho"]) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{e(x) if len(str(x)) > 9 else e(x).replace(' ', chr(160))}</td>" for x in l) + "</tr>" for l in b["linhas"]) + "</tbody></table></div>"
    if t == "lista": return '<div class="lst">' + "".join(abre(f'<span class="tt">{e(x["titulo"])}</span><span class="vl">{e(x.get("valor", ""))}</span>', (f'<p>{e(x["nota"])}</p>' if x.get("nota") else "") + ligs(x.get("ligacoes"), x["titulo"]), "passo linha") for x in b["itens"]) + "</div>"
    if t == "orcamento":
        for x in b["itens"]:
            if x.get("soma"): x["valor"] = 0; CONTAS.append((x["soma"], x["titulo"]))
            if not isinstance(x.get("valor"), (int, float)) or x["valor"] < 0: erro(f"orçamento: '{x['titulo']}' precisa de 'valor', um número para o grupo, ou de 'soma'")
        it = sorted(b["itens"], key=lambda x: (bool(x.get("soma")), -x["valor"]))
        dados = json.dumps({"i": [x["valor"] for x in it], "p": b["pessoas"], "s": b.get("moeda", "€"), "r": b.get("reservas", {}), "k": [slug(x["titulo"]) for x in it], "c": [x.get("soma", "") for x in it]}, ensure_ascii=False).replace("<", "\\u003c")
        lin = "".join(abre(f'{ico(x["icone"])}<span class="tt">{e(x["titulo"])}<span class="barra"><i class="pl"></i><i class="re"></i></span><span class="rs gs"></span></span><span class="vl"></span>', (f'<p>{e(x["nota"])}</p>' if x.get("nota") else "") + (f'<ul class="sg">{linhas(x["poupar"])}</ul>' if x.get("poupar") else "") + ligs(x.get("ligacoes"), x["titulo"]) + ('<ul class="lanc orig" aria-label="Passos do itinerário"></ul>' if x.get("soma") else "") + formgasto(x["titulo"], b.get("moeda", "€")) + '<ul class="lanc" aria-label="Gastos registados"></ul>', "passo gasto") for x in it)
        return (f'<div class="orc" data-orc="{html.escape(dados, quote=True)}"><p class="tot" aria-live="polite"></p>'
            f'<div class="saldo"><span class="barra" data-g="b" role="img"><i></i></span><p><span>Gasto<small data-g="tn"></small></span><b data-g="t"></b></p><p><span data-g="fn">Falta</span><b data-g="f"></b></p><p><span>Hoje</span><b data-g="h"></b></p></div>'
            f'{lin}'
            + ('<div class="feito"><p><b>Já reservado</b><span class="vl"></span></p><span class="barra"><i></i></span><p class="n">Sobe quando marcas uma reserva como feita.</p></div>' if b.get("reservas") else "") + "</div>")
    if t == "restaurantes":
        m = b.get("moeda", "€")
        def rest(x):
            for k in ("titulo", "foto", "alt", "credito", "nota", "avaliacoes", "fonte", "preco", "quando", "facto", "ligacoes"):
                if x.get(k) in (None, "", []): erro(f"restaurante sem '{k}': {x.get('titulo')}")
            if not 0 < x["nota"] <= 5: erro(f"restaurante: a nota vai até 5: {x['titulo']}")
            n = f"{x['nota']:.1f}".replace(".", ","); pr = f"{x['preco']:.0f} {m}"; f = AQUI / x["foto"]
            CRED.append((x["titulo"], x["credito"]))
            cab = (foto(x["foto"], x["alt"], x["credito"], 200_000).replace('width="320" height="240"', 'width="800" height="600"') + (f'<span class="rp">{ico("circle-check", "")}No plano</span>' if x.get("plano") else "")
                   + f'<span class="ra"><span class="tt">{e(x["titulo"])}</span><span class="rl"><span class="est" style="--v:{x["nota"] * 20:.0f}%" role="img" aria-label="{n} de 5 estrelas"></span><b aria-hidden="true">{n}</b><span class="vl">{pr}</span></span></span>')
            pt_ = "".join(f'<li>{ico(i, "")}<b>{e(v)}</b><small>{e(q)}</small></li>' for i, q, v in x.get("pratos", []))
            li = "".join(f'<li>{ico(i)}<span><b>{r}</b> {e(x[k])}</span></li>' for k, i, r in (("pedir", "utensils", "Pedir."), ("facto", "lightbulb", "Sabias que?"), ("saber", "clock", "Bom saber."), ("quando", "calendar-days", "Quando.")) if x.get(k))
            nv = f"{x['avaliacoes']:,}".replace(",", ".")
            return abre(cab, (f'<ul class="pt">{pt_}</ul>' if pt_ else "") + f'<ul class="ri">{li}</ul><p class="n">{nv} avaliações no {e(x["fonte"])}.</p>' + ligs(x["ligacoes"], x["titulo"]), "rst")
        return '<div class="rsts">' + "".join(map(rest, b["itens"])) + "</div>" + (f'<p class="n">{e(b["texto"])}</p>' if b.get("texto") else "")
    if t == "sugestoes":
        if not isinstance(b.get("base"), (int, float)): erro("sugestões: 'base' tem de ser o total da viagem, em número")
        s = [("sg-" + slug(c["titulo"]), c) for c in b["categorias"]]
        def cartao(x):
            for k in ("titulo", "foto", "alt", "credito", "preco", "nota", "ligacoes"):
                if x.get(k) in (None, ""): erro(f"sugestão sem '{k}': {x.get('titulo')}")
            if not x["ligacoes"]: erro(f"sugestão sem ligação: {x['titulo']}")
            f = AQUI / x["foto"]
            if not f.is_file(): erro(f"falta a fotografia {f}")
            if f.stat().st_size > 200_000: erro(f"fotografia com mais de 200 KB, reduz para 800 px: {f}")
            src = f"data:image/{'png' if f.suffix == '.png' else 'jpeg'};base64," + base64.b64encode(f.read_bytes()).decode()
            pr = "Grátis" if x["preco"] == 0 else f"{x['preco']:.0f} {b.get('moeda', '€')}"
            cab = f'<span class="tt">{e(x["titulo"])}<span class="rs">{e(x["quando"])}</span></span><span class="vl">{pr}</span>'
            CRED.append((x["titulo"], x["credito"]))
            corpo = f'<p>{e(x["nota"])}</p>' + (f'<ul class="sg">{linhas(x["sugestoes"])}</ul>' if x.get("sugestoes") else "") + ligs(x["ligacoes"], x["titulo"])
            return f'<article class="sug"><img src="{src}" alt="{e(x["alt"])}" width="800" height="500">{abre(cab, corpo, "passo linha")}<div class="chk"><label><input type="checkbox" id="extra-{slug(x["titulo"])}" data-k="extra-{slug(x["titulo"])}" data-preco="{x["preco"]}"><span>Juntar ao plano</span></label></div></article>'
        return (f'<div class="extra" data-base="{b["base"]}" data-s="{b.get("moeda", "€")}"><p class="soma" aria-live="polite"></p><div class="abas" role="tablist" aria-label="Zona" hidden>' + "".join(f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{e(c["titulo"])}</button>' for i, (k, c) in enumerate(s)) + "</div>"
            + "".join(f'<div class="aba sugs" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}">' + "".join(map(cartao, c["itens"])) + "</div>" for k, c in s) + "</div>" + (f'<p class="n">{e(b["texto"])}</p>' if b.get("texto") else ""))
    if t == "checklist": return f'<div class="chks"><ul class="chk">' + "".join(item(b.get("categoria", ""), x, CH) for x in b["itens"]) + "</ul></div>"
    if t == "separadores":
        s = [(slug(c["titulo"]), c) for c in b["categorias"]]
        return '<div class="abas" role="tablist" aria-label="Categorias" hidden>' + "".join(f'<button type="button" role="tab" id="t-{k}" aria-controls="p-{k}" aria-selected="{"true" if i == 0 else "false"}" tabindex="{0 if i == 0 else -1}">{e(c["titulo"])}</button>' for i, (k, c) in enumerate(s)) + "</div>" + "".join(f'<div class="chks aba" role="tabpanel" id="p-{k}" aria-labelledby="t-{k}"><p class="conta">{len(c["itens"])} por fazer</p><ul class="chk">' + "".join(item(c["titulo"], x, CH) for x in c["itens"]) + "</ul>" + (f'<p class="n">{e(c["nota"])}</p>' if c.get("nota") else "") + "</div>" for k, c in s)
    erro(f"tipo de bloco desconhecido: {t}")
MODO = {"voo": "plane", "carro": "car-front", "metro": "train-front", "comboio": "train-front", "autocarro": "bus", "pe": "footprints", "bicicleta": "bike", "barco": "ship"}
def tempo_do_dia(c, x, titulo):
    """clima de um dia: o ícone, a máxima e a mínima que aparecem no separador"""
    q = dt.date.fromisoformat(x["data"]); n = x["chuva"]; anos = c.get("anos", 10); pv = x.get("previsao"); t = pv or x; ch = pv["chuva"] / 100 if pv else n / anos
    if x["min"] > x["max"] or t["min"] > t["max"]: erro(f"clima: mínima maior do que a máxima a {q}")
    if pv:
        vs = dt.date.fromisoformat(pv["vista"])
        if not 0 <= pv["chuva"] <= 100: erro(f"clima: a chuva da previsão é uma percentagem, a {q}")
        if not 0 <= (q - vs).days <= 10: erro(f"clima: previsão de {q} vista a {vs}; só serve de 10 dias antes até ao próprio dia")
    ic = "snowflake" if pv and pv.get("neve") else "cloud-rain" if ch >= .5 else "cloud" if ch >= .3 else "sun"
    voz = f'{DIAS[q.weekday()]} {q.day}. {titulo}. Máxima de {t["max"]} graus, mínima de {t["min"]}. ' + (f'{pv["chuva"]}% de chuva.' if pv else f"Choveu em {n} dos últimos {anos} anos.")
    return ico(ic), f'<span class="mm"><b>{t["max"]}°</b><span class="ws">{t["min"]}°</span></span>'.replace("-", "\u2212"), voz.replace("-", "\u2212")
PRIOR = ("baixa", "media", "alta", "fixa")
def ver_passo(p, onde, d, lg, dias):
    """recusa um passo mal feito antes de ele chegar à página"""
    q = f"{onde}, '{p.get('titulo')}'"
    if not str(p.get("titulo", "")).strip(): erro(f"{onde}: passo sem título: {p}")
    if p.get("icone") not in ICO: erro(f"{q}: o ícone '{p.get('icone')}' não existe em assets/lucide.json")
    if "custo" in p and not (isinstance(p["custo"], (int, float)) and p["custo"] >= 0): erro(f"{q}: 'custo' é um número, para o grupo. Grátis não leva custo")
    if p.get("custo") and not p.get("conta"): erro(f"{q}: tem 'custo' mas falta 'conta', e o valor desaparecia do total. Usa {[c for c, _ in CONTAS] + ['fixo']}")
    if p.get("conta", "refeicoes") not in [c for c, _ in CONTAS] + ["fixo"]: erro(f"{q}: a conta '{p['conta']}' não existe no orçamento. Usa {[c for c, _ in CONTAS] + ['fixo']}")
    if "hora" in p and minutos(p["hora"]) is None: erro(f"{q}: a hora escreve-se 9h05")
    if p.get("dia") and p["dia"] not in dias: erro(f"{q}: o dia {p['dia']} não é da viagem")
    if isinstance(p.get("lugar"), str) and p["lugar"] not in lg: erro(f"{q}: falta o lugar '{p['lugar']}' em mapa.lugares")
    for c in p.get("caminho", []):
        if c.get("modo") not in MODO: erro(f"{q}: modo desconhecido '{c.get('modo')}'. Usa um de {list(MODO)}")
        for k in ("de", "para"):
            if c.get(k) and c[k] not in lg: erro(f"{q}: falta o lugar '{c[k]}' em mapa.lugares")
    n = p.get("esforco", 0)
    if n not in range(6): erro(f"{q}: o esforço é um número de 0 a 5")
    if n >= 2 and not (p.get("porque") and p.get("avaliacoes")): erro(f"{q}: tem esforço {n}. Junta 'porque' e 'avaliacoes', com a ligação")
    for t, u in (p.get("ligacoes") or []) + (p.get("avaliacoes") or []):
        if not re.fullmatch(r"https?://[^\s\"'<>]+", u): erro(f"{q}: ligação inválida: {u}")
NA_PAGINA = {"dia", "hora", "titulo", "icone", "custo", "rotulo", "conta", "lugar", "caminho", "opcional", "troca", "esforco", "porque", "avaliacoes", "descanso", "fuso", "nota", "sugestoes", "ligacoes", "foto"}
def confere(passos, lg, rotas, dias):
    """o que não bate certo no plano: sítio fechado, hora curta para o caminho, visita que acaba depois do fecho"""
    out = []; pos = lambda p: "x" if isinstance(p.get("lugar"), dict) else p.get("lugar"); de = None; sem = "domingo segunda terça quarta quinta sexta sábado".split()
    tx = lambda v: f"{v // 60}h{v % 60:02d}"
    def leva(c, a, b):
        if c.get("minutos"): return c["minutos"]
        r = rotas.get(f"{a}|{b}|{c['modo']}") or rotas.get(f"{b}|{a}|{c['modo']}")
        if r: return r["m"]
        if a == b or a not in lg or b not in lg: return 0
        (_, x, y), (_, u, v) = lg[a][:3], lg[b][:3]; km = math.hypot((u - x) * 111.32 * math.cos(math.radians(y)), (v - y) * 111.2)
        f, k, h = {"pe": (0, 1.3, 4.5), "bicicleta": (4, 1.3, 13), "metro": (10, 1.3, 25), "comboio": (12, 1.2, 45), "autocarro": (8, 1.4, 15), "carro": (6, 1.4, 25), "barco": (60, 0, 1), "voo": (45, 1, 750)}[c["modo"]]; return max(5, round((f + km * k / h * 60) / 5) * 5)
    for d in dias:
        w = (dt.date.fromisoformat(d).weekday() + 1) % 7; fim = None; antes = ""; fz = 0
        for p in sorted((p for p in passos if p["dia"] == d), key=lambda p: minutos(p["hora"])):
            h = minutos(p["hora"]); q = f"{d}, {p['hora']} {p['titulo']}"; via = 0; a = de
            for c in p.get("caminho", []):
                x, b = c.get("de") or a, c.get("para") or pos(p); t = leva(c, x, b) if x and b else c.get("minutos", 0)
                if not c.get("alternativa"): a = b; via += 0 if c.get("dentro") or x == b else t
            viaja = p.get("conta") == "transportes" or any(c["modo"] == "voo" for c in p.get("caminho", []))
            dur = p.get("dur") or (via or 30 if viaja else 120 if p.get("descanso") else {"refeicoes": 75, "entradas": 90, "compras": 45}.get(p.get("conta"), 30))
            if fim is not None and not p.get("opcional") and h < fim + (0 if viaja else via) - 5: out.append(f"{q}: '{antes}' acaba às {tx(fim)}" + (f" e o caminho leva {via} min" if via and not viaja else ""))
            ab = p.get("horas", {}).get(str(w)) or p.get("horas", {}).get("t")
            if w in p.get("fecha", []): out.append(f"{q}: fecha à {sem[w]}")
            elif ab and h < minutos(ab[0]): out.append(f"{q}: só abre às {ab[0]}")
            elif ab and h + dur > minutos(ab[1]): out.append(f"{q}: fecha às {ab[1]}")
            if not p.get("opcional"):
                fuso = 60 * (p["fuso"] - fz) if "fuso" in p else 0; fz = p.get("fuso", fz); fim = h + dur + fuso; antes = p["titulo"]; de = pos(p) or de
    return out
def itinerario(d, moeda="€"):
    """um widget só: separadores dos dias com o tempo, o mapa e os passos. Os passos desenham-se em assets/passos.js"""
    dias = d["dias"]; m = d.get("mapa"); c = d.get("clima"); lg = m["lugares"] if m else {}; tabs = pain = img = ""; peso = 0; dd = [x["data"] for x in dias]; fotos = {}
    if c and [x["data"] for x in c["dias"]] != dd: erro("clima: tem de haver uma linha por cada dia da viagem")
    if m:
        for f in m["fundos"]:
            for k, extra in (("ficheiro", f' data-oeste="{f["oeste"]}" data-norte="{f["norte"]}" data-escala="{f["escala"]}"'), ("escuro", "")):
                if not f.get(k): erro("mapa: cada fundo precisa de 'ficheiro' e de 'escuro', a versão para o modo escuro")
                a = AQUI / f[k]
                if not a.is_file(): erro(f"falta a imagem do mapa {a}")
                peso += a.stat().st_size; img += f'<img alt=""{extra} src="data:image/{"jpeg" if a.suffix in (".jpg", ".jpeg") else a.suffix[1:]};base64,{base64.b64encode(a.read_bytes()).decode()}">'
        if peso > 2_500_000: erro(f"mapas pesados: {peso // 1000} KB. Ficam abaixo de 2500 KB")
        if m["fundos"] and not m.get("credito"): erro("mapa sem o crédito que a licença pede")
        for k, x in m.get("rotas", {}).items():
            a, b, q = k.split("|")
            if a not in lg or b not in lg or q not in MODO: erro(f"mapa: a rota '{k}' escreve-se de|para|modo, com lugares que existam")
    cat = d.get("catalogo", []); C = {x["id"]: x for x in cat}; prop = d.get("propostas", [])
    if len(C) != len(cat): erro("catálogo: há dois itens com o mesmo 'id'")
    for p in cat:
        ver_passo(p, "catálogo", d, lg, dd)
        for h in p.get("horas", {}).values():
            if len(h) != 2 or None in map(minutos, h): erro(f"catálogo, '{p['titulo']}': 'horas' leva a abertura e o fecho, por dia da semana (0 é domingo) ou 't' para todos")
    def junta(p, onde):
        """um passo com 'cat' herda o que está no catálogo. O que o passo disser vale mais"""
        if p.get("cat") and p["cat"] not in C: erro(f"{onde}: '{p['cat']}' não existe no catálogo")
        q = {k: v for k, v in {**C.get(p.get("cat"), {}), **p}.items() if v is not None}
        if not (q.get("dia") and q.get("hora")): erro(f"{onde}: faltam o dia ou a hora em '{q.get('titulo')}'")
        ver_passo(q, onde, d, lg, dd); return q
    passos = [junta({**p, "dia": x["data"]}, "itinerário") for x in dias for p in x.get("passos", [])]; prop = [junta(p, "propostas") for p in prop]
    if PROPOSTA: passos += [p for p in prop if p["dia"] not in {q["dia"] for q in passos}]
    for x in confere(passos, lg, m.get("rotas", {}) if m else {}, dd): print(" aviso:", x)
    for p in passos:
        f = p.get("foto")
        if not f: continue
        a = AQUI / f["ficheiro"]
        if not a.is_file(): erro(f"falta a fotografia {a}")
        if a.stat().st_size > 60_000: erro(f"fotografia pesada, reduz para 320 por 240: {a}")
        if not f.get("alt") or not f.get("credito"): erro(f"fotografia sem descrição ou sem autor e licença: {f['ficheiro']}")
        k = a.stem; fotos[k] = [f'data:image/{"png" if a.suffix == ".png" else "jpeg"};base64,{base64.b64encode(a.read_bytes()).decode()}', f["alt"]]; CRED.append((p.get("titulo", k), f["credito"])); p["foto"] = k
    # a página leva só o que os passos usam: o catálogo e as propostas ficam no ficheiro
    usa = {p["lugar"] for p in passos if isinstance(p.get("lugar"), str)} | {c[k] for p in passos for c in p.get("caminho", []) for k in ("de", "para") if c.get(k)}
    rotas = {k: v for k, v in (m.get("rotas", {}) if m else {}).items() if set(k.split("|")[:2]) <= usa}
    passos = [{k: v for k, v in p.items() if k in NA_PAGINA} for p in passos]
    for i, x in enumerate(dias):
        for k in ("titulo", "resumo"):
            if not str(x.get(k, "")).strip(): erro(f"itinerário, {x['data']}: falta '{k}'")
        q = dt.date.fromisoformat(x["data"])
        if m and len(x.get("vista", [])) != 4: erro(f"itinerário, {x['data']}: falta 'vista', a zona que o mapa mostra num dia vazio: [oeste, norte, leste, sul]")
        ic, mm, voz = tempo_do_dia(c, c["dias"][i], x["titulo"]) if c else ("", "", f'{DIAS[q.weekday()]} {q.day}. {x["titulo"]}.')
        tabs += (f'<button type="button" role="tab" class="wd" id="t-m{i}" aria-controls="p-m{i}" aria-selected="{"true" if not i else "false"}" tabindex="{0 if not i else -1}" data-mapa-dia="{x["data"]}" aria-label="{e(voz)}">'
                 f'<span class="dw"><span class="wn">{q.day}</span><span class="ws">{DIAS[q.weekday()][:3]}</span></span>{ic}{mm}</button>')
        pain += (f'<div class="dia" role="tabpanel" id="p-m{i}" aria-labelledby="t-m{i}" data-dia="{x["data"]}"{" hidden" if i else ""}><div class="dc"><h3>{e(x["titulo"])}</h3><strong hidden></strong><p>{e(x["resumo"])}</p></div>'
                 '<div class="passos"><div class="lista"></div></div><div class="pe" hidden></div></div>')
    s = lambda p: f'<svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg>'; quadro = ""
    dados = {"dias": [{"data": x["data"], "titulo": x["titulo"], "resumo": x["resumo"], "dicas": x.get("dicas", [])} for x in dias], "passos": passos, "lugares": {k: v for k, v in lg.items() if k in usa}, "rotas": rotas, "nomes": m.get("nomes", []) if m else [],
             "vistas": {x["data"]: x.get("vista") for x in dias}, "modos": {k: ICO[v] for k, v in MODO.items()}, "ico": ICO, "cor": COR, "fotos": fotos, "ritmo": d.get("ritmo"), "moeda": moeda, "categorias": [{"id": a, "titulo": b} for a, b in CONTAS], "pernas": {}, "paragens": {}}
    dados = f'<script type="application/json" id="itinerario-dados">{json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", chr(92) + "u003c")}</script>'
    if m:
        quadro = (f'<div class="trilho"><div class="tela">{img}<canvas aria-hidden="true"></canvas><svg class="rt" aria-hidden="true"></svg><div class="bt"><button type="button" aria-label="Aproximar">{s('<path d="M12 5v14M5 12h14"/>')}</button><button type="button" aria-label="Afastar">{s('<path d="M5 12h14"/>')}</button><button type="button" aria-label="Ver o dia todo">{s('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>')}</button></div>'
                  f'<button type="button" class="anda">{s('<path d="M7 4v16l13-8z"/>')}<span>Percorrer</span></button><a class="mcred" href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">{e(m.get("credito", ""))}</a></div></div>')
    return (f'<section class="mapa" id="mapa" aria-label="Itinerário"><div class="cz"><h2 class="wt"><span class="we">{ico("map")}Itinerário</span></h2></div><div class="abas dias" role="tablist" aria-label="Dias">{tabs}</div>'
            f'<div class="mg{"" if m else " um"}">{quadro}<div class="lado">{pain}</div></div>{dados}</section>')
def minutos(h):
    m = re.fullmatch(r"(\d{1,2})h(\d{2})", h); return int(m[1]) * 60 + int(m[2]) if m else None

def valor(c):
    """12,50 € → 12.5; Grátis, Incluído ou Fim → 0"""
    m = re.fullmatch(r"([\d.]+(?:,\d+)?)\s?€", c.strip()); return float(m[1].replace(".", "").replace(",", ".")) if m else 0
def main():
    global AQUI, PROPOSTA
    PROPOSTA = "--proposta" in sys.argv; sys.argv = [a for a in sys.argv if a != "--proposta"]
    if len(sys.argv) != 3: sys.exit(__doc__)
    AQUI = pathlib.Path(sys.argv[1]).resolve().parent
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    ini, fim = dt.date.fromisoformat(d["inicio"]), dt.date.fromisoformat(d["fim"])
    if len(d["dias"]) != (fim - ini).days + 1: erro("o número de dias não bate com as datas")
    for i, x in enumerate(d["dias"]):
        if x.get("data") != (ini + dt.timedelta(i)).isoformat(): erro(f"o dia {i+1} devia ter a data {ini + dt.timedelta(i)}")
    sec = {}
    for x in d["temas"]:
        if any(b["tipo"] == "orcamento" for b in x["blocos"]): continue
        sec.setdefault(x.get("seccao", "Preparar"), []).append(abre(f'{ico(x["icone"])}<span class="qq"><span class="tt">{e(x["titulo"])}</span><span class="rs">{e(x["resumo"])}</span></span><span class="vl"{" data-conta" if x.get("contar") else ""}>{e(x.get("valor", ""))}</span>', "".join(map(bloco, x["blocos"])), "tema").replace('class="ac tema"', f'class="ac tema" data-tema="{slug(x["titulo"])}"', 1))
    temas = "".join(f'<h2>{e(k)}</h2><section aria-label="{e(k)}">{"".join(l)}</section>' for k, l in sec.items())
    def widget(k, rotulo, cab, corpo):
        i = f"w{k}"
        return f'<div class="ac wid" id="{i}"><button type="button" class="cab" aria-expanded="true" aria-controls="{i}d" aria-label="{rotulo}">{cab}</button><div class="dobra" id="{i}d" role="region" aria-label="{rotulo}"><div class="dentro">{corpo}</div></div></div>'
    w = ""
    for x in d["temas"]:
        o = next((b for b in x["blocos"] if b["tipo"] == "orcamento"), None)
        if not o: continue
        t = sum(y.get("valor", 0) for y in o["itens"]); m = o.get("moeda", "€")
        nn = lambda v: f"{v:,.0f}".replace(",", ".") + chr(160) + m
        w += widget("orcamento", "Orçamento, ver detalhes", f'<span class="wt"><span class="we">{ico(x["icone"])}{e(x["titulo"])}</span><span class="ws" data-cada>{nn(t / o["pessoas"])} cada</span>{MAIS}</span><span class="wv">{nn(t)}</span><span class="wr"><span class="barra"><i></i></span><span class="ws"></span></span>{MAIS}', "".join(map(bloco, x["blocos"])))
    datas = f"{ini.day} de {MESES[ini.month-1]} de {ini.year}" if ini == fim else f"{ini.day} de {MESES[ini.month-1]} a {fim.day} de {MESES[fim.month-1]} de {fim.year}" if ini.month != fim.month else f"{ini.day} a {fim.day} de {MESES[fim.month-1]} de {fim.year}"
    quem, _, noites = d["grupo"].strip().rstrip(".").partition(". ")
    nn = (fim - ini).days; noites = noites or (f"{nn} noites" if nn != 1 else "1 noite")
    w = (f'<div class="wid vg"><div class="cab"><span class="wt"><span class="we">{ico("luggage")}<span id="faltar">Viagem</span></span></span><span class="wv" id="falta">{(fim - ini).days + 1} dias</span>'
         f'<span class="vi"><span>{ico("calendar-days")}{e(datas)}</span><span>{ico("users")}{e(quem)}</span><span>{ico("moon")}{e(noites)}</span></span></div></div>') + w
    if w: w = f'<section class="wids" aria-label="Resumo">{w}</section>'
    iti = itinerario(d)
    lst = " ".join(f"{e(t)}: {e(c)}." for t, c in dict.fromkeys(CRED)).replace("--", "- -")
    cred = "" if not CRED else (f'<details class="cre"><summary>Créditos das fotos</summary><p>Wikimedia Commons, cortadas para caber. {lst}</p></details>' if d.get("mostrar_creditos") else f"<!-- Fotos: Wikimedia Commons, cortadas para caber. {lst} -->")
    font = base64.b64encode((RAIZ / "inter.woff2").read_bytes()).decode()
    pag = (RAIZ / "site-template.html").read_text(encoding="utf-8")
    for k, v in {"TITULO": e(d["titulo"]), "NOME": e(d.get("nome", d["titulo"])), "PESQUISA": e(d.get("pesquisa", "Roteiro de viagem em acordeões, com reservas, orçamento e listas para marcar.")), "INICIO": ini.isoformat(), "FIM": fim.isoformat(), "GUARDA": slug(d["titulo"] + " " + d["inicio"]), "WIDGETS": w + iti, "MAPA_CSS": (RAIZ / "mapa.css").read_text(encoding="utf-8"), "PASSOS_JS": (RAIZ / "passos.js").read_text(encoding="utf-8"), "MAPA_JS": (RAIZ / "mapa.js").read_text(encoding="utf-8"), "CREDITOS": cred, "TEMAS": temas, "FONTE": font}.items(): pag = pag.replace("%%" + k + "%%", v)
    if "%%" in re.sub(r"base64,[^)]*", "", pag): erro("ficou um campo por preencher no modelo")
    pathlib.Path(sys.argv[2]).write_text(pag, encoding="utf-8"); print("site criado:", sys.argv[2], f"({len(pag)//1024} KB)")
if __name__ == "__main__": main()
