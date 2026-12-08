"""Biblioteca de assets graficos (starbursts, selos, icones) e presets de templates adaptaveis."""
import math
import os
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw

BASE_DIR = Path(__file__).resolve().parent
IS_VERCEL = bool(os.environ.get("VERCEL"))
ASSETS_DIR = BASE_DIR / "studio_assets"
LIB_DIR = ASSETS_DIR / "library"
UPLOADS_DIR = Path("/tmp/gp_uploads") if IS_VERCEL else (ASSETS_DIR / "uploads")
TEMPLATES_DIR = BASE_DIR / "templates_studio"


def ensure_studio_assets() -> None:
    """Garante diretorios do estudio e gera graficos iniciais da Image Library."""
    if IS_VERCEL:
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        return
    for d in (ASSETS_DIR, LIB_DIR, UPLOADS_DIR, TEMPLATES_DIR):
        d.mkdir(parents=True, exist_ok=True)

    _gen_starburst(LIB_DIR / "starburst_preto.png", (0, 0, 0, 255), (255, 255, 255, 255), spikes=12)
    _gen_starburst(LIB_DIR / "starburst_vermelho.png", (255, 0, 0, 255), (255, 255, 0, 255), spikes=14)
    _gen_starburst(LIB_DIR / "starburst_amarelo.png", (255, 255, 0, 255), (0, 0, 0, 255), spikes=12)
    _gen_lemon(LIB_DIR / "limao_demo.png")
    _gen_badge_percent(LIB_DIR / "selo_desconto.png")
    _gen_cart_icon(LIB_DIR / "icone_clube.png")


def _gen_starburst(path: Path, fill: tuple, border: tuple, spikes: int = 12) -> None:
    if path.exists():
        return
    sz = 180
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = cy = sz / 2
    pts = []
    for i in range(spikes * 2):
        ang = math.pi * i / spikes - math.pi / 2
        r = 84 if i % 2 == 0 else 62
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=fill)
    # Anel interno sutil como no Starburst da FutureShelf
    pts_in = []
    for i in range(spikes * 2):
        ang = math.pi * i / spikes - math.pi / 2
        r = 74 if i % 2 == 0 else 55
        pts_in.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts_in, outline=border, width=3)
    im.save(path, "PNG")


def _gen_lemon(path: Path) -> None:
    if path.exists():
        return
    sz = 160
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((14, 24, 142, 136), fill=(255, 255, 0, 255))
    d.polygon([(134, 68), (154, 80), (134, 92)], fill=(255, 255, 0, 255))
    d.ellipse((24, 34, 132, 126), fill=(255, 255, 255, 255))
    d.ellipse((30, 40, 126, 120), fill=(255, 255, 0, 255))
    for k in range(8):
        ang = math.pi * k / 4
        d.line((78, 80, 78 + 48 * math.cos(ang), 80 + 40 * math.sin(ang)), fill=(255, 255, 255, 255), width=4)
    d.ellipse((72, 74, 84, 86), fill=(255, 255, 255, 255))
    im.save(path, "PNG")


def _gen_badge_percent(path: Path) -> None:
    if path.exists():
        return
    sz = 120
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 20, 114, 100), radius=18, fill=(255, 0, 0, 255))
    d.ellipse((24, 34, 46, 56), outline=(255, 255, 255, 255), width=5)
    d.ellipse((74, 64, 96, 86), outline=(255, 255, 255, 255), width=5)
    d.line((32, 86, 88, 34), fill=(255, 255, 255, 255), width=6)
    im.save(path, "PNG")


def _gen_cart_icon(path: Path) -> None:
    if path.exists():
        return
    sz = 120
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 112, 112), radius=24, fill=(0, 0, 0, 255))
    d.polygon([(60, 24), (70, 46), (94, 48), (76, 64), (82, 88), (60, 75), (38, 88), (44, 64), (26, 48), (50, 46)],
              fill=(255, 255, 0, 255))
    im.save(path, "PNG")


