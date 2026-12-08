"""Renderiza etiqueta BWR (preto, branco, vermelho) 250x122 para ESL 2,13".

Saida: PNG com apenas 3 cores puras, sem antialiasing, pronto para elemento de imagem.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

W, H = 250, 122
K, WH, R = (0, 0, 0), (255, 255, 255), (255, 0, 0)
PALETA = {K, WH, R}

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
F_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
F_COND = FONT_DIR / "DejaVuSansCondensed-Bold.ttf"
F_REG = FONT_DIR / "DejaVuSansCondensed.ttf"

EAN_L = ["0001101", "0011001", "0010011", "0111101", "0100011",
         "0110001", "0101111", "0111011", "0110111", "0001011"]
EAN_G = ["0100111", "0110011", "0011011", "0100001", "0011101",
         "0111001", "0000101", "0010001", "0001001", "0010111"]
EAN_R = ["1110010", "1100110", "1101100", "1000010", "1011100",
         "1001110", "1010000", "1000100", "1001000", "1110100"]
EAN_PARIDADE = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
                "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


@dataclass
class Produto:
    descricao: str
    preco: float
    ean: str
    sku: str
    unidade_medida: str          # "kg", "L", "100g", "un"
    preco_unidade: float
    preco_de: Optional[float] = None   # preenchido = oferta
    # campos dos temas ESL (todos vindos do ERP)
    preco_clube: Optional[float] = None
    preco_unidade_clube: Optional[float] = None
    multibuy_qtd: Optional[int] = None
    multibuy_preco: Optional[float] = None
    atacarejo_qtd: Optional[int] = None
    atacarejo_preco: Optional[float] = None
    validade: str = ""


def fonte(path: Path, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), tam)


def brl(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ean13_completo(codigo: str) -> str:
    digitos = [int(c) for c in codigo]
    if len(digitos) == 12:
        soma = sum(d * (3 if i % 2 else 1) for i, d in enumerate(digitos))
        digitos.append((10 - soma % 10) % 10)
    if len(digitos) != 13:
        raise ValueError(f"EAN-13 invalido: {codigo}")
    return "".join(map(str, digitos))


def ean13_bits(codigo: str) -> str:
    digitos = [int(c) for c in ean13_completo(codigo)]
    par = EAN_PARIDADE[digitos[0]]
    esq = "".join((EAN_L if p == "L" else EAN_G)[d] for p, d in zip(par, digitos[1:7]))
    dir_ = "".join(EAN_R[d] for d in digitos[7:])
    return "101" + esq + "01010" + dir_ + "101"


def quebra_linhas(draw, texto, f, largura, max_linhas):
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = f"{atual} {p}".strip()
        if draw.textlength(teste, font=f) <= largura:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    linhas.append(atual)
    if len(linhas) > max_linhas:
        linhas = linhas[:max_linhas]
        while draw.textlength(linhas[-1] + "...", font=f) > largura:
            linhas[-1] = linhas[-1][:-1]
        linhas[-1] += "..."
    return linhas


def desenha_codigo_barras(draw, codigo, x, y, altura, modulo=2):
    for i, b in enumerate(ean13_bits(codigo)):
        if b == "1":
            draw.rectangle([x + i * modulo, y, x + (i + 1) * modulo - 1, y + altura - 1], fill=K)
    return 95 * modulo


def desenha_preco(draw, preco, x_dir, y_base, cor):
    inteiro, cent = brl(preco).split(",")
    f_int, f_cent, f_rs = fonte(F_BOLD, 46), fonte(F_BOLD, 22), fonte(F_BOLD, 14)
    w_cent = draw.textlength("," + cent, font=f_cent)
    w_int = draw.textlength(inteiro, font=f_int)
    w_rs = draw.textlength("R$", font=f_rs)
    x_cent = x_dir - w_cent
    x_int = x_cent - w_int - 1
    x_rs = x_int - w_rs - 3
    draw.text((x_int, y_base), inteiro, font=f_int, fill=cor, anchor="ls")
    draw.text((x_cent, y_base - 22), "," + cent, font=f_cent, fill=cor, anchor="ls")
    draw.text((x_rs, y_base - 28), "R$", font=f_rs, fill=cor, anchor="ls")
    return x_rs


def render(p: Produto) -> Image.Image:
    img = Image.new("RGB", (W, H), WH)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    oferta = p.preco_de is not None

    # faixa superior
    topo = 0
    if oferta:
        d.rectangle([0, 0, W - 1, 15], fill=R)
        d.text((5, 8), "OFERTA", font=fonte(F_BOLD, 12), fill=WH, anchor="lm")
        de_txt = f"De R$ {brl(p.preco_de)}"
        f_de = fonte(F_COND, 11)
        x_de = W - 5 - d.textlength(de_txt, font=f_de)
        d.text((x_de, 8), de_txt, font=f_de, fill=WH, anchor="lm")
        d.line([x_de - 1, 8, W - 4, 8], fill=WH, width=1)
        topo = 16

    # descricao (2 linhas)
    f_desc = fonte(F_COND, 13)
    for i, linha in enumerate(quebra_linhas(d, p.descricao.upper(), f_desc, W - 10, 2)):
        d.text((5, topo + 3 + i * 15), linha, font=f_desc, fill=K)

    # preco
    cor_preco = R if oferta else K
    y_base_preco = 88
    desenha_preco(d, p.preco, W - 6, y_base_preco, cor_preco)

    # preco por unidade de medida (obrigatorio) e SKU, a esquerda do preco
    f_peq = fonte(F_REG, 10)
    d.text((5, y_base_preco - 16), f"R$ {brl(p.preco_unidade)}", font=fonte(F_COND, 11), fill=K, anchor="ls")
    d.text((5, y_base_preco - 4), f"por {p.unidade_medida}", font=f_peq, fill=K, anchor="ls")

    # separador
    d.line([5, 93, W - 6, 93], fill=K, width=1)

    # codigo de barras EAN-13, modulo 2 px (~0,38 mm), zona de silencio 11 modulos
    x_cb = 22
    desenha_codigo_barras(d, p.ean, x_cb, 96, 18, modulo=2)
    f_num = fonte(F_REG, 8)
    d.text((x_cb + 95, 121), ean13_completo(p.ean), font=f_num, fill=K, anchor="mb")
    d.text((W - 4, 121), p.sku, font=f_num, fill=K, anchor="rb")

    cores = set(img.get_flattened_data())
    if not cores <= PALETA:
        raise RuntimeError(f"cores fora da paleta BWR: {cores - PALETA}")
    return img


if __name__ == "__main__":
    import sys
    saida = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    saida.mkdir(parents=True, exist_ok=True)
    exemplos = {
        "normal": Produto("Cafe Brasileiro Tradicional Almofada 500g", 28.99,
                          "789100003901", "SKU 104522", "kg", 57.98),
        "oferta": Produto("Cafe Brasileiro Tradicional Almofada 500g", 21.99,
                          "789100003901", "SKU 104522", "kg", 43.98, preco_de=28.99),
    }
    for nome, prod in exemplos.items():
        img = render(prod)
        img.save(saida / f"etiqueta_bwr_{nome}.png", optimize=True)
        img.resize((W * 4, H * 4), Image.NEAREST).save(saida / f"preview_{nome}_4x.png")
