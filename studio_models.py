"""Catalogo de hardware ESL, fontes Windows, campos Bind Data e produtos de amostra para o GondolPrice."""
from pathlib import Path
from typing import Dict, List, Any

HARDWARE_CATALOG: List[Dict[str, Any]] = [
    # Modelos principais ja mapeados no projeto
    {"code": "ESL-21BWRY", "name": 'ESL-21BWRY (2.13" Hypoink 4 Cores)', "provider": "HYPOINK", "inch": '2.13"', "width": 250, "height": 128, "paleta": "BWRY", "colors": 4, "featured": True},
    {"code": "ESL-37BWRY", "name": 'ESL-37BWRY (3.7" Hypoink 4 Cores)', "provider": "HYPOINK", "inch": '3.7"', "width": 416, "height": 240, "paleta": "BWRY", "colors": 4, "featured": True},
    {"code": "ESL-58BWR",  "name": 'ESL-58BWR (5.8" Hypoink 3 Cores)',  "provider": "HYPOINK", "inch": '5.8"', "width": 648, "height": 480, "paleta": "BWR",  "colors": 3, "featured": True},
    {"code": "ESL-75BWR",  "name": 'ESL-75BWR (7.5" Hypoink 3 Cores)',  "provider": "HYPOINK", "inch": '7.5"', "width": 800, "height": 480, "paleta": "BWR",  "colors": 3, "featured": True},
    {"code": "ESL-21BW",   "name": 'ESL-21BW Freezer (2.13" P&B)',      "provider": "HYPOINK", "inch": '2.13"', "width": 250, "height": 122, "paleta": "BW",   "colors": 2, "featured": True},
    {"code": "ZKC21V-N",   "name": 'ZKC21V-N (2.13" Zkong 3 Cores)',    "provider": "ZKONG",   "inch": '2.13"', "width": 250, "height": 122, "paleta": "BWR",  "colors": 3, "featured": True},

    # Demais modelos Hypoink & Zkong mapeados
    {"code": "ESL-15BW",     "name": 'ESL-15BW (1.54" P&B)',            "provider": "HYPOINK", "inch": '1.54"', "width": 152, "height": 152, "paleta": "BW",   "colors": 2, "featured": False},
    {"code": "ESL-15R",      "name": 'ESL-15R (1.54" 3 Cores BWR)',     "provider": "HYPOINK", "inch": '1.54"', "width": 152, "height": 152, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-15MBWRY",  "name": 'ESL-15MBWRY (1.54" 4 Cores)',     "provider": "HYPOINK", "inch": '1.54"', "width": 152, "height": 152, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-21R",      "name": 'ESL-21R (2.13" 3 Cores BWR)',     "provider": "HYPOINK", "inch": '2.13"', "width": 250, "height": 122, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-26BWRY",   "name": 'ESL-26BWRY (2.66" 4 Cores)',      "provider": "HYPOINK", "inch": '2.66"', "width": 296, "height": 152, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-29BW",     "name": 'ESL-29BW (2.9" P&B)',             "provider": "HYPOINK", "inch": '2.9"',  "width": 296, "height": 128, "paleta": "BW",   "colors": 2, "featured": False},
    {"code": "ESL-29R",      "name": 'ESL-29R (2.9" 3 Cores BWR)',      "provider": "HYPOINK", "inch": '2.9"',  "width": 296, "height": 128, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-29BWRY",   "name": 'ESL-29BWRY (2.9" 4 Cores)',       "provider": "HYPOINK", "inch": '2.9"',  "width": 296, "height": 128, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-35BWRY",   "name": 'ESL-35BWRY (3.5" 4 Cores)',       "provider": "HYPOINK", "inch": '3.5"',  "width": 384, "height": 184, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-352R",     "name": 'ESL-352R (3.52" 3 Cores BWR)',    "provider": "HYPOINK", "inch": '3.52"', "width": 360, "height": 240, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-37R",      "name": 'ESL-37R (3.7" 3 Cores BWR)',      "provider": "HYPOINK", "inch": '3.7"',  "width": 416, "height": 240, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-42R",      "name": 'ESL-42R (4.2" 3 Cores BWR)',      "provider": "HYPOINK", "inch": '4.2"',  "width": 400, "height": 300, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ESL-42BWRY",   "name": 'ESL-42BWRY (4.2" 4 Cores)',       "provider": "HYPOINK", "inch": '4.2"',  "width": 400, "height": 300, "paleta": "BWRY", "colors": 4, "featured": True},
    {"code": "ESL-58BWRY",   "name": 'ESL-58BWRY (5.8" 4 Cores)',       "provider": "HYPOINK", "inch": '5.8"',  "width": 648, "height": 480, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-75BWRY",   "name": 'ESL-75BWRY (7.5" 4 Cores)',       "provider": "HYPOINK", "inch": '7.5"',  "width": 800, "height": 480, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-102BWRY",  "name": 'ESL-102BWRY (10.2" 4 Cores)',     "provider": "HYPOINK", "inch": '10.2"', "width": 960, "height": 640, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ESL-133R",     "name": 'ESL-133R (13.3" 3 Cores BWR)',    "provider": "HYPOINK", "inch": '13.3"', "width": 1600, "height": 1200, "paleta": "BWR", "colors": 3, "featured": False},
    {"code": "ZKC21V-NE4",   "name": 'ZKC21V-NE4 (2.13" Zkong 4 Cores)', "provider": "ZKONG",   "inch": '2.13"', "width": 250, "height": 122, "paleta": "BWRY", "colors": 4, "featured": False},
    {"code": "ZKC29V",       "name": 'ZKC29V (2.9" Zkong 3 Cores)',     "provider": "ZKONG",   "inch": '2.9"',  "width": 296, "height": 128, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ZKC42V",       "name": 'ZKC42V (4.2" Zkong 3 Cores)',     "provider": "ZKONG",   "inch": '4.2"',  "width": 400, "height": 300, "paleta": "BWR",  "colors": 3, "featured": False},
    {"code": "ZKC75V",       "name": 'ZKC75V (7.5" Zkong 3 Cores)',     "provider": "ZKONG",   "inch": '7.5"',  "width": 800, "height": 480, "paleta": "BWR",  "colors": 3, "featured": False},

    # Modelos 6 Cores (Spectra 6 — Full Color: Preto, Branco, Vermelho, Amarelo, Azul, Verde)
    {"code": "ESL-40-6C",    "name": 'ESL-40-6C (4.0" Spectra 6 — 6 Cores)',   "provider": "SPECTRA6", "inch": '4.0"',  "width": 400,  "height": 600,  "paleta": "6C", "colors": 6, "featured": False},
    {"code": "ESL-73-6C",    "name": 'ESL-73-6C (7.3" Spectra 6 — 6 Cores)',   "provider": "SPECTRA6", "inch": '7.3"',  "width": 800,  "height": 480,  "paleta": "6C", "colors": 6, "featured": False},
    {"code": "ESL-133-6C",   "name": 'ESL-133-6C (13.3" Spectra 6 — 6 Cores)', "provider": "SPECTRA6", "inch": '13.3"', "width": 1600, "height": 1200, "paleta": "6C", "colors": 6, "featured": False},
]

