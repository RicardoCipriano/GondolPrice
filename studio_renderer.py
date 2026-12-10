"""Motor de renderizacao JSON -> PNG E-Paper (pixel-perfect) para o GondolPrice."""
import base64
import datetime as dt
import io
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageOps

import esl_core
from esl_core import (
    K, W, R, Y, RGB, PALETAS, BAYER4, Contexto,
    nova_tela, desenho, bayer, xadrez, bloco,
    painel_pincel, faixa_borda, faixa_borda_degrade, aneis, raios, pilula, risca,
    desenha_preco_destaque, desenha_ean13, ean13_largura_total, EAN_MODULO, EAN_QZ_ESQ,
    finaliza, verifica_paleta,
)
from etiqueta_bwr import brl, ean13_completo, quebra_linhas
from studio_models import (
    MODELS_BY_CODE, FONTS_BY_ID, DEFAULT_FONT_ID,
    GONDOLTONE_BY_ID,
)

# Extensao 6 Cores (Spectra 6: Azul e Verde fisicos) — so usada quando modelo 6C e selecionado
B, G = 4, 5
esl_core.RGB[B] = (0, 85, 255)
esl_core.RGB[G] = (0, 170, 68)
esl_core.PALETAS["6C"] = (K, W, R, Y, B, G)

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "studio_assets"
UPLOADS_DIR = ASSETS_DIR / "uploads"

HEX_TO_IDX = {
    "#000000": K, "000000": K, "K": K, "BLACK": K, "PRETO": K,
    "#FFFFFF": W, "FFFFFF": W, "W": W, "WHITE": W, "BRANCO": W,
    "#FF0000": R, "FF0000": R, "DC2626": R, "#DC2626": R, "R": R, "RED": R, "VERMELHO": R,
    "#FFFF00": Y, "FFFF00": Y, "FACC15": Y, "#FACC15": Y, "Y": Y, "YELLOW": Y, "AMARELO": Y,
    "#0055FF": B, "0055FF": B, "B": B, "BLUE": B, "AZUL": B,
    "#00AA44": G, "00AA44": G, "G": G, "GREEN": G, "VERDE": G,
}
IDX_TO_HEX = {K: "#000000", W: "#FFFFFF", R: "#FF0000", Y: "#FFFF00", B: "#0055FF", G: "#00AA44"}


def _apply_studio_palette(img_p: Image.Image) -> Image.Image:
    pal: List[int] = []
    for i in range(6):
        pal.extend(esl_core.RGB[i])
    img_p.putpalette(pal + [0] * (768 - len(pal)))
    return img_p


def nova_tela(ctx: Contexto, fundo: int = W) -> Image.Image:
    img = Image.new("P", ctx.wh, fundo)
    return _apply_studio_palette(img)


def is_tone(val: Any) -> bool:
    return isinstance(val, str) and val.strip().lower() in GONDOLTONE_BY_ID and val.strip().lower().startswith("tone:")


def _make_tone_tile(w: int, h: int, tone_id: str, ctx: Contexto) -> Image.Image:
    """Gera imagem em modo 'P' preenchida com a matriz 4x4 do GondolTone respeitando a paleta ativa."""
    tone = GONDOLTONE_BY_ID[tone_id.strip().lower()]
    mat = tone["matrix4x4"]
    pal = ctx.paleta
    m_idx = [[resolve_color_idx(p, pal, K) for p in row] for row in mat]

    out = nova_tela(ctx, W).resize((max(1, w), max(1, h)))
    px = out.load()
    for y in range(out.height):
        row = m_idx[y & 3]
        for x in range(out.width):
            px[x, y] = row[x & 3]
    return out


def resolve_color_idx(val: Any, paleta: str, default: int = K) -> int:
    """Converte hex/nome/tone em indice de paleta valido para o hardware."""
    if val is None or val == "":
        idx = default
    elif isinstance(val, int) and val in RGB:
        idx = val
    else:
        s_raw = str(val).strip()
        if s_raw.lower() in GONDOLTONE_BY_ID and s_raw.lower().startswith("tone:"):
            s_raw = GONDOLTONE_BY_ID[s_raw.lower()]["previewHex"]
        s = s_raw.upper()
        if s in HEX_TO_IDX:
            idx = HEX_TO_IDX[s]
        elif s.startswith("#") and len(s) == 7:
            # Mapeia cor RGB arbitraria para a cor mais proxima da paleta
            try:
                rv, gv, bv = int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16)
                allowed = PALETAS[paleta]
                idx = min(allowed, key=lambda c: (RGB[c][0]-rv)**2 + (RGB[c][1]-gv)**2 + (RGB[c][2]-bv)**2)
            except ValueError:
                idx = default
        else:
            idx = default

    allowed = PALETAS[paleta]
    if idx in allowed:
        return idx
    if idx in (B, G):
        return K if K in allowed else allowed[0]
    if idx == Y:
        return R if R in allowed else W
    if idx == R:
        return K if K in allowed else W
    return allowed[0]


def get_font(font_id: Optional[str], size: int) -> ImageFont.FreeTypeFont:
    path = FONTS_BY_ID.get(font_id or DEFAULT_FONT_ID) or FONTS_BY_ID[DEFAULT_FONT_ID]
    return ImageFont.truetype(str(path), max(6, int(round(size))))


def resolve_bind(bind_code: Optional[str], product: Optional[Dict[str, Any]], fallback: str = "") -> str:
    """Resolve campo dinamico (#pn, #pp, etc.) usando o produto ativo."""
    if not bind_code:
        return fallback
    if not product:
        return fallback or bind_code

    code = bind_code.strip().lower()
    if code == "#pn":
        return str(product.get("descricao") or product.get("nome") or fallback)
    if code == "#pp":
        v = product.get("preco")
        return f"{float(v):.2f}" if v is not None else fallback
    if code == "#pop":
        v = product.get("preco_de")
        if v is None:
            return ""
        return f"de R$ {brl(float(v))}"
    if code == "#pop_num":
        v = product.get("preco_de")
        return f"{float(v):.2f}" if v is not None else ""
    if code == "#vp":
        v = product.get("preco_clube")
        return f"{float(v):.2f}" if v is not None else fallback
    if code == "#pu":
        vu = product.get("preco_unidade")
        um = product.get("unidade_medida", "un")
        return f"R$ {brl(float(vu))} / {um}" if vu is not None else fallback
    if code == "#vpu":
        vu = product.get("preco_unidade_clube")
        um = product.get("unidade_medida", "un")
        return f"R$ {brl(float(vu))} / {um}" if vu is not None else fallback
    if code == "#um":
        return str(product.get("unidade_medida") or fallback)
    if code == "#pc":
        return str(product.get("ean") or fallback)
    if code == "#sku":
        return str(product.get("sku") or fallback)
    if code == "#pqr":
        return str(product.get("qr_url") or fallback)
    if code == "#ps":
        return str(product.get("subtitulo") or fallback)
    if code == "#po":
        return str(product.get("origem") or fallback)
    if code == "#val":
        return str(product.get("validade") or fallback)
    if code == "#mb":
        return str(product.get("multibuy") or fallback)
    return fallback


def eval_code_expr(expr: str, product: Optional[Dict[str, Any]]) -> str:
    """Avalia expressao dinamica simples para o bloco Code (</>)."""
    if not expr:
        return ""
    p = product or {}
    pp = float(p.get("preco") or 0)
    pop = float(p.get("preco_de") or 0)
    vp = float(p.get("preco_clube") or 0)
    env = {
        "pp": pp, "pop": pop, "vp": vp,
        "pn": str(p.get("descricao") or ""),
        "sku": str(p.get("sku") or ""),
        "ean": str(p.get("ean") or ""),
        "um": str(p.get("unidade_medida") or "un"),
        "brl": brl, "round": round, "int": int, "float": float, "str": str,
        "abs": abs, "min": min, "max": max,
    }
    try:
        res = eval(expr, {"__builtins__": {}}, env)
        return "" if res is None else str(res)
    except Exception as exc:
        return f"[expr: {exc}]"


def eval_temp_rule(rule_code: str, product: Optional[Dict[str, Any]]) -> str:
    """Avalia Temp Rule (JS-like ou Python) retornando o nome do estado/regra."""
    if not rule_code or not rule_code.strip():
        return "NORMAL"
    p = product or {}
    # Suporta sintaxe simples estilo FutureShelf/JS ou expressao Python
    txt = rule_code.strip()
    if "preco_clube" in txt and p.get("preco_clube") is not None:
        return "CLUBE"
    if "preco_de" in txt and p.get("preco_de") is not None:
        return "OFERTA"
    # Tenta extrair return '...'
    if "return" in txt:
        import re
        m = re.findall(r"return\s+['\"]([^'\"]+)['\"]", txt)
        if m:
            return m[-1]
    return "NORMAL"


