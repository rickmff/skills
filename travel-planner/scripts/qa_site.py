#!/usr/bin/env python3
"""
Testa um site criado por scripts/gera_site.py.

    python3 scripts/qa_site.py site.html [--out pasta]

Saída: PASS (0), FAIL (1) ou NAO TESTADO (2, falta o Playwright).
PASS quer dizer que nada disto falhou. Não prova que os preços estão certos
nem que as ligações abrem: isso confirma-se à mão.

Verifica, em computador, tablet, dois telemóveis e telemóvel deitado, com tudo fechado e tudo aberto:
erros, scroll lateral, texto ou tabelas cortados, letra, alvos de toque, acordeões, separadores,
vistos, ligações, texto por preencher e dados que não devem estar num site.
Se o itinerário se edita na página, enche-o com uma base de dados a fingir e junta, muda, move e apaga um passo.
"""
import argparse, pathlib, re, sys
from urllib.parse import urlparse

ENCURTADORES = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly", "cutt.ly", "rb.gy", "tiny.cc", "shorturl.at"}
MARCADORES = re.compile(r"%%|\{\w+\}|(?-i:\bTODO\b)|\bTBD\b|\bXXX+\b|lorem ipsum|\bundefined\b|\bNaN\b|\bNone\b|\[object |\b(?:a|por) preencher\b", re.I)
PTBR = re.compile(r"\b(trem|celular|ônibus|metrô|banheiro|café da manhã|bate-volta|econômico|ingresso)s?\b", re.I)
SENSIVEL = [
    ("cartão de pagamento", re.compile(r"\b(?:\d[ -]?){15,16}\b")),
    ("IBAN", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){4,7}\b")),
    ("número de documento", re.compile(r"(?:passaporte|cart[ãa]o de cidad[ãa]o|passport|\bBI\b)\D{0,20}\b(?=[A-Z0-9]*\d{4})[A-Z0-9]{6,12}\b", re.I)),
    ("código de reserva", re.compile(r"(?:c[óo]digo (?:da |de )?reserva|localizador|\bPNR\b)\s*(?:n\.?º|:|é)?\s*(?-i:(?=[A-Z0-9]*\d|[A-Z]{6}\b)[A-Z0-9]{5,8})\b", re.I)),
]
JS = """(tel) => {
  const f = [], vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; }, tx = e => (e.innerText || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 40);
  if (document.documentElement.scrollWidth > innerWidth + 1) f.push('scroll lateral');
  document.querySelectorAll('.tb').forEach(e => { if (vis(e) && e.scrollWidth > e.clientWidth + 1) f.push('tabela cortada: ' + tx(e)); });
  document.querySelectorAll('main *').forEach(e => {
    if (!vis(e) || ![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())) return;
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (parseFloat(s.fontSize) < 15 && !e.matches('.mcred, .bi i')) f.push('letra pequena (' + s.fontSize + '): ' + tx(e));
    if (!s.fontFamily.includes('Inter')) f.push('letra errada: ' + tx(e));
    if ((r.right > innerWidth + 1 || r.left < -1) && !e.closest('.tb, .tela')) f.push('texto fora do ecrã: ' + tx(e));  // os pinos do mapa têm teste próprio, depois da animação
  });
  document.querySelectorAll('button:not(.pino):not(.eb), .lk a, .cab, .feito p, .nums strong').forEach(e => { if (vis(e) && e.scrollWidth > e.clientWidth + 1) f.push('texto maior do que o botão: ' + tx(e)); });
  if (!document.fonts.check('20px Inter')) f.push('a letra Inter não carregou');
  if (tel) document.querySelectorAll('button:not(.pino), .lk a, .pr > a, .chk label').forEach(e => { if (vis(e) && e.getBoundingClientRect().height < 43.5) f.push('alvo de toque pequeno: ' + tx(e)); });
  return [...new Set(f)];
}"""