MODELS_BY_CODE: Dict[str, Dict[str, Any]] = {m["code"]: m for m in HARDWARE_CATALOG}

FONT_CATALOG: List[Dict[str, str]] = [
    {"id": "arial_black",   "label": "Arial Black",         "file": "ariblk.ttf"},
    {"id": "arial_bold",    "label": "Arial Bold",          "file": "arialbd.ttf"},
    {"id": "arial",         "label": "Arial Regular",       "file": "arial.ttf"},
    {"id": "arial_narrow_b","label": "Arial Narrow Bold",   "file": "ARIALNB.TTF"},
    {"id": "impact",        "label": "Impact (Condensada)", "file": "impact.ttf"},
    {"id": "segoe_bold",    "label": "Segoe UI Bold",       "file": "segoeuib.ttf"},
    {"id": "segoe",         "label": "Segoe UI Regular",    "file": "segoeui.ttf"},
    {"id": "bahnschrift",   "label": "Bahnschrift",         "file": "bahnschrift.ttf"},
    {"id": "calibri_bold",  "label": "Calibri Bold",        "file": "calibrib.ttf"},
    {"id": "calibri",       "label": "Calibri Regular",     "file": "calibri.ttf"},
    {"id": "tahoma_bold",   "label": "Tahoma Bold",         "file": "tahomabd.ttf"},
    {"id": "verdana_bold",  "label": "Verdana Bold",        "file": "verdanab.ttf"},
    {"id": "georgia_bold",  "label": "Georgia Bold",        "file": "georgiab.ttf"},
    {"id": "consolas_bold", "label": "Consolas Bold (Mono)","file": "consolab.ttf"},
    {"id": "comic_bold",       "label": "Comic Sans Bold",           "file": "comicbd.ttf"},
    {"id": "permanent_marker", "label": "Cartaz Pincel (Marker)",    "file": "PermanentMarker-Regular.ttf"},
    {"id": "bangers",          "label": "Cartaz Impacto (Bangers)",  "file": "Bangers-Regular.ttf"},
    {"id": "bebas_neue",       "label": "Cartaz Condensada (Bebas)", "file": "BebasNeue-Regular.ttf"},
    {"id": "knewave",          "label": "Cartaz Pincel Grosso (Knewave)", "file": "Knewave-Regular.ttf"},
    {"id": "sedgwick_ave",     "label": "Cartaz Pincel Chato (Sedgwick)", "file": "SedgwickAveDisplay-Regular.ttf"},
    {"id": "caveat_brush",     "label": "Cartaz Pincel Solto (Caveat)",   "file": "CaveatBrush-Regular.ttf"},
    {"id": "rubik_distressed", "label": "Cartaz Tinta Seca (Rubik)",      "file": "RubikDistressed-Regular.ttf"},
    {"id": "oferta_do_dia",    "label": "Cartaz Oferta do Dia (BR)",      "file": "Oferta-do-Dia.ttf"},
]