def _make_context(model_code: str, custom_w: Optional[int] = None, custom_h: Optional[int] = None,
                  custom_paleta: Optional[str] = None) -> Tuple[Contexto, Dict[str, Any]]:
    info = MODELS_BY_CODE.get(model_code) or MODELS_BY_CODE["ESL-42BWRY"]
    w = int(custom_w or info["width"])
    h = int(custom_h or info["height"])
    pal = custom_paleta or info["paleta"]
    key = f"studio_{w}x{h}"
    esl_core.TAMANHOS[key] = (w, h)
    ctx = Contexto(paleta=pal, tamanho=key)
    return ctx, {**info, "width": w, "height": h, "paleta": pal}


def _build_palette_image(paleta: str) -> Image.Image:
    """Cria imagem 1x1 em modo 'P' com a paleta exata para quantize() do Pillow."""
    p_img = Image.new("P", (1, 1))
    allowed = PALETAS[paleta]
    flat: List[int] = []
    for idx in allowed:
        flat.extend(RGB[idx])
    # Completa ate 256 entradas repetindo a ultima para evitar uso de cores pretas fantasmas no quantize
    last = RGB[allowed[-1]]
    while len(flat) < 768:
        flat.extend(last)
    p_img.putpalette(flat)
    return p_img


def quantize_to_palette(rgba: Image.Image, paleta: str, method: str = "floyd_steinberg",
                        alpha_threshold: int = 100) -> Tuple[Image.Image, Optional[Image.Image]]:
    """Converte RGBA para imagem em modo 'P' (indices K,W,R,Y) e retorna (img_p, mask_L_ou_None)."""
    if rgba.mode != "RGBA":
        rgba = rgba.convert("RGBA")
    alpha = rgba.getchannel("A")
    # Fundo branco para pixels transparentes antes da quantizacao
    bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    comp = Image.alpha_composite(bg, rgba).convert("RGB")
    allowed = PALETAS[paleta]

    if method == "bayer":
        w, h = comp.size
        out = Image.new("P", (w, h), W)
        _apply_studio_palette(out)
        src_px = comp.load()
        dst_px = out.load()
        pal_rgbs = [(idx, RGB[idx]) for idx in allowed]
        for y in range(h):
            row_b = BAYER4[y & 3]
            for x in range(w):
                r, g, b = src_px[x, y]
                # Perturbacao Bayer ordenada [-48..+48]
                delta = (row_b[x & 3] / 15.0 - 0.5) * 96.0
                rr = max(0, min(255, r + delta))
                gg = max(0, min(255, g + delta))
                bb = max(0, min(255, b + delta))
                best_idx = pal_rgbs[0][0]
                best_d = 1e12
                for idx, (pr, pg, pb) in pal_rgbs:
                    d = (rr - pr) ** 2 + (gg - pg) ** 2 + (bb - pb) ** 2
                    if d < best_d:
                        best_d = d
                        best_idx = idx
                dst_px[x, y] = best_idx
    else:
        pal_img = _build_palette_image(paleta)
        dither = Image.Dither.FLOYDSTEINBERG if method == "floyd_steinberg" else Image.Dither.NONE
        q = comp.quantize(colors=len(allowed), palette=pal_img, dither=dither)
        # Remapeia indices 0..len(allowed)-1 para indices globais K,W,R,Y,B,G
        lut = [allowed[i] if i < len(allowed) else W for i in range(256)]
        out = q.point(lut)
        _apply_studio_palette(out)

    # Mascara de transparencia se houver alpha real
    extrema = alpha.getextrema()
    mask = alpha.point(lambda a: 255 if a >= alpha_threshold else 0) if extrema[0] < 250 else None
    return out, mask


def _load_image_source(src: str) -> Optional[Image.Image]:
    if not src:
        return None
    if src.startswith("data:image"):
        try:
            _, b64 = src.split(",", 1)
            return Image.open(io.BytesIO(base64.b64decode(b64)))
        except Exception:
            return None
    # Caminho relativo em studio_assets ou modelos_hypoink_limpos
    candidates = [
        Path(src),
        ASSETS_DIR / src,
        UPLOADS_DIR / src,
        BASE_DIR / "modelos_hypoink_limpos" / src,
        BASE_DIR / src.lstrip("/"),
    ]
    if src.startswith("/assets/uploads/"):
        candidates.insert(0, UPLOADS_DIR / src[len("/assets/uploads/"):])
    if src.startswith("/assets/"):
        candidates.insert(0, ASSETS_DIR / src[len("/assets/"):])
    if src.startswith("/hypoink-bg/"):
        candidates.insert(0, BASE_DIR / "modelos_hypoink_limpos" / src[len("/hypoink-bg/"):])
    for c in candidates:
        if c.exists() and c.is_file():
            try:
                return Image.open(c)
            except Exception:
                return None
    return None


def _draw_procedural_bg(img: Image.Image, ctx: Contexto, style: str) -> None:
    """Desenha fundo procedural no estilo Tema Classico adaptado para qualquer resolucao."""
    w, h = ctx.wh
    s = max(0.5, h / 240.0)
    m = max(4, round(8 * s))
    pal = ctx.paleta

    if style == "normal":
        fx = max(3, round(6 * s))
        claro = Y if Y in PALETAS[pal] else W
        top_c = R if R in PALETAS[pal] else K
        bloco(img, 0, 0, fx, h, lambda x, y: bayer(top_c, claro, 1 - y / max(1, h - 1))(x, y))
        if h >= 180:
            d = desenho(img)
            d.rectangle((fx + m, m + round(44 * s), fx + m + round(36 * s), m + round(46 * s)), fill=top_c)

    elif style == "oferta":
        x_painel = round(w * 0.44)
        cor_p = R if R in PALETAS[pal] else K
        cor_b = Y if Y in PALETAS[pal] else W
        xs = painel_pincel(img, 0, h - 1, x_painel, cor_p, seed=11, amplitude=max(3, round(4 * s)))
        faixa_borda_degrade(img, xs, 0, max(3, round(8 * s)), cor_p, cor_b)

    elif style == "clube":
        fundo = Y if Y in PALETAS[pal] else (R if R in PALETAS[pal] else K)
        img.paste(fundo, (0, 0, w, h))
        cx1 = round(w * 0.46)
        r0 = round(min(w - cx1, h) * 0.62)
        if fundo == Y:
            faixas = [
                (r0, max(1, r0 - round(10 * s)), xadrez(Y, W)),
                (max(1, r0 - round(18 * s)), max(1, r0 - round(26 * s)), bayer(R if R in PALETAS[pal] else K, Y, 0.5)),
            ]
        else:
            faixas = [
                (r0, max(1, r0 - round(10 * s)), xadrez(fundo, W)),
                (max(1, r0 - round(18 * s)), max(1, r0 - round(26 * s)), xadrez(K, fundo)),
            ]
        aneis(img, w, 0, faixas, mascara=lambda x, y: x > cx1 + m)
        d = desenho(img)
        d.rounded_rectangle((m, m, cx1, h - m), radius=max(4, round(10 * s)), fill=W)

    elif style == "header_red":
        cor_h = R if R in PALETAS[pal] else K
        d = desenho(img)
        hh = max(18, round(h * 0.22))
        d.rectangle((0, 0, w - 1, hh), fill=cor_h)

    elif style == "split_yellow":
        cor_y = Y if Y in PALETAS[pal] else (R if R in PALETAS[pal] else K)
        d = desenho(img)
        d.rectangle((round(w * 0.55), 0, w - 1, h - 1), fill=cor_y)


def _fill_pattern_rect(img: Image.Image, box: Tuple[int, int, int, int], fill_idx: int,
                       pattern: str, fill2_idx: int) -> None:
    x0, y0, x1, y1 = box
    w = max(1, x1 - x0)
    h = max(1, y1 - y0)
    if pattern == "xadrez":
        fn = xadrez(fill_idx, fill2_idx)
    elif pattern == "bayer_25":
        fn = bayer(fill_idx, fill2_idx, 0.25)
    elif pattern == "bayer_50":
        fn = bayer(fill_idx, fill2_idx, 0.5)
    elif pattern == "bayer_75":
        fn = bayer(fill_idx, fill2_idx, 0.75)
    elif pattern == "grad_h":
        fn = lambda x, y: bayer(fill2_idx, fill_idx, (x - x0) / max(1, w - 1))(x, y)
    elif pattern == "grad_v":
        fn = lambda x, y: bayer(fill2_idx, fill_idx, (y - y0) / max(1, h - 1))(x, y)
    else:
        return
    bloco(img, max(0, x0), max(0, y0), min(img.width - max(0, x0), w), min(img.height - max(0, y0), h), fn)


