"""Exportadores editaveis nativos para Hypoink (.zip) e Zkong (.zip)."""
import base64
import datetime as dt
import io
import json
import math
import re
import uuid
import zipfile
from typing import Any, Dict, List, Optional, Tuple

import qrcode
from PIL import Image

from studio_models import FONT_CATALOG, MODELS_BY_CODE
from studio_renderer import render_template

_FONT_NAME_MAP: Dict[str, str] = {
    "arial_black": "Arial Black",
    "arial_bold": "Arial",
    "arial": "Arial",
    "arial_narrow_b": "Arial Narrow",
    "impact": "Impact",
    "segoe_bold": "Segoe UI",
    "segoe": "Segoe UI",
    "bahnschrift": "Bahnschrift",
    "calibri_bold": "Calibri",
    "calibri": "Calibri",
    "tahoma_bold": "Tahoma",
    "verdana_bold": "Verdana",
    "georgia_bold": "Georgia",
    "consolas_bold": "Consolas",
    "comic_bold": "Comic Sans MS",
}

_BOLD_FONTS = {
    "arial_black", "arial_bold", "arial_narrow_b", "impact",
    "segoe_bold", "calibri_bold", "tahoma_bold", "verdana_bold",
    "georgia_bold", "consolas_bold", "comic_bold",
}

_ZKONG_BIND_MAP: Dict[str, str] = {
    "#pn": "itemTitle",
    "#pp": "price",
    "#pop": "originalPrice",
    "#vp": "memberPrice",
    "#pu": "unit",
    "#vpu": "memberUnitPrice",
    "#um": "unit",
    "#pc": "barCode",
    "#sku": "itemCode",
    "#pqr": "qrCode",
    "#ps": "specification",
    "#po": "origin",
    "#val": "custFeature1",
    "#mb": "custFeature2",
}


def _safe_hex(color: Optional[str], fallback: str = "#000000") -> str:
    if isinstance(color, str) and color.startswith("#") and len(color) in (4, 7):
        return color.upper()
    return fallback


def _is_gondoltone(color: Optional[str]) -> bool:
    return isinstance(color, str) and color.startswith("tone:")


def _render_single_block_png_b64(blk: Dict[str, Any], paleta: str, cw: int, ch: int) -> Tuple[str, int, int, int, int]:
    """Renderiza um bloco isolado em PNG transparente (recortado na caixa do bloco) em base64."""
    x = max(0, int(round(blk.get("x", 0))))
    y = max(0, int(round(blk.get("y", 0))))
    w = max(4, int(round(blk.get("w", 40))))
    h = max(4, int(round(blk.get("h", 40))))

    # Usa um fundo temporario contrastante para extrair transparencia limpa quando bg_transparent=True
    bg_hex = "#FFFFFF" if _safe_hex(blk.get("color")) != "#FFFFFF" else "#000000"
    sub_blk = {**blk, "x": 0, "y": 0}
    sub_tpl = {
        "name": "single",
        "model_code": "ESL-37BWRY",
        "width": w,
        "height": h,
        "paleta": paleta,
        "bg_mode": "solid",
        "bg_color": bg_hex,
        "blocks": [sub_blk],
    }
    img = render_template(sub_tpl, None)["image"].convert("RGBA")
    if blk.get("bg_transparent", True):
        key_rgb = (255, 255, 255) if bg_hex == "#FFFFFF" else (0, 0, 0)
        px = img.load()
        for py in range(img.height):
            for px_x in range(img.width):
                r, g, b, a = px[px_x, py]
                if (r, g, b) == key_rgb:
                    px[px_x, py] = (r, g, b, 0)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return b64, x, y, w, h


def _make_qr_data_url(text: str, fg: str = "#000000", bg: str = "#FFFFFF", size: int = 84) -> str:
    qr = qrcode.QRCode(border=0, box_size=2, error_correction=qrcode.constants.ERROR_CORRECT_L)
    qr.add_data(text or "https://gondolprice.vercel.app")
    qr.make(fit=True)
    im = qr.make_image(fill_color=fg, back_color=bg).convert("RGB").resize((size, size), Image.Resampling.NEAREST)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _format_price_parts(blk: Dict[str, Any]) -> Tuple[str, str, str]:
    raw = str(blk.get("value", "19.99")).replace(",", ".")
    try:
        val = float(raw)
    except ValueError:
        val = 19.99
    inteiro = f"{int(val)}"
    cents = f"{val:.2f}".split(".")[1]
    return f"{inteiro}.{cents}", inteiro, cents


# ==================== HYPOINK (.ZIP) ====================