# desce o itinerário todo e mede se o mapa preso passa por cima do esforço e das dicas
PRESO = """async () => { const t = document.querySelector('#mapa .tela'), e = [...document.querySelectorAll('#mapa .pe')].find(x => x.offsetHeight), y0 = scrollY; let m = 0; if (!t || !e) return 0;
  const z = document.querySelector('#mapa').getBoundingClientRect(); for (let y = Math.max(0, z.top + scrollY - 100); y < z.bottom + y0; y += 80) { scrollTo({top: y, behavior: 'instant'}); await new Promise(requestAnimationFrame); const a = t.getBoundingClientRect(), b = e.getBoundingClientRect(); m = Math.max(m, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)); }
  scrollTo({top: y0, behavior: 'instant'}); return Math.round(m); }"""

# base de dados a fingir: guarda os vistos e os gastos do teste sem tocar na verdadeira
FALSO = """(() => { const S = window.__S = new Map(), O = [], filhos = p => [...S].filter(([k]) => k.startsWith(p + '/')), foto = p => ({ metadata: { fromCache: false }, docs: filhos(p).map(([k, v]) => ({ id: k.split('/').pop(), exists: true, data: () => JSON.parse(JSON.stringify(v)) })) }), diz = p => O.filter(o => o.p === p.split('/')[0]).forEach(o => setTimeout(() => o.f(foto(o.p)), 5));
  const db = { doc: p => ({ set: async v => { S.set(p, JSON.parse(JSON.stringify(v, (k, x) => { if (x === undefined) throw new Error('campo vazio: ' + k); return x; }))); diz(p); }, delete: async () => { S.delete(p); diz(p); } }), collection: p => ({ onSnapshot: f => { O.push({ p, f }); setTimeout(() => f(foto(p)), 20); return () => {}; } }) };
  let cheio = false; window.claude = { use: async n => { if (n === 'db' && !cheio) { cheio = true; (window.__antes || []).forEach(([k, v]) => S.set(k, v)); } return n === 'db' ? db : null; } }; })()"""
# a página só mostra o plano, e o orçamento é a soma dos passos
SOMAS = """() => { const f = [], D = JSON.parse(document.getElementById('itinerario-dados').textContent), n = t => +t.replace(/[^\\d,]/g, '').replace(',', '.');
  if (document.querySelector('#mapa form, #mapa input, #mapa select, #mapa textarea, #mapa [draggable=true]')) f.push('itinerário: a página tem campos de edição. O plano muda-se só na conversa');
    D.categorias.forEach(x => { const s = D.passos.filter(p => p.conta === x.id && !p.opcional).reduce((a, p) => a + (p.custo || 0), 0), l = [...document.querySelectorAll('.orc .ac')].find(e => e.querySelector('.tt')?.textContent.trim() === x.titulo); if (l && Math.abs(n(l.querySelector('.vl').textContent) - s) > .51) f.push('orçamento, ' + x.titulo + ': mostra ' + l.querySelector('.vl').textContent + ' e os passos somam ' + s.toFixed(2)); });
  document.querySelectorAll('#mapa .dia').forEach(d => { const s = D.passos.filter(p => p.dia === d.dataset.dia).length, m = d.querySelectorAll('.passo[data-id]').length; if (s !== m) f.push('itinerário, ' + d.dataset.dia + ': ' + s + ' passos no ficheiro e ' + m + ' na página'); });
  if (/NaN|Infinity|undefined/.test(document.querySelector('main').innerText)) f.push('há uma conta sem resultado na página');
  return f; }"""

