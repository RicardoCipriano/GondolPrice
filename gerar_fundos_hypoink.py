"""Gera os 12 fundos base limpos (sem textos de produto) no padrao Tema Classico,
em resolucao 1:1 exata para os 4 modelos de etiquetas da Hypoink:
  - ESL-21BWRY : 250 x 128 (BWRY - 4 cores)
  - ESL-37BWRY : 416 x 240 (BWRY - 4 cores)
  - ESL-58BWR  : 648 x 480 (BWR  - 3 cores)
  - ESL-75BWR  : 800 x 480 (BWR  - 3 cores)

Cada modelo recebe os 3 layouts: normal, oferta e clube.
"""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import esl_core
from esl_core import (
    K, W, R, Y,
    Contexto, nova_tela, desenho, texto_topo, pilula,
    painel_pincel, faixa_borda, faixa_borda_degrade,
    raios, bloco, xadrez, bayer, aneis,
    ean13_largura_total, EAN_QZ_ESQ, EAN_MODULO, finaliza
)

# Ajuste exato de resolucao para ESL-21BWRY da Hypoink (250x128)
esl_core.TAMANHOS["2.13_hypoink"] = (250, 128)

MODELOS_HYPOINK = [
    ("ESL-21BWRY", "2.13_hypoink", "BWRY"),
    ("ESL-37BWRY", "3.7", "BWRY"),
    ("ESL-58BWR",  "5.8", "BWR"),
    ("ESL-75BWR",  "7.5", "BWR"),
]

WIN_FONTS = {
    "titulo":    Path(r"C:\Windows\Fonts\ariblk.ttf"),
    "texto":     Path(r"C:\Windows\Fonts\arialbd.ttf"),
    "texto_reg": Path(r"C:\Windows\Fonts\arial.ttf"),
    "texto_g":   Path(r"C:\Windows\Fonts\segoeuib.ttf"),
    "texto_g_reg": Path(r"C:\Windows\Fonts\segoeui.ttf"),
}


def fonte_win(key: str, tam: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(WIN_FONTS[key]), tam)


# ---------- GRADE COMPACTA 2.13" (250x128) ----------

Y_FAIXA_21 = 109  # 19 px livres na base para o codigo de barras (#pc)


def fundo_normal_pequeno(ctx: Contexto):
    img = nova_tela(ctx, W)
    d = desenho(img)
    # Filete vermelho fino abaixo da area reservada para o nome do produto (2 linhas)
    d.rectangle((5, 30, 30, 31), fill=R)
    return finaliza(img, ctx)


def fundo_oferta_pequeno(ctx: Contexto):
    img = nova_tela(ctx, W)
    x_painel = 112
    xs = painel_pincel(img, 0, Y_FAIXA_21 - 2, x_painel, R, seed=11, amplitude=4)
    if ctx.paleta == "BWRY":
        faixa_borda(img, xs, 0, 4, bayer(R, Y, 0.5))
    else:
        faixa_borda(img, xs, 0, 3, bayer(R, W, 0.5))
    d = desenho(img)

    # Selo OFERTA (fixo)
    f_selo = fonte_win("titulo", 13)
    sx, sy = 12, 46
    bw, bh = texto_topo(d, (0, -100), "OFERTA", f_selo, W)
    cor_selo = ctx.cor(Y, R)
    cor_txt_selo = K if cor_selo == Y else W
    pilula(d, (sx, sy, sx + bw + 10, sy + bh + 8), cor_selo)
    texto_topo(d, (sx + 5, sy + 4), "OFERTA", f_selo, cor_txt_selo)
    cy = sy + (bh + 8) // 2
    cor_raio = R if cor_selo == Y else K
    meia = (bh + 8) // 2
    raios(d, sx + meia, cy, meia + 3, meia + 8, (135, 180, 225), cor_raio, espessura=2)
    raios(d, sx + bw + 10 - meia, cy, meia + 3, meia + 8, (45, 0, -45), cor_raio, espessura=2)

    return finaliza(img, ctx)


def fundo_clube_pequeno(ctx: Contexto):
    w, h = ctx.wh
    fundo = ctx.cor(Y, R)
    img = nova_tela(ctx, fundo)
    d = desenho(img)

    # Cartao branco em L: bloco esquerdo + faixa inferior do codigo de barras
    cx1 = 120
    d.rounded_rectangle((3, 3, cx1, Y_FAIXA_21 + 4), radius=7, fill=W)
    d.rounded_rectangle((3, Y_FAIXA_21 - 3, w - 4, h - 3), radius=7, fill=W)
    d.rectangle((cx1 - 8, Y_FAIXA_21 - 8, cx1 + 7, Y_FAIXA_21 - 3), fill=W)
    d.ellipse((cx1 + 1, Y_FAIXA_21 - 22, cx1 + 15, Y_FAIXA_21 - 4), fill=fundo)

    # Meia-lua decorativa no canto superior direito
    if fundo == Y:
        r_arco = 26
        bloco(img, w - r_arco, 0, r_arco, r_arco, xadrez(Y, W),
              mascara=lambda x, y: (x - w) ** 2 + y ** 2 <= r_arco ** 2
                      and (x - w) ** 2 + y ** 2 >= (r_arco - 7) ** 2)

    # Rotulo fixo "preço normal" dentro do cartao branco
    texto_topo(d, (9, 36), "preço normal", fonte_win("texto_reg", 9), K)

    # Selo fixo "PREÇO CLUBE" no topo do painel direito
    f_tag = fonte_win("texto", 10)
    tag = "PREÇO CLUBE"
    tw, th = texto_topo(d, (0, -100), tag, f_tag, W)
    x_centro = (cx1 + 4 + w - 4) // 2
    tx0 = x_centro - (tw + 10) // 2
    cor_tag = R if fundo == Y else W
    pilula(d, (tx0, 8, tx0 + tw + 10, 8 + th + 6), cor_tag)
    texto_topo(d, (tx0 + 5, 11), tag, f_tag, W if cor_tag == R else R)

    return finaliza(img, ctx)


