"""Tema 1 - Supermercado classico (vermelho). Estados 1, 2 e 4 em 2,13"."""
import logging

from PIL import Image

from esl_core import (K, W, R, Y, FONTES, Contexto, Produto, nova_tela, desenho, fonte, brl,
                      quebra_linhas, texto_topo, desenha_preco_destaque, pilula, risca,
                      painel_pincel, faixa_borda, raios, desenha_ean13, ean13_largura_total,
                      bloco, xadrez, bayer, faixa_borda_degrade, aneis, EAN_QZ_ESQ, EAN_MODULO,
                      finaliza)

logger = logging.getLogger(__name__)

# Grade 2,13" (250x122): conteudo em y 0..104, faixa do codigo de barras em y 105..121
Y_FAIXA = 105
BARRAS_Y, BARRAS_H = 107, 13


def _medir_preco(valor, f_int, f_cent, f_rs, pilula_rs):
    tmp = Image.new("P", (1200, 300), 0)
    d = desenho(tmp)
    x0, _, x1, _ = desenha_preco_destaque(d, 1100, 250, valor, f_int, f_cent, f_rs, 1,
                                 cor_rs=1, fundo_rs=1 if pilula_rs else None)
    return x1 - x0


def _fontes_preco(valor, larg_max, tam_int, pilula_rs=True, tam_min=24, tam_rs=None):
    tam = tam_int
    while True:
        f_int = fonte(FONTES["preco"], tam)
        f_cent = fonte(FONTES["preco"], max(12, round(tam * 0.38)))
        if tam_rs is not None:
            f_rs = fonte(FONTES["texto_g"], max(9, min(tam_rs, round(tam * 0.2))))
        else:
            f_rs = fonte(FONTES["texto"], 11 if tam >= 48 else 9)
        if _medir_preco(valor, f_int, f_cent, f_rs, pilula_rs) <= larg_max or tam <= tam_min:
            return f_int, f_cent, f_rs
        tam -= 2


def _unidade(valor, um):
    return f"{"R$ " + brl(valor)} / {um}"


def _barras(d, p: Produto, ctx: Contexto):
    w, _ = ctx.wh
    x_qz = (w - ean13_largura_total()) // 2
    desenha_ean13(d, x_qz, BARRAS_Y, BARRAS_H, p.ean)


def _descricao(d, p, x, y, larg, tam=11, cor=K, entrelinha=12):
    f = fonte(FONTES["texto"], tam)
    linhas = quebra_linhas(d, p.descricao, f, larg, 2)
    for i, ln in enumerate(linhas):
        texto_topo(d, (x, y + i * entrelinha), ln, f, cor)
    return y + len(linhas) * entrelinha


def render_normal(p: Produto, ctx: Contexto):
    if ctx.wh[1] >= 200:
        return _normal_grande(p, ctx)
    img = nova_tela(ctx, W)
    d = desenho(img)
    w, _ = ctx.wh

    y_fim = _descricao(d, p, 5, 4, w - 10)
    d.rectangle((5, y_fim + 1, 30, y_fim + 2), fill=R)

    f_int, f_cent, f_rs = _fontes_preco(p.preco, 150, 76)
    desenha_preco_destaque(d, w - 5, 99, p.preco, f_int, f_cent, f_rs, K, cor_rs=W, fundo_rs=R)

    f_un = fonte(FONTES["texto"], 10)
    f_cod = fonte(FONTES["texto_reg"], 9)
    texto_topo(d, (5, 80), _unidade(p.preco_unidade, p.unidade_medida), f_un, K)
    if p.sku:
        texto_topo(d, (5, 93), p.sku, f_cod, K)

    _barras(d, p, ctx)
    return finaliza(img, ctx)