def _paste_block(canvas: Image.Image, blk_img: Image.Image, x: int, y: int, rotation: int,
                 bg_transparent: bool, transparent_key: int = W) -> None:
    """Rotaciona bloco em qualquer angulo (0-359°) e compoe no canvas sem antialiasing."""
    rot = int(round(float(rotation or 0))) % 360
    ow, oh = blk_img.size

    if rot == 0:
        if bg_transparent:
            mask = blk_img.point(lambda v: 0 if v == transparent_key else 255, mode="1")
            canvas.paste(blk_img, (x, y), mask)
        else:
            canvas.paste(blk_img, (x, y))
        return

    if rot in (90, 180, 270):
        if rot == 90:
            blk_img = blk_img.transpose(Image.Transpose.ROTATE_270)
        elif rot == 180:
            blk_img = blk_img.transpose(Image.Transpose.ROTATE_180)
        elif rot == 270:
            blk_img = blk_img.transpose(Image.Transpose.ROTATE_90)
        if bg_transparent:
            mask = blk_img.point(lambda v: 0 if v == transparent_key else 255, mode="1")
            canvas.paste(blk_img, (x, y), mask)
        else:
            canvas.paste(blk_img, (x, y))
        return

    # Rotacao livre (qualquer angulo): gira bloco e mascara centrados no centro original
    mask = blk_img.point(lambda v: 0 if v == transparent_key else 255, mode="1") if bg_transparent else Image.new("1", (ow, oh), 1)
    rot_img = blk_img.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
    rot_mask = mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
    nx = round(x + (ow - rot_img.width) / 2)
    ny = round(y + (oh - rot_img.height) / 2)
    canvas.paste(rot_img, (nx, ny), rot_mask)


def _draw_crisp_text(target_p: Image.Image, xy: Tuple[int, int], text: str,
                     font: ImageFont.FreeTypeFont, fg_idx: int, threshold: int = 108) -> None:
    """Renderiza texto otimizado para E-Paper 1-bit:
    - Fontes pequenas (<=11px): usa hinting monocromatico nativo FreeType (fontmode='1'),
      mantendo hastes inteiras sem sumir nem embolar.
    - Fontes medias/grandes (>=12px): usa antialiasing + threshold calibrado para curvas suaves."""
    if not text:
        return
    fsz = getattr(font, "size", 14)
    buf = Image.new("L", target_p.size, 0)
    dl = ImageDraw.Draw(buf)
    if fsz <= 11:
        dl.fontmode = "1"
        dl.text(xy, text, font=font, fill=255)
        mask = buf.point(lambda v: 255 if v > 0 else 0, mode="1")
    else:
        dl.fontmode = "L"
        dl.text(xy, text, font=font, fill=255)
        eff_thr = threshold if fg_idx == W else max(threshold, 118)
        mask = buf.point(lambda v: 255 if v >= eff_thr else 0, mode="1")
    target_p.paste(fg_idx, (0, 0), mask)