def _fabric_common(obj_id: str, otype: str, left: float, top: float, width: float, height: float,
                   fill: Optional[str], stroke: Optional[str] = None, stroke_width: int = 0,
                   angle: float = 0.0, bg: str = "", origin_x: str = "left") -> Dict[str, Any]:
    return {
        "type": otype,
        "version": "5.3.0",
        "originX": origin_x,
        "originY": "top",
        "left": round(left, 2),
        "top": round(top, 2),
        "width": round(width, 2),
        "height": round(height, 2),
        "fill": fill,
        "stroke": stroke,
        "strokeWidth": stroke_width,
        "strokeDashArray": None,
        "strokeLineCap": "butt",
        "strokeDashOffset": 0,
        "strokeLineJoin": "miter",
        "strokeUniform": False,
        "strokeMiterLimit": 4,
        "scaleX": 1,
        "scaleY": 1,
        "angle": angle,
        "flipX": False,
        "flipY": False,
        "opacity": 1,
        "shadow": None,
        "visible": True,
        "backgroundColor": bg,
        "fillRule": "nonzero",
        "paintFirst": "fill",
        "globalCompositeOperation": "source-over",
        "skewX": 0,
        "skewY": 0,
        "id": obj_id,
    }


def _shape_polygon_points(btype: str, sw: float, sh: float, blk: Dict[str, Any]) -> List[Dict[str, float]]:
    """Gera vertices (x, y) locais (0..sw, 0..sh) para exportar formas como polygon nativo Fabric.js."""
    pts: List[Tuple[float, float]] = []
    if btype == "arrow_header":
        tip = max(8.0, min(sh / 2.0, sh * float(blk.get("tip_ratio", 0.34))))
        pts = [(0.0, 0.0), (sw, 0.0), (sw, sh - tip), (sw / 2.0, sh), (0.0, sh - tip)]
    elif btype == "starburst":
        n_pts = max(8, min(36, int(blk.get("points", 16))))
        cx, cy = sw / 2.0, sh / 2.0
        rx_out, ry_out = sw / 2.0 - 1.0, sh / 2.0 - 1.0
        rx_in, ry_in = rx_out * 0.68, ry_out * 0.68
        for i in range(n_pts * 2):
            ang = math.pi * i / n_pts - math.pi / 2.0
            rx = rx_out if i % 2 == 0 else rx_in
            ry = ry_out if i % 2 == 0 else ry_in
            pts.append((round(cx + rx * math.cos(ang), 2), round(cy + ry * math.sin(ang), 2)))
    elif btype == "diagonal":
        slant = max(-0.48, min(0.48, float(blk.get("slant", 0.25))))
        if slant >= 0:
            dy = round(sh * slant, 2)
            pts = [(0.0, 0.0), (sw, 0.0), (sw, sh - dy), (0.0, sh)]
        else:
            dy = round(sh * abs(slant), 2)
            pts = [(0.0, dy), (sw, 0.0), (sw, sh), (0.0, sh)]
    elif btype == "wave":
        amp = max(2.0, min(sh / 3.0, sh * float(blk.get("wave_amp", 0.14))))
        freq = max(1, min(6, int(blk.get("wave_count", 2))))
        pts = [(0.0, 0.0), (sw, 0.0)]
        steps = 28
        for i in range(steps, -1, -1):
            px = sw * i / steps
            py = (sh - amp) + math.sin(i / steps * math.pi * 2 * freq) * amp
            pts.append((round(px, 2), round(py, 2)))
    elif btype == "brush_top":
        amp = max(6.0, min(sh / 3.0, sh * float(blk.get("brush_amp", 0.22))))
        pts = [(0.0, 0.0), (sw, 0.0)]
        steps = 28
        for i in range(steps, -1, -1):
            px = sw * i / steps
            jag = abs(math.sin(i * 1.85) * 0.62 + math.cos(i * 4.1) * 0.38)
            pts.append((round(px, 2), round(sh - jag * amp, 2)))
    elif btype == "wave_footer":
        steps = 24
        left_y = sh * 0.58
        for i in range(steps + 1):
            t = i / steps
            pts.append((round(sw * t, 2), round(left_y * ((1.0 - t) ** 1.45), 2)))
        pts.extend([(sw, sh), (0.0, sh)])
    elif btype == "arch":
        r = min(sw / 2.0, sh)
        steps = 20
        for i in range(steps + 1):
            ang = math.pi + math.pi * i / steps
            pts.append((round(sw / 2.0 + (sw / 2.0) * math.cos(ang), 2), round(r + r * math.sin(ang), 2)))
        if sh > r:
            pts.extend([(sw, sh), (0.0, sh)])
    elif btype == "heart":
        raw_pts = []
        for i in range(40):
            t = 2 * math.pi * i / 40
            hx = 16 * (math.sin(t) ** 3)
            hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            raw_pts.append((hx, hy))
        xs, ys = [p[0] for p in raw_pts], [p[1] for p in raw_pts]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)
        pts = [(round((px - minx) / max(1e-6, maxx - minx) * sw, 2),
                round((py - miny) / max(1e-6, maxy - miny) * sh, 2)) for px, py in raw_pts]
    elif btype == "ribbon":
        notch = max(6.0, min(sw / 3.0, sh * 0.45))
        pts = [(0.0, 0.0), (sw, 0.0), (sw - notch, sh / 2.0), (sw, sh), (0.0, sh)]
    elif btype == "triangle":
        pts = [(0.0, 0.0), (sw, 0.0), (0.0, sh)]
    return [{"x": round(x, 2), "y": round(y, 2)} for x, y in pts]


