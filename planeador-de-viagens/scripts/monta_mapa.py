#!/usr/bin/env python3
"""Junta capturas lado a lado numa imagem de fundo do mapa do site.

    python3 scripts/monta_mapa.py mapa/cidade.webp 2 cap1.jpg cap2.jpg cap3.jpg cap4.jpg

O número é o de colunas. As capturas entram da esquerda para a direita e de cima para baixo.
A margem fica esbatida, para a zona de cima não ter uma aresta. Com --sem-margem fica inteira:
usa isso só na zona mais larga. Precisa do Pillow e do numpy.
"""
import pathlib, sys
import numpy as np
from PIL import Image

def main():
    a = [x for x in sys.argv[1:] if x != "--sem-margem"]
    if len(a) < 3: sys.exit(__doc__)
    sai, col, caps = pathlib.Path(a[0]), int(a[1]), [Image.open(x).convert("RGB") for x in a[2:]]
    w, h = caps[0].size
    if len(caps) % col: sys.exit("ERRO: o número de capturas não enche as colunas")
    if any(c.size != (w, h) for c in caps): sys.exit("ERRO: as capturas têm tamanhos diferentes")
    im = Image.new("RGB", (w * col, h * (len(caps) // col)))
    for k, c in enumerate(caps):  # a última linha e a última coluna da captura trazem a sombra da janela
        c = np.asarray(c).copy(); c[-2:] = c[-3:-2]; c[:, -2:] = c[:, -3:-2]; im.paste(Image.fromarray(c), (k % col * w, k // col * h))
    if "--sem-margem" not in sys.argv:
        r = lambda n: np.clip(np.minimum(np.arange(n) + .5, n - np.arange(n) - .5) / 60, 0, 1)
        im.putalpha(Image.fromarray((np.outer(r(im.height), r(im.width)) * 255).astype("uint8")))
    sai.parent.mkdir(parents=True, exist_ok=True); im.save(sai, quality=66, method=6)
    print(f"{sai}: {im.width} × {im.height}, {sai.stat().st_size // 1024} KB")

if __name__ == "__main__": main()