def render_oferta(p: Produto, ctx: Contexto):
    if ctx.wh[1] >= 200:
        return _oferta_grande(p, ctx)
    if p.preco_de is None:
        raise ValueError("Estado oferta exige preco_de vindo do ERP")
    img = nova_tela(ctx, W)
    w, _ = ctx.wh
    x_painel = 112

    xs = painel_pincel(img, 0, Y_FAIXA - 2, x_painel, R, seed=11, amplitude=4)
    if ctx.paleta == "BWRY":
        faixa_borda(img, xs, 0, 4, bayer(R, Y, 0.5))     # laranja
    else:
        faixa_borda(img, xs, 0, 3, bayer(R, W, 0.5))     # rosa
    d = desenho(img)

    # lado branco
    _descricao(d, p, 5, 4, x_painel - 22, tam=10, entrelinha=11)

    # selo OFERTA
    f_selo = fonte(FONTES["titulo"], 14)
    sx, sy = 12, 44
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

    texto_topo(d, (5, 80), _unidade(p.preco_unidade, p.unidade_medida), fonte(FONTES["texto"], 10), K)
    if p.sku:
        texto_topo(d, (5, 93), p.sku, fonte(FONTES["texto_reg"], 9), K)

    # painel: preco antigo riscado acima, preco novo
    f_ant = fonte(FONTES["texto"], 11)
    txt_ant = f"de {"R$ " + brl(p.preco_de)}"
    aw, ah = texto_topo(d, (0, -100), txt_ant, f_ant, W)
    ax = w - 6 - aw
    texto_topo(d, (ax, 8), txt_ant, f_ant, W)
    risca(d, (ax + 15, 8, ax + aw, 8 + ah), W, espessura=1)

    f_int, f_cent, f_rs = _fontes_preco(p.preco, w - x_painel - 16, 72)
    cor_pil = ctx.cor(Y, W)
    desenha_preco_destaque(d, w - 5, 96, p.preco, f_int, f_cent, f_rs, W,
                  cor_rs=K if cor_pil == Y else R, fundo_rs=cor_pil)

    _barras(d, p, ctx)
    return finaliza(img, ctx)


def render_clube(p: Produto, ctx: Contexto):
    if ctx.wh[1] >= 200:
        return _clube_grande(p, ctx)
    if p.preco_clube is None:
        raise ValueError("Estado clube exige preco_clube vindo do ERP")
    w, h = ctx.wh
    fundo = ctx.cor(Y, R)
    tinta = K if fundo == Y else W
    img = nova_tela(ctx, fundo)
    d = desenho(img)

    # cartao branco em L: bloco esquerdo + faixa do codigo de barras
    cx1 = 120
    d.rounded_rectangle((3, 3, cx1, Y_FAIXA + 4), radius=7, fill=W)
    d.rounded_rectangle((3, Y_FAIXA - 3, w - 4, h - 3), radius=7, fill=W)
    d.rectangle((cx1 - 8, Y_FAIXA - 8, cx1 + 7, Y_FAIXA - 3), fill=W)
    d.ellipse((cx1 + 1, Y_FAIXA - 22, cx1 + 15, Y_FAIXA - 4), fill=fundo)

    # decoracao: meia-lua com dithering no canto superior direito (fora de texto)
    if fundo == Y:
        r_arco = 26
        bloco(img, w - r_arco, 0, r_arco, r_arco, xadrez(Y, W),
              mascara=lambda x, y: (x - w) ** 2 + y ** 2 <= r_arco ** 2
                      and (x - w) ** 2 + y ** 2 >= (r_arco - 7) ** 2)

    # conteudo do cartao
    _descricao(d, p, 9, 8, cx1 - 14, tam=10, entrelinha=11)
    texto_topo(d, (9, 36), "preço normal", fonte(FONTES["texto_reg"], 9), K)
    f_int, f_cent, f_rs = _fontes_preco(p.preco, cx1 - 18, 30, pilula_rs=False, tam_min=20)
    desenha_preco_destaque(d, cx1 - 6, 72, p.preco, f_int, f_cent, f_rs, K)
    texto_topo(d, (9, 78), _unidade(p.preco_unidade, p.unidade_medida), fonte(FONTES["texto"], 9), K)
    if p.sku:
        texto_topo(d, (9, 90), p.sku, fonte(FONTES["texto_reg"], 9), K)

    # painel do clube
    f_tag = fonte(FONTES["texto"], 10)
    tag = "PREÇO CLUBE"
    tw, th = texto_topo(d, (0, -100), tag, f_tag, W)
    x_centro = (cx1 + 4 + w - 4) // 2
    tx0 = x_centro - (tw + 10) // 2
    cor_tag = R if fundo == Y else W
    pilula(d, (tx0, 8, tx0 + tw + 10, 8 + th + 6), cor_tag)
    texto_topo(d, (tx0 + 5, 11), tag, f_tag, W if cor_tag == R else R)

    f_int, f_cent, f_rs = _fontes_preco(p.preco_clube, w - cx1 - 14, 64)
    desenha_preco_destaque(d, w - 6, 84, p.preco_clube, f_int, f_cent, f_rs, tinta,
                  cor_rs=W if fundo == Y else R, fundo_rs=R if fundo == Y else W)
    if p.preco_unidade_clube is not None:
        f_u = fonte(FONTES["texto"], 9)
        txt = _unidade(p.preco_unidade_clube, p.unidade_medida)
        uw, _ = texto_topo(d, (0, -100), txt, f_u, tinta)
        texto_topo(d, (w - 6 - uw, 89), txt, f_u, tinta)

    _barras(d, p, ctx)
    return finaliza(img, ctx)