def _apply_cartazista_fx(sub: Image.Image, bg: int, fg: int, blk: Dict[str, Any], ctx: Contexto) -> Image.Image:
    """Aplica inclinacao cartazista, cerda seca e sombra/contorno 1-bit em blocos de texto/preco."""
    use_italic = bool(blk.get("cartaz_italic", False))
    use_shadow = bool(blk.get("cartaz_shadow", False))
    use_dry = bool(blk.get("cartaz_drybrush", False))
    if not (use_italic or use_shadow or use_dry):
        return sub

    sw, sh = sub.size
    if use_italic:
        shear = 0.18  # ~10 graus para a direita (estilo cartazista rapido)
        cy = sh / 2.0
        sub = sub.transform((sw, sh), Image.AFFINE, (1.0, shear, -shear * cy, 0.0, 1.0, 0.0),
                            resample=Image.NEAREST, fillcolor=bg)

    # Extrai mascara binaria do primeiro plano (tudo que nao e bg)
    fg_mask = sub.point(lambda p: 255 if p != bg else 0, mode="L").convert("1")

    if use_dry:
        # Textura deterministica de cerdas de pincel chato (riscos sutis nas hastes)
        dpx = fg_mask.load()
        for yy in range(sh):
            # Linhas de cerda mais visiveis em tracos horizontais/medios
            bristle = ((yy * 7 + (yy // 3) * 5) % 13)
            if bristle in (0, 5):
                for xx in range(sw):
                    if dpx[xx, yy] and ((xx + yy * 3) % 11 < 3):
                        dpx[xx, yy] = 0
        # Reaplica mascara limpa no sub
        clean = nova_tela(ctx, bg).resize((sw, sh))
        clean.paste(sub, (0, 0), fg_mask)
        sub = clean

    if use_shadow:
        from PIL import ImageFilter
        pal = ctx.paleta
        default_sh = K if fg != K else (R if R in PALETAS[pal] else W)
        sh_col = resolve_color_idx(blk.get("cartaz_shadow_color"), pal, default_sh)
        if sh_col == fg:
            sh_col = W if fg != W else K
        fsz = int(blk.get("font_size", 24))
        off = max(2, min(6, round(fsz * 0.075)))

        # Contorno 1px + sombra dura deslocada (+off, +off)
        outline_l = fg_mask.convert("L").filter(ImageFilter.MaxFilter(3))
        out_canvas = nova_tela(ctx, bg).resize((sw, sh))
        shadow_only = Image.new("1", (sw, sh), 0)
        shadow_only.paste(fg_mask, (off, off))
        out_canvas.paste(sh_col, (0, 0), shadow_only)
        out_canvas.paste(sh_col, (0, 0), outline_l.convert("1"))
        out_canvas.paste(sub, (0, 0), fg_mask)
        sub = out_canvas

    return sub


def _render_block_text(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto,
                       product: Optional[Dict[str, Any]]) -> None:
    w = max(4, int(round(blk.get("w", 100))))
    h = max(4, int(round(blk.get("h", 30))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    fg = resolve_color_idx(blk.get("color"), pal, K)
    bg_transp = bool(blk.get("bg_transparent", True))
    bg = resolve_color_idx(blk.get("bg_color"), pal, W)
    if bg_transp and bg == fg:
        bg = W if fg != W else K

    sub = nova_tela(ctx, bg)
    # Ajusta tamanho da subimagem conforme rotacao
    rot = int(blk.get("rotation", 0)) % 360
    sw, sh = (h, w) if rot in (90, 270) else (w, h)
    sub = sub.resize((sw, sh))
    d = desenho(sub)

    text = resolve_bind(blk.get("bind"), product, str(blk.get("text", "")))
    font_id = blk.get("font_family") or DEFAULT_FONT_ID
    font_size = int(blk.get("font_size", 14))
    align = blk.get("text_align", "left")
    valign = blk.get("valign", "top")
    underline = bool(blk.get("underline", False))
    strike = bool(blk.get("strikethrough", False))
    auto_scale = bool(blk.get("auto_scale", False))
    show_border = bool(blk.get("show_border", False))
    border_c = resolve_color_idx(blk.get("border_color"), pal, fg)

    pad = 2 if show_border else 1
    avail_w = max(4, sw - 2 * pad)
    avail_h = max(4, sh - 2 * pad)

    # Auto scale reduz tamanho ate caber na altura/largura
    f = get_font(font_id, font_size)
    if auto_scale and text:
        cur_sz = font_size
        while cur_sz > 7:
            f = get_font(font_id, cur_sz)
            lines_try = quebra_linhas(d, text, f, avail_w, 20)
            line_h = max(8, round(cur_sz * 1.18))
            if len(lines_try) * line_h <= avail_h:
                break
            cur_sz -= 1

    line_h = max(8, round(f.size * 1.18))
    max_lines = max(1, avail_h // line_h)
    lines = quebra_linhas(d, text, f, avail_w, max_lines) if text else []

    total_h = len(lines) * line_h
    if valign == "middle":
        cy = max(pad, (sh - total_h) // 2)
    elif valign == "bottom":
        cy = max(pad, sh - pad - total_h)
    else:
        cy = pad

    for i, ln in enumerate(lines):
        bx0, by0, bx1, by1 = d.textbbox((0, 0), ln, font=f, anchor="la")
        lw = bx1 - bx0
        lh = by1 - by0
        if align == "center":
            tx = (sw - lw) // 2 - bx0
        elif align == "right":
            tx = sw - pad - lw - bx0
        else:
            tx = pad - bx0
        ty = cy + i * line_h - by0
        _draw_crisp_text(sub, (tx, ty), ln, f, fg, threshold=105 if f.size <= 14 else 118)
        if underline:
            uy = cy + i * line_h + lh + 1
            ux0 = tx + bx0
            d.line((ux0, uy, ux0 + lw, uy), fill=fg, width=1)
        if strike:
            sy = cy + i * line_h + lh // 2
            ux0 = tx + bx0
            d.line((ux0, sy, ux0 + lw, sy), fill=fg, width=max(1, round(f.size * 0.08)))

    if show_border:
        d.rectangle((0, 0, sw - 1, sh - 1), outline=border_c, width=1)

    sub = _apply_cartazista_fx(sub, bg, fg, blk, ctx)
    _paste_block(canvas, sub, x, y, rot, bg_transp, bg)


def _render_block_number(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto,
                         product: Optional[Dict[str, Any]]) -> None:
    w = max(10, int(round(blk.get("w", 120))))
    h = max(10, int(round(blk.get("h", 50))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    fg = resolve_color_idx(blk.get("color"), pal, K)
    bg_transp = bool(blk.get("bg_transparent", True))
    bg = resolve_color_idx(blk.get("bg_color"), pal, W)
    if bg_transp and bg == fg:
        bg = W if fg != W else K

    rot = int(blk.get("rotation", 0)) % 360
    sw, sh = (h, w) if rot in (90, 270) else (w, h)
    sub = nova_tela(ctx, bg).resize((sw, sh))
    d = desenho(sub)

    raw_val = resolve_bind(blk.get("bind"), product, str(blk.get("value", "19.99")))
    try:
        num = float(str(raw_val).replace(",", "."))
    except ValueError:
        num = 0.0

    prefix = str(blk.get("prefix", "R$"))
    suffix = str(blk.get("suffix", ""))
    price_mode = blk.get("price_mode", "split")
    font_int_id = blk.get("font_family") or "arial_black"
    font_size = int(blk.get("font_size", 42))
    dec_sep = str(blk.get("dec_sep", ","))
    group_sep = str(blk.get("group_sep", "."))
    show_pill = bool(blk.get("pill_prefix", True))
    pill_bg = resolve_color_idx(blk.get("pill_bg"), pal, R if R in PALETAS[pal] else fg)
    pill_fg = resolve_color_idx(blk.get("pill_fg"), pal, W)
    if pill_bg == pill_fg:
        pill_fg = W if pill_bg != W else K

    if price_mode == "split":
        # Ajusta escala ate caber inteiro + centavos + prefixo dentro de sw x sh sem cortar
        tam = max(8, font_size)
        margin_w = 2 if sw < 90 else 4
        while True:
            px_p = 2 if tam < 20 else 3
            py_p = 1 if tam < 20 else 2
            rs_gap = 2 if tam < 20 else 3
            cent_gap = 1 if tam < 20 else 2
            cent_sz = max(7, round(tam * 0.44))
            cent_font_id = "arial_bold" if (cent_sz <= 11 and font_int_id == "arial_black") else font_int_id
            f_int = get_font(font_int_id, tam)
            f_cent = get_font(cent_font_id, cent_sz)
            f_rs = get_font("arial_bold", max(7, min(16, round(tam * 0.30))))
            inteiro, cent = brl(num).split(",")
            if group_sep != ".":
                inteiro = inteiro.replace(".", group_sep)
            cent_txt = dec_sep + cent + suffix
            bi = d.textbbox((0, 0), inteiro, font=f_int, anchor="la")
            bc = d.textbbox((0, 0), cent_txt, font=f_cent, anchor="la")
            br = d.textbbox((0, 0), prefix, font=f_rs, anchor="la") if prefix else (0, 0, 0, 0)
            w_rs = (br[2] - br[0] + (2 * px_p + rs_gap if show_pill else rs_gap)) if prefix else 0
            total_w = w_rs + (bi[2] - bi[0]) + cent_gap + (bc[2] - bc[0])
            h_rs = (br[3] - br[1] + (2 * py_p if show_pill else 0)) if prefix else 0
            total_h = max(bi[3] - bi[1], bc[3] - bc[1], h_rs)
            if (total_w <= sw - margin_w and total_h <= sh - 2) or tam <= 8:
                break
            tam -= 1

        w_int, h_int = bi[2] - bi[0], bi[3] - bi[1]
        w_cent = bc[2] - bc[0]
        align = blk.get("text_align", "right")
        y_base = sh - max(1, (sh - h_int) // 2)
        topo = y_base - h_int

        if align == "left":
            x_start = 1
        elif align == "center":
            x_start = max(1, (sw - total_w) // 2)
        else:
            x_start = max(1, sw - total_w - 1)

        cur_x = x_start
        if prefix:
            w_r, h_r = br[2] - br[0], br[3] - br[1]
            if show_pill:
                pilula(d, (cur_x, topo, cur_x + w_r + 2 * px_p, topo + h_r + 2 * py_p), pill_bg, raio=3 if tam < 20 else 4)
                _draw_crisp_text(sub, (cur_x + px_p - br[0], topo + py_p - br[1]), prefix, f_rs, pill_fg, threshold=130)
                cur_x += w_r + 2 * px_p + rs_gap
            else:
                _draw_crisp_text(sub, (cur_x - br[0], topo - br[1]), prefix, f_rs, fg, threshold=130)
                cur_x += w_r + rs_gap

        _draw_crisp_text(sub, (cur_x - bi[0], y_base - bi[3]), inteiro, f_int, fg, threshold=124)
        cur_x += w_int + cent_gap
        _draw_crisp_text(sub, (cur_x - bc[0], topo - bc[1]), cent_txt, f_cent, fg, threshold=142)
    else:
        txt = f"{prefix}{brl(num)}{suffix}"
        f = get_font(font_int_id, font_size)
        while f.size > 8:
            bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f, anchor="la")
            if (bx1 - bx0) <= sw - 4 and (by1 - by0) <= sh - 4:
                break
            f = get_font(font_int_id, f.size - 2)
        bx0, by0, bx1, by1 = d.textbbox((0, 0), txt, font=f, anchor="la")
        tx = (sw - (bx1 - bx0)) // 2 - bx0
        ty = (sh - (by1 - by0)) // 2 - by0
        _draw_crisp_text(sub, (tx, ty), txt, f, fg, threshold=112)

    if blk.get("show_border"):
        d.rectangle((0, 0, sw - 1, sh - 1), outline=fg, width=1)

    sub = _apply_cartazista_fx(sub, bg, fg, blk, ctx)
    _paste_block(canvas, sub, x, y, rot, bg_transp, bg)


def _render_block_barcode(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto,
                          product: Optional[Dict[str, Any]]) -> None:
    w = max(40, int(round(blk.get("w", 180))))
    h = max(12, int(round(blk.get("h", 32))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    fg = resolve_color_idx(blk.get("color"), pal, K)
    bg_transp = bool(blk.get("bg_transparent", False))
    bg = resolve_color_idx(blk.get("bg_color"), pal, W)
    if bg == fg:
        bg = W if fg != W else K

    rot = int(blk.get("rotation", 0)) % 360
    sw, sh = (h, w) if rot in (90, 270) else (w, h)
    sub = nova_tela(ctx, bg).resize((sw, sh))
    d = desenho(sub)

    code_raw = resolve_bind(blk.get("bind"), product, str(blk.get("text", "7891000100103")))
    digits = "".join(c for c in code_raw if c.isdigit())
    show_digits = bool(blk.get("show_digits", True))

    text_h = 10 if show_digits and sh >= 24 else 0
    bar_h = max(8, sh - text_h - 2)

    if len(digits) in (12, 13):
        ean = ean13_completo(digits[:12] if len(digits) == 12 else digits)
        mod = max(1, (sw - 8) // 95)
        total_bw = 95 * mod
        bx = max(2, (sw - total_bw) // 2)
        from etiqueta_bwr import ean13_bits
        for i, b in enumerate(ean13_bits(ean)):
            if b == "1":
                d.rectangle((bx + i * mod, 1, bx + (i + 1) * mod - 1, 1 + bar_h - 1), fill=fg)
        label = ean
    else:
        # Fallback deterministico de barras para codigos nao EAN-13
        src = code_raw or "0000"
        bits = "101" + "".join(f"{ord(c):08b}0" for c in src[:12]) + "101"
        mod = max(1, (sw - 6) // len(bits))
        bx = max(2, (sw - len(bits) * mod) // 2)
        for i, b in enumerate(bits):
            if b == "1":
                d.rectangle((bx + i * mod, 1, bx + (i + 1) * mod - 1, 1 + bar_h - 1), fill=fg)
        label = src

    if text_h > 0:
        f = get_font("consolas_bold", 9)
        bx0, by0, bx1, by1 = d.textbbox((0, 0), label, font=f, anchor="la")
        d.text(((sw - (bx1 - bx0)) // 2 - bx0, 1 + bar_h + 1 - by0), label, font=f, fill=fg)

    _paste_block(canvas, sub, x, y, rot, bg_transp, bg)


def _render_block_qrcode(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto,
                         product: Optional[Dict[str, Any]]) -> None:
    w = max(20, int(round(blk.get("w", 80))))
    h = max(20, int(round(blk.get("h", 80))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    fg = resolve_color_idx(blk.get("color"), pal, K)
    bg_transp = bool(blk.get("bg_transparent", False))
    bg = resolve_color_idx(blk.get("bg_color"), pal, W)
    if bg == fg:
        bg = W if fg != W else K

    content = resolve_bind(blk.get("bind"), product, str(blk.get("text", "https://gondoleye.com.br"))) or "gondoleye"
    qr = qrcode.QRCode(border=1, box_size=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(content)
    qr.make(fit=True)
    mat = qr.get_matrix()
    n = len(mat)
    side = min(w, h)
    mod = max(1, side // n)
    qr_px = n * mod

    sub = nova_tela(ctx, bg).resize((w, h))
    d = desenho(sub)
    ox = (w - qr_px) // 2
    oy = (h - qr_px) // 2
    for r_i, row in enumerate(mat):
        for c_i, cell in enumerate(row):
            if cell:
                d.rectangle((ox + c_i * mod, oy + r_i * mod,
                             ox + (c_i + 1) * mod - 1, oy + (r_i + 1) * mod - 1), fill=fg)

    if blk.get("show_border"):
        d.rectangle((0, 0, w - 1, h - 1), outline=fg, width=1)

    _paste_block(canvas, sub, x, y, int(blk.get("rotation", 0)), bg_transp, bg)


def _paste_shape_mask(canvas: Image.Image, x: int, y: int, w: int, h: int, mask: Image.Image,
                      raw_color: Any, use_tone: bool, fill: int, bg_transp: bool,
                      stroke: int, stroke_w: int, rot: int, ctx: Contexto,
                      outline_mask: Optional[Image.Image] = None) -> None:
    """Compoe uma forma (solida ou GondolTone) com suporte a rotacao livre 0-359°."""
    rot = int(round(float(rot or 0))) % 360
    ow, oh = mask.size
    if rot == 90:
        mask = mask.transpose(Image.Transpose.ROTATE_270)
        if outline_mask is not None:
            outline_mask = outline_mask.transpose(Image.Transpose.ROTATE_270)
        px, py = x, y
    elif rot == 180:
        mask = mask.transpose(Image.Transpose.ROTATE_180)
        if outline_mask is not None:
            outline_mask = outline_mask.transpose(Image.Transpose.ROTATE_180)
        px, py = x, y
    elif rot == 270:
        mask = mask.transpose(Image.Transpose.ROTATE_90)
        if outline_mask is not None:
            outline_mask = outline_mask.transpose(Image.Transpose.ROTATE_90)
        px, py = x, y
    elif rot != 0:
        mask = mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        if outline_mask is not None:
            outline_mask = outline_mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        px = round(x + (ow - mask.width) / 2)
        py = round(y + (oh - mask.height) / 2)
    else:
        px, py = x, y

    if not bg_transp:
        if use_tone:
            canvas.paste(_make_tone_tile(mask.width, mask.height, raw_color, ctx), (px, py), mask)
        else:
            canvas.paste(fill, (px, py), mask)
    if stroke_w > 0 and outline_mask is not None:
        canvas.paste(stroke, (px, py), outline_mask)


def _render_block_shape(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto) -> None:
    btype = blk.get("type", "rect")
    w = max(2, int(round(blk.get("w", 80))))
    h = max(2, int(round(blk.get("h", 40))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta
    rot = int(round(float(blk.get("rotation", 0) or 0))) % 360

    raw_color = blk.get("color")
    use_tone = is_tone(raw_color) and not bool(blk.get("bg_transparent", False))
    fill = resolve_color_idx(raw_color, pal, R if R in PALETAS[pal] else K)
    fill2 = resolve_color_idx(blk.get("color2"), pal, W)
    bg_transp = bool(blk.get("bg_transparent", False))
    stroke = resolve_color_idx(blk.get("border_color"), pal, K)
    stroke_w = int(blk.get("border_width", 0))
    dither_pat = blk.get("dither_pattern", "none")

    if btype == "rect":
        rad = max(0, int(blk.get("border_radius", 0)))
        if dither_pat and dither_pat != "none" and not bg_transp and rad == 0 and rot == 0 and not use_tone:
            _fill_pattern_rect(canvas, (x, y, x + w, y + h), fill, dither_pat, fill2)
            if stroke_w > 0:
                desenho(canvas).rectangle((x, y, x + w - 1, y + h - 1), outline=stroke, width=stroke_w)
            return
        mask = Image.new("1", (w, h), 0)
        dm = ImageDraw.Draw(mask)
        out_m = Image.new("1", (w, h), 0) if stroke_w > 0 else None
        if rad > 0:
            r_eff = min(rad, w // 2, h // 2)
            dm.rounded_rectangle((0, 0, w - 1, h - 1), radius=r_eff, fill=1)
            if out_m is not None:
                ImageDraw.Draw(out_m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r_eff, outline=1, width=stroke_w)
        else:
            dm.rectangle((0, 0, w - 1, h - 1), fill=1)
            if out_m is not None:
                ImageDraw.Draw(out_m).rectangle((0, 0, w - 1, h - 1), outline=1, width=stroke_w)
        _paste_shape_mask(canvas, x, y, w, h, mask, raw_color, use_tone, fill, bg_transp, stroke, stroke_w, rot, ctx, out_m)

    elif btype == "circle":
        mask = Image.new("1", (w, h), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, w - 1, h - 1), fill=1)
        out_m = Image.new("1", (w, h), 0) if stroke_w > 0 else None
        if out_m is not None:
            ImageDraw.Draw(out_m).ellipse((0, 0, w - 1, h - 1), outline=1, width=stroke_w)
        _paste_shape_mask(canvas, x, y, w, h, mask, raw_color, use_tone, fill, bg_transp, stroke, stroke_w, rot, ctx, out_m)

    elif btype == "starburst":
        spikes = max(6, min(32, int(blk.get("spikes", 12))))
        inner_ratio = float(blk.get("inner_ratio", 0.72))
        cx, cy = w / 2.0, h / 2.0
        rx, ry = w / 2.0 - 1, h / 2.0 - 1
        pts: List[Tuple[float, float]] = []
        for i in range(spikes * 2):
            ang = math.pi * i / spikes - math.pi / 2
            scale = 1.0 if i % 2 == 0 else inner_ratio
            pts.append((cx + rx * scale * math.cos(ang), cy + ry * scale * math.sin(ang)))
        mask = Image.new("1", (w, h), 0)
        ImageDraw.Draw(mask).polygon(pts, fill=1)
        out_m = Image.new("1", (w, h), 0) if stroke_w > 0 else None
        if out_m is not None:
            ImageDraw.Draw(out_m).polygon(pts, outline=1, width=stroke_w)
        _paste_shape_mask(canvas, x, y, w, h, mask, raw_color, use_tone, fill, bg_transp, stroke, stroke_w, rot, ctx, out_m)

    elif btype == "line":
        orient = blk.get("orientation", "horizontal")
        sw_l = max(1, int(blk.get("stroke_width", 2)))
        mask = Image.new("1", (w, h), 0)
        dm = ImageDraw.Draw(mask)
        if orient == "vertical":
            dm.line((w // 2, 0, w // 2, h - 1), fill=1, width=sw_l)
        elif orient == "diag_down":
            dm.line((0, 0, w - 1, h - 1), fill=1, width=sw_l)
        elif orient == "diag_up":
            dm.line((0, h - 1, w - 1, 0), fill=1, width=sw_l)
        else:
            dm.line((0, h // 2, w - 1, h // 2), fill=1, width=sw_l)
        _paste_shape_mask(canvas, x, y, w, h, mask, raw_color, False, fill, False, stroke, 0, rot, ctx, None)

    elif btype in ("diagonal", "wave", "arch", "heart", "ribbon", "triangle", "arrow_header", "brush_top", "wave_footer", "double_frame"):
        sw, sh = (h, w) if rot in (90, 270) else (w, h)
        mask = Image.new("1", (sw, sh), 0)
        dm = ImageDraw.Draw(mask)
        pts = []

        if btype == "diagonal":
            slant = max(-0.48, min(0.48, float(blk.get("slant", 0.25))))
            if slant >= 0:
                dy = round(sh * slant)
                pts = [(0, 0), (sw - 1, 0), (sw - 1, sh - 1 - dy), (0, sh - 1)]
            else:
                dy = round(sh * abs(slant))
                pts = [(0, dy), (sw - 1, 0), (sw - 1, sh - 1), (0, sh - 1)]
            dm.polygon(pts, fill=1)

        elif btype == "wave":
            amp = max(2, min(sh // 3, int(round(sh * float(blk.get("wave_amp", 0.14))))))
            freq = max(1, min(6, int(blk.get("wave_count", 2))))
            pts = [(0, 0), (sw - 1, 0)]
            steps = max(24, sw // 4)
            for i in range(steps, -1, -1):
                px = (sw - 1) * i / steps
                py = (sh - 1 - amp) + math.sin(i / steps * math.pi * 2 * freq) * amp
                pts.append((px, py))
            dm.polygon(pts, fill=1)

        elif btype == "arch":
            r = min(sw // 2, sh)
            dm.ellipse((0, 0, sw - 1, min(sh - 1, r * 2)), fill=1)
            if sh > r:
                dm.rectangle((0, r, sw - 1, sh - 1), fill=1)

        elif btype == "heart":
            steps = 64
            raw_pts = []
            for i in range(steps):
                t = 2 * math.pi * i / steps
                hx = 16 * (math.sin(t) ** 3)
                hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
                raw_pts.append((hx, hy))
            xs = [p[0] for p in raw_pts]
            ys = [p[1] for p in raw_pts]
            minx, maxx = min(xs), max(xs)
            miny, maxy = min(ys), max(ys)
            pts = [((px - minx) / max(1e-6, maxx - minx) * (sw - 2) + 1,
                    (py - miny) / max(1e-6, maxy - miny) * (sh - 2) + 1) for px, py in raw_pts]
            dm.polygon(pts, fill=1)

        elif btype == "ribbon":
            notch = max(6, min(sw // 3, round(sh * 0.45)))
            pts = [(0, 0), (sw - 1, 0), (sw - 1 - notch, sh / 2.0), (sw - 1, sh - 1), (0, sh - 1)]
            dm.polygon(pts, fill=1)

        elif btype == "triangle":
            pts = [(0, 0), (sw - 1, 0), (0, sh - 1)]
            dm.polygon(pts, fill=1)

        elif btype == "arrow_header":
            tip = max(8, min(sh // 2, round(sh * float(blk.get("tip_ratio", 0.34)))))
            pts = [(0, 0), (sw - 1, 0), (sw - 1, sh - 1 - tip), (sw / 2.0, sh - 1), (0, sh - 1 - tip)]
            dm.polygon(pts, fill=1)

        elif btype == "brush_top":
            amp = max(6, min(sh // 3, round(sh * float(blk.get("brush_amp", 0.22)))))
            pts = [(0, 0), (sw - 1, 0)]
            steps = max(28, sw // 10)
            for i in range(steps, -1, -1):
                px = (sw - 1) * i / steps
                jag = abs(math.sin(i * 1.85) * 0.62 + math.cos(i * 4.1) * 0.38)
                py = (sh - 1) - jag * amp
                pts.append((px, py))
            dm.polygon(pts, fill=1)

        elif btype == "wave_footer":
            steps = max(24, sw // 6)
            left_y = round(sh * 0.58)
            pts = []
            for i in range(steps + 1):
                t = i / steps
                px = (sw - 1) * t
                py = left_y * ((1.0 - t) ** 1.45)
                pts.append((px, py))
            pts.extend([(sw - 1, sh - 1), (0, sh - 1)])
            dm.polygon(pts, fill=1)

        elif btype == "double_frame":
            rad = max(4, min(sw, sh) // 14)
            inset = max(4, min(sw, sh) // 24)
            bw = max(2, stroke_w or 2)
            if blk.get("outline_only"):
                out_m_custom = Image.new("1", (sw, sh), 0)
                do = ImageDraw.Draw(out_m_custom)
                do.rounded_rectangle((0, 0, sw - 1, sh - 1), radius=rad, outline=1, width=bw)
                if sw > inset * 4 and sh > inset * 4:
                    do.rounded_rectangle((inset, inset, sw - 1 - inset, sh - 1 - inset), radius=max(2, rad - inset // 2), outline=1, width=bw)
                _paste_shape_mask(canvas, x, y, sw, sh, mask, raw_color, False, fill, True, stroke, bw, rot, ctx, out_m_custom)
                return
            dm.rounded_rectangle((0, 0, sw - 1, sh - 1), radius=rad, fill=1)
            if sw > inset * 4 and sh > inset * 4:
                out_m_custom = Image.new("1", (sw, sh), 0)
                do = ImageDraw.Draw(out_m_custom)
                do.rounded_rectangle((inset, inset, sw - 1 - inset, sh - 1 - inset), radius=max(2, rad - inset // 2), outline=1, width=bw)
                _paste_shape_mask(canvas, x, y, sw, sh, mask, raw_color, use_tone, fill, bg_transp, stroke, stroke_w, rot, ctx, out_m_custom)
                return

        out_m = None
        if stroke_w > 0 and pts:
            out_m = Image.new("1", (sw, sh), 0)
            ImageDraw.Draw(out_m).polygon(pts, outline=1, width=stroke_w)
        _paste_shape_mask(canvas, x, y, sw, sh, mask, raw_color, use_tone, fill, bg_transp, stroke, stroke_w, rot, ctx, out_m)


def _render_block_image(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto) -> None:
    w = max(8, int(round(blk.get("w", 80))))
    h = max(8, int(round(blk.get("h", 80))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    src = blk.get("image_src", "")
    im = _load_image_source(src)
    if im is None:
        # Placeholder pontilhado caso nao haja imagem carregada ainda
        d = desenho(canvas)
        c = K if K in PALETAS[pal] else PALETAS[pal][0]
        d.rectangle((x, y, x + w - 1, y + h - 1), outline=c, width=1)
        d.line((x, y, x + w - 1, y + h - 1), fill=c, width=1)
        d.line((x, y + h - 1, x + w - 1, y), fill=c, width=1)
        return

    auto_scale = bool(blk.get("auto_scale", True))
    dither_mode = blk.get("dithering", "nearest")
    if dither_mode is True:
        dither_mode = "floyd_steinberg"
    elif dither_mode is False:
        dither_mode = "nearest"
    bg_transp = bool(blk.get("bg_transparent", True))

    im = im.convert("RGBA")
    if auto_scale:
        im_fit = ImageOps.contain(im, (w, h), method=Image.Resampling.LANCZOS)
        framed = Image.new("RGBA", (w, h), (255, 255, 255, 0 if bg_transp else 255))
        framed.paste(im_fit, ((w - im_fit.width) // 2, (h - im_fit.height) // 2), im_fit)
        im = framed
    else:
        im = im.resize((w, h), Image.Resampling.LANCZOS)

    rot = int(round(float(blk.get("rotation", 0) or 0))) % 360
    ow, oh = im.size
    if rot == 90:
        im = im.transpose(Image.Transpose.ROTATE_270)
        px, py = x, y
    elif rot == 180:
        im = im.transpose(Image.Transpose.ROTATE_180)
        px, py = x, y
    elif rot == 270:
        im = im.transpose(Image.Transpose.ROTATE_90)
        px, py = x, y
    elif rot != 0:
        im = im.rotate(-rot, expand=True, resample=Image.Resampling.BICUBIC)
        px = round(x + (ow - im.width) / 2)
        py = round(y + (oh - im.height) / 2)
    else:
        px, py = x, y

    q_p, mask = quantize_to_palette(im, pal, method=dither_mode)
    if bg_transp and mask is not None:
        canvas.paste(q_p, (px, py), mask)
    else:
        canvas.paste(q_p, (px, py))

    if blk.get("show_border"):
        bc = resolve_color_idx(blk.get("border_color"), pal, K)
        desenho(canvas).rectangle((x, y, x + q_p.width - 1, y + q_p.height - 1), outline=bc, width=1)


def _star_points(cx: float, cy: float, r_out: float, r_in: float) -> List[Tuple[float, float]]:
    pts = []
    for i in range(10):
        ang = math.pi * i / 5 - math.pi / 2
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


def _render_block_rank(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto,
                       product: Optional[Dict[str, Any]]) -> None:
    w = max(20, int(round(blk.get("w", 90))))
    h = max(10, int(round(blk.get("h", 18))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta

    fg = resolve_color_idx(blk.get("color"), pal, R if R in PALETAS[pal] else K)
    empty_c = resolve_color_idx(blk.get("border_color"), pal, K)
    max_stars = max(1, min(10, int(blk.get("max_stars", 5))))
    val = product.get("rank", blk.get("value", 5)) if blk.get("bind") == "#rank" and product else blk.get("value", 5)
    filled = max(0, min(max_stars, int(round(float(val)))))

    d = desenho(canvas)
    cell_w = w / max_stars
    r_out = min(cell_w, h) * 0.44
    r_in = r_out * 0.44
    for i in range(max_stars):
        cx = x + cell_w * (i + 0.5)
        cy = y + h / 2.0
        pts = _star_points(cx, cy, r_out, r_in)
        d.polygon(pts, fill=fg if i < filled else None, outline=fg if i < filled else empty_c, width=1)


def _render_block_badge(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto) -> None:
    """Selo pronto de varejo (OFERTA, CLUBE, LEVE 3 PAGUE 2, NOVO, DESCONTO %) com alto contraste e-Ink."""
    w = max(24, int(round(blk.get("w", 110))))
    h = max(16, int(round(blk.get("h", 34))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta
    rot = int(round(float(blk.get("rotation", 0) or 0))) % 360

    raw_bg = blk.get("color", "#FF0000")
    use_tone = is_tone(raw_bg)
    bg_idx = resolve_color_idx(raw_bg, pal, R if R in PALETAS[pal] else K)
    txt_idx = resolve_color_idx(blk.get("text_color", "#FFFFFF"), pal, W if bg_idx != W else K)
    border_idx = resolve_color_idx(blk.get("border_color", "#000000"), pal, K)
    style = blk.get("badge_style", "pill")
    text = str(blk.get("text", "OFERTA"))
    font_id = blk.get("font_family") or "arial_black"

    # Chave de transparencia que nao colide com bg nem texto
    tkey = next((c for c in (W, K, R, Y) if c != bg_idx and c != txt_idx), W)
    sub = nova_tela(ctx, tkey).resize((w, h))
    mask = Image.new("1", (w, h), 0)
    dm = ImageDraw.Draw(mask)
    d = desenho(sub)

    if style == "pill":
        rad = min(h // 2, max(6, h // 3))
        dm.rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)
        if blk.get("show_border"):
            d.rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, outline=border_idx, width=max(1, h // 16))
    elif style == "tag":
        notch = max(6, min(w // 5, h // 2))
        pts = [(0, 0), (w - 1 - notch, 0), (w - 1, h // 2), (w - 1 - notch, h - 1), (0, h - 1)]
        dm.polygon(pts, fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)
        # Furo decorativo de etiqueta
        r_hole = max(2, h // 9)
        d.ellipse((w - notch - r_hole - 2, h // 2 - r_hole, w - notch + r_hole - 2, h // 2 + r_hole), fill=txt_idx)
    elif style == "burst":
        spikes = 14
        cx, cy = w / 2.0, h / 2.0
        rx, ry = w / 2.0 - 1, h / 2.0 - 1
        pts = []
        for i in range(spikes * 2):
            ang = math.pi * i / spikes - math.pi / 2
            sc = 1.0 if i % 2 == 0 else 0.78
            pts.append((cx + rx * sc * math.cos(ang), cy + ry * sc * math.sin(ang)))
        dm.polygon(pts, fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)
    else:  # outline (moldura dupla classica de varejo)
        rad = max(4, h // 5)
        dm.rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)
        bw = max(1, h // 16)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, outline=txt_idx, width=bw)
        d.rounded_rectangle((bw + 2, bw + 2, w - 1 - bw - 2, h - 1 - bw - 2), radius=max(2, rad - 2), outline=txt_idx, width=1)

    # Auto-fit do texto centralizado no selo
    pad_x = max(8, round(w * (0.14 if style in ("burst", "tag") else 0.08)))
    pad_y = max(3, round(h * (0.20 if style == "burst" else 0.14)))
    avail_w = max(8, w - 2 * pad_x)
    avail_h = max(8, h - 2 * pad_y)
    cur_sz = max(9, min(int(blk.get("font_size", 18)), avail_h))
    f = get_font(font_id, cur_sz)
    while cur_sz > 7:
        f = get_font(font_id, cur_sz)
        bx0, by0, bx1, by1 = d.textbbox((0, 0), text, font=f, anchor="la")
        if (bx1 - bx0) <= avail_w and (by1 - by0) <= avail_h:
            break
        cur_sz -= 1
    bx0, by0, bx1, by1 = d.textbbox((0, 0), text, font=f, anchor="la")
    tx = (w - (bx1 - bx0)) // 2 - bx0
    ty = (h - (by1 - by0)) // 2 - by0
    _draw_crisp_text(sub, (tx, ty), text, f, txt_idx, threshold=108)

    # Usa a mascara da forma para colagem limpa (sem caixa quadrada em volta)
    if rot == 90:
        sub = sub.transpose(Image.Transpose.ROTATE_270)
        mask = mask.transpose(Image.Transpose.ROTATE_270)
        px, py = x, y
    elif rot == 180:
        sub = sub.transpose(Image.Transpose.ROTATE_180)
        mask = mask.transpose(Image.Transpose.ROTATE_180)
        px, py = x, y
    elif rot == 270:
        sub = sub.transpose(Image.Transpose.ROTATE_90)
        mask = mask.transpose(Image.Transpose.ROTATE_90)
        px, py = x, y
    elif rot != 0:
        ow, oh = sub.size
        sub = sub.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        mask = mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        px = round(x + (ow - sub.width) / 2)
        py = round(y + (oh - sub.height) / 2)
    else:
        px, py = x, y
    canvas.paste(sub, (px, py), mask)


def _render_block_atacarejo(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto) -> None:
    """Caixa dupla de Atacarejo / Preco Escalonado (Varejo x Atacado a partir de X un.)."""
    w = max(80, int(round(blk.get("w", 240))))
    h = max(44, int(round(blk.get("h", 86))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta
    rot = int(round(float(blk.get("rotation", 0) or 0))) % 360

    raw_accent = blk.get("color", "#FF0000")
    use_tone = is_tone(raw_accent)
    accent_idx = resolve_color_idx(raw_accent, pal, R if R in PALETAS[pal] else K)
    bg_left = resolve_color_idx(blk.get("bg_color", "#FFFFFF"), pal, W)
    txt_left = K if bg_left != K else W
    txt_right = resolve_color_idx(blk.get("text_color", "#FFFFFF"), pal, W if accent_idx != W else K)
    border_idx = resolve_color_idx(blk.get("border_color", "#000000"), pal, K)
    rad = max(0, min(14, int(blk.get("border_radius", 6))))

    lbl_var = str(blk.get("label_varejo", "Varejo (1 un.)"))
    prc_var = str(blk.get("preco_varejo", "R$ 19,90"))
    lbl_ata = str(blk.get("label_atacado", "A partir de 3 un."))
    prc_ata = str(blk.get("preco_atacado", "R$ 16,90"))

    sub = nova_tela(ctx, bg_left).resize((w, h))
    mask = Image.new("1", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, fill=1)
    d = desenho(sub)

    split_x = round(w * 0.45)
    # Lado direito (Atacado em destaque)
    r_mask = Image.new("1", (w - split_x, h), 0)
    ImageDraw.Draw(r_mask).rectangle((0, 0, w - split_x - 1, h - 1), fill=1)
    if use_tone:
        sub.paste(_make_tone_tile(w - split_x, h, raw_accent, ctx), (split_x, 0), r_mask)
    else:
        d.rectangle((split_x, 0, w - 1, h - 1), fill=accent_idx)

    # Divisoria e borda externa
    d.line((split_x, 0, split_x, h - 1), fill=border_idx, width=max(1, h // 45))
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=rad, outline=border_idx, width=max(1, h // 40))

    def _fit_center(text: str, bx0_box: int, by0_box: int, bw: int, bh: int, font_id: str, max_sz: int, fg: int):
        sz = max(7, min(max_sz, bh))
        f = get_font(font_id, sz)
        while sz > 7:
            f = get_font(font_id, sz)
            bb = d.textbbox((0, 0), text, font=f, anchor="la")
            if (bb[2] - bb[0]) <= bw - 6 and (bb[3] - bb[1]) <= bh - 2:
                break
            sz -= 1
        bb = d.textbbox((0, 0), text, font=f, anchor="la")
        tx = bx0_box + (bw - (bb[2] - bb[0])) // 2 - bb[0]
        ty = by0_box + (bh - (bb[3] - bb[1])) // 2 - bb[1]
        _draw_crisp_text(sub, (tx, ty), text, f, fg, threshold=108)

    top_h = round(h * 0.34)
    # Esquerda: Varejo
    _fit_center(lbl_var, 2, 3, split_x - 4, top_h, "segoe_bold", max(9, round(h * 0.16)), txt_left)
    _fit_center(prc_var, 2, top_h, split_x - 4, h - top_h - 4, "arial_black", max(14, round(h * 0.36)), txt_left)
    # Direita: Atacado
    rw = w - split_x
    _fit_center(lbl_ata, split_x + 2, 3, rw - 4, top_h, "segoe_bold", max(9, round(h * 0.17)), txt_right)
    _fit_center(prc_ata, split_x + 2, top_h, rw - 4, h - top_h - 4, "arial_black", max(16, round(h * 0.44)), txt_right)

    if rot == 90:
        sub = sub.transpose(Image.Transpose.ROTATE_270)
        mask = mask.transpose(Image.Transpose.ROTATE_270)
        px, py = x, y
    elif rot == 180:
        sub = sub.transpose(Image.Transpose.ROTATE_180)
        mask = mask.transpose(Image.Transpose.ROTATE_180)
        px, py = x, y
    elif rot == 270:
        sub = sub.transpose(Image.Transpose.ROTATE_90)
        mask = mask.transpose(Image.Transpose.ROTATE_90)
        px, py = x, y
    elif rot != 0:
        ow, oh = sub.size
        sub = sub.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        mask = mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        px = round(x + (ow - sub.width) / 2)
        py = round(y + (oh - sub.height) / 2)
    else:
        px, py = x, y
    canvas.paste(sub, (px, py), mask)


def _render_block_icon(canvas: Image.Image, blk: Dict[str, Any], ctx: Contexto) -> None:
    """Biblioteca vetorial nitida 1-bit de icones de setor para supermercado."""
    w = max(16, int(round(blk.get("w", 48))))
    h = max(16, int(round(blk.get("h", 48))))
    x = int(round(blk.get("x", 0)))
    y = int(round(blk.get("y", 0)))
    pal = ctx.paleta
    rot = int(round(float(blk.get("rotation", 0) or 0))) % 360

    icon_name = blk.get("icon_name", "hortifruti")
    frame = blk.get("icon_frame", "circle")  # none | circle | rounded
    fg = resolve_color_idx(blk.get("color", "#000000"), pal, K)
    raw_bg = blk.get("bg_color", "#FFFF00")
    use_tone = is_tone(raw_bg)
    bg_idx = resolve_color_idx(raw_bg, pal, Y if Y in PALETAS[pal] else W)
    if frame != "none" and bg_idx == fg and not use_tone:
        fg = K if bg_idx != K else W

    tkey = next((c for c in (W, K, R, Y) if c != bg_idx and c != fg), W)
    sub = nova_tela(ctx, tkey).resize((w, h))
    mask = Image.new("1", (w, h), 0)
    dm = ImageDraw.Draw(mask)
    d = desenho(sub)

    if frame == "circle":
        dm.ellipse((0, 0, w - 1, h - 1), fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)
    elif frame == "rounded":
        dm.rounded_rectangle((0, 0, w - 1, h - 1), radius=max(4, min(w, h) // 5), fill=1)
        if use_tone:
            sub.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0), mask)
        else:
            sub.paste(bg_idx, (0, 0), mask)

    # Carrega o icone HD gerado em studio_assets/icons/ e converte para mascara 1-bit nitida
    pad = 0.18 if frame != "none" else 0.06
    iw = max(8, round(w * (1 - 2 * pad)))
    ih = max(8, round(h * (1 - 2 * pad)))
    ix = (w - iw) // 2
    iy = (h - ih) // 2

    imask = Image.new("1", (w, h), 0)
    icon_file = ASSETS_DIR / "icons" / f"{icon_name}.png"
    if icon_file.exists():
        ic_rgba = Image.open(icon_file).convert("RGBA")
        ic_alpha = ic_rgba.getchannel("A").resize((iw, ih), Image.Resampling.LANCZOS)
        ic_bin = ic_alpha.point(lambda v: 255 if v >= 110 else 0, mode="1")
        imask.paste(ic_bin, (ix, iy))
    else:
        ImageDraw.Draw(imask).ellipse((ix, iy, ix + iw - 1, iy + ih - 1), fill=1)

    sub.paste(fg, (0, 0), imask)
    final_mask = mask if frame != "none" else imask

    if rot == 90:
        sub = sub.transpose(Image.Transpose.ROTATE_270)
        final_mask = final_mask.transpose(Image.Transpose.ROTATE_270)
        px, py = x, y
    elif rot == 180:
        sub = sub.transpose(Image.Transpose.ROTATE_180)
        final_mask = final_mask.transpose(Image.Transpose.ROTATE_180)
        px, py = x, y
    elif rot == 270:
        sub = sub.transpose(Image.Transpose.ROTATE_90)
        final_mask = final_mask.transpose(Image.Transpose.ROTATE_90)
        px, py = x, y
    elif rot != 0:
        ow, oh = sub.size
        sub = sub.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        final_mask = final_mask.rotate(-rot, expand=True, resample=Image.Resampling.NEAREST)
        px = round(x + (ow - sub.width) / 2)
        py = round(y + (oh - sub.height) / 2)
    else:
        px, py = x, y
    canvas.paste(sub, (px, py), final_mask)


def render_template(template: Dict[str, Any], product: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Renderiza JSON do template para imagem E-Paper verificada pela paleta."""
    model_code = template.get("model_code", "ESL-42BWRY")
    ctx, model_info = _make_context(
        model_code,
        template.get("width"),
        template.get("height"),
        template.get("paleta"),
    )
    w, h = ctx.wh
    pal = ctx.paleta

    bg_mode = template.get("bg_mode", "solid")
    raw_bg = template.get("bg_color", "#FFFFFF")
    bg_color = resolve_color_idx(raw_bg, pal, W)
    img = nova_tela(ctx, bg_color)

    if bg_mode == "solid" and is_tone(raw_bg):
        img.paste(_make_tone_tile(w, h, raw_bg, ctx), (0, 0))
    elif bg_mode == "procedural":
        _draw_procedural_bg(img, ctx, template.get("bg_style", "normal"))
    elif bg_mode == "image" and template.get("bg_image"):
        bg_im = _load_image_source(template["bg_image"])
        if bg_im is not None:
            bg_im = ImageOps.fit(bg_im.convert("RGBA"), (w, h), method=Image.Resampling.LANCZOS)
            q_bg, _ = quantize_to_palette(bg_im, pal, method=template.get("bg_dithering", "floyd_steinberg"))
            img.paste(q_bg, (0, 0))

    blocks: List[Dict[str, Any]] = template.get("blocks", [])
    for blk in blocks:
        if blk.get("visible", True) is False:
            continue
        btype = blk.get("type", "text")
        if btype == "text":
            _render_block_text(img, blk, ctx, product)
        elif btype == "number":
            _render_block_number(img, blk, ctx, product)
        elif btype == "barcode":
            _render_block_barcode(img, blk, ctx, product)
        elif btype == "qrcode":
            _render_block_qrcode(img, blk, ctx, product)
        elif btype in ("rect", "circle", "starburst", "line", "diagonal", "wave", "arch", "heart", "ribbon", "triangle", "arrow_header", "brush_top", "wave_footer", "double_frame"):
            _render_block_shape(img, blk, ctx)
        elif btype == "image":
            _render_block_image(img, blk, ctx)
        elif btype == "rank":
            _render_block_rank(img, blk, ctx, product)
        elif btype == "badge":
            _render_block_badge(img, blk, ctx)
        elif btype == "atacarejo":
            _render_block_atacarejo(img, blk, ctx)
        elif btype == "icon":
            _render_block_icon(img, blk, ctx)
        elif btype == "date":
            now_blk = {**blk, "bind": "", "text": dt.datetime.now().strftime(blk.get("format", "%d/%m/%Y"))}
            _render_block_text(img, now_blk, ctx, product)
        elif btype == "time":
            now_blk = {**blk, "bind": "", "text": dt.datetime.now().strftime(blk.get("format", "%H:%M"))}
            _render_block_text(img, now_blk, ctx, product)
        elif btype == "code":
            res = eval_code_expr(str(blk.get("code_expr", "")), product)
            code_blk = {**blk, "bind": "", "text": res}
            _render_block_text(img, code_blk, ctx, product)

    # Rotacao global do template se configurada (0 ou 180 mantendo dimensao)
    t_rot = int(template.get("rotation", 0)) % 360
    if t_rot == 180:
        img = img.transpose(Image.Transpose.ROTATE_180)

    rgb = finaliza(img, ctx)
    verifica_paleta(rgb, pal)

    # Conta cores reais usadas
    colors_used = rgb.getcolors(maxcolors=64) or []
    rule_result = eval_temp_rule(str(template.get("temp_rule", "")), product)

    return {
        "image": rgb,
        "width": w,
        "height": h,
        "paleta": pal,
        "model_info": model_info,
        "colors_count": len(colors_used),
        "rule_result": rule_result,
    }


def image_to_base64_png(rgb: Image.Image, scale: int = 1) -> str:
    out = rgb if scale <= 1 else rgb.resize((rgb.width * scale, rgb.height * scale), Image.Resampling.NEAREST)
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def render_template_hd(template: Dict[str, Any], product: Optional[Dict[str, Any]] = None) -> Image.Image:
    """Renderiza versao HD (2x ou 3x) na mesma paleta E-Paper para edicao nitida sem serrilhado no zoom."""
    w = int(template.get("width") or 400)
    h = int(template.get("height") or 300)
    sc = 3 if w <= 420 else (2 if w <= 800 else 1)
    if sc == 1:
        return render_template(template, product)["image"]

    scaled_blocks = []
    for b in template.get("blocks", []):
        nb = dict(b)
        for k in ("x", "y", "w", "h", "font_size", "border_radius", "border_width", "stroke_width"):
            if k in nb and nb[k] is not None:
                nb[k] = round(float(nb[k]) * sc)
        scaled_blocks.append(nb)

    scaled_tpl = {
        **template,
        "width": w * sc,
        "height": h * sc,
        "blocks": scaled_blocks,
    }
    return render_template(scaled_tpl, product)["image"]
