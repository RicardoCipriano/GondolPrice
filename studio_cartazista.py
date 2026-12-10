"""Biblioteca Cartazista BR — 10 exemplos de cartazes e blocos de varejo brasileiro para etiquetas ESL."""
import copy
from typing import Any, Dict, List, Optional


def _adapt_color(hex_color: str, paleta: str) -> str:
    c = (hex_color or "#000000").upper()
    pal = (paleta or "BWRY").upper()
    if pal == "BW":
        if c in ("#FF0000", "#0000FF", "#00AA00"):
            return "#000000"
        if c == "#FFFF00":
            return "#FFFFFF"
    elif pal == "BWR":
        if c == "#FFFF00":
            return "#FFFFFF"
        if c in ("#0000FF", "#00AA00"):
            return "#FF0000"
    elif pal == "BWRY":
        if c == "#0000FF":
            return "#000000"
        if c == "#00AA00":
            return "#000000"
    return c


def _scale_block(blk: Dict[str, Any], sx: float, sy: float, paleta: str, idx: int) -> Dict[str, Any]:
    b = copy.deepcopy(blk)
    b["id"] = f"cz_{idx}_{b.get('type', 'blk')}"
    s_min = min(sx, sy)
    b["x"] = int(round(b.get("x", 0) * sx))
    b["y"] = int(round(b.get("y", 0) * sy))
    b["w"] = max(10, int(round(b.get("w", 40) * sx)))
    b["h"] = max(8, int(round(b.get("h", 20) * sy)))
    if "font_size" in b:
        b["font_size"] = max(7, int(round(b["font_size"] * s_min)))
    for wk in ("stroke_width", "border_width"):
        if wk in b and b[wk]:
            b[wk] = max(1, int(round(b[wk] * s_min)))
    for ck in ("color", "stroke_color", "border_color", "bg_color", "pill_bg", "pill_fg", "header_bg", "header_fg", "cartaz_shadow_color"):
        if ck in b and b[ck] and str(b[ck]).startswith("#"):
            b[ck] = _adapt_color(b[ck], paleta)
    return b