def export_hypoink_zip(template: Dict[str, Any]) -> Tuple[bytes, str]:
    """Gera pacote ZIP compativel com a plataforma Hypoink (Fabric.js 5.3.0 + show.png + .cond)."""
    w = int(template.get("width") or 250)
    h = int(template.get("height") or 128)
    paleta = str(template.get("paleta") or "BWRY")
    bg_color = _safe_hex(template.get("bg_color"), "#FFFFFF")

    workspace_obj = {
        **_fabric_common("workspace", "rect", 0, 0, w, h, bg_color, stroke=None, stroke_width=1),
        "rx": 0,
        "ry": 0,
    }
    objects: List[Dict[str, Any]] = [workspace_obj]

    # Se o fundo for imagem ou procedural, inclui como imagem de fundo nao-bloqueante
    if template.get("bg_mode") in ("image", "procedural"):
        bg_only = {**template, "blocks": []}
        bg_im = render_template(bg_only, None)["image"]
        buf_bg = io.BytesIO()
        bg_im.save(buf_bg, format="PNG")
        objects.append({
            **_fabric_common(str(uuid.uuid4()), "image", 0, 0, w, h, "rgb(0,0,0)"),
            "cropX": 0,
            "cropY": 0,
            "crossOrigin": None,
            "filters": [],
            "src": "data:image/png;base64," + base64.b64encode(buf_bg.getvalue()).decode("ascii"),
        })

    for blk in template.get("blocks", []):
        if blk.get("visible", True) is False:
            continue
        btype = blk.get("type", "text")
        bx = float(blk.get("x", 0))
        by = float(blk.get("y", 0))
        bw = max(4.0, float(blk.get("w", 60)))
        bh = max(4.0, float(blk.get("h", 30)))
        rot = float(blk.get("rotation", 0) or 0)
        fg = _safe_hex(blk.get("color"), "#000000")
        obj_id = str(uuid.uuid4())

        if btype == "rect" and not _is_gondoltone(blk.get("color")):
            bw_px = int(blk.get("border_width") or 0)
            bcol = _safe_hex(blk.get("border_color"), "#000000") if bw_px > 0 else None
            rad = int(blk.get("border_radius") or blk.get("radius") or 0)
            fill_col = "transparent" if blk.get("bg_transparent") else fg
            objects.append({
                **_fabric_common(obj_id, "rect", bx, by, bw, bh, fill_col, stroke=bcol, stroke_width=bw_px, angle=rot),
                "rx": rad,
                "ry": rad,
            })

        elif btype == "double_frame":
            bw_px = max(2, int(blk.get("border_width") or 3))
            bcol = _safe_hex(blk.get("border_color"), "#FF0000")
            rad = max(4, int(min(bw, bh) // 14))
            inset = max(4, int(min(bw, bh) // 24))
            outer_fill = "transparent" if blk.get("outline_only") else fg
            objects.append({
                **_fabric_common(obj_id, "rect", bx, by, bw, bh, outer_fill, stroke=bcol, stroke_width=bw_px, angle=rot),
                "rx": rad,
                "ry": rad,
            })
            if bw > inset * 4 and bh > inset * 4:
                objects.append({
                    **_fabric_common(str(uuid.uuid4()), "rect", bx + inset, by + inset, bw - 2 * inset, bh - 2 * inset,
                                     "transparent", stroke=bcol, stroke_width=bw_px, angle=rot),
                    "rx": max(2, rad - inset // 2),
                    "ry": max(2, rad - inset // 2),
                })

        elif btype == "circle":
            bw_px = int(blk.get("border_width") or 0)
            bcol = _safe_hex(blk.get("border_color"), "#000000") if bw_px > 0 else None
            fill_col = "transparent" if blk.get("bg_transparent") else fg
            r = max(4.0, round(min(bw, bh) / 2.0, 2))
            obj = {
                **_fabric_common(obj_id, "circle", bx, by, r * 2.0, r * 2.0, fill_col, stroke=bcol, stroke_width=bw_px, angle=rot),
                "radius": r,
                "startAngle": 0,
                "endAngle": 360,
            }
            if abs(bw - bh) > 2:
                obj["scaleX"] = round(bw / (r * 2.0), 4)
                obj["scaleY"] = round(bh / (r * 2.0), 4)
            objects.append(obj)

        elif btype == "triangle":
            bw_px = int(blk.get("border_width") or 0)
            bcol = _safe_hex(blk.get("border_color"), "#000000") if bw_px > 0 else None
            fill_col = "transparent" if blk.get("bg_transparent") else fg
            objects.append({
                **_fabric_common(obj_id, "triangle", bx, by, bw, bh, fill_col, stroke=bcol, stroke_width=bw_px, angle=rot),
            })

        elif btype == "arrow_header":
            # Decompoe seta OFERTA em 1 Rect + 1 Triangle invertido (100% nativos da Hypoink)
            tip = max(8.0, min(bh / 2.0, round(bh * float(blk.get("tip_ratio", 0.34)), 2)))
            body_h = max(4.0, round(bh - tip, 2))
            objects.append({
                **_fabric_common(obj_id, "rect", bx, by, bw, body_h, fg, stroke=None, stroke_width=0),
                "rx": 0, "ry": 0,
            })
            objects.append({
                **_fabric_common(str(uuid.uuid4()), "triangle", bx + bw, by + bh, bw, tip, fg, stroke=None, stroke_width=0, angle=180),
            })

        elif btype == "line":
            orient = blk.get("orientation", "horizontal")
            sw_l = max(1, int(blk.get("stroke_width") or 2))
            if orient == "vertical":
                objects.append({
                    **_fabric_common(obj_id, "line", bx + bw / 2.0, by, 0, bh, "rgb(0,0,0)", stroke=fg, stroke_width=sw_l, angle=rot),
                    "strokeUniform": True, "x1": 0, "x2": 0, "y1": round(-bh / 2.0, 2), "y2": round(bh / 2.0, 2),
                })
            elif orient in ("diag_down", "diag_up"):
                y1, y2 = (round(-bh / 2.0, 2), round(bh / 2.0, 2)) if orient == "diag_down" else (round(bh / 2.0, 2), round(-bh / 2.0, 2))
                objects.append({
                    **_fabric_common(obj_id, "line", bx, by, bw, bh, "rgb(0,0,0)", stroke=fg, stroke_width=sw_l, angle=rot),
                    "strokeUniform": True, "x1": round(-bw / 2.0, 2), "x2": round(bw / 2.0, 2), "y1": y1, "y2": y2,
                })
            else:
                objects.append({
                    **_fabric_common(obj_id, "line", bx, by + bh / 2.0, bw, 0, "rgb(0,0,0)", stroke=fg, stroke_width=sw_l, angle=rot),
                    "strokeUniform": True, "x1": round(-bw / 2.0, 2), "x2": round(bw / 2.0, 2), "y1": 0, "y2": 0,
                })

        elif btype == "barcode":
            bc_txt = str(blk.get("text") or "7891000100103")
            bg_bc = _safe_hex(blk.get("bg_color"), "#FFFFFF")
            b64, ix, iy, iw, ih = _render_single_block_png_b64(blk, paleta, w, h)
            objects.append({
                **_fabric_common(obj_id, "barcode", ix, iy, iw, ih, "rgb(0,0,0)", bg=bg_bc, stroke=None, stroke_width=0, angle=rot),
                "cropX": 0,
                "cropY": 0,
                "src": b64,
                "crossOrigin": None,
                "filters": [],
                "text": bc_txt,
                "lineColor": fg,
                "background": "",
                "barWidth": 1,
                "barHeight": max(10, int(round(ih))),
                "displayValue": bool(blk.get("show_digits", False)),
                "margin": 0,
                "format": "CODE128",
                "marginTop": "",
                "marginBottom": "",
                "marginLeft": "",
                "marginRight": "",
                "bind": blk.get("bind") or "#pc",
            })

        elif btype in ("starburst", "diagonal", "wave", "arch", "heart", "ribbon", "brush_top", "wave_footer"):
            bw_px = int(blk.get("border_width") or 0)
            bcol = _safe_hex(blk.get("border_color"), "#000000") if bw_px > 0 else None
            fill_col = "transparent" if blk.get("bg_transparent") else fg
            pts = _shape_polygon_points(btype, bw, bh, blk)
            objects.append({
                **_fabric_common(obj_id, "polygon", bx, by, bw, bh, fill_col, stroke=bcol, stroke_width=bw_px, angle=rot),
                "points": pts,
                "pathOffset": {"x": round(bw / 2.0, 2), "y": round(bh / 2.0, 2)},
            })

        elif btype == "badge":
            bg_b = _safe_hex(blk.get("bg_color"), "#FF0000")
            fg_b = _safe_hex(blk.get("color"), "#FFFFFF")
            rad = int(bh / 2) if blk.get("style", "pill") == "pill" else 4
            objects.append({
                **_fabric_common(obj_id, "rect", bx, by, bw, bh, bg_b, angle=rot),
                "rx": rad, "ry": rad,
            })
            objects.append({
                **_fabric_common(str(uuid.uuid4()), "textbox", bx + 4, by + max(2, (bh - 13) / 2), max(16, bw - 8), max(14, bh - 4), fg_b, angle=rot),
                "fontFamily": "Arial", "fontWeight": "bold", "fontSize": max(9, min(18, int(bh * 0.52))),
                "text": str(blk.get("text") or "OFERTA"), "textAlign": "center", "styles": [], "bind": blk.get("bind") or "",
            })

        elif btype == "atacarejo":
            h_bg = _safe_hex(blk.get("header_bg"), "#FF0000")
            h_fg = _safe_hex(blk.get("header_fg"), "#FFFFFF")
            objects.append({**_fabric_common(obj_id, "rect", bx, by, bw, bh, "#FFFFFF", stroke="#000000", stroke_width=2), "rx": 4, "ry": 4})
            objects.append({**_fabric_common(str(uuid.uuid4()), "rect", bx, by, bw, min(22, bh * 0.28), h_bg), "rx": 0, "ry": 0})
            objects.append({
                **_fabric_common(str(uuid.uuid4()), "textbox", bx + 4, by + 3, bw - 8, 16, h_fg),
                "fontFamily": "Arial", "fontWeight": "bold", "fontSize": 11,
                "text": str(blk.get("header_text") or "ATACADO"), "textAlign": "center", "styles": [], "bind": "",
            })
            objects.append({
                **_fabric_common(str(uuid.uuid4()), "hprice", bx + 6, by + min(26, bh * 0.32), bw - 12, bh * 0.45, "#000000"),
                "dot": ",", "text": str(blk.get("value") or "19.99"),
                "fontFamily1": "Arial", "fontFamily2": "Arial",
                "fontSize1": max(14, int(bh * 0.36)), "fontSize2": max(9, int(bh * 0.18)),
                "fontWeight1": "bold", "fontWeight2": "bold", "decimal_size": 2, "bind": blk.get("bind") or "#vp",
            })

        elif btype in ("text", "date", "time"):
            if btype == "date":
                txt = dt.datetime.now().strftime(blk.get("format", "%d/%m/%Y"))
            elif btype == "time":
                txt = dt.datetime.now().strftime(blk.get("format", "%H:%M"))
            else:
                txt = str(blk.get("text", "Texto"))
            fid = blk.get("font_family") or "arial_bold"
            fsz = int(blk.get("font_size") or 14)
            objects.append({
                **_fabric_common(obj_id, "textbox", bx, by, bw, bh, fg, angle=rot),
                "fontFamily": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontWeight": "bold" if fid in _BOLD_FONTS else "normal",
                "fontSize": fsz,
                "text": txt,
                "underline": bool(blk.get("underline", False)),
                "overline": False,
                "linethrough": bool(blk.get("strikethrough", False)),
                "textAlign": blk.get("text_align", "left"),
                "fontStyle": "normal",
                "lineHeight": 1.08,
                "textBackgroundColor": "",
                "charSpacing": 0,
                "styles": [],
                "direction": "ltr",
                "path": None,
                "pathStartOffset": 0,
                "pathSide": "left",
                "pathAlign": "baseline",
                "minWidth": 20,
                "splitByGrapheme": False,
                "bind": blk.get("bind") or "",
            })

        elif btype == "number":
            price_dot, inteiro, _ = _format_price_parts(blk)
            fid = blk.get("font_family") or "arial_black"
            fsz = int(blk.get("font_size") or 42)
            prefix = str(blk.get("prefix", "R$"))
            p_w = max(18.0, min(26.0, bw * 0.24)) if prefix else 0.0
            if prefix:
                if blk.get("pill_prefix", True):
                    objects.append({
                        **_fabric_common(str(uuid.uuid4()), "rect", bx, by + 2, p_w, 13, _safe_hex(blk.get("pill_bg"), "#FF0000")),
                        "rx": 3,
                        "ry": 3,
                    })
                objects.append({
                    **_fabric_common(str(uuid.uuid4()), "textbox", bx + 1, by + 3, p_w, 12,
                                     _safe_hex(blk.get("pill_fg"), "#FFFFFF") if blk.get("pill_prefix", True) else fg),
                    "fontFamily": "Arial",
                    "fontWeight": "bold",
                    "fontSize": 9,
                    "text": prefix,
                    "underline": False,
                    "overline": False,
                    "linethrough": False,
                    "textAlign": "center",
                    "fontStyle": "normal",
                    "lineHeight": 1.05,
                    "textBackgroundColor": "",
                    "charSpacing": 0,
                    "styles": [],
                    "direction": "ltr",
                    "path": None,
                    "pathStartOffset": 0,
                    "pathSide": "left",
                    "pathAlign": "baseline",
                    "minWidth": 16,
                    "splitByGrapheme": False,
                    "bind": prefix,
                })

            # Ajusta fontSize1/2 para caber dentro de avail_w sem vazar pela direita
            avail_w = max(28.0, bw - p_w - 2)
            max_by_h = max(12, int(bh * 0.85))
            max_by_w = max(12, int(avail_w / max(1.8, (len(inteiro) * 0.62 + 1.05))))
            fit_fsz = min(fsz, max_by_h, max_by_w)
            objects.append({
                **_fabric_common(obj_id, "hprice", bx + p_w + 2, by, avail_w, bh, fg, angle=rot),
                "dot": str(blk.get("dec_sep", ",")),
                "text": price_dot,
                "fontFamily1": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontFamily2": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontSize1": fit_fsz,
                "fontSize2": max(9, round(fit_fsz * 0.48)),
                "fontWeight1": "bold",
                "fontWeight2": "bold",
                "fontStyle1": "normal",
                "fontStyle2": "normal",
                "linethrough1": False,
                "linethrough2": False,
                "underline1": False,
                "underline2": False,
                "decimal_size": 2,
                "decimal_mode": "ceil",
                "integer_mode": "thousandth",
                "integer_symbol_char": str(blk.get("group_sep", ".")),
                "slash_mode": "default",
                "slash_line_stroke_width": 1,
                "prefix": "",
                "suffix": str(blk.get("suffix", "")),
                "bind": blk.get("bind") or "#pp",
                "deltaY": 2,
            })

        elif btype == "qrcode":
            qtxt = str(blk.get("text") or "https://gondolprice.vercel.app")
            bg_q = _safe_hex(blk.get("bg_color"), "#FFFFFF")
            qsz = max(24, int(min(bw, bh)))
            objects.append({
                **_fabric_common(obj_id, "qrcode", bx, by, qsz, qsz, fg, bg=bg_q, angle=rot),
                "cropX": 0,
                "cropY": 0,
                "crossOrigin": None,
                "filters": [],
                "src": _make_qr_data_url(qtxt, fg, bg_q, qsz),
                "text": qtxt,
                "qrVersion": -1,
                "errorLevel": "L",
                "qrScale": 2,
                "margin": 0,
                "bind": blk.get("bind") or "#pqr",
            })

        else:
            b64, ix, iy, iw, ih = _render_single_block_png_b64(blk, paleta, w, h)
            objects.append({
                **_fabric_common(obj_id, "image", ix, iy, iw, ih, "rgb(0,0,0)"),
                "cropX": 0,
                "cropY": 0,
                "crossOrigin": None,
                "filters": [],
                "src": b64,
                "bind": blk.get("bind") or "",
            })

    # Renderiza show.png oficial 1:1
    show_im = render_template(template, None)["image"]
    show_buf = io.BytesIO()
    show_im.save(show_buf, format="PNG", optimize=True)

    file_hash = uuid.uuid4().hex[:13]
    clip_obj = {
        **_fabric_common("clip", "rect", 0, 0, w, h, "rgb(0,0,0)"),
        "rx": 0,
        "ry": 0,
    }
    clip_obj.pop("id", None)
    fabric_doc = {
        "version": "5.3.0",
        "objects": objects,
        "clipPath": clip_obj,
    }

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{file_hash}.json", json.dumps(fabric_doc, ensure_ascii=False))
        zf.writestr("show.png", show_buf.getvalue())
        zf.writestr(f"{file_hash}.cond", b"")

    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", template.get("name", "template")).strip("_") or "template"
    model_code = template.get("model_code") or "ESL"
    return zbuf.getvalue(), f"Hypoink_{safe_name}_{model_code}.zip"


# ==================== ZKONG (.ZIP) ====================

def _zkong_hardware_str(paleta: str) -> str:
    return {
        "BW": "Blackwhite",
        "BWR": "Blackwhitered",
        "BWRY": "Blackwhitered",
        "6C": "Blackwhitered",
    }.get(paleta, "Blackwhitered")


# Especificacoes oficiais do banco de hardware Zkong Cloud (width, height, size)
_ZKONG_OFFICIAL_SPECS: List[Tuple[int, int, str]] = [
    (152, 152, "1.54"),
    (250, 122, "2.13"),
    (296, 128, "2.9"),
    (400, 300, "4.2"),
    (648, 480, "5.8"),
    (800, 480, "7.5"),
    (960, 640, "10.2"),
]


def _zkong_norm_wh(w: int, h: int) -> Tuple[int, int, str]:
    """Encontra sempre a especificacao oficial Zkong mais proxima (mesmo se o usuario redimensionou o canvas)."""
    best = min(_ZKONG_OFFICIAL_SPECS, key=lambda s: (s[0] - w) ** 2 + (s[1] - h) ** 2)
    return best


def _zkong_element_base(layer: int, etype: int, x: int, y: int, w: int, h: int, **extra: Any) -> Dict[str, Any]:
    base = {
        "angle": 0,
        "barcodeType": 10,
        "borderColor": "#000000",
        "borderType": 1,
        "color": "#000000",
        "conRealResult": 1,
        "content": "",
        "dateFormat": "YYYY-MM-dd HH:mm:ss",
        "decimalSeparator": "point",
        "fieldCode": "",
        "fillColor": "",
        "fitSetting": 1,
        "fontSize": 14,
        "fontType": "Arial",
        "height": max(2, h),
        "horizontalAlign": 0,
        "ifBold": 0,
        "ifCondition": 0,
        "ifItalic": 0,
        "ifStrikeThrough": 0,
        "ifUnderline": 0,
        "itemOrder": 1,
        "layer": layer,
        "lineBreak": "",
        "lineSpace": 0,
        "lineWeight": 0,
        "marginLeft": x,
        "marginTop": y,
        "maxLines": 3,
        "minFontSize": 10,
        "noResourceHide": 0,
        "omitStyle": 0,
        "postfix": "",
        "prefix": "",
        "scaleX": 0,
        "scaleY": 0,
        "screenIndex": 0,
        "splice": "",
        "textAdvanceProperty": 0,
        "thousandSeparator": "comma",
        "type": etype,
        "vertex1X": 0,
        "vertex1Y": 0,
        "vertex2X": 0,
        "vertex2Y": 0,
        "vertex3X": 0,
        "vertex3Y": 0,
        "verticalAlign": 0,
        "width": max(2, w),
        "wordDefense": 1,
        "wordMargin": 0,
    }
    base.update(extra)
    return base


def _zkong_color(color: Optional[str], hw_str: str, fallback: str = "#000000") -> str:
    c = _safe_hex(color, fallback)
    if hw_str == "Blackwhite":
        return "#FFFFFF" if c == "#FFFFFF" else "#000000"
    # Blackwhitered aceita apenas #000000, #FFFFFF e #FF0000
    if c in ("#000000", "#FFFFFF", "#FF0000"):
        return c
    if c == "#FFFF00":
        return "#FF0000"
    return fallback


def export_zkong_zip(template: Dict[str, Any]) -> Tuple[bytes, str]:
    """Gera pacote ZIP compativel com a plataforma Zkong (<Nome>.templateRefactor)."""
    src_w = int(template.get("width") or 250)
    src_h = int(template.get("height") or 128)
    w, h, inch_str = _zkong_norm_wh(src_w, src_h)
    sx_scale = w / max(1, src_w)
    sy_scale = h / max(1, src_h)
    paleta = str(template.get("paleta") or "BWRY")
    hw_str = _zkong_hardware_str(paleta)
    tname = str(template.get("name") or "GondolPrice Template")

    elements: List[Dict[str, Any]] = []
    layer_idx = 0

    def push_el(etype: int, x: int, y: int, bw: int, bh: int, **extra: Any) -> None:
        nonlocal layer_idx
        cx = max(0, min(w - 2, x))
        cy = max(0, min(h - 2, y))
        cw = max(2, min(w - cx, bw))
        ch = max(2, min(h - cy, bh))
        elements.append(_zkong_element_base(layer_idx, etype, cx, cy, cw, ch, **extra))
        layer_idx += 1

    bg_zk = _zkong_color(template.get("bg_color"), hw_str, "#FFFFFF")
    if bg_zk != "#FFFFFF":
        push_el(2, 0, 0, w, h, color=bg_zk, content="Background")

    used_price_fcs = set()
    for blk in template.get("blocks", []):
        if blk.get("visible", True) is False:
            continue
        btype = blk.get("type", "text")
        bx = int(round(blk.get("x", 0) * sx_scale))
        by = int(round(blk.get("y", 0) * sy_scale))
        bw = max(4, int(round(blk.get("w", 60) * sx_scale)))
        bh = max(2, int(round(blk.get("h", 30) * sy_scale)))
        rot = int(round(blk.get("rotation", 0) or 0))
        fg = _zkong_color(blk.get("color"), hw_str, "#000000")
        fc = _ZKONG_BIND_MAP.get(str(blk.get("bind") or ""), "")

        if btype == "rect":
            push_el(
                2, bx, by, bw, bh,
                color=fg,
                content=str(blk.get("name") or "Rectangle"),
                borderColor=_zkong_color(blk.get("border_color"), hw_str, "#000000"),
                lineWeight=int(blk.get("border_width") or 0),
                angle=rot,
            )

        elif btype == "line":
            orient = blk.get("orientation", "horizontal")
            sw = max(1, int(blk.get("stroke_width") or 2))
            lw = bw if orient == "horizontal" else sw
            lh = sw if orient == "horizontal" else bh
            push_el(2, bx, by, lw, lh, color=fg, content="Line")

        elif btype in ("text", "date", "time"):
            if btype == "date":
                txt = dt.datetime.now().strftime(blk.get("format", "%d/%m/%Y"))
                fc = fc or "custFeature1"
            elif btype == "time":
                txt = dt.datetime.now().strftime(blk.get("format", "%H:%M"))
            else:
                txt = str(blk.get("text", "Texto"))
            fid = blk.get("font_family") or "arial_bold"
            align_map = {"left": 0, "center": 1, "right": 2}
            t_fsz = max(8, int(round((blk.get("font_size") or 14) * sy_scale)))
            t_bh = min(h - by, max(t_fsz + 3, bh + 2))
            t_bw = min(w - bx, bw + 4)
            push_el(
                1, bx, by, max(8, t_bw), max(10, t_bh),
                color=fg,
                content=txt,
                fieldCode=fc,
                fontSize=t_fsz,
                minFontSize=max(6, t_fsz - 3),
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                horizontalAlign=align_map.get(blk.get("text_align", "left"), 0),
                ifBold=1 if fid in _BOLD_FONTS else 0,
                ifUnderline=1 if blk.get("underline") else 0,
                ifStrikeThrough=1 if blk.get("strikethrough", False) else 0,
                angle=rot,
            )

        elif btype == "number":
            _, inteiro, cents = _format_price_parts(blk)
            fid = blk.get("font_family") or "arial_black"
            raw_fsz = max(12, int(round((blk.get("font_size") or 42) * sy_scale)))
            base_fc = fc if fc in ("price", "originalPrice", "memberPrice") else "price"
            if base_fc in used_price_fcs:
                base_fc = "originalPrice" if "originalPrice" not in used_price_fcs else "memberPrice"
            used_price_fcs.add(base_fc)

            prefix = str(blk.get("prefix", "R$"))
            pref_w = 18 if prefix else 0
            p_bh = max(20, bh + 4)
            int_w = max(28, int((bw - pref_w) * 0.62))
            cent_w = max(20, max(bw - pref_w - int_w, 20))
            int_x = bx + pref_w
            # Escala a fonte inteira para caber dentro de int_w x p_bh no motor Zkong sem cortar digitos
            fit_fsz = min(
                raw_fsz,
                max(12, int(p_bh * 0.88)),
                max(12, int(int_w / max(1.15, len(inteiro) * 0.64))),
            )
            cent_fsz = max(9, round(fit_fsz * 0.50))

            if prefix:
                push_el(
                    1, bx, by + 2, pref_w, 14,
                    color=_zkong_color(blk.get("pill_bg"), hw_str, "#FF0000") if blk.get("pill_prefix", True) else fg,
                    content=prefix,
                    fontSize=9,
                    minFontSize=7,
                    fontType="Arial",
                    ifBold=1,
                )
            push_el(
                1, int_x, by, int_w, p_bh,
                color=fg,
                content=inteiro,
                fieldCode=f"{base_fc}_1",
                fontSize=fit_fsz,
                minFontSize=10,
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                ifBold=1,
                horizontalAlign=2,
            )
            push_el(
                1, min(w - cent_w, int_x + int_w + 1), by, cent_w, max(14, p_bh // 2 + 2),
                color=fg,
                content=f",{cents}",
                fieldCode=f"{base_fc}_2",
                fontSize=cent_fsz,
                minFontSize=8,
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                ifBold=1,
                horizontalAlign=0,
            )

        elif btype == "barcode":
            push_el(
                6, bx, by, bw, max(10, bh),
                color=fg,
                content=str(blk.get("text") or "7891000100103"),
                fieldCode=fc or "barCode",
                barcodeType=0,
                angle=rot,
            )

        elif btype == "qrcode":
            qsz = max(24, min(bw, bh))
            push_el(
                7, bx, by, qsz, qsz,
                color=fg,
                fillColor=_zkong_color(blk.get("bg_color"), hw_str, "#FFFFFF"),
                content=str(blk.get("text") or "https://gondolprice.vercel.app"),
                fieldCode=fc or "qrCode",
                barcodeType=0,
                angle=rot,
            )

        else:
            # Fallback como caixa de texto/moldura se houver bloco grafico nao-nativo
            if blk.get("text"):
                push_el(
                    1, bx, by, bw, max(12, bh),
                    color=fg,
                    content=str(blk.get("text")),
                    fontSize=11,
                    fontType="Arial",
                    ifBold=1,
                    horizontalAlign=1,
                )

    # Zkong ordena do layer maior para o menor
    elements.reverse()

    zkong_doc = {
        "templateBase": {
            "attrCategory": "",
            "attrName": "",
            "complete": False,
            "drawLayout": 1,
            "enable": True,
            "flag": 1,
            "hardwareStr": _zkong_hardware_str(paleta),
            "hardwareType": 1,
            "height": h,
            "isEnable": 1,
            "itemNum": 1,
            "merchantName": "",
            "modelId": "",
            "resolution": f"{w}*{h}",
            "sceneNumber": 1,
            "screenType": 0,
            "size": inch_str,
            "specType": 1,
            "storeId": 0,
            "storeName": "",
            "tempPicUrl": "",
            "tempPicUrls": [],
            "templateName": tname,
            "templateNumber": "",
            "templateVersion": "1.0",
            "width": w,
        },
        "templateElementAdvancedAttributes": [],
        "templateElements": elements,
    }

    encoded = base64.b64encode(json.dumps(zkong_doc, ensure_ascii=False).encode("utf-8"))
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", tname).strip("_") or "Template"

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"{safe_name}.templateRefactor", encoded)

    return zbuf.getvalue(), f"Zkong_{safe_name}_{w}x{h}.zip"
