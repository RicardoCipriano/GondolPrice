"""Nucleo de renderizacao ESL: paleta, dithering, primitivas em pixel, EAN-13 e validacao."""
import logging
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from etiqueta_bwr import (Produto, fonte, brl, ean13_completo, ean13_bits, quebra_linhas,
                          desenha_codigo_barras)

logger = logging.getLogger(__name__)

# Indices fixos de paleta (imagem em modo "P")
K, W, R, Y = 0, 1, 2, 3
RGB = {K: (0, 0, 0), W: (255, 255, 255), R: (255, 0, 0), Y: (255, 255, 0)}

PALETAS = {"BWRY": (K, W, R, Y), "BWR": (K, W, R), "BW": (K, W)}

TAMANHOS = {
    "2.13": (250, 122),
    "2.9": (296, 128),
    "3.7": (416, 240),
    "4.2": (400, 300),
    "5.8": (648, 480),
    "7.5": (800, 480),
}

# modelo fisico -> (tamanho, paleta)
MODELOS = {
    "zkong_21v_n": ("2.13", "BWR"),
    "hipoink_21_bw_freezer": ("2.13", "BW"),
    "hipoink_21_bwry": ("2.13", "BWRY"),
    "hipoink_37_bwry": ("3.7", "BWRY"),
    "hipoink_58_bwr": ("5.8", "BWR"),
    "hipoink_75_bwr": ("7.5", "BWR"),
}

FONTES = {
    "preco": Path("/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"),
    "titulo": Path("/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"),
    "texto": Path("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"),
    "texto_reg": Path("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf"),
    "texto_g": Path("/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"),
    "texto_g_reg": Path("/usr/share/fonts/opentype/inter/Inter-Medium.otf"),
}

BAYER4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


@dataclass
class Contexto:
    paleta: str = "BWRY"
    tamanho: str = "2.13"

    @property
    def wh(self):
        return TAMANHOS[self.tamanho]

    def cor(self, idx, fallback):
        """BW desenha como BWR e o vermelho vira preto em finaliza()."""
        pal = PALETAS["BWR"] if self.paleta == "BW" else PALETAS[self.paleta]
        return idx if idx in pal else fallback

    @property
    def escala(self):
        """Fator vertical em relacao a grade de 240 px (3,7")."""
        return self.wh[1] / 240


def nova_tela(ctx: Contexto, fundo=W):
    img = Image.new("P", ctx.wh, fundo)
    pal = []
    for i in range(4):
        pal.extend(RGB[i])
    img.putpalette(pal + [0] * (768 - len(pal)))
    return img


def desenho(img):
    d = ImageDraw.Draw(img)
    d.fontmode = "1"
    return d


# ---------- formatacao (apresentacao apenas) ----------

def formata_preco(valor):
    """Retorna (inteiro, centavos) em formato brasileiro, ex.: ('1.299', '90')."""
    inteiro, cent = brl(valor).split(",")
    return inteiro, cent


# ---------- texto ----------

def largura(d, texto, f):
    x0, _, x1, _ = d.textbbox((0, 0), texto, font=f)
    return x1 - x0




def texto_topo(d, xy, texto, f, cor, ancora="la"):
    """Desenha texto alinhando pelo topo real da tinta (ignora ascent vazio)."""
    x, y = xy
    bx0, by0, bx1, by1 = d.textbbox((0, 0), texto, font=f, anchor=ancora)
    d.text((x - bx0 if ancora[0] == "l" else x, y - by0), texto, font=f, fill=cor, anchor=ancora)
    return bx1 - bx0, by1 - by0


def caixa_tinta(d, texto, f):
    return d.textbbox((0, 0), texto, font=f, anchor="la")


