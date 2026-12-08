"""Gera PNGs reais, previas 4x e folha de contato do tema classico."""
import logging
import os
import sys

from PIL import Image, ImageDraw, ImageFont

from esl_core import Contexto, Produto, MODELOS, salva
import tema_classico

logger = logging.getLogger(__name__)

AMOSTRAS = [
    Produto(descricao="Café Torrado e Moído Tradicional Pacote Almofada 500g",
            preco=18.99, unidade_medida="kg", preco_unidade=37.98,
            ean="7891000100103", sku="SKU 104522",
            preco_de=23.49,
            preco_clube=16.49, preco_unidade_clube=32.98),
    Produto(descricao="Leite UHT Integral 1L",
            preco=4.79, unidade_medida="L", preco_unidade=4.79,
            ean="7896051111115", sku="SKU 2231",
            preco_de=5.99,
            preco_clube=3.99, preco_unidade_clube=3.99),
    Produto(descricao="Azeite de Oliva Extra Virgem Português Vidro 500ml Safra Especial Reserva",
            preco=1299.90, unidade_medida="L", preco_unidade=2599.80,
            ean="5601012011500", sku="SKU 998877",
            preco_de=1499.00,
            preco_clube=1149.90, preco_unidade_clube=2299.80),
]


def folha_contato(arquivos, destino, escala=2, colunas=3, titulo=""):
    imgs = [Image.open(a) for a in arquivos]
    w, h = imgs[0].size
    w, h = w * escala, h * escala
    m, topo = 16, 28
    linhas = (len(imgs) + colunas - 1) // colunas
    folha = Image.new("RGB", (m + colunas * (w + m), topo + m + linhas * (h + m + 14)), (225, 225, 225))
    d = ImageDraw.Draw(folha)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    d.text((m, 8), titulo, fill=(0, 0, 0), font=f)
    for i, (im, a) in enumerate(zip(imgs, arquivos)):
        x = m + (i % colunas) * (w + m)
        y = topo + (i // colunas) * (h + m + 14)
        folha.paste(im.resize((w, h), Image.NEAREST), (x, y))
        d.rectangle((x - 1, y - 1, x + w, y + h), outline=(120, 120, 120))
        d.text((x, y + h + 2), os.path.basename(a), fill=(60, 60, 60), font=f)
    folha.save(destino)
    logger.info("folha %s", destino)


def main(saida="saida", modelos=None):
    os.makedirs(saida, exist_ok=True)
    for modelo in (modelos or MODELOS):
        tamanho, pal = MODELOS[modelo]
        ctx = Contexto(paleta=pal, tamanho=tamanho)
        reais = []
        for estado, fn in tema_classico.RENDERS.items():
            for i, p in enumerate(AMOSTRAS):
                rgb = fn(p, ctx)
                caminho = os.path.join(saida, f"classico_{estado}_{modelo}_p{i + 1}.png")
                salva(rgb, caminho)
                reais.append(caminho)
        escala = 2 if ctx.wh[0] < 300 else 1
        folha_contato(reais, os.path.join(saida, f"folha_classico_{modelo}.png"), escala=escala,
                      titulo=f"Tema classico - {modelo} ({tamanho}\" {pal}, {ctx.wh[0]}x{ctx.wh[1]})")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)
    main()