WIN_FONT_DIR = Path(r"C:\Windows\Fonts")
BUNDLED_FONT_DIR = Path(__file__).resolve().parent / "studio_assets" / "fonts"

_FALLBACK_FONT_MAP: Dict[str, str] = {
    "arial_black":    "Poppins-Black.ttf",
    "arial_bold":     "Poppins-Bold.ttf",
    "arial":          "Poppins-Regular.ttf",
    "arial_narrow_b": "Anton-Regular.ttf",
    "impact":         "Anton-Regular.ttf",
    "segoe_bold":     "Poppins-Bold.ttf",
    "segoe":          "Poppins-Regular.ttf",
    "bahnschrift":    "Poppins-Bold.ttf",
    "calibri_bold":   "Poppins-Bold.ttf",
    "calibri":        "Poppins-Regular.ttf",
    "tahoma_bold":    "Poppins-Bold.ttf",
    "verdana_bold":   "Poppins-Bold.ttf",
    "georgia_bold":   "Poppins-Bold.ttf",
    "consolas_bold":  "RobotoMono-Bold.ttf",
    "comic_bold":       "Poppins-Bold.ttf",
    "permanent_marker": "PermanentMarker-Regular.ttf",
    "bangers":          "Bangers-Regular.ttf",
    "bebas_neue":       "BebasNeue-Regular.ttf",
    "knewave":          "Knewave-Regular.ttf",
    "sedgwick_ave":     "SedgwickAveDisplay-Regular.ttf",
    "caveat_brush":     "CaveatBrush-Regular.ttf",
    "rubik_distressed": "RubikDistressed-Regular.ttf",
    "oferta_do_dia":    "Oferta-do-Dia.ttf",
}

FONTS_BY_ID: Dict[str, Path] = {}
for _f in FONT_CATALOG:
    _win_p = WIN_FONT_DIR / _f["file"]
    _bun_p = BUNDLED_FONT_DIR / _FALLBACK_FONT_MAP.get(_f["id"], "Poppins-Bold.ttf")
    if _win_p.exists():
        FONTS_BY_ID[_f["id"]] = _win_p
    elif _bun_p.exists():
        FONTS_BY_ID[_f["id"]] = _bun_p