def desenha_preco_destaque(d, x_dir, y_base, valor, f_int, f_cent, f_rs, cor, cor_rs=None, fundo_rs=None,
                  gap=2, escala=1):
    """Preco alinhado a direita em x_dir, base dos numeros em y_base.
    Centavos sobrescritos alinhados ao topo do inteiro. Retorna bbox."""
    inteiro, cent = formata_preco(valor)
    cent = "," + cent
    bi = caixa_tinta(d, inteiro, f_int)
    bc = caixa_tinta(d, cent, f_cent)
    w_int = bi[2] - bi[0]
    h_int = bi[3] - bi[1]
    w_cent = bc[2] - bc[0]
    topo = y_base - h_int
    gap = round(gap * escala)
    x_cent = x_dir - w_cent
    x_int = x_cent - gap - w_int
    d.text((x_int - bi[0], y_base - bi[3]), inteiro, font=f_int, fill=cor)
    d.text((x_cent - bc[0], topo - bc[1]), cent, font=f_cent, fill=cor)
    # R$
    br = caixa_tinta(d, "R$", f_rs)
    w_rs, h_rs = br[2] - br[0], br[3] - br[1]
    if fundo_rs is not None:
        px, py = round(3 * escala), round(2 * escala)
        x1 = x_int - round(3 * escala)
        x0 = x1 - w_rs - 2 * px
        y0 = topo
        pilula(d, (x0, y0, x1, y0 + h_rs + 2 * py), fundo_rs, raio=round(4 * escala))
        d.text((x0 + px - br[0], y0 + py - br[1]), "R$", font=f_rs, fill=cor_rs)
        x_min = x0
    else:
        x0 = x_int - round(3 * escala) - w_rs
        d.text((x0 - br[0], topo - br[1]), "R$", font=f_rs, fill=cor_rs if cor_rs is not None else cor)
        x_min = x0
    return (x_min, topo, x_dir, y_base)