# ---------- tamanhos grandes (3,7" / 5,8" / 7,5"), grade proporcional a altura ----------

def _g(ctx):
    w, h = ctx.wh
    s = ctx.escala
    return w, h, s, round(10 * s)


def _barras_g(d, p, x_qz, y_base_barras, s):
    hb = round(22 * s)
    desenha_ean13(d, x_qz, y_base_barras - hb, hb, p.ean)
    return y_base_barras - hb


def _descricao_g(d, p, x, y, larg, s, cor=K, tam=20):
    f = fonte(FONTES["texto_g"], round(tam * s))
    ent = round(tam * 1.18 * s)
    for i, ln in enumerate(quebra_linhas(d, p.descricao, f, larg, 2)):
        texto_topo(d, (x, y + i * ent), ln, f, cor)
    return y + 2 * ent


def _texto_dir(d, x_dir, y, txt, f, cor):
    tw, th = texto_topo(d, (0, -2000), txt, f, cor)
    texto_topo(d, (x_dir - tw, y), txt, f, cor)
    return tw, th


def _normal_grande(p: Produto, ctx: Contexto):
    w, h, s, m = _g(ctx)
    img = nova_tela(ctx, W)
    claro = ctx.cor(Y, W)
    # filete lateral em degrade vertical (vermelho -> laranja/rosa)
    fx = round(6 * s)
    bloco(img, 0, 0, fx, h, lambda x, y: bayer(R, claro, 1 - y / (h - 1))(x, y))
    d = desenho(img)
    x0 = fx + m

    y_fim = _descricao_g(d, p, x0, m, w - x0 - m, s)
    d.rectangle((x0, y_fim + round(2 * s), x0 + round(40 * s), y_fim + round(4 * s)), fill=R)

    y_bar = _barras_g(d, p, max(fx, x0 - EAN_QZ_ESQ * EAN_MODULO), h - m, s)
    f_un = fonte(FONTES["texto_g"], round(15 * s))
    f_sku = fonte(FONTES["texto_g_reg"], round(11 * s))
    tw, th = texto_topo(d, (0, -2000), "R$ 0", f_un, K)
    _texto_dir(d, w - m, h - m - th, _unidade(p.preco_unidade, p.unidade_medida), f_un, K)
    if p.sku:
        _, ts = texto_topo(d, (0, -2000), p.sku, f_sku, K)
        _texto_dir(d, w - m, h - m - th - round(5 * s) - ts, p.sku, f_sku, K)

    f_int, f_cent, f_rs = _fontes_preco(p.preco, w - x0 - m, round(140 * s), tam_rs=round(18 * s))
    desenha_preco_destaque(d, w - m, y_bar - round(12 * s), p.preco, f_int, f_cent, f_rs, K,
                           cor_rs=W, fundo_rs=R, escala=s)
    return finaliza(img, ctx)