DEFAULT_FONT_ID = "arial_bold" if "arial_bold" in FONTS_BY_ID else (next(iter(FONTS_BY_ID)) if FONTS_BY_ID else "arial_bold")

BIND_FIELDS: List[Dict[str, str]] = [
    {"code": "",     "label": "Nenhum (Texto/Valor Fixo)", "example": ""},
    {"code": "#pn",  "label": "Nome do Produto (#pn)",     "example": "Café Torrado e Moído 500g"},
    {"code": "#pp",  "label": "Preço Atual (#pp)",         "example": "18.99"},
    {"code": "#pop", "label": "Preço De / Anterior (#pop)","example": "23.49"},
    {"code": "#vp",  "label": "Preço Clube / VIP (#vp)",   "example": "16.49"},
    {"code": "#pu",  "label": "Preço por Unidade (#pu)",   "example": "R$ 37,98 / kg"},
    {"code": "#vpu", "label": "Preço Unit. Clube (#vpu)",  "example": "R$ 32,98 / kg"},
    {"code": "#um",  "label": "Unidade de Medida (#um)",   "example": "kg"},
    {"code": "#pc",  "label": "Código de Barras EAN (#pc)","example": "7891000100103"},
    {"code": "#sku", "label": "SKU / Código Interno (#sku)","example": "SKU 104522"},
    {"code": "#pqr", "label": "URL / QR Code (#pqr)",      "example": "https://gondoleye.com.br/p/104522"},
    {"code": "#ps",  "label": "Subtítulo / Detalhe (#ps)", "example": "Tradicional Pacote Almofada"},
    {"code": "#po",  "label": "Origem / Marca (#po)",      "example": "Indústria Brasileira"},
    {"code": "#val", "label": "Validade Oferta (#val)",    "example": "Válido até 10/12"},
    {"code": "#mb",  "label": "Leve X Pague Y (#mb)",      "example": "Leve 3 por R$ 15,90"},
]


def _solid_m(p: str) -> List[List[str]]:
    return [[p, p, p, p] for _ in range(4)]


def _mix_m(a: str, b: str, ratio_b: int) -> List[List[str]]:
    if ratio_b == 50:
        return [[a, b, a, b], [b, a, b, a], [a, b, a, b], [b, a, b, a]]
    if ratio_b == 25:
        return [[b, a, a, a], [a, a, b, a], [a, b, a, a], [a, a, a, b]]
    if ratio_b == 75:
        return [[a, b, b, b], [b, b, a, b], [b, a, b, b], [b, b, b, a]]
    if ratio_b == 12:
        return [[b, a, a, a], [a, a, a, a], [a, a, b, a], [a, a, a, a]]
    return [[a, b, b, b], [b, b, b, b], [b, b, a, b], [b, b, b, b]]