# com o rato por cima, o texto de cada botão tem de continuar a ler-se: um de cada tipo, no claro e no escuro
def prova_rato(pg):
    f = []; CTX = {"itinerário": "#mapa .dia:not([hidden]) .lk a", "restaurantes": ".rst .lk a", "sugestões": ".sug .lk a", "listas": ".chk .lk a", "dias": "#mapa [role=tab][aria-selected=false]", "mapa": "#mapa .anda", "gastos": ".reg button"}
    for modo in ("dark", "light"):
        pg.emulate_media(color_scheme=modo)
        for q, s in CTX.items():
            s += ":not([hidden] *)"
            if not pg.locator(s).count(): continue
            # abrir um passo fecha os outros: abre os acordeões onde este botão está, de fora para dentro
            e = pg.locator(s).first
            for _ in range(5):
                if not e.evaluate("e => { const a = []; for (let x = e.closest('.dobra'); x; x = x.parentElement.closest('.dobra')) a.unshift(x.parentElement); const f = a.find(x => x.firstElementChild.getAttribute('aria-expanded') === 'false'); if (f) f.firstElementChild.click(); return !!f; }"): break
                pg.wait_for_timeout(800)
            try: e.hover(timeout=4000)
            except Exception as x: f.append(f"não consegui pôr o rato num botão de {q}: {str(x).splitlines()[0][:80]}"); continue
            pg.wait_for_timeout(500)
            c = e.evaluate("""e => { const P = s => { const m = s.match(/[\\d.]+/g).map(Number), k = s.startsWith('color(') ? 255 : 1; return [m[0] * k, m[1] * k, m[2] * k, m[3] ?? 1]; }, p = []; for (let x = e; x; x = x.parentElement) { p.push(P(getComputedStyle(x).backgroundColor)); if (p.at(-1)[3] >= 1) break; }
              const g = p.reverse().reduce((g, k) => g.map((v, i) => v * (1 - k[3]) + k[i] * k[3]), [128, 128, 128]), l = c => { const [a, b, d] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * a + .7152 * b + .0722 * d; }, t = l(P(getComputedStyle(e).color).slice(0, 3)), b = l(g); return (Math.max(t, b) + .05) / (Math.min(t, b) + .05); }""")
            if c < 4.5: f.append(f"com o rato por cima, o botão não se lê em {q}, modo {'escuro' if modo == 'dark' else 'claro'}: contraste {c:.1f}")
    pg.emulate_media(color_scheme="light"); pg.mouse.move(0, 0); return f

# o design aprovado: a ordem da página e os tamanhos de letra não mudam
DESENHO = """() => { const f = [], m = document.querySelector('main'), pos = s => { const e = m.querySelector(s); return e ? e.getBoundingClientRect().top + scrollY : null; }, h = t => { const e = [...m.querySelectorAll(':scope > h2')].find(x => x.textContent === t); return e ? e.getBoundingClientRect().top + scrollY : null; };
  const o = [['título', pos('h1')], ['viagem', pos('.wid.vg')], ['orçamento', pos('#worcamento')], ['itinerário', pos('#mapa')], ['Sugestões', h('Sugestões')], ['Preparar', h('Preparar')]].filter(x => x[1] !== null);
  o.forEach((x, i) => { if (i && x[1] <= o[i - 1][1]) f.push('design: ' + x[0] + ' aparece antes de ' + o[i - 1][0]); });
  if (document.querySelector('dialog, [role=dialog], [aria-modal]')) f.push('design: há uma janela por cima da página. Usa acordeões');
  const certo = [12, 13, 15, 17, 20, 24], livre = 'h1, h2:not(.wt), .wv, .tot', maus = new Set();
  m.querySelectorAll('*').forEach(e => { if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || e.closest('script, style, svg, option, ' + livre)) return; const t = parseFloat(getComputedStyle(e).fontSize); if (!certo.includes(t)) maus.add(t + ' em .' + (e.className || e.tagName)); });
  if (maus.size) f.push('design: tamanhos de letra fora dos sete aprovados: ' + [...maus].slice(0, 5).join(', '));
  const i = pos('#mapa'); if (i && i > innerHeight && innerHeight > 600) f.push('design: o itinerário não aparece no primeiro ecrã');
  return f; }"""