def build_preset(preset_id: str, model_code: str, w: int, h: int, paleta: str) -> Dict[str, Any]:
    """Constroi um template inicial completo adaptado ao tamanho e paleta escolhidos."""
    has_y = "Y" in paleta
    has_r = "R" in paleta
    accent = "#FF0000" if has_r else "#000000"
    highlight = "#FFFF00" if has_y else accent
    small = h < 180

    if preset_id == "demo_futureshelf":
        split_x = round(w * 0.55)
        rw = w - split_x
        sb_sz = min(round(rw * 0.78), round(h * 0.46))
        sb_x = split_x + (rw - sb_sz) // 2
        sb_y = max(6, round(h * 0.07))
        qr_sz = min(round(rw * 0.56), round(h * 0.36))
        qr_x = split_x + round(rw * 0.12)
        qr_y = h - qr_sz - max(8, round(h * 0.05))
        return {
            "name": "Demo Estilo FutureShelf",
            "model_code": model_code,
            "width": w,
            "height": h,
            "paleta": paleta,
            "bg_mode": "solid",
            "bg_color": "#FFFFFF",
            "rotation": 0,
            "temp_rule": "if (true) { return 'NORMAL'; }",
            "blocks": [
                {"id": "b_panel", "type": "rect", "name": "Painel Direito", "x": split_x, "y": 0, "w": rw, "h": h, "color": highlight, "border_radius": 0, "bg_transparent": False, "locked": False, "visible": True},
                {"id": "b_title", "type": "text", "name": "Titulo Produto", "x": 10, "y": 8, "w": split_x - 16, "h": round(h * 0.22), "text": "Limões", "bind": "#pn", "font_family": "comic_bold", "font_size": max(16, round(h * 0.13)), "color": "#000000", "text_align": "left", "bg_transparent": True, "auto_scale": True, "rotation": 0, "visible": True},
                {"id": "b_sub", "type": "text", "name": "Subtitulo", "x": 12, "y": round(h * 0.28), "w": split_x - 20, "h": round(h * 0.12), "text": "Cultivo Nacional", "bind": "#ps", "font_family": "segoe_bold", "font_size": max(10, round(h * 0.065)), "color": "#000000", "text_align": "left", "bg_transparent": True, "auto_scale": True, "rotation": 0, "visible": True},
                {"id": "b_orig", "type": "text", "name": "Origem", "x": 12, "y": round(h * 0.40), "w": split_x - 20, "h": round(h * 0.10), "text": "Orgânico", "bind": "#po", "font_family": "segoe_bold", "font_size": max(10, round(h * 0.058)), "color": "#000000", "text_align": "left", "bg_transparent": True, "auto_scale": True, "rotation": 0, "visible": True},
                {"id": "b_img", "type": "image", "name": "Imagem Produto", "x": round(split_x * 0.18), "y": round(h * 0.52), "w": round(split_x * 0.64), "h": round(h * 0.44), "image_src": "/assets/library/limao_demo.png", "dithering": "floyd_steinberg", "auto_scale": True, "bg_transparent": True, "rotation": 0, "visible": True},
                {"id": "b_star", "type": "starburst", "name": "Selo Starburst", "x": sb_x, "y": sb_y, "w": sb_sz, "h": sb_sz, "color": "#000000", "border_color": "#FFFFFF", "border_width": 2, "spikes": 12, "inner_ratio": 0.72, "bg_transparent": False, "visible": True},
                {"id": "b_price", "type": "number", "name": "Preco Destaque", "x": sb_x + 8, "y": sb_y + round(sb_sz * 0.20), "w": sb_sz - 16, "h": round(sb_sz * 0.42), "value": "6.90", "bind": "#pp", "prefix": "R$", "price_mode": "split", "pill_prefix": False, "font_family": "impact", "font_size": max(18, round(sb_sz * 0.34)), "color": "#FFFFFF", "text_align": "center", "bg_transparent": True, "visible": True},
                {"id": "b_unit", "type": "text", "name": "Unidade", "x": sb_x + 12, "y": sb_y + round(sb_sz * 0.64), "w": sb_sz - 24, "h": round(sb_sz * 0.18), "text": "por kg", "bind": "#um", "font_family": "segoe_bold", "font_size": max(9, round(sb_sz * 0.12)), "color": "#FFFFFF", "text_align": "center", "bg_transparent": True, "visible": True},
                {"id": "b_qr", "type": "qrcode", "name": "QR Code", "x": qr_x, "y": qr_y, "w": qr_sz, "h": qr_sz, "text": "https://gondoleye.com.br", "bind": "#pqr", "color": "#000000", "bg_color": "#FFFFFF", "bg_transparent": False, "show_border": False, "rotation": 0, "visible": True},
                {"id": "b_scan", "type": "text", "name": "Scan Me (270°)", "x": qr_x + qr_sz + 4, "y": qr_y, "w": max(18, round(rw * 0.18)), "h": qr_sz, "text": "Escaneie aqui", "font_family": "segoe_bold", "font_size": max(9, round(h * 0.045)), "color": "#FFFFFF" if not has_y and has_r else "#000000", "text_align": "center", "valign": "middle", "bg_transparent": True, "rotation": 270, "visible": True},
            ],
        }

    if preset_id == "classico_oferta":
        xp = round(w * 0.44)
        bar_h = 18 if small else max(22, round(h * 0.14))
        return {
            "name": "Oferta Clássica (Pincel + Degradê)",
            "model_code": model_code,
            "width": w,
            "height": h,
            "paleta": paleta,
            "bg_mode": "procedural",
            "bg_style": "oferta",
            "bg_color": "#FFFFFF",
            "rotation": 0,
            "temp_rule": "if (preco_de) { return 'OFERTA'; }",
            "blocks": [
                {"id": "o_desc", "type": "text", "name": "Descrição", "x": 8, "y": 6, "w": xp - 18, "h": round(h * 0.30), "text": "Café Torrado 500g", "bind": "#pn", "font_family": "segoe_bold", "font_size": 10 if small else max(13, round(h * 0.075)), "color": "#000000", "text_align": "left", "bg_transparent": True, "auto_scale": True, "visible": True},
                {"id": "o_selo", "type": "rect", "name": "Pílula OFERTA", "x": 10, "y": round(h * 0.36), "w": max(54, round(xp * 0.56)), "h": 20 if small else round(h * 0.12), "color": highlight, "border_radius": 8, "bg_transparent": False, "visible": True},
                {"id": "o_selo_txt", "type": "text", "name": "Texto OFERTA", "x": 10, "y": round(h * 0.36), "w": max(54, round(xp * 0.56)), "h": 20 if small else round(h * 0.12), "text": "OFERTA", "font_family": "arial_black", "font_size": 11 if small else max(13, round(h * 0.068)), "color": "#000000" if has_y else "#FFFFFF", "text_align": "center", "valign": "middle", "bg_transparent": True, "visible": True},
                {"id": "o_un", "type": "text", "name": "Preço Unitário", "x": 8, "y": round(h * 0.58), "w": xp - 16, "h": 16 if small else round(h * 0.10), "text": "R$ 37,98 / kg", "bind": "#pu", "font_family": "segoe_bold", "font_size": 9 if small else max(11, round(h * 0.055)), "color": "#000000", "bg_transparent": True, "auto_scale": True, "visible": True},
                {"id": "o_bar", "type": "barcode", "name": "EAN-13", "x": 6, "y": h - bar_h - 4, "w": max(95, xp - 14), "h": bar_h, "text": "7891000100103", "bind": "#pc", "color": "#000000", "bg_color": "#FFFFFF", "show_digits": not small, "visible": True},
                {"id": "o_de", "type": "text", "name": "Preço Anterior", "x": xp + 8, "y": 6, "w": w - xp - 16, "h": 18 if small else round(h * 0.11), "text": "de R$ 23,49", "bind": "#pop", "font_family": "segoe_bold", "font_size": 10 if small else max(13, round(h * 0.068)), "color": "#FFFFFF", "text_align": "right", "strikethrough": True, "bg_transparent": True, "visible": True},
                {"id": "o_pp", "type": "number", "name": "Preço Oferta", "x": xp + 6, "y": round(h * 0.24), "w": w - xp - 14, "h": round(h * 0.56), "value": "18.99", "bind": "#pp", "prefix": "R$", "price_mode": "split", "pill_prefix": True, "pill_bg": highlight, "pill_fg": "#000000" if has_y else accent, "font_family": "arial_black", "font_size": 42 if small else max(48, round(h * 0.34)), "color": "#FFFFFF", "text_align": "right", "bg_transparent": True, "visible": True},
                {"id": "o_val", "type": "text", "name": "Validade", "x": xp + 8, "y": h - 20, "w": w - xp - 16, "h": 16, "text": "Oferta até 15/12", "bind": "#val", "font_family": "segoe", "font_size": 9 if small else 12, "color": "#FFFFFF", "text_align": "right", "bg_transparent": True, "visible": True},
            ],
        }

    if preset_id == "classico_clube":
        cx1 = round(w * 0.46)
        ink_r = "#000000" if has_y else "#FFFFFF"
        return {
            "name": "Clube de Vantagens (Cartão + Anéis)",
            "model_code": model_code,
            "width": w,
            "height": h,
            "paleta": paleta,
            "bg_mode": "procedural",
            "bg_style": "clube",
            "bg_color": "#FFFFFF",
            "rotation": 0,
            "temp_rule": "if (preco_clube) { return 'CLUBE'; }",
            "blocks": [
                {"id": "c_desc", "type": "text", "name": "Descrição", "x": 10, "y": 10, "w": cx1 - 20, "h": round(h * 0.24), "text": "Café Torrado 500g", "bind": "#pn", "font_family": "segoe_bold", "font_size": 10 if small else max(13, round(h * 0.072)), "color": "#000000", "bg_transparent": True, "auto_scale": True, "visible": True},
                {"id": "c_lbl_n", "type": "text", "name": "Rótulo Normal", "x": 10, "y": round(h * 0.34), "w": cx1 - 20, "h": 14, "text": "preço normal", "font_family": "segoe", "font_size": 9 if small else 12, "color": "#000000", "bg_transparent": True, "visible": True},
                {"id": "c_pp_n", "type": "number", "name": "Preço Normal", "x": 10, "y": round(h * 0.43), "w": cx1 - 20, "h": round(h * 0.24), "value": "18.99", "bind": "#pp", "prefix": "R$", "price_mode": "split", "pill_prefix": False, "font_family": "arial_black", "font_size": 22 if small else max(28, round(h * 0.16)), "color": "#000000", "text_align": "right", "bg_transparent": True, "visible": True},
                {"id": "c_bar", "type": "barcode", "name": "EAN-13", "x": 10, "y": h - (22 if small else 32), "w": cx1 - 20, "h": 16 if small else 24, "text": "7891000100103", "bind": "#pc", "color": "#000000", "bg_color": "#FFFFFF", "show_digits": not small, "visible": True},
                {"id": "c_tag", "type": "rect", "name": "Pílula CLUBE", "x": cx1 + 10, "y": 10, "w": min(130, w - cx1 - 20), "h": 20 if small else round(h * 0.12), "color": accent if has_y else "#FFFFFF", "border_radius": 6, "visible": True},
                {"id": "c_tag_t", "type": "text", "name": "Texto CLUBE", "x": cx1 + 10, "y": 10, "w": min(130, w - cx1 - 20), "h": 20 if small else round(h * 0.12), "text": "PREÇO CLUBE", "font_family": "arial_black", "font_size": 9 if small else max(12, round(h * 0.06)), "color": "#FFFFFF" if has_y else accent, "text_align": "center", "valign": "middle", "bg_transparent": True, "visible": True},
                {"id": "c_vp", "type": "number", "name": "Preço Clube", "x": cx1 + 8, "y": round(h * 0.28), "w": w - cx1 - 16, "h": round(h * 0.50), "value": "16.49", "bind": "#vp", "prefix": "R$", "price_mode": "split", "pill_prefix": True, "pill_bg": accent if has_y else "#FFFFFF", "pill_fg": "#FFFFFF" if has_y else accent, "font_family": "arial_black", "font_size": 40 if small else max(46, round(h * 0.32)), "color": ink_r, "text_align": "right", "bg_transparent": True, "visible": True},
                {"id": "c_vpu", "type": "text", "name": "Unitário Clube", "x": cx1 + 8, "y": h - 22, "w": w - cx1 - 16, "h": 18, "text": "R$ 32,98 / kg", "bind": "#vpu", "font_family": "segoe_bold", "font_size": 9 if small else 13, "color": ink_r, "text_align": "right", "bg_transparent": True, "visible": True},
            ],
        }

    # Padrao: classico_normal
    bar_w = min(round(w * 0.58), 210)
    bar_h = 18 if small else max(24, round(h * 0.14))
    return {
        "name": "Padrão Gôndola Clássico",
        "model_code": model_code,
        "width": w,
        "height": h,
        "paleta": paleta,
        "bg_mode": "procedural",
        "bg_style": "normal",
        "bg_color": "#FFFFFF",
        "rotation": 0,
        "temp_rule": "return 'NORMAL';",
        "blocks": [
            {"id": "n_desc", "type": "text", "name": "Descrição", "x": 14, "y": 6, "w": w - 24, "h": round(h * 0.28), "text": "Café Torrado e Moído 500g", "bind": "#pn", "font_family": "segoe_bold", "font_size": 11 if small else max(15, round(h * 0.085)), "color": "#000000", "bg_transparent": True, "auto_scale": True, "visible": True},
            {"id": "n_pp", "type": "number", "name": "Preço Principal", "x": round(w * 0.28), "y": round(h * 0.30), "w": round(w * 0.70), "h": round(h * 0.46), "value": "18.99", "bind": "#pp", "prefix": "R$", "price_mode": "split", "pill_prefix": True, "pill_bg": accent, "pill_fg": "#FFFFFF", "font_family": "arial_black", "font_size": 46 if small else max(52, round(h * 0.38)), "color": "#000000", "text_align": "right", "bg_transparent": True, "visible": True},
            {"id": "n_un", "type": "text", "name": "Unitário", "x": 14, "y": h - bar_h - 24, "w": w - 24, "h": 18, "text": "R$ 37,98 / kg", "bind": "#pu", "font_family": "segoe_bold", "font_size": 9 if small else 13, "color": "#000000", "text_align": "left" if small else "right", "bg_transparent": True, "visible": True},
            {"id": "n_sku", "type": "text", "name": "SKU", "x": 14, "y": h - bar_h - 38, "w": 140, "h": 14, "text": "SKU 104522", "bind": "#sku", "font_family": "segoe", "font_size": 8 if small else 11, "color": "#000000", "bg_transparent": True, "visible": True},
            {"id": "n_bar", "type": "barcode", "name": "Código EAN-13", "x": 12, "y": h - bar_h - 4, "w": bar_w, "h": bar_h, "text": "7891000100103", "bind": "#pc", "color": "#000000", "bg_color": "#FFFFFF", "show_digits": not small, "visible": True},
        ],
    }