# Base de referencia: 400 x 300 (escala proporcionalmente para 4.2", 5.8", 7.3", 7.5", 10.2", etc.)
CARTAZISTA_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "cartaz_oferta_seta_br",
        "kind": "template",
        "title": "Cartaz Oferta Clássica",
        "subtitle": "Fundo amarelo + topo seta vermelha + preço R$",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "double_frame", "name": "Moldura Dupla Oferta", "x": 6, "y": 6, "w": 388, "h": 288, "color": "#FFFF00", "fill": True, "border_color": "#FF0000", "border_width": 3, "z": 1},
            {"type": "arrow_header", "name": "Topo Seta OFERTA", "x": 36, "y": 6, "w": 328, "h": 84, "color": "#FF0000", "fill": True, "tip_ratio": 0.34, "z": 2},
            {"type": "text", "name": "Título OFERTA", "x": 40, "y": 14, "w": 320, "h": 48, "text": "OFERTA", "font_family": "oferta_do_dia", "font_size": 44, "color": "#FFFFFF", "text_align": "center", "cartaz_shadow": True, "cartaz_shadow_color": "#000000", "z": 3},
            {"type": "text", "name": "Nome do Produto", "x": 20, "y": 98, "w": 360, "h": 54, "text": "CAFÉ TORRADO E MOÍDO 500G", "bind": "#pn", "font_family": "arial_black", "font_size": 21, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço Oferta", "x": 30, "y": 156, "w": 290, "h": 106, "bind": "#pp", "font_family": "impact", "font_size": 84, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "cartaz_shadow": True, "cartaz_shadow_color": "#000000", "z": 5},
            {"type": "text", "name": "Unidade", "x": 288, "y": 236, "w": 84, "h": 24, "text": "UND", "bind": "#pu", "font_family": "arial_black", "font_size": 16, "color": "#000000", "text_align": "center", "z": 6},
            {"type": "barcode", "name": "Código EAN", "x": 110, "y": 266, "w": 180, "h": 22, "bind": "#bc", "color": "#000000", "z": 7},
        ],
    },
    {
        "id": "cartaz_descontao_de_por",
        "kind": "template",
        "title": "Descontão De / Por",
        "subtitle": "Estilo Cometa • Preço riscado + POR R$ gigante",
        "tag": "Cartaz",
        "badge_color": "#000000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "arrow_header", "name": "Topo Descontão", "x": 0, "y": 0, "w": 400, "h": 88, "color": "#000000", "fill": True, "tip_ratio": 0.30, "z": 1},
            {"type": "text", "name": "Subtítulo Descontão", "x": 20, "y": 8, "w": 360, "h": 26, "text": "DESCONTÃO", "font_family": "arial_black", "font_size": 20, "color": "#FFFF00", "text_align": "center", "z": 2},
            {"type": "text", "name": "Marca / Campanha", "x": 20, "y": 32, "w": 360, "h": 34, "text": "SUPER OFERTAS", "font_family": "impact", "font_size": 28, "color": "#FFFFFF", "text_align": "center", "z": 3},
            {"type": "text", "name": "Produto", "x": 18, "y": 92, "w": 364, "h": 44, "text": "ARROZ BRANCO TIPO 1 5KG", "bind": "#pn", "font_family": "arial_black", "font_size": 19, "color": "#000000", "text_align": "left", "multiline": True, "z": 4},
            {"type": "text", "name": "Label DE", "x": 18, "y": 144, "w": 90, "h": 22, "text": "DE R$", "font_family": "arial_black", "font_size": 15, "color": "#000000", "text_align": "left", "z": 5},
            {"type": "number", "name": "Preço Anterior", "x": 18, "y": 164, "w": 96, "h": 32, "bind": "#pop", "font_family": "arial_black", "font_size": 24, "color": "#000000", "show_rs": False, "strike": True, "z": 6},
            {"type": "text", "name": "Label POR R$", "x": 18, "y": 204, "w": 96, "h": 28, "text": "POR R$", "font_family": "arial_black", "font_size": 18, "color": "#FF0000", "text_align": "left", "z": 7},
            {"type": "number", "name": "Preço Promocional", "x": 114, "y": 140, "w": 270, "h": 112, "bind": "#pp", "font_family": "impact", "font_size": 92, "color": "#FF0000", "show_rs": False, "cartaz_italic": True, "cartaz_shadow": True, "cartaz_shadow_color": "#000000", "z": 8},
            {"type": "wave_footer", "name": "Rodapé Curvo Loja", "x": 0, "y": 244, "w": 400, "h": 56, "color": "#FFFFFF", "fill": True, "border_color": "#000000", "border_width": 2, "z": 9},
            {"type": "text", "name": "Slogan Rodapé", "x": 96, "y": 266, "w": 292, "h": 26, "text": "O menor preço da região pra você!", "font_family": "arial_black", "font_size": 13, "color": "#000000", "text_align": "right", "z": 10},
        ],
    },
    {
        "id": "cartaz_super_oferta_explosao",
        "kind": "template",
        "title": "Super Oferta Explosão",
        "subtitle": "Fundo vermelho + estrela branca central gigante",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FF0000",
        "blocks": [
            {"type": "text", "name": "Título Super Oferta", "x": 16, "y": 12, "w": 368, "h": 42, "text": "SUPER OFERTA", "font_family": "impact", "font_size": 36, "color": "#FFFFFF", "text_align": "center", "z": 1},
            {"type": "line", "name": "Divisor Superior", "x": 70, "y": 56, "w": 260, "h": 6, "color": "#000000", "orientation": "horizontal", "stroke_width": 3, "z": 2},
            {"type": "starburst", "name": "Explosão Branca Preço", "x": 44, "y": 64, "w": 312, "h": 182, "color": "#FFFFFF", "fill": True, "border_color": "#000000", "border_width": 2, "points": 28, "z": 3},
            {"type": "number", "name": "Preço Central", "x": 86, "y": 108, "w": 228, "h": 92, "bind": "#pp", "font_family": "impact", "font_size": 74, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "z": 4},
            {"type": "text", "name": "Descrição Produto", "x": 20, "y": 248, "w": 360, "h": 24, "text": "AZEITE EXTRA VIRGEM 500ML", "bind": "#pn", "font_family": "arial_black", "font_size": 15, "color": "#FFFFFF", "text_align": "center", "z": 5},
            {"type": "text", "name": "Texto Rodapé", "x": 20, "y": 274, "w": 360, "h": 18, "text": "Oferta válida enquanto durar o estoque", "font_family": "arial_bold", "font_size": 10, "color": "#FFFFFF", "text_align": "center", "z": 6},
        ],
    },
    {
        "id": "cartaz_black_friday_pincel",
        "kind": "template",
        "title": "Black Friday Pincelado",
        "subtitle": "Topo preto rasgado + tag inclinada + corpo amarelo",
        "tag": "Cartaz",
        "badge_color": "#000000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "brush_top", "name": "Topo Pincelado Preto", "x": 0, "y": 0, "w": 400, "h": 96, "color": "#000000", "fill": True, "brush_amp": 0.24, "z": 1},
            {"type": "rect", "name": "Borda Tag Black", "x": 64, "y": 12, "w": 272, "h": 62, "color": "#000000", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 2},
            {"type": "text", "name": "BLACK FRIDAY", "x": 70, "y": 18, "w": 260, "h": 50, "text": "BLACK FRIDAY", "font_family": "rubik_distressed", "font_size": 30, "color": "#FFFFFF", "text_align": "center", "z": 3},
            {"type": "text", "name": "Produto Black", "x": 22, "y": 102, "w": 356, "h": 46, "text": "WHISKY ESCOCÊS 12 ANOS 1L", "bind": "#pn", "font_family": "arial_black", "font_size": 19, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço Black", "x": 36, "y": 154, "w": 328, "h": 98, "bind": "#pp", "font_family": "impact", "font_size": 84, "color": "#000000", "show_rs": True, "style_mode": "rs_pill", "pill_bg": "#000000", "pill_fg": "#FFFF00", "z": 5},
            {"type": "rect", "name": "Faixa Rodapé Black", "x": 0, "y": 262, "w": 400, "h": 38, "color": "#000000", "fill": True, "z": 6},
            {"type": "text", "name": "Limite Black", "x": 16, "y": 269, "w": 368, "h": 24, "text": "LIMITE 3 UNIDADES POR CLIENTE", "font_family": "arial_black", "font_size": 13, "color": "#FFFF00", "text_align": "center", "z": 7},
        ],
    },
    {
        "id": "cartaz_super_oferta_logo",
        "kind": "template",
        "title": "Super Oferta + Espaço Logo",
        "subtitle": "Topo vermelho + selo circular para logo da loja",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "diagonal", "name": "Topo Vermelho Inclinado", "x": 0, "y": 0, "w": 400, "h": 88, "color": "#FF0000", "fill": True, "slant": -0.14, "z": 1},
            {"type": "text", "name": "Badge SUPER", "x": 70, "y": 8, "w": 110, "h": 24, "text": "SUPER", "font_family": "arial_black", "font_size": 16, "color": "#FFFF00", "text_align": "center", "z": 2},
            {"type": "text", "name": "Título OFERTA", "x": 16, "y": 28, "w": 244, "h": 48, "text": "OFERTA!", "font_family": "impact", "font_size": 40, "color": "#FFFFFF", "text_align": "center", "z": 3},
            {"type": "circle", "name": "Espaço Logo Loja", "x": 282, "y": 8, "w": 96, "h": 96, "color": "#FFFFFF", "fill": True, "border_color": "#FF0000", "border_width": 3, "z": 4},
            {"type": "text", "name": "Texto Logo", "x": 292, "y": 32, "w": 76, "h": 48, "text": "SUA\nLOGO", "font_family": "arial_black", "font_size": 15, "color": "#000000", "text_align": "center", "multiline": True, "z": 5},
            {"type": "text", "name": "Produto", "x": 20, "y": 110, "w": 360, "h": 46, "text": "REFRIGERANTE COLA PET 2L", "bind": "#pn", "font_family": "arial_black", "font_size": 19, "color": "#000000", "text_align": "left", "multiline": True, "z": 6},
            {"type": "number", "name": "Preço Oferta", "x": 40, "y": 162, "w": 320, "h": 96, "bind": "#pp", "font_family": "impact", "font_size": 82, "color": "#000000", "show_rs": True, "style_mode": "rs_pill", "pill_bg": "#FF0000", "pill_fg": "#FFFFFF", "z": 7},
            {"type": "wave_footer", "name": "Onda Vermelha Base", "x": 0, "y": 260, "w": 400, "h": 40, "color": "#FF0000", "fill": True, "z": 8},
        ],
    },
    {
        "id": "cartaz_hortifruti_manual",
        "kind": "template",
        "title": "Hortifrúti / Açougue Manual",
        "subtitle": "Cartaz de setor com destaque KG e validade",
        "tag": "Cartaz",
        "badge_color": "#00AA00",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFFFF",
        "blocks": [
            {"type": "rect", "name": "Topo Setor Verde", "x": 0, "y": 0, "w": 400, "h": 54, "color": "#00AA00", "fill": True, "z": 1},
            {"type": "text", "name": "Título Setor", "x": 16, "y": 10, "w": 240, "h": 34, "text": "HORTIFRÚTI FRESCO", "font_family": "impact", "font_size": 24, "color": "#FFFFFF", "text_align": "left", "z": 2},
            {"type": "badge", "name": "Selo Hoje", "x": 274, "y": 12, "w": 112, "h": 30, "text": "SO HOJE", "bg_color": "#FFFF00", "color": "#000000", "style": "pill", "z": 3},
            {"type": "rect", "name": "Faixa Amarela Preço", "x": 12, "y": 64, "w": 376, "h": 192, "color": "#FFFF00", "fill": True, "border_color": "#000000", "border_width": 2, "z": 4},
            {"type": "text", "name": "Produto Hortifrúti", "x": 24, "y": 74, "w": 352, "h": 46, "text": "TOMATE ITALIANO SELECIONADO", "bind": "#pn", "font_family": "arial_black", "font_size": 20, "color": "#000000", "text_align": "center", "multiline": True, "z": 5},
            {"type": "number", "name": "Preço KG", "x": 36, "y": 126, "w": 276, "h": 108, "bind": "#pp", "font_family": "impact", "font_size": 86, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "z": 6},
            {"type": "text", "name": "Unidade KG", "x": 310, "y": 202, "w": 66, "h": 28, "text": "KG", "bind": "#pu", "font_family": "arial_black", "font_size": 20, "color": "#000000", "text_align": "center", "z": 7},
            {"type": "text", "name": "Origem / Origem BR", "x": 16, "y": 264, "w": 220, "h": 24, "text": "Produção Nacional Selecionada", "bind": "#po", "font_family": "arial_bold", "font_size": 12, "color": "#000000", "text_align": "left", "z": 8},
            {"type": "barcode", "name": "Código Balança", "x": 246, "y": 262, "w": 140, "h": 26, "bind": "#bc", "color": "#000000", "z": 9},
        ],
    },
    {
        "id": "cartaz_carrinho_oferta",
        "kind": "template",
        "title": "Carrinho OFERTA!",
        "subtitle": "Carrinho amarelo vazado (fundo branco tratado)",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_mode": "image",
        "bg_image": "/assets/cartaz_carrinho_oferta.png",
        "bg_color": "#FFFFFF",
        "blocks": [
            {"type": "text", "name": "Produto Carrinho", "x": 68, "y": 116, "w": 244, "h": 46, "text": "LEITE INTEGRAL 1L", "bind": "#pn", "font_family": "arial_black", "font_size": 18, "color": "#000000", "text_align": "center", "multiline": True, "z": 5},
            {"type": "number", "name": "Preço Carrinho", "x": 64, "y": 162, "w": 252, "h": 76, "bind": "#pp", "font_family": "impact", "font_size": 68, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "cartaz_shadow": True, "cartaz_shadow_color": "#000000", "z": 6},
        ],
    },
    {
        "id": "cartaz_dia_de_feira",
        "kind": "template",
        "title": "Hoje é Dia de Feira",
        "subtitle": "Borda verde + pincel manual + preço KG",
        "tag": "Cartaz",
        "badge_color": "#00AA00",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "rect", "name": "Borda Verde Feira", "x": 0, "y": 0, "w": 400, "h": 300, "color": "#FFFF00", "fill": True, "border_color": "#00AA00", "border_width": 8, "z": 1},
            {"type": "text", "name": "Título Dia de Feira", "x": 16, "y": 12, "w": 368, "h": 48, "text": "Hoje é Dia de Feira", "font_family": "caveat_brush", "font_size": 38, "color": "#00AA00", "text_align": "center", "z": 2},
            {"type": "text", "name": "Produto Feira", "x": 20, "y": 72, "w": 360, "h": 54, "text": "MAMÃO PAPAYA", "bind": "#pn", "font_family": "oferta_do_dia", "font_size": 40, "color": "#000000", "text_align": "center", "z": 3},
            {"type": "number", "name": "Preço Feira", "x": 40, "y": 136, "w": 276, "h": 118, "bind": "#pp", "font_family": "oferta_do_dia", "font_size": 94, "color": "#FF0000", "show_rs": False, "cartaz_italic": True, "z": 4},
            {"type": "text", "name": "Unidade KG", "x": 312, "y": 218, "w": 64, "h": 34, "text": "kg", "bind": "#pu", "font_family": "caveat_brush", "font_size": 28, "color": "#000000", "text_align": "center", "z": 5},
        ],
    },
    {
        "id": "cartaz_oferta_dia_moldura",
        "kind": "template",
        "title": "Oferta do Dia + Moldura",
        "subtitle": "Amarelo clássico + moldura vermelha + sublinhado",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "rect", "name": "Moldura Vermelha", "x": 10, "y": 10, "w": 380, "h": 280, "color": "#FFFF00", "fill": True, "border_color": "#FF0000", "border_width": 4, "z": 1},
            {"type": "text", "name": "Título OFERTA DO DIA", "x": 24, "y": 24, "w": 352, "h": 48, "text": "OFERTA DO DIA", "font_family": "impact", "font_size": 42, "color": "#FF0000", "text_align": "center", "z": 2},
            {"type": "line", "name": "Linha Título", "x": 34, "y": 74, "w": 332, "h": 6, "color": "#FF0000", "orientation": "horizontal", "stroke_width": 4, "z": 3},
            {"type": "text", "name": "Produto", "x": 24, "y": 92, "w": 352, "h": 54, "text": "FEIJÃO CARIOCA 1KG", "bind": "#pn", "font_family": "arial_black", "font_size": 22, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço", "x": 36, "y": 156, "w": 328, "h": 112, "bind": "#pp", "font_family": "impact", "font_size": 88, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 5},
        ],
    },
    {
        "id": "cartaz_oferta_imperdivel",
        "kind": "template",
        "title": "Oferta Imperdível",
        "subtitle": "Topo vermelho + letra script + quadro amarelo",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FF0000",
        "blocks": [
            {"type": "text", "name": "Topo OFERTA", "x": 16, "y": 6, "w": 368, "h": 56, "text": "OFERTA", "font_family": "impact", "font_size": 52, "color": "#FFFFFF", "text_align": "center", "z": 1},
            {"type": "text", "name": "Subtítulo Imperdível", "x": 96, "y": 48, "w": 288, "h": 34, "text": "Imperdível", "font_family": "caveat_brush", "font_size": 30, "color": "#FFFFFF", "text_align": "right", "cartaz_shadow": True, "cartaz_shadow_color": "#FF0000", "z": 2},
            {"type": "rect", "name": "Corpo Amarelo", "x": 12, "y": 84, "w": 376, "h": 204, "color": "#FFFF00", "fill": True, "border_radius": 12, "z": 3},
            {"type": "text", "name": "Produto", "x": 24, "y": 98, "w": 352, "h": 52, "text": "ÓLEO DE SOJA 900ML", "bind": "#pn", "font_family": "arial_black", "font_size": 21, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço", "x": 36, "y": 158, "w": 328, "h": 112, "bind": "#pp", "font_family": "impact", "font_size": 88, "color": "#000000", "show_rs": True, "style_mode": "rs_pill", "pill_bg": "#FF0000", "pill_fg": "#FFFFFF", "cartaz_italic": True, "z": 5},
        ],
    },
    {
        "id": "cartaz_estrela_amarela_oferta",
        "kind": "template",
        "title": "Estrela Amarela + Oval",
        "subtitle": "Fundo branco limpo + explosão amarela e borda vermelha",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFFFF",
        "blocks": [
            {"type": "starburst", "name": "Estrela Amarela", "x": 12, "y": 54, "w": 376, "h": 236, "color": "#FFFF00", "fill": True, "border_color": "#FF0000", "border_width": 3, "points": 24, "z": 1},
            {"type": "circle", "name": "Oval OFERTA", "x": 86, "y": 8, "w": 228, "h": 68, "color": "#FF0000", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 2},
            {"type": "text", "name": "Título OFERTA", "x": 96, "y": 20, "w": 208, "h": 44, "text": "OFERTA", "font_family": "knewave", "font_size": 34, "color": "#FFFF00", "text_align": "center", "z": 3},
            {"type": "text", "name": "Produto", "x": 64, "y": 106, "w": 272, "h": 44, "text": "MACARRÃO ESPAGUETE 500G", "bind": "#pn", "font_family": "arial_black", "font_size": 16, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço", "x": 76, "y": 150, "w": 248, "h": 92, "bind": "#pp", "font_family": "impact", "font_size": 74, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 5},
        ],
    },
    {
        "id": "cartaz_promocao_valida_ate",
        "kind": "template",
        "title": "Promoção Oferta do Dia",
        "subtitle": "Topo vermelho angular + selo validade no rodapé",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "arrow_header", "name": "Topo Promoção", "x": 0, "y": 0, "w": 400, "h": 106, "color": "#FF0000", "fill": True, "tip_ratio": 0.24, "z": 1},
            {"type": "text", "name": "Subtítulo Promoção", "x": 20, "y": 6, "w": 360, "h": 18, "text": "» P R O M O Ç Ã O «", "font_family": "arial_black", "font_size": 11, "color": "#FFFFFF", "text_align": "center", "z": 2},
            {"type": "text", "name": "Título OFERTA", "x": 20, "y": 24, "w": 360, "h": 36, "text": "OFERTA", "font_family": "impact", "font_size": 34, "color": "#FFFFFF", "text_align": "center", "z": 3},
            {"type": "text", "name": "Título DO DIA", "x": 20, "y": 58, "w": 360, "h": 30, "text": "DO DIA", "font_family": "impact", "font_size": 26, "color": "#FFFF00", "text_align": "center", "z": 4},
            {"type": "text", "name": "Produto", "x": 20, "y": 112, "w": 360, "h": 44, "text": "LARANJA BAHIA KG", "bind": "#pn", "font_family": "arial_black", "font_size": 21, "color": "#FF0000", "text_align": "center", "cartaz_italic": True, "multiline": True, "z": 5},
            {"type": "number", "name": "Preço", "x": 36, "y": 156, "w": 328, "h": 98, "bind": "#pp", "font_family": "impact", "font_size": 86, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 6},
            {"type": "rect", "name": "Faixa Validade", "x": 64, "y": 264, "w": 272, "h": 24, "color": "#FF0000", "fill": True, "border_radius": 4, "z": 7},
            {"type": "text", "name": "Texto Validade", "x": 70, "y": 268, "w": 260, "h": 16, "text": "OFERTA VÁLIDA ATÉ DURAR O ESTOQUE", "font_family": "arial_bold", "font_size": 10, "color": "#FFFFFF", "text_align": "center", "z": 8},
        ],
    },
    {
        "id": "cartaz_promocao_seta_explosao",
        "kind": "template",
        "title": "Promoção + Explosão Branca",
        "subtitle": "Seta vermelha PROMOÇÃO + estrela branca borda vermelha",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "arrow_header", "name": "Topo Promoção", "x": 0, "y": 0, "w": 400, "h": 88, "color": "#FF0000", "fill": True, "tip_ratio": 0.30, "z": 1},
            {"type": "text", "name": "Título PROMOÇÃO", "x": 20, "y": 12, "w": 360, "h": 46, "text": "PROMOÇÃO", "font_family": "impact", "font_size": 42, "color": "#FFFF00", "text_align": "center", "z": 2},
            {"type": "starburst", "name": "Explosão Branca", "x": 22, "y": 86, "w": 356, "h": 202, "color": "#FFFFFF", "fill": True, "border_color": "#FF0000", "border_width": 3, "points": 28, "z": 3},
            {"type": "text", "name": "Produto", "x": 74, "y": 124, "w": 252, "h": 36, "text": "SABÃO EM PÓ 1,6KG", "bind": "#pn", "font_family": "arial_black", "font_size": 16, "color": "#000000", "text_align": "center", "z": 4},
            {"type": "number", "name": "Preço", "x": 78, "y": 162, "w": 244, "h": 86, "bind": "#pp", "font_family": "impact", "font_size": 70, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 5},
        ],
    },
    {
        "id": "cartaz_promocao_de_por_linhas",
        "kind": "template",
        "title": "Promoção De: R$ / Por: R$",
        "subtitle": "Cartaz clássico de loja com linhas De / Por",
        "tag": "Cartaz",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "bg_color": "#FFFF00",
        "blocks": [
            {"type": "rect", "name": "Topo Promoção", "x": 0, "y": 0, "w": 400, "h": 74, "color": "#FF0000", "fill": True, "z": 1},
            {"type": "text", "name": "Título PROMOÇÃO", "x": 16, "y": 12, "w": 368, "h": 50, "text": "PROMOÇÃO", "font_family": "impact", "font_size": 46, "color": "#FFFF00", "text_align": "center", "z": 2},
            {"type": "text", "name": "Produto", "x": 20, "y": 82, "w": 360, "h": 34, "text": "DETERGENTE LÍQUIDO 500ML", "bind": "#pn", "font_family": "arial_black", "font_size": 18, "color": "#000000", "text_align": "left", "z": 3},
            {"type": "text", "name": "Label De:", "x": 20, "y": 122, "w": 64, "h": 24, "text": "De:", "font_family": "arial_bold", "font_size": 16, "color": "#FF0000", "text_align": "left", "z": 4},
            {"type": "number", "name": "Preço De", "x": 20, "y": 144, "w": 356, "h": 42, "bind": "#pop", "font_family": "oferta_do_dia", "font_size": 34, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "z": 5},
            {"type": "line", "name": "Linha De", "x": 86, "y": 186, "w": 292, "h": 4, "color": "#FF0000", "orientation": "horizontal", "stroke_width": 3, "z": 6},
            {"type": "text", "name": "Label Por:", "x": 20, "y": 196, "w": 64, "h": 24, "text": "Por:", "font_family": "arial_bold", "font_size": 16, "color": "#FF0000", "text_align": "left", "z": 7},
            {"type": "number", "name": "Preço Por", "x": 20, "y": 216, "w": 356, "h": 66, "bind": "#pp", "font_family": "oferta_do_dia", "font_size": 58, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "z": 8},
            {"type": "line", "name": "Linha Por", "x": 86, "y": 284, "w": 292, "h": 4, "color": "#FF0000", "orientation": "horizontal", "stroke_width": 3, "z": 9},
        ],
    },
    {
        "id": "cartaz_hf_estrela_verde",
        "kind": "template",
        "title": "Hortifrúti: Estrela Verde",
        "subtitle": "Fundo branco + explosão amarela borda verde + oval",
        "tag": "Cartaz",
        "badge_color": "#00AA00",
        "min_hint": "4.2\"+ (6C)",
        "bg_color": "#FFFFFF",
        "blocks": [
            {"type": "starburst", "name": "Estrela Hortifrúti", "x": 12, "y": 54, "w": 376, "h": 236, "color": "#FFFF00", "fill": True, "border_color": "#00AA00", "border_width": 3, "points": 24, "z": 1},
            {"type": "circle", "name": "Oval HORTIFRUTI", "x": 76, "y": 8, "w": 248, "h": 68, "color": "#00AA00", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 2},
            {"type": "text", "name": "Título HORTIFRUTI", "x": 86, "y": 22, "w": 228, "h": 40, "text": "HORTIFRUTI", "font_family": "impact", "font_size": 32, "color": "#FFFF00", "text_align": "center", "z": 3},
            {"type": "text", "name": "Produto", "x": 64, "y": 108, "w": 272, "h": 42, "text": "MAÇÃ GALA NACIONAL KG", "bind": "#pn", "font_family": "arial_black", "font_size": 16, "color": "#000000", "text_align": "center", "multiline": True, "z": 4},
            {"type": "number", "name": "Preço", "x": 78, "y": 152, "w": 244, "h": 92, "bind": "#pp", "font_family": "impact", "font_size": 74, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 5},
        ],
    },
    {
        "id": "cartaz_hf_estrela_frutas",
        "kind": "template",
        "title": "Hortifrúti: Estrela + Frutas",
        "subtitle": "Estrela amarela e verde com ilustração de frutas",
        "tag": "Cartaz",
        "badge_color": "#00AA00",
        "min_hint": "4.2\"+ (6C)",
        "bg_mode": "image",
        "bg_image": "/assets/cartaz_hf_estrela_frutas.png",
        "bg_color": "#FFFFFF",
        "blocks": [
            {"type": "text", "name": "Produto Frutas", "x": 68, "y": 126, "w": 264, "h": 38, "text": "MELÃO AMARELO KG", "bind": "#pn", "font_family": "arial_black", "font_size": 17, "color": "#000000", "text_align": "center", "multiline": True, "z": 5},
            {"type": "number", "name": "Preço Frutas", "x": 76, "y": 164, "w": 248, "h": 82, "bind": "#pp", "font_family": "impact", "font_size": 68, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "cartaz_shadow": True, "cartaz_shadow_color": "#000000", "z": 6},
        ],
    },
    # --- 4 BLOCOS AVULSOS CARTAZISTA BR ---
    {
        "id": "bloco_topo_seta_oferta",
        "kind": "block_group",
        "title": "Bloco: Topo Seta OFERTA",
        "subtitle": "Insere faixa seta vermelha + título branco",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "Qualquer",
        "blocks": [
            {"type": "arrow_header", "name": "Seta OFERTA", "x": 24, "y": 6, "w": 352, "h": 78, "color": "#FF0000", "fill": True, "tip_ratio": 0.34, "z": 20},
            {"type": "text", "name": "Texto OFERTA", "x": 30, "y": 12, "w": 340, "h": 44, "text": "OFERTA", "font_family": "impact", "font_size": 38, "color": "#FFFFFF", "text_align": "center", "z": 21},
        ],
    },
    {
        "id": "bloco_de_por_cartazista",
        "kind": "block_group",
        "title": "Bloco: Preço DE / POR",
        "subtitle": "Insere De R$ riscado (#pop) + Por R$ (#pp)",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "text", "name": "Label DE R$", "x": 20, "y": 120, "w": 90, "h": 20, "text": "DE R$", "font_family": "arial_black", "font_size": 14, "color": "#000000", "text_align": "left", "z": 20},
            {"type": "number", "name": "Preço DE", "x": 20, "y": 140, "w": 94, "h": 30, "bind": "#pop", "font_family": "arial_black", "font_size": 22, "color": "#000000", "show_rs": False, "strike": True, "z": 21},
            {"type": "text", "name": "Label POR R$", "x": 20, "y": 176, "w": 94, "h": 24, "text": "POR R$", "font_family": "arial_black", "font_size": 17, "color": "#FF0000", "text_align": "left", "z": 22},
            {"type": "number", "name": "Preço POR", "x": 116, "y": 120, "w": 260, "h": 100, "bind": "#pp", "font_family": "impact", "font_size": 82, "color": "#FF0000", "show_rs": False, "z": 23},
        ],
    },
    {
        "id": "bloco_explosao_preco",
        "kind": "block_group",
        "title": "Bloco: Explosão de Preço",
        "subtitle": "Estrela 28 pontas branca + preço central",
        "tag": "Bloco",
        "badge_color": "#000000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "starburst", "name": "Explosão Cartaz", "x": 60, "y": 64, "w": 280, "h": 168, "color": "#FFFFFF", "fill": True, "border_color": "#FF0000", "border_width": 2, "points": 28, "z": 20},
            {"type": "number", "name": "Preço Explosão", "x": 96, "y": 106, "w": 208, "h": 84, "bind": "#pp", "font_family": "impact", "font_size": 68, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "z": 21},
        ],
    },
    {
        "id": "bloco_rodape_curvo",
        "kind": "block_group",
        "title": "Bloco: Rodapé Curvo + Slogan",
        "subtitle": "Divisor em curva inferior para marca/frase",
        "tag": "Bloco",
        "badge_color": "#000000",
        "min_hint": "Qualquer",
        "blocks": [
            {"type": "wave_footer", "name": "Rodapé Curvo", "x": 0, "y": 244, "w": 400, "h": 56, "color": "#000000", "fill": True, "z": 20},
            {"type": "text", "name": "Slogan Loja", "x": 86, "y": 268, "w": 300, "h": 24, "text": "Economia todos os dias pra você!", "font_family": "arial_black", "font_size": 13, "color": "#FFFFFF", "text_align": "right", "z": 21},
        ],
    },
    {
        "id": "bloco_topo_black_pincel",
        "kind": "block_group",
        "title": "Bloco: Topo Pincelado (Black)",
        "subtitle": "Faixa rasgada + moldura amarela + texto editável",
        "tag": "Bloco",
        "badge_color": "#000000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "brush_top", "name": "Topo Pincelado", "x": 0, "y": 0, "w": 400, "h": 90, "color": "#000000", "fill": True, "brush_amp": 0.24, "z": 20},
            {"type": "rect", "name": "Borda Tag Topo", "x": 58, "y": 10, "w": 284, "h": 56, "color": "#000000", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 21},
            {"type": "text", "name": "Título Pincelado", "x": 66, "y": 16, "w": 268, "h": 44, "text": "BLACK FRIDAY", "font_family": "rubik_distressed", "font_size": 28, "color": "#FFFFFF", "text_align": "center", "z": 22},
        ],
    },
    {
        "id": "bloco_topo_setor_so_hoje",
        "kind": "block_group",
        "title": "Bloco: Topo Setor + SÓ HOJE",
        "subtitle": "Faixa de setor + selo SÓ HOJE independentes",
        "tag": "Bloco",
        "badge_color": "#00AA00",
        "min_hint": "Qualquer",
        "blocks": [
            {"type": "rect", "name": "Faixa Setor", "x": 0, "y": 0, "w": 400, "h": 50, "color": "#00AA00", "fill": True, "z": 20},
            {"type": "text", "name": "Nome do Setor", "x": 16, "y": 10, "w": 244, "h": 30, "text": "AÇOUGUE ESPECIAL", "font_family": "impact", "font_size": 24, "color": "#FFFFFF", "text_align": "left", "z": 21},
            {"type": "badge", "name": "Selo Só Hoje", "x": 274, "y": 10, "w": 112, "h": 30, "text": "SO HOJE", "bg_color": "#FFFF00", "color": "#000000", "style": "pill", "z": 22},
        ],
    },
    {
        "id": "bloco_oval_oferta",
        "kind": "block_group",
        "title": "Bloco: Oval OFERTA (Topo)",
        "subtitle": "Selo oval vermelho para encaixar sobre estrela",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "circle", "name": "Fundo Oval OFERTA", "x": 86, "y": 8, "w": 228, "h": 64, "color": "#FF0000", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 20},
            {"type": "text", "name": "Texto Oval OFERTA", "x": 98, "y": 18, "w": 204, "h": 42, "text": "OFERTA", "font_family": "knewave", "font_size": 34, "color": "#FFFF00", "text_align": "center", "z": 21},
        ],
    },
    {
        "id": "bloco_leve_x_pague_y",
        "kind": "block_group",
        "title": "Bloco: Leve X Pague Y",
        "subtitle": "Combo 2 cores com chamada + preço #vp",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "rect", "name": "Caixa Combo", "x": 20, "y": 110, "w": 360, "h": 116, "color": "#FFFFFF", "fill": True, "border_color": "#FF0000", "border_width": 3, "border_radius": 8, "z": 20},
            {"type": "rect", "name": "Topo Combo", "x": 20, "y": 110, "w": 360, "h": 34, "color": "#FF0000", "fill": True, "z": 21},
            {"type": "text", "name": "Chamada Leve/Pague", "x": 28, "y": 115, "w": 344, "h": 24, "text": "LEVE 3  •  PAGUE 2", "font_family": "impact", "font_size": 21, "color": "#FFFFFF", "text_align": "center", "z": 22},
            {"type": "text", "name": "Subtítulo Combo", "x": 32, "y": 152, "w": 124, "h": 54, "text": "NA COMPRA DE 3 UN. CADA SAI:", "font_family": "arial_bold", "font_size": 12, "color": "#000000", "text_align": "left", "multiline": True, "z": 23},
            {"type": "number", "name": "Preço Combo (#vp)", "x": 158, "y": 148, "w": 210, "h": 70, "bind": "#vp", "font_family": "impact", "font_size": 58, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 24},
        ],
    },
    {
        "id": "bloco_preco_clube_app",
        "kind": "block_group",
        "title": "Bloco: Preço Clube / App",
        "subtitle": "Compara preço normal (#pp) vs clube (#vp)",
        "tag": "Bloco",
        "badge_color": "#000000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "rect", "name": "Fundo Normal", "x": 18, "y": 120, "w": 174, "h": 110, "color": "#FFFFFF", "fill": True, "border_color": "#000000", "border_width": 2, "z": 20},
            {"type": "text", "name": "Label Normal", "x": 24, "y": 126, "w": 162, "h": 22, "text": "PREÇO NORMAL", "font_family": "arial_black", "font_size": 12, "color": "#000000", "text_align": "center", "z": 21},
            {"type": "number", "name": "Preço Normal (#pp)", "x": 24, "y": 154, "w": 162, "h": 66, "bind": "#pp", "font_family": "impact", "font_size": 48, "color": "#000000", "show_rs": True, "style_mode": "rs_solid", "z": 22},
            {"type": "rect", "name": "Fundo Clube", "x": 202, "y": 120, "w": 180, "h": 110, "color": "#FFFF00", "fill": True, "border_color": "#FF0000", "border_width": 3, "z": 23},
            {"type": "rect", "name": "Topo Clube", "x": 202, "y": 120, "w": 180, "h": 26, "color": "#FF0000", "fill": True, "z": 24},
            {"type": "text", "name": "Label Clube", "x": 206, "y": 124, "w": 172, "h": 18, "text": "PREÇO CLUBE / APP", "font_family": "arial_black", "font_size": 11, "color": "#FFFFFF", "text_align": "center", "z": 25},
            {"type": "number", "name": "Preço Clube (#vp)", "x": 208, "y": 152, "w": 168, "h": 70, "bind": "#vp", "font_family": "impact", "font_size": 54, "color": "#FF0000", "show_rs": True, "style_mode": "rs_solid", "cartaz_italic": True, "z": 26},
        ],
    },
    {
        "id": "bloco_faixa_validade_limite",
        "kind": "block_group",
        "title": "Bloco: Faixa Validade / Limite",
        "subtitle": "Barra inferior contrastada com aviso editável",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "Qualquer",
        "blocks": [
            {"type": "rect", "name": "Fundo Faixa Validade", "x": 16, "y": 258, "w": 368, "h": 28, "color": "#FF0000", "fill": True, "border_radius": 4, "z": 20},
            {"type": "text", "name": "Texto Validade / Limite", "x": 24, "y": 263, "w": 352, "h": 18, "text": "OFERTA VÁLIDA ENQUANTO DURAR O ESTOQUE", "font_family": "arial_bold", "font_size": 11, "color": "#FFFFFF", "text_align": "center", "z": 21},
        ],
    },
    {
        "id": "bloco_moldura_dupla",
        "kind": "block_group",
        "title": "Bloco: Moldura Dupla Cartaz",
        "subtitle": "Borda dupla transparente (não cobre o fundo)",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "Qualquer",
        "blocks": [
            {"type": "double_frame", "name": "Moldura Dupla Cartaz", "x": 6, "y": 6, "w": 388, "h": 288, "color": "#FF0000", "border_color": "#FF0000", "border_width": 3, "outline_only": True, "bg_transparent": True, "z": 18},
        ],
    },
    {
        "id": "bloco_selo_canto_desconto",
        "kind": "block_group",
        "title": "Bloco: Selo Circular Canto",
        "subtitle": "Círculo destacado para desconto % ou logo",
        "tag": "Bloco",
        "badge_color": "#FF0000",
        "min_hint": "4.2\"+",
        "blocks": [
            {"type": "circle", "name": "Círculo Destaque", "x": 286, "y": 12, "w": 96, "h": 96, "color": "#FF0000", "fill": True, "border_color": "#FFFF00", "border_width": 3, "z": 20},
            {"type": "text", "name": "Texto Selo Canto", "x": 296, "y": 34, "w": 76, "h": 52, "text": "-30%\nOFF", "font_family": "impact", "font_size": 24, "color": "#FFFFFF", "text_align": "center", "multiline": True, "z": 21},
        ],
    },
]