# ---------- GRADE GRANDE PROPORCIONAL (3.7", 5.8", 7.5") ----------

def _g(ctx: Contexto):
    w, h = ctx.wh
    s = ctx.escala
    return w, h, s, round(10 * s)


def fundo_normal_grande(ctx: Contexto):
    w, h, s, m = _g(ctx)
    img = nova_tela(ctx, W)
    claro = ctx.cor(Y, W)
    fx = round(6 * s)
    bloco(img, 0, 0, fx, h, lambda x, y: bayer(R, claro, 1 - y / (h - 1))(x, y))
    d = desenho(img)
    x0 = fx + m
    # Linha vermelha decorativa abaixo das 2 linhas reservadas para o nome (#pn)
    y_fim = m + 2 * round(20 * 1.18 * s)
    d.rectangle((x0, y_fim + round(2 * s), x0 + round(40 * s), y_fim + round(4 * s)), fill=R)
    return finaliza(img, ctx)


def _selo_oferta_grande(img, d, ctx, x, y, s):
    f = fonte_win("titulo", round(18 * s))
    bw, bh = texto_topo(d, (0, -2000), "OFERTA", f, W)
    px, py = round(9 * s), round(6 * s)
    box = (x, y, x + bw + 2 * px, y + bh + 2 * py)
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    cor = ctx.cor(Y, R)
    halo = bayer(R, Y, 0.5) if cor == Y else xadrez(R, W)
    rx = (box[2] - box[0]) // 2 + round(10 * s)
    ry = (box[3] - box[1]) // 2 + round(10 * s)
    bloco(img, cx - rx, cy - ry, 2 * rx + 1, 2 * ry + 1, halo,
          mascara=lambda xx, yy: ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1)
    pilula(d, box, cor, raio=round(6 * s))
    texto_topo(d, (box[0] + px, box[1] + py), "OFERTA", f, K if cor == Y else W)
    meia = (box[3] - box[1]) // 2
    cor_r = R if cor == Y else K
    raios(d, box[0] + meia, cy,
          meia + rx - (box[2] - box[0]) // 2 + round(2 * s),
          meia + rx - (box[2] - box[0]) // 2 + round(9 * s),
          (140, 180, 220), cor_r, espessura=max(2, round(2 * s)))
    raios(d, box[2] - meia, cy,
          meia + rx - (box[2] - box[0]) // 2 + round(2 * s),
          meia + rx - (box[2] - box[0]) // 2 + round(9 * s),
          (40, 0, -40), cor_r, espessura=max(2, round(2 * s)))


def fundo_oferta_grande(ctx: Contexto):
    w, h, s, m = _g(ctx)
    img = nova_tela(ctx, W)
    larg_ean = ean13_largura_total()
    x_painel = max(round(w * 0.42), m + larg_ean - EAN_QZ_ESQ * EAN_MODULO + round(26 * s))
    if w - x_painel < w * 0.5:
        x_painel = round(w * 0.42)
        painel_total = False
    else:
        painel_total = True
    hb = round(22 * s)
    y_bar_topo = h - m - hb
    y_painel_fim = h - 1 if painel_total else y_bar_topo - round(8 * s)

    xs = painel_pincel(img, 0, y_painel_fim, x_painel, R, seed=11, amplitude=round(5 * s))
    faixa_borda_degrade(img, xs, 0, round(12 * s), R, ctx.cor(Y, W))
    d = desenho(img)

    y_desc_fim = m + 2 * round(15 * 1.18 * s)
    _selo_oferta_grande(img, d, ctx, m + round(14 * s), y_desc_fim + round(16 * s), s)
    return finaliza(img, ctx)