def _selo_oferta(img, d, ctx, x, y, s):
    f = fonte(FONTES["titulo"], round(19 * s))
    bw, bh = texto_topo(d, (0, -2000), "OFERTA", f, W)
    px, py = round(9 * s), round(6 * s)
    box = (x, y, x + bw + 2 * px, y + bh + 2 * py)
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    cor = ctx.cor(Y, R)
    halo = bayer(R, Y, 0.5) if cor == Y else xadrez(R, W)
    rx, ry = (box[2] - box[0]) // 2 + round(10 * s), (box[3] - box[1]) // 2 + round(10 * s)
    bloco(img, cx - rx, cy - ry, 2 * rx + 1, 2 * ry + 1, halo,
          mascara=lambda xx, yy: ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1)
    pilula(d, box, cor, raio=round(6 * s))
    texto_topo(d, (box[0] + px, box[1] + py), "OFERTA", f, K if cor == Y else W)
    meia = (box[3] - box[1]) // 2
    cor_r = R if cor == Y else K
    raios(d, box[0] + meia, cy, meia + rx - (box[2] - box[0]) // 2 + round(2 * s),
          meia + rx - (box[2] - box[0]) // 2 + round(9 * s), (140, 180, 220), cor_r,
          espessura=max(2, round(2 * s)))
    raios(d, box[2] - meia, cy, meia + rx - (box[2] - box[0]) // 2 + round(2 * s),
          meia + rx - (box[2] - box[0]) // 2 + round(9 * s), (40, 0, -40), cor_r,
          espessura=max(2, round(2 * s)))
    return box[3] + ry - meia


def _oferta_grande(p: Produto, ctx: Contexto):
    if p.preco_de is None:
        raise ValueError("Estado oferta exige preco_de vindo do ERP")
    w, h, s, m = _g(ctx)
    img = nova_tela(ctx, W)
    larg_ean = ean13_largura_total()
    x_painel = max(round(w * 0.42), m + larg_ean - EAN_QZ_ESQ * EAN_MODULO + round(26 * s))
    if w - x_painel < w * 0.5:
        x_painel = round(w * 0.42)
        painel_total = False           # barcode precisa da faixa inteira
    else:
        painel_total = True
    hb = round(22 * s)
    y_bar_topo = h - m - hb
    y_painel_fim = h - 1 if painel_total else y_bar_topo - round(8 * s)

    xs = painel_pincel(img, 0, y_painel_fim, x_painel, R, seed=11, amplitude=round(5 * s))
    faixa_borda_degrade(img, xs, 0, round(12 * s), R, ctx.cor(Y, W))
    d = desenho(img)

    y = _descricao_g(d, p, m, m, x_painel - m - round(20 * s), s, tam=15)
    y_selo = _selo_oferta(img, d, ctx, m + round(14 * s), y + round(16 * s), s)

    f_un = fonte(FONTES["texto_g"], round(15 * s))
    f_sku = fonte(FONTES["texto_g_reg"], round(11 * s))
    _, th = texto_topo(d, (0, -2000), "R$ 0", f_un, K)
    _, ts = texto_topo(d, (0, -2000), "SKU 0", f_sku, K)
    y_un = y_bar_topo - round(8 * s) - ts - round(5 * s) - th
    texto_topo(d, (m, max(y_un, y_selo + round(4 * s))), _unidade(p.preco_unidade, p.unidade_medida), f_un, K)
    if p.sku:
        texto_topo(d, (m, y_bar_topo - round(8 * s) - ts), p.sku, f_sku, K)
    _barras_g(d, p, m - EAN_QZ_ESQ * EAN_MODULO if m >= EAN_QZ_ESQ * EAN_MODULO else 0, h - m, s)

    f_ant = fonte(FONTES["texto_g"], round(17 * s))
    txt_ant = "de R$ " + brl(p.preco_de)
    aw, ah = _texto_dir(d, w - m, m, txt_ant, f_ant, W)
    w_de = texto_topo(d, (0, -2000), "de ", f_ant, W)[0]
    risca(d, (w - m - aw + w_de, m, w - m, m + ah), W, espessura=max(1, round(1.5 * s)))

    larg_preco = w - x_painel - 2 * m - round(6 * s)
    f_int, f_cent, f_rs = _fontes_preco(p.preco, larg_preco, round(130 * s), tam_rs=round(18 * s))
    cor_pil = ctx.cor(Y, W)
    y_base = y_painel_fim - round(14 * s)
    desenha_preco_destaque(d, w - m, y_base, p.preco, f_int, f_cent, f_rs, W,
                           cor_rs=K if cor_pil == Y else R, fundo_rs=cor_pil, escala=s)
    return finaliza(img, ctx)