def prova_mapa(pg, img):
    if not pg.locator("#mapa .tela").count(): return []  # um site sem mapa tem só os passos
    f = []; ver = "([...document.querySelectorAll('#mapa .pino')].filter(e => e.style.display !== 'none').map(e => { const a = e.getBoundingClientRect(), b = document.querySelector('#mapa .tela').getBoundingClientRect(); return a.left >= b.left - 1 && a.right <= b.right + 1 && a.top >= b.top - 1 && a.bottom <= b.bottom + 1; }))"
    if pg.evaluate("[...document.querySelectorAll('#mapa .dia')].some(o => { const c = [...o.querySelectorAll('.pc svg')].map(s => getComputedStyle(s).color).slice(0, 8); return new Set(c).size !== c.length; })"): f.append("mapa: dois percursos do mesmo dia com a mesma cor")
    if pg.evaluate("[...document.querySelectorAll('#mapa .tela img')].some(i => !i.naturalWidth)"): f.append("mapa: uma imagem de fundo não abriu")
    for t in pg.locator("#mapa [role=tab]").all():
        t.click(); pg.wait_for_timeout(1900); n = t.inner_text().replace("\n", " "); p = pg.evaluate(ver)
        if pg.locator("#mapa .dia.vago:not([hidden])").count(): continue
        if not p or not all(p): f.append(f"mapa, {n}: paragens fora do quadro: {p}")
        v = pg.evaluate(PRESO)
        if v > 1: f.append(f"itinerário, {n}: ao descer a página, o mapa tapa {v} píxeis do que está por baixo dos passos")
        l = pg.locator("#mapa .dia:not([hidden]) .passo"); c = l.locator("> .cab")
        for i in range(l.count()):
            s = l.nth(i)
            if "so" in s.get_attribute("class").split(): continue  # um passo sem detalhes não abre
            c.nth(i).evaluate("e => e.click()"); pg.wait_for_timeout(300)
            if c.nth(i).get_attribute("aria-expanded") != "true": f.append(f"itinerário, {n}: o passo {i + 1} não abre")
            if pg.locator("#mapa .dia:not([hidden]) .passo.on").count() != 1: f.append(f"itinerário, {n}: ao abrir o passo {i + 1}, o anterior não fecha")
            if s.get_attribute("data-p") and "agora" not in s.get_attribute("class"): f.append(f"itinerário, {n}: o passo {i + 1} não desenha o seu percurso")
        pg.wait_for_timeout(3600); p = pg.evaluate(ver)
        if not p or not any(p): f.append(f"mapa, {n}: o último passo não aparece")
        pg.locator("#mapa .dia:not([hidden]) .passo.on > .cab").last.evaluate("e => e.click()"); pg.wait_for_timeout(1900); p = pg.evaluate(ver)
        if not p or not all(p): f.append(f"mapa, {n}: fechar o passo não volta ao dia todo")
    pg.locator("#mapa").screenshot(path=str(img)); return f

