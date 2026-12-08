"""Cartela de dithering por modelo, no tamanho real, para teste na etiqueta fisica."""
import logging
import os
import sys
from itertools import combinations

from esl_core import (K, W, R, Y, PALETAS, MODELOS, FONTES, Contexto, nova_tela, desenho, fonte,
                      bloco, bayer, xadrez, finaliza, salva, texto_topo)

logger = logging.getLogger(__name__)
NOMES = {K: "K", W: "W", R: "R", Y: "Y"}


def cartela(modelo):
    tamanho, pal = MODELOS[modelo]
    ctx = Contexto(paleta=pal, tamanho=tamanho)
    w, h = ctx.wh
    img = nova_tela(ctx, W)
    cores = PALETAS[pal]
    pares = list(combinations(cores, 2))
    fracs = (0.25, 0.5, 0.75)
    f = fonte(FONTES["texto"], max(9, h // 30))
    rot_h = f.size + 3
    d = desenho(img)

    # metade de cima: grade de pares x (25%, xadrez 50%, 75%)
    area_h = h // 2
    lin_h = max(8, area_h // len(pares))
    col_w = (w - f.size * 3) // len(fracs)
    for i, (a, b) in enumerate(pares):
        y = i * lin_h
        texto_topo(d, (1, y + 1), f"{NOMES[a]}{NOMES[b]}", f, K)
        for j, fr in enumerate(fracs):
            fn = xadrez(a, b) if fr == 0.5 else bayer(a, b, fr)
            bloco(img, f.size * 3 + j * col_w, y, col_w - 1, lin_h - 1, fn)

    # metade de baixo: degrades Bayer de cada par
    y0 = area_h + rot_h
    gh = max(4, (h - y0) // len(pares))
    for i, (a, b) in enumerate(pares):
        yy = y0 + i * gh
        bloco(img, 0, yy, w, gh - 1, lambda x, y, a=a, b=b: bayer(a, b, x / (w - 1))(x, y))
    texto_topo(d, (1, area_h + 1), "degrades: " + " ".join(f"{NOMES[a]}{NOMES[b]}" for a, b in pares), f, K)
    return finaliza(img, ctx)


def main(saida="saida/dither"):
    os.makedirs(saida, exist_ok=True)
    for modelo in MODELOS:
        salva(cartela(modelo), os.path.join(saida, f"cartela_dither_{modelo}.png"))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    main()