def _clube_grande(p: Produto, ctx: Contexto):
    if p.preco_clube is None:
        raise ValueError("Estado clube exige preco_clube vindo do ERP")
    w, h, s, m = _g(ctx)
    fundo = ctx.cor(Y, R)
    tinta = K if fundo == Y else W
    img = nova_tela(ctx, fundo)

    pad = round(10 * s)
    cx1 = max(round(w * 0.46), m + ean13_largura_total())
    # aneis decorativos no canto superior direito
    r0 = round(min(w - cx1, h) * 0.62)
    if fundo == Y:
        faixas = [(r0, r0 - round(12 * s), xadrez(Y, W)),
                  (r0 - round(20 * s), r0 - round(28 * s), bayer(R, Y, 0.5)),
                  (r0 - round(36 * s), r0 - round(40 * s), xadrez(Y, W))]
    else:
        faixas = [(r0, r0 - round(12 * s), xadrez(R, W)),
                  (r0 - round(20 * s), r0 - round(28 * s), xadrez(K, R)),
                  (r0 - round(36 * s), r0 - round(40 * s), xadrez(R, W))]
    aneis(img, w, 0, faixas, mascara=lambda x, y: x > cx1 + m)
    d = desenho(img)

    d.rounded_rectangle((m, m, cx1, h - m), radius=round(12 * s), fill=W)
    xi = m + pad
    y = _descricao_g(d, p, xi, m + pad, cx1 - xi - pad, s, tam=17)
    f_lab = fonte(FONTES["texto_g_reg"], round(12 * s))
    _, lh = texto_topo(d, (xi, y + round(8 * s)), "preço normal", f_lab, K)
    y_lab = y + round(8 * s) + lh
    f_int, f_cent, f_rs = _fontes_preco(p.preco, cx1 - xi - pad, round(56 * s), pilula_rs=False,
                                        tam_min=20, tam_rs=round(14 * s))
    bi = d.textbbox((0, 0), "0", font=f_int, anchor="la")
    y_base_n = y_lab + round(6 * s) + (bi[3] - bi[1])
    desenha_preco_destaque(d, cx1 - pad, y_base_n, p.preco, f_int, f_cent, f_rs, K, escala=s)
    f_un = fonte(FONTES["texto_g"], round(14 * s))
    _, uh = texto_topo(d, (xi, y_base_n + round(8 * s)), _unidade(p.preco_unidade, p.unidade_medida),
                       f_un, K)
    hb = round(22 * s)
    y_bar_topo = h - m - pad - hb
    if p.sku:
        f_sku = fonte(FONTES["texto_g_reg"], round(11 * s))
        _, ts = texto_topo(d, (0, -2000), p.sku, f_sku, K)
        texto_topo(d, (xi, y_bar_topo - round(6 * s) - ts), p.sku, f_sku, K)
    _barras_g(d, p, max(m, xi - EAN_QZ_ESQ * EAN_MODULO), h - m - pad, s)

    # painel clube
    xp0 = cx1 + m
    f_tag = fonte(FONTES["texto_g"], round(15 * s))
    tw, th = texto_topo(d, (0, -2000), "PREÇO CLUBE", f_tag, W)
    cor_tag = R if fundo == Y else W
    tpx, tpy = round(8 * s), round(5 * s)
    pilula(d, (xp0, m, xp0 + tw + 2 * tpx, m + th + 2 * tpy), cor_tag, raio=round(6 * s))
    texto_topo(d, (xp0 + tpx, m + tpy), "PREÇO CLUBE", f_tag, W if cor_tag == R else R)

    f_uc = fonte(FONTES["texto_g"], round(15 * s))
    _, uch = texto_topo(d, (0, -2000), "R$ 0", f_uc, tinta)
    y_uc = h - m - uch
    if p.preco_unidade_clube is not None:
        _texto_dir(d, w - m, y_uc, _unidade(p.preco_unidade_clube, p.unidade_medida), f_uc, tinta)
    f_int, f_cent, f_rs = _fontes_preco(p.preco_clube, w - xp0 - m, round(120 * s),
                                        tam_rs=round(18 * s))
    desenha_preco_destaque(d, w - m, y_uc - round(12 * s), p.preco_clube, f_int, f_cent, f_rs, tinta,
                           cor_rs=W if fundo == Y else R, fundo_rs=R if fundo == Y else W, escala=s)
    return finaliza(img, ctx)


RENDERS = {
    "normal": render_normal,
    "oferta": render_oferta,
    "clube": render_clube,
}