def pilula(d, box, cor, raio=4):
    x0, y0, x1, y1 = box
    raio = min(raio, (y1 - y0) // 2)
    d.rounded_rectangle(box, radius=raio, fill=cor)


def risca(d, box, cor, espessura=1):
    x0, y0, x1, y1 = box
    ym = (y0 + y1) // 2
    d.rectangle((x0 - 1, ym, x1 + 1, ym + espessura - 1), fill=cor)


# ---------- dithering (somente areas decorativas) ----------

def xadrez(a, b):
    return lambda x, y: a if (x + y) % 2 == 0 else b


def bayer(a, b, frac):
    return lambda x, y: a if BAYER4[y % 4][x % 4] < frac * 16 else b


def bloco(img, x0, y0, w, h, fn, mascara=None):
    """Preenche area com fn(x, y). mascara(x, y) opcional limita a forma."""
    px = img.load()
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            if mascara is None or mascara(x, y):
                px[x, y] = fn(x, y)


# ---------- formas em pixel ----------

def borda_pincel(altura, x_base, amplitude=4, seed=7, suavizacao=3):
    """Gera, por linha, o x da borda de pincel (deterministico)."""
    rnd = random.Random(seed)
    bruto = [rnd.uniform(-amplitude, amplitude) for _ in range(altura + 2 * suavizacao)]
    xs = []
    for y in range(altura):
        janela = bruto[y:y + 2 * suavizacao + 1]
        xs.append(x_base + round(sum(janela) / len(janela) * 1.8))
    # cerdas: alguns riscos horizontais curtos para fora da borda
    cerdas = {}
    for _ in range(max(2, altura // 14)):
        y = rnd.randrange(2, altura - 2)
        cerdas[y] = rnd.randint(3, 7)
    return xs, cerdas


def painel_pincel(img, y0, y1, x_base, cor, x_fim=None, seed=7, amplitude=4):
    """Painel solido da borda de pincel ate a direita. Retorna lista de x da borda."""
    w = img.width
    x_fim = w - 1 if x_fim is None else x_fim
    d = ImageDraw.Draw(img)
    xs, cerdas = borda_pincel(y1 - y0 + 1, x_base, amplitude, seed)
    xs = [xb - cerdas.get(i, 0) for i, xb in enumerate(xs)]
    for i, y in enumerate(range(y0, y1 + 1)):
        d.line((xs[i], y, x_fim, y), fill=cor)
    return xs


def faixa_borda(img, xs, y0, largura_faixa, fn):
    """Faixa decorativa com dithering acompanhando a borda (lado de fora do painel)."""
    px = img.load()
    for i, xb in enumerate(xs):
        y = y0 + i
        for x in range(max(0, xb - largura_faixa), xb):
            px[x, y] = fn(x, y)


def faixa_borda_degrade(img, xs, y0, largura_faixa, cor_a, cor_b, frac_max=0.85):
    """Faixa com Bayer que esmaece de cor_a (junto a borda) para cor_b (longe dela)."""
    px = img.load()
    for i, xb in enumerate(xs):
        y = y0 + i
        for k in range(1, largura_faixa + 1):
            x = xb - k
            if x < 0:
                break
            frac = frac_max * (1 - (k - 1) / largura_faixa)
            px[x, y] = cor_a if BAYER4[y % 4][x % 4] < frac * 16 else cor_b


def aneis(img, cx, cy, raios_fn, mascara=None):
    """Aneis concentricos decorativos. raios_fn: lista (r_ext, r_int, fn)."""
    px = img.load()
    r_max = max(r for r, _, _ in raios_fn)
    for y in range(max(0, cy - r_max), min(img.height, cy + r_max + 1)):
        for x in range(max(0, cx - r_max), min(img.width, cx + r_max + 1)):
            if mascara is not None and not mascara(x, y):
                continue
            d2 = (x - cx) ** 2 + (y - cy) ** 2
            for r_ext, r_int, fn in raios_fn:
                if r_int ** 2 <= d2 <= r_ext ** 2:
                    px[x, y] = fn(x, y)
                    break


def raios(d, cx, cy, r_in, r_out, angulos, cor, espessura=2):
    import math
    for a in angulos:
        t = math.radians(a)
        x0, y0 = cx + r_in * math.cos(t), cy - r_in * math.sin(t)
        x1, y1 = cx + r_out * math.cos(t), cy - r_out * math.sin(t)
        d.line((round(x0), round(y0), round(x1), round(y1)), fill=cor, width=espessura)


# ---------- EAN-13 ----------

EAN_MODULO = 2
EAN_QZ_ESQ = 11
EAN_QZ_DIR = 7


def ean13_largura_total(modulo=EAN_MODULO):
    return (95 + EAN_QZ_ESQ + EAN_QZ_DIR) * modulo


def desenha_ean13(d, x_qz, y0, altura, ean, modulo=EAN_MODULO):
    """x_qz = inicio da zona de silencio esquerda. Retorna x final da zona de silencio direita."""
    x = x_qz + EAN_QZ_ESQ * modulo
    return x + desenha_codigo_barras(d, ean, x, y0, altura, modulo) + EAN_QZ_DIR * modulo


# ---------- validacao e saida ----------

def verifica_paleta(img_rgb, paleta):
    permitidas = {RGB[i] for i in PALETAS[paleta]}
    cores = img_rgb.getcolors(maxcolors=1 << 16) or []
    fora = [c for _, c in cores if c not in permitidas]
    if fora:
        raise ValueError(f"Cores fora da paleta {paleta}: {fora[:5]}")


def finaliza(img_p, ctx: Contexto):
    if img_p.size != ctx.wh:
        raise ValueError(f"Tamanho {img_p.size} != {ctx.wh}")
    if ctx.paleta == "BW":
        img_p = img_p.point(lambda v: K if v == R else v)
        img_p.putpalette(nova_tela(ctx).getpalette())
    if ctx.paleta in ("BWR", "BW"):
        px = img_p.load()
        for y in range(img_p.height):
            for x in range(img_p.width):
                if px[x, y] == Y:
                    raise ValueError("Amarelo em template BWR")
    rgb = img_p.convert("RGB")
    verifica_paleta(rgb, ctx.paleta)
    return rgb


def salva(rgb, caminho, escala=4):
    rgb.save(caminho, "PNG")
    prev = rgb.resize((rgb.width * escala, rgb.height * escala), Image.NEAREST)
    prev_path = caminho.replace(".png", f"_x{escala}.png")
    prev.save(prev_path, "PNG")
    logger.info("salvo %s e %s", caminho, prev_path)
    return prev_path