def fundo_clube_grande(ctx: Contexto):
    w, h, s, m = _g(ctx)
    fundo = ctx.cor(Y, R)
    img = nova_tela(ctx, fundo)

    pad = round(10 * s)
    cx1 = max(round(w * 0.46), m + ean13_largura_total())

    # Aneis decorativos no canto superior direito
    r0 = round(min(w - cx1, h) * 0.62)
    if fundo == Y:
        faixas = [
            (r0, r0 - round(12 * s), xadrez(Y, W)),
            (r0 - round(20 * s), r0 - round(28 * s), bayer(R, Y, 0.5)),
            (r0 - round(36 * s), r0 - round(40 * s), xadrez(Y, W)),
        ]
    else:
        faixas = [
            (r0, r0 - round(12 * s), xadrez(R, W)),
            (r0 - round(20 * s), r0 - round(28 * s), xadrez(K, R)),
            (r0 - round(36 * s), r0 - round(40 * s), xadrez(R, W)),
        ]
    aneis(img, w, 0, faixas, mascara=lambda x, y: x > cx1 + m)
    d = desenho(img)

    # Cartao branco arredondado a esquerda
    d.rounded_rectangle((m, m, cx1, h - m), radius=round(12 * s), fill=W)

    # Rotulo fixo "preço normal"
    xi = m + pad
    y_desc_fim = m + pad + 2 * round(17 * 1.18 * s)
    f_lab = fonte_win("texto_g_reg", round(12 * s))
    texto_topo(d, (xi, y_desc_fim + round(8 * s)), "preço normal", f_lab, K)

    # Selo fixo "PREÇO CLUBE"
    xp0 = cx1 + m
    f_tag = fonte_win("texto_g", round(15 * s))
    tw, th = texto_topo(d, (0, -2000), "PREÇO CLUBE", f_tag, W)
    cor_tag = R if fundo == Y else W
    tpx, tpy = round(8 * s), round(5 * s)
    pilula(d, (xp0, m, xp0 + tw + 2 * tpx, m + th + 2 * tpy), cor_tag, raio=round(6 * s))
    texto_topo(d, (xp0 + tpx, m + tpy), "PREÇO CLUBE", f_tag, W if cor_tag == R else R)

    return finaliza(img, ctx)


def render_fundo(estado: str, ctx: Contexto):
    grande = ctx.wh[1] >= 200
    if estado == "normal":
        return fundo_normal_grande(ctx) if grande else fundo_normal_pequeno(ctx)
    if estado == "oferta":
        return fundo_oferta_grande(ctx) if grande else fundo_oferta_pequeno(ctx)
    if estado == "clube":
        return fundo_clube_grande(ctx) if grande else fundo_clube_pequeno(ctx)
    raise ValueError(estado)


def main():
    out_dir = Path(r"C:\Users\Ricardo\Documents\GondolEye\Estudo Hypoink\modelos template\modelos_hypoink_limpos")
    out_dir.mkdir(parents=True, exist_ok=True)

    gerados = []
    for nome_modelo, tam_key, paleta in MODELOS_HYPOINK:
        ctx = Contexto(paleta=paleta, tamanho=tam_key)
        w, h = ctx.wh
        for estado in ("normal", "oferta", "clube"):
            rgb = render_fundo(estado, ctx)
            fname = f"{nome_modelo}_{w}x{h}_{estado}.png"
            fpath = out_dir / fname
            rgb.save(fpath, "PNG", optimize=True)
            cores = rgb.getcolors(maxcolors=256)
            print(f"[OK] {fname:36s} | {rgb.size[0]}x{rgb.size[1]} | paleta={paleta} ({len(cores)} cores)")
            gerados.append((nome_modelo, estado, fpath))

    # Gera folha de previa unica com os 12 fundos lado a lado (4 linhas x 3 colunas)
    cell_w, cell_h = 340, 220
    pad = 16
    header_h = 34
    sheet = Image.new("RGB", (pad + 3 * (cell_w + pad), header_h + pad + 4 * (cell_h + pad + 20)), (235, 238, 242))
    ds = ImageDraw.Draw(sheet)
    f_hdr = fonte_win("texto", 16)
    f_lbl = fonte_win("texto_reg", 12)
    ds.text((pad, 8), "Prévia dos 12 Fundos Base Limpos — Hypoink (Normal | Oferta | Clube)", fill=(15, 23, 42), font=f_hdr)

    for idx, (nome_modelo, estado, fpath) in enumerate(gerados):
        row = idx // 3
        col = idx % 3
        im = Image.open(fpath)
        scale = min((cell_w - 8) / im.width, (cell_h - 8) / im.height)
        nw, nh = max(1, round(im.width * scale)), max(1, round(im.height * scale))
        resized = im.resize((nw, nh), Image.NEAREST)
        x0 = pad + col * (cell_w + pad)
        y0 = header_h + pad + row * (cell_h + pad + 20)
        ds.rectangle((x0, y0, x0 + cell_w, y0 + cell_h), fill=(255, 255, 255), outline=(180, 188, 198))
        px = x0 + (cell_w - nw) // 2
        py = y0 + (cell_h - nh) // 2
        sheet.paste(resized, (px, py))
        ds.rectangle((px - 1, py - 1, px + nw, py + nh), outline=(100, 116, 139))
        ds.text((x0 + 2, y0 + cell_h + 3), fpath.name, fill=(30, 41, 59), font=f_lbl)

    previa_path = out_dir / "_PREVIA_12_FUNDOS_HYPOINK.png"
    sheet.save(previa_path, "PNG")
    print(f"\n[OK] Previa consolidada salva em: {previa_path}")


if __name__ == "__main__":
    main()