ESF = """() => { const f = [];
  document.querySelectorAll('.dia:not(.vago)').forEach(d => { const era = d.hidden; d.hidden = false; const x = d.querySelector('.esf'), n = d.dataset.dia; if (!x) { if (d.querySelector('.pts')) f.push(n + ': falta o gráfico do esforço'); d.hidden = era; return; }
    const [t, l] = x.querySelector('.ev').textContent.split(' de ').map(Number), g = x.querySelector('.eg').getBoundingClientRect(), b = [...x.querySelectorAll('.eb')];
    if (!(t <= l)) f.push(n + ': esforço ' + t + ' acima do limite ' + l);
    if (!b.length) f.push(n + ': gráfico sem barras');
    b.forEach(e => { const r = e.getBoundingClientRect(), i = e.firstElementChild.getBoundingClientRect(); if (r.left < g.left - 1 || r.right > g.right + 1 || i.top < g.top) f.push(n + ': barra fora do gráfico: ' + e.dataset.t); });
    const o = d.querySelectorAll('.passo .opc').length, r = x.querySelectorAll('.eb.opc').length; if (o !== r) f.push(n + ': ' + o + ' passos opcionais e ' + r + ' barras riscadas');
    const e = x.querySelector('.el'), a = e.textContent; b[b.length - 1].focus(); if (e.textContent === a) f.push(n + ': a frase do gráfico não muda'); b[b.length - 1].blur(); if (e.textContent !== a) f.push(n + ': a frase do gráfico não volta'); d.hidden = era; });
  return f; }"""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("html"); ap.add_argument("--out", default="qa"); a = ap.parse_args()
    fich = pathlib.Path(a.html).resolve(); out = pathlib.Path(a.out)
    if not fich.is_file(): print("FAIL\n - ficheiro não encontrado:", fich); sys.exit(1)
    out.mkdir(parents=True, exist_ok=True)
    try: from playwright.sync_api import sync_playwright
    except ImportError: print("NAO TESTADO: falta o Playwright. Não digas que o site passou no teste."); sys.exit(2)
    falhas, avisos, tudo = [], [], ""
    with sync_playwright() as p:
        try: b = p.chromium.launch()
        except Exception as x: print("NAO TESTADO: o navegador não abriu:", str(x)[:200]); sys.exit(2)
        for nome, w, h in [("computador", 1440, 900), ("tablet", 720, 900), ("telemovel", 390, 844), ("telemovel-pequeno", 360, 640), ("telemovel-deitado", 844, 390)]:
            tel = nome.startswith("telemovel"); pg = b.new_page(viewport={"width": w, "height": h}); erros = []; pg.set_default_timeout(8000)
            pg.on("pageerror", lambda x, erros=erros: erros.append(str(x))); pg.add_init_script(FALSO); pg.goto(fich.as_uri()); pg.wait_for_timeout(900)
            falhas += [f"{nome}: {x}" for x in pg.evaluate(DESENHO)]; falhas += [f"{nome}, fechado: {x}" for x in pg.evaluate(JS, tel)]; pg.screenshot(path=str(out / f"{nome}.png"), full_page=True)
            if not pg.locator(".dia").count(): falhas.append(f"{nome}: nenhum dia aparece")
            try:
                c = pg.locator(".tema > .cab").first; aberto = c.get_attribute("aria-expanded") == "true"
                if aberto: c.click(); pg.wait_for_timeout(700)
                d = pg.locator(".tema").first; h0 = d.bounding_box()["height"]; c.click(); pg.wait_for_timeout(700); h1 = d.bounding_box()["height"]; c.click(); pg.wait_for_timeout(700)
                if h1 < h0 + 40 or abs(d.bounding_box()["height"] - h0) > 2: falhas.append(f"{nome}: o acordeão não abre ou não fecha")
            except Exception as x: falhas.append(f"{nome}: acordeão: {str(x).splitlines()[0][:90]}")
            for s in ((".wid>.cab", ".tema>.cab") if w >= 760 else (".tema>.cab",)):
                pg.mouse.move(0, 0); pg.wait_for_timeout(600)
                a = pg.evaluate("s => [...document.querySelectorAll(s)].map(e => Math.round(e.getBoundingClientRect().height))", s)
                if a and max(a) - min(a) > 1: falhas.append(f"{nome}: cartões com alturas diferentes em {s}: {a}")
            pg.evaluate("document.querySelectorAll('.cab[aria-expanded=false]').forEach(b => b.click())"); pg.wait_for_timeout(900)
            falhas += [f"{nome}, aberto: {x}" for x in pg.evaluate(JS, tel)]
            if pg.locator(".esf").count(): falhas += [f"{nome}, esforço, {x}" for x in pg.evaluate(ESF)]
            for t in pg.locator("[role=tab]").all():
                t.click(); pg.wait_for_timeout(60)
                if not pg.locator("#" + t.get_attribute("aria-controls")).is_visible(): falhas.append(f"{nome}: separador não abre: {t.inner_text()}")
                falhas += [f"{nome}, {t.inner_text()}: {x}" for x in pg.evaluate(JS, tel)]
            pg.screenshot(path=str(out / f"{nome}-aberto.png"), full_page=True)
            if nome == "computador": falhas += [f"{nome}: {x}" for x in prova_rato(pg)]
            if pg.locator("#mapa").count():
                falhas += [f"{nome}: {x}" for x in prova_mapa(pg, out / f"{nome}-mapa.png")]
            if pg.locator("#mapa").count(): falhas += [f"{nome}: {x}" for x in pg.evaluate(SOMAS)]
            if pg.locator(".reg [name=valor]").count():
                pg.locator(".reg [name=valor]").first.fill("9.912,50"); pg.locator(".reg [name=nota]").first.fill("<b>teste</b>"); pg.locator(".reg button").first.click(); pg.wait_for_timeout(500)
                if pg.locator(".lanc:not(.orig) li").count() != 1 or "9.912,50" not in pg.locator(".wr .ws").inner_text(): falhas.append(f"{nome}: o gasto registado não aparece")
                falhas += [f"{nome}, com um gasto: {x}" for x in pg.evaluate(JS, tel)]
                x = pg.locator(".lanc:not(.orig) button").first; x.click(); x.click(); pg.wait_for_timeout(300)
                if pg.locator(".lanc:not(.orig) li").count(): falhas.append(f"{nome}: o gasto não se apaga")
            if pg.locator(".chk input").count():
                i = pg.locator(".chk input").first; k = i.get_attribute("data-k"); i.evaluate("e => e.click()")
                if not pg.evaluate("k => [...document.querySelectorAll('[data-k=\"' + k + '\"]')].every(e => e.checked)", k): falhas.append(f"{nome}: um visto repetido não ficou ligado")
                # a memória do navegador perde-se ao recarregar um ficheiro: passa-se à mão o que a base de dados tinha
                pg.wait_for_timeout(300); pg.add_init_script("window.__antes = " + pg.evaluate("JSON.stringify([...window.__S].filter(([k]) => k.startsWith('feito/')))")); pg.reload()
                for _ in range(24):  # a página pode demorar a abrir: espera até 12 segundos
                    pg.wait_for_timeout(500)
                    if pg.locator(".chk input").count() and pg.locator(".chk input").first.is_checked(): break
                else: falhas.append(f"{nome}: o visto não ficou guardado")
            if erros: falhas.append(f"{nome}: erros de JavaScript: {erros[:3]}")
            if nome == "computador":
                tudo = pg.evaluate("(() => { const m = document.querySelector('main').cloneNode(true); m.querySelectorAll('script').forEach(s => s.remove()); return m.textContent; })() + ' ' + document.title")
                ligs = pg.evaluate("[...document.querySelectorAll('main a:not([href^=\"#\"])')].map(a => [a.textContent.trim(), a.getAttribute('href') || ''])")
                passos = pg.evaluate("[...document.querySelectorAll('.dia .passo.so .tt')].map(e => e.textContent)")
            pg.close()
        b.close()
    for t, u in ligs:
        host = (urlparse(u).hostname or "").lower()
        if not re.fullmatch(r"https?://[^\s\"'<>]+", u) or "." not in host: falhas.append(f"ligação inválida em '{t}': {u[:80]}")
        elif re.search(r"(^|\.)example\.(com|org|net)$|\.(test|invalid|local)$", host): falhas.append(f"ligação de exemplo: {u[:80]}")
        elif host.removeprefix("www.") in ENCURTADORES: falhas.append(f"ligação encurtada, usa a oficial: {u[:80]}")
        elif u.startswith("http://"): avisos.append(f"ligação sem https: {u[:80]}")
    if not ligs: falhas.append("nenhuma ligação em todo o site")
    if passos: avisos.append(f"passos sem detalhes para abrir: {passos[:5]}")
    m = {x.group(0) for x in MARCADORES.finditer(tudo)}
    if m: falhas.append(f"texto por preencher: {sorted(m)[:6]}")
    for nome, rx in SENSIVEL:
        if rx.search(tudo): falhas.append(f"segurança: parece haver {nome} no site. Tira-o")
    br = {x.group(0).lower() for x in PTBR.finditer(tudo)}
    if br: avisos.append(f"palavras do Brasil num site em pt-PT: {sorted(br)[:6]}")
    falhas = list(dict.fromkeys(falhas)); print(f"{len(ligs)} ligações, {len(falhas)} falhas, {len(avisos)} avisos. Imagens em {out}")
    for x in avisos: print(" aviso:", x)
    for x in falhas[:40]: print(" FALHA:", x)
    print(" por confirmar à mão: abrir cada ligação e conferir os preços"); print("FAIL" if falhas else "PASS"); sys.exit(1 if falhas else 0)

if __name__ == "__main__": main()