def list_cartazista_items() -> List[Dict[str, Any]]:
    return [
        {
            "id": item["id"],
            "kind": item["kind"],
            "title": item["title"],
            "subtitle": item["subtitle"],
            "tag": item["tag"],
            "badge_color": item["badge_color"],
            "min_hint": item["min_hint"],
            "blocks_count": len(item["blocks"]),
        }
        for item in CARTAZISTA_CATALOG
    ]


def build_cartazista_item(item_id: str, width: int, height: int, paleta: str, model_code: str = "") -> Optional[Dict[str, Any]]:
    src = next((x for x in CARTAZISTA_CATALOG if x["id"] == item_id), None)
    if not src:
        return None
    w = max(120, int(width or 400))
    h = max(80, int(height or 300))
    sx = w / 400.0
    sy = h / 300.0
    scaled_blocks = [_scale_block(b, sx, sy, paleta, i + 1) for i, b in enumerate(src["blocks"])]

    if src["kind"] == "template":
        tpl = {
            "name": src["title"],
            "model_code": model_code or "ESL-42BWRY",
            "width": w,
            "height": h,
            "paleta": paleta or "BWRY",
            "bg_mode": src.get("bg_mode", "solid"),
            "bg_color": _adapt_color(src.get("bg_color", "#FFFFFF"), paleta),
            "rotation": 0,
            "temp_rule": "return 'NORMAL';",
            "blocks": scaled_blocks,
        }
        if src.get("bg_image"):
            tpl["bg_image"] = src["bg_image"]
        return {"kind": "template", "template": tpl}
    return {
        "kind": "block_group",
        "title": src["title"],
        "blocks": scaled_blocks,
    }