# GondolTone — Paleta Estendida Adaptativa (portada do gondoleye-esl-web / ShelfTalker)
GONDOLTONE_PALETTE: List[Dict[str, Any]] = [
    # Puras
    {"id": "#000000", "name": "Preto Puro",    "category": "Puras", "previewHex": "#000000", "isPure": True,  "minColors": 2, "matrix4x4": _solid_m("K")},
    {"id": "#FFFFFF", "name": "Branco Puro",   "category": "Puras", "previewHex": "#FFFFFF", "isPure": True,  "minColors": 2, "matrix4x4": _solid_m("W")},
    {"id": "#FF0000", "name": "Vermelho Puro", "category": "Puras", "previewHex": "#FF0000", "isPure": True,  "minColors": 3, "matrix4x4": _solid_m("R")},
    {"id": "#FFFF00", "name": "Amarelo Puro",  "category": "Puras", "previewHex": "#FFFF00", "isPure": True,  "minColors": 4, "matrix4x4": _solid_m("Y")},
    {"id": "#0055FF", "name": "Azul Puro",     "category": "Puras", "previewHex": "#0055FF", "isPure": True,  "minColors": 6, "matrix4x4": _solid_m("B")},
    {"id": "#00AA44", "name": "Verde Puro",    "category": "Puras", "previewHex": "#00AA44", "isPure": True,  "minColors": 6, "matrix4x4": _solid_m("G")},

    # Cinzas & Lousa (2+ cores — BW / BWR / BWRY)
    {"id": "tone:chalkboard", "name": "Lousa / Giz",   "category": "Cinzas & Lousa", "previewHex": "#202020", "isPure": False, "minColors": 2, "matrix4x4": _mix_m("K", "W", 12)},
    {"id": "tone:charcoal",   "name": "Cinza Grafite", "category": "Cinzas & Lousa", "previewHex": "#404040", "isPure": False, "minColors": 2, "matrix4x4": _mix_m("K", "W", 25)},
    {"id": "tone:gray-mid",   "name": "Cinza Médio",   "category": "Cinzas & Lousa", "previewHex": "#808080", "isPure": False, "minColors": 2, "matrix4x4": _mix_m("K", "W", 50)},
    {"id": "tone:gray-light", "name": "Cinza Claro",   "category": "Cinzas & Lousa", "previewHex": "#C0C0C0", "isPure": False, "minColors": 2, "matrix4x4": _mix_m("K", "W", 75)},
    {"id": "tone:ice",        "name": "Gelo Suave",    "category": "Cinzas & Lousa", "previewHex": "#E5E5E5", "isPure": False, "minColors": 2, "matrix4x4": _mix_m("K", "W", 87)},

    # Rosas & Vinho (3+ cores — BWR / BWRY)
    {"id": "tone:wine-dark",   "name": "Vinho Escuro",   "category": "Rosas & Vinho", "previewHex": "#800000", "isPure": False, "minColors": 3, "matrix4x4": _mix_m("K", "R", 50)},
    {"id": "tone:bordeaux",    "name": "Bordô Profundo", "category": "Rosas & Vinho", "previewHex": "#4A0000", "isPure": False, "minColors": 3, "matrix4x4": _mix_m("K", "R", 25)},
    {"id": "tone:crimson",     "name": "Carmesim",       "category": "Rosas & Vinho", "previewHex": "#BF0000", "isPure": False, "minColors": 3, "matrix4x4": _mix_m("K", "R", 75)},
    {"id": "tone:rose-vivid",  "name": "Rosa Oferta",    "category": "Rosas & Vinho", "previewHex": "#FF8080", "isPure": False, "minColors": 3, "matrix4x4": _mix_m("W", "R", 50)},
    {"id": "tone:rose-pastel", "name": "Rosa Pastel",    "category": "Rosas & Vinho", "previewHex": "#FFC0C0", "isPure": False, "minColors": 3, "matrix4x4": _mix_m("W", "R", 25)},

    # Quentes (4 cores — BWRY)
    {"id": "tone:orange-vivid", "name": "Laranja Vivo",     "category": "Quentes", "previewHex": "#FF8000", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("R", "Y", 50)},
    {"id": "tone:orange-burnt", "name": "Laranja Queimado", "category": "Quentes", "previewHex": "#FF4400", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("R", "Y", 25)},
    {"id": "tone:amber-gold",   "name": "Âmbar Dourado",    "category": "Quentes", "previewHex": "#FFBF00", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("R", "Y", 75)},
    {"id": "tone:coral",        "name": "Coral Varejo",     "category": "Quentes", "previewHex": "#FF6655", "isPure": False, "minColors": 4, "matrix4x4": [["R", "Y", "R", "W"], ["W", "R", "Y", "R"], ["R", "W", "R", "Y"], ["Y", "R", "W", "R"]]},
    {"id": "tone:peach",        "name": "Pêssego",          "category": "Quentes", "previewHex": "#FFCC80", "isPure": False, "minColors": 4, "matrix4x4": [["Y", "W", "R", "W"], ["W", "Y", "W", "Y"], ["R", "W", "Y", "W"], ["W", "Y", "W", "W"]]},
    {"id": "tone:cream-warm",   "name": "Creme Quente",     "category": "Quentes", "previewHex": "#FFF5B8", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("W", "Y", 25)},
    {"id": "tone:sun-soft",     "name": "Amarelo Suave",    "category": "Quentes", "previewHex": "#FFFF80", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("W", "Y", 50)},

    # Terrosos (4 cores — BWRY)
    {"id": "tone:coffee",     "name": "Marrom Café",  "category": "Terrosos", "previewHex": "#5C2E00", "isPure": False, "minColors": 4, "matrix4x4": [["K", "R", "K", "Y"], ["Y", "K", "R", "K"], ["K", "Y", "K", "R"], ["R", "K", "Y", "K"]]},
    {"id": "tone:terracotta", "name": "Terracota",    "category": "Terrosos", "previewHex": "#B54822", "isPure": False, "minColors": 4, "matrix4x4": [["R", "K", "R", "Y"], ["Y", "R", "W", "R"], ["K", "Y", "R", "K"], ["R", "W", "Y", "R"]]},
    {"id": "tone:ochre",      "name": "Ocre",         "category": "Terrosos", "previewHex": "#808000", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("K", "Y", 50)},
    {"id": "tone:olive-dark", "name": "Oliva Escuro", "category": "Terrosos", "previewHex": "#454500", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("K", "Y", 25)},
    {"id": "tone:mustard",    "name": "Mostarda",     "category": "Terrosos", "previewHex": "#C8B800", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("K", "Y", 75)},
    {"id": "tone:sand",       "name": "Areia",        "category": "Terrosos", "previewHex": "#D8D0A8", "isPure": False, "minColors": 4, "matrix4x4": [["W", "Y", "W", "K"], ["W", "W", "Y", "W"], ["Y", "W", "W", "W"], ["W", "K", "W", "Y"]]},
    {"id": "tone:vanilla",    "name": "Baunilha",     "category": "Terrosos", "previewHex": "#FFFBE0", "isPure": False, "minColors": 4, "matrix4x4": _mix_m("W", "Y", 12)},

    # Azuis, Verdes & Roxos (somente 6 Cores — Spectra 6)
    {"id": "tone:navy",     "name": "Azul Marinho",   "category": "Azuis & Verdes (6 Cores)", "previewHex": "#002B80", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("K", "B", 50)},
    {"id": "tone:sky-blue", "name": "Azul Céu",       "category": "Azuis & Verdes (6 Cores)", "previewHex": "#80AAFF", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("W", "B", 50)},
    {"id": "tone:ice-blue", "name": "Azul Gelo",      "category": "Azuis & Verdes (6 Cores)", "previewHex": "#BFD6FF", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("W", "B", 25)},
    {"id": "tone:teal",     "name": "Turquesa / Teal","category": "Azuis & Verdes (6 Cores)", "previewHex": "#0080A2", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("B", "G", 50)},
    {"id": "tone:forest",   "name": "Verde Floresta", "category": "Azuis & Verdes (6 Cores)", "previewHex": "#005522", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("K", "G", 50)},
    {"id": "tone:mint",     "name": "Verde Menta",    "category": "Azuis & Verdes (6 Cores)", "previewHex": "#80D5A2", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("W", "G", 50)},
    {"id": "tone:lime",     "name": "Verde Limão",    "category": "Azuis & Verdes (6 Cores)", "previewHex": "#80D522", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("G", "Y", 50)},
    {"id": "tone:purple",   "name": "Roxo / Violeta", "category": "Azuis & Verdes (6 Cores)", "previewHex": "#802B80", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("R", "B", 50)},
    {"id": "tone:lilac",    "name": "Lilás Suave",    "category": "Azuis & Verdes (6 Cores)", "previewHex": "#C095DF", "isPure": False, "minColors": 6, "matrix4x4": [["R", "W", "B", "W"], ["W", "B", "W", "R"], ["B", "W", "R", "W"], ["W", "R", "W", "B"]]},
    {"id": "tone:magenta",  "name": "Magenta Promo",  "category": "Azuis & Verdes (6 Cores)", "previewHex": "#C01555", "isPure": False, "minColors": 6, "matrix4x4": _mix_m("R", "B", 25)},
]

GONDOLTONE_BY_ID: Dict[str, Dict[str, Any]] = {t["id"].lower(): t for t in GONDOLTONE_PALETTE}
