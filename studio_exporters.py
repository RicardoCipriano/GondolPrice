"""Exportadores editaveis nativos para Hypoink (.zip) e Zkong (.zip)."""
import base64
import datetime as dt
import io
import json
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

def export_hypoink_zip(template: Dict[str, Any]) -> Tuple[bytes, str]:
    """Gera pacote ZIP compativel com a plataforma Hypoink (Fabric.js 5.3.0 + show.png + .cond)."""
    w = int(template.get("width") or 250)
    h = int(template.get("height") or 128)
    paleta = str(template.get("paleta") or "BWRY")
    bg_color = _safe_hex(template.get("bg_color"), "#FFFFFF")

    objects: List[Dict[str, Any]] = [
        {
            "type": "rect",
            "version": "5.3.0",
            "originX": "left",
            "originY": "top",
            "left": 0,
            "top": 0,
            "width": w,
            "height": h,
            "fill": bg_color,
            "stroke": None,
            "strokeWidth": 1,
            "scaleX": 1,
            "scaleY": 1,
            "angle": 0,
            "opacity": 1,
            "visible": True,
            "rx": 0,
            "ry": 0,
            "id": "workspace",
        }
    ]

    # Se o fundo for imagem ou procedural, inclui como imagem de fundo nao-bloqueante
    if template.get("bg_mode") in ("image", "procedural"):
        bg_only = {**template, "blocks": []}
        bg_im = render_template(bg_only, None)["image"]
        buf_bg = io.BytesIO()
        bg_im.save(buf_bg, format="PNG")
        objects.append({
            "type": "image",
            "version": "5.3.0",
            "originX": "left",
            "originY": "top",
            "left": 0,
            "top": 0,
            "width": w,
            "height": h,
            "scaleX": 1,
            "scaleY": 1,
            "angle": 0,
            "opacity": 1,
            "visible": True,
            "src": "data:image/png;base64," + base64.b64encode(buf_bg.getvalue()).decode("ascii"),
            "id": str(uuid.uuid4()),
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
            rad = int(blk.get("radius") or 0)
            objects.append({
                "type": "rect",
                "version": "5.3.0",
                "originX": "left",
                "originY": "top",
                "left": bx,
                "top": by,
                "width": bw,
                "height": bh,
                "fill": fg,
                "stroke": bcol,
                "strokeWidth": bw_px,
                "scaleX": 1,
                "scaleY": 1,
                "angle": rot,
                "opacity": 1,
                "visible": True,
                "rx": rad,
                "ry": rad,
                "id": obj_id,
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
                "type": "textbox",
                "version": "5.3.0",
                "originX": "left",
                "originY": "top",
                "left": bx,
                "top": by,
                "width": bw,
                "height": bh,
                "fill": fg,
                "stroke": None,
                "strokeWidth": 0,
                "scaleX": 1,
                "scaleY": 1,
                "angle": rot,
                "opacity": 1,
                "visible": True,
                "fontFamily": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontWeight": "bold" if fid in _BOLD_FONTS else "normal",
                "fontSize": fsz,
                "text": txt,
                "underline": bool(blk.get("underline", False)),
                "linethrough": bool(blk.get("strikethrough", False)),
                "textAlign": blk.get("text_align", "left"),
                "fontStyle": "normal",
                "lineHeight": 1.08,
                "bind": blk.get("bind") or "",
                "id": obj_id,
            })

        elif btype == "number":
            price_dot, _, _ = _format_price_parts(blk)
            fid = blk.get("font_family") or "arial_black"
            fsz = int(blk.get("font_size") or 42)
            prefix = str(blk.get("prefix", "R$"))
            if prefix:
                p_w = max(20.0, min(32.0, bw * 0.25))
                if blk.get("pill_prefix", True):
                    objects.append({
                        "type": "rect",
                        "version": "5.3.0",
                        "originX": "left",
                        "originY": "top",
                        "left": bx,
                        "top": by + 2,
                        "width": p_w,
                        "height": 14,
                        "fill": _safe_hex(blk.get("pill_bg"), "#FF0000"),
                        "stroke": None,
                        "strokeWidth": 0,
                        "scaleX": 1,
                        "scaleY": 1,
                        "angle": 0,
                        "rx": 3,
                        "ry": 3,
                        "visible": True,
                        "id": str(uuid.uuid4()),
                    })
                objects.append({
                    "type": "textbox",
                    "version": "5.3.0",
                    "originX": "left",
                    "originY": "top",
                    "left": bx + 2,
                    "top": by + 3,
                    "width": p_w,
                    "height": 14,
                    "fill": _safe_hex(blk.get("pill_fg"), "#FFFFFF") if blk.get("pill_prefix", True) else fg,
                    "fontFamily": "Arial",
                    "fontWeight": "bold",
                    "fontSize": 10,
                    "text": prefix,
                    "textAlign": "center",
                    "bind": prefix,
                    "visible": True,
                    "id": str(uuid.uuid4()),
                })

            objects.append({
                "type": "hprice",
                "version": "5.3.0",
                "originX": "left",
                "originY": "top",
                "left": bx + (24 if prefix else 0),
                "top": by,
                "width": max(30.0, bw - (24 if prefix else 0)),
                "height": bh,
                "fill": fg,
                "stroke": None,
                "strokeWidth": 0,
                "scaleX": 1,
                "scaleY": 1,
                "angle": rot,
                "visible": True,
                "dot": str(blk.get("dec_sep", ",")),
                "text": price_dot,
                "fontFamily1": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontFamily2": _FONT_NAME_MAP.get(fid, "Arial"),
                "fontSize1": fsz,
                "fontSize2": max(10, round(fsz * 0.48)),
                "fontWeight1": "bold",
                "fontWeight2": "bold",
                "decimal_size": 2,
                "decimal_mode": "ceil",
                "integer_mode": "thousandth",
                "integer_symbol_char": str(blk.get("group_sep", ".")),
                "prefix": "",
                "suffix": str(blk.get("suffix", "")),
                "bind": blk.get("bind") or "#pp",
                "deltaY": 2,
                "id": obj_id,
            })

        elif btype == "qrcode":
            qtxt = str(blk.get("text") or "https://gondolprice.vercel.app")
            bg_q = _safe_hex(blk.get("bg_color"), "#FFFFFF")
            qsz = max(24, int(min(bw, bh)))
            objects.append({
                "type": "qrcode",
                "version": "5.3.0",
                "originX": "left",
                "originY": "top",
                "left": bx,
                "top": by,
                "width": qsz,
                "height": qsz,
                "fill": fg,
                "backgroundColor": bg_q,
                "scaleX": 1,
                "scaleY": 1,
                "angle": rot,
                "visible": True,
                "src": _make_qr_data_url(qtxt, fg, bg_q, qsz),
                "text": qtxt,
                "qrVersion": -1,
                "errorLevel": "L",
                "qrScale": 2,
                "margin": 0,
                "bind": blk.get("bind") or "#pqr",
                "id": obj_id,
            })

        else:
            # Blocos especiais (Selos, Atacarejo, Icones, Barcode, Formas, Imagens) -> PNG transparente
            b64, ix, iy, iw, ih = _render_single_block_png_b64(blk, paleta, w, h)
            objects.append({
                "type": "image",
                "version": "5.3.0",
                "originX": "left",
                "originY": "top",
                "left": ix,
                "top": iy,
                "width": iw,
                "height": ih,
                "scaleX": 1,
                "scaleY": 1,
                "angle": 0,
                "opacity": 1,
                "visible": True,
                "src": b64,
                "bind": blk.get("bind") or "",
                "id": obj_id,
            })

    # Renderiza show.png oficial 1:1
    show_im = render_template(template, None)["image"]
    show_buf = io.BytesIO()
    show_im.save(show_buf, format="PNG", optimize=True)

    file_hash = uuid.uuid4().hex[:13]
    fabric_doc = {"version": "5.3.0", "objects": objects}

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
        "BWRY": "Blackwhiteredyellow",
        "6C": "SixColor",
    }.get(paleta, "Blackwhiteredyellow")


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


def export_zkong_zip(template: Dict[str, Any]) -> Tuple[bytes, str]:
    """Gera pacote ZIP compativel com a plataforma Zkong (<Nome>.templateRefactor)."""
    w = int(template.get("width") or 250)
    h = int(template.get("height") or 128)
    paleta = str(template.get("paleta") or "BWRY")
    tname = str(template.get("name") or "GondolPrice Template")
    model_code = str(template.get("model_code") or "ESL-21BWRY")
    model_info = MODELS_BY_CODE.get(model_code, {})
    inch_str = str(model_info.get("inch") or '2.13"').replace('"', "")

    elements: List[Dict[str, Any]] = []
    layer_idx = 0

    def push_el(etype: int, x: int, y: int, bw: int, bh: int, **extra: Any) -> None:
        nonlocal layer_idx
        elements.append(_zkong_element_base(layer_idx, etype, x, y, bw, bh, **extra))
        layer_idx += 1

    # Fundo caso seja imagem/procedural
    if template.get("bg_mode") in ("image", "procedural"):
        bg_only = {**template, "blocks": []}
        bg_im = render_template(bg_only, None)["image"]
        buf_bg = io.BytesIO()
        bg_im.save(buf_bg, format="PNG")
        b64_bg = "data:image/png;base64," + base64.b64encode(buf_bg.getvalue()).decode("ascii")
        push_el(4, 0, 0, w, h, content=b64_bg)
    elif _safe_hex(template.get("bg_color"), "#FFFFFF") != "#FFFFFF":
        push_el(2, 0, 0, w, h, color=_safe_hex(template.get("bg_color")))

    for blk in template.get("blocks", []):
        if blk.get("visible", True) is False:
            continue
        btype = blk.get("type", "text")
        bx = int(round(blk.get("x", 0)))
        by = int(round(blk.get("y", 0)))
        bw = max(4, int(round(blk.get("w", 60))))
        bh = max(4, int(round(blk.get("h", 30))))
        rot = int(round(blk.get("rotation", 0) or 0))
        fg = _safe_hex(blk.get("color"), "#000000")
        fc = _ZKONG_BIND_MAP.get(str(blk.get("bind") or ""), "")

        if btype == "rect" and not _is_gondoltone(blk.get("color")):
            push_el(
                2, bx, by, bw, bh,
                color=fg,
                borderColor=_safe_hex(blk.get("border_color"), "#000000"),
                lineWeight=int(blk.get("border_width") or 0),
                angle=rot,
            )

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
            push_el(
                1, bx, by, bw, bh,
                color=fg,
                content=txt,
                fieldCode=fc,
                fontSize=int(blk.get("font_size") or 14),
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                horizontalAlign=align_map.get(blk.get("text_align", "left"), 0),
                ifBold=1 if fid in _BOLD_FONTS else 0,
                ifUnderline=1 if blk.get("underline") else 0,
                ifStrikeThrough=1 if blk.get("strikethrough") else 0,
                angle=rot,
            )

        elif btype == "number":
            _, inteiro, cents = _format_price_parts(blk)
            fid = blk.get("font_family") or "arial_black"
            fsz = int(blk.get("font_size") or 42)
            base_fc = fc if fc in ("price", "originalPrice", "memberPrice") else "price"
            prefix = str(blk.get("prefix", "R$"))
            int_w = max(24, int(bw * 0.52))
            cent_w = max(18, int(bw * 0.26))
            int_x = bx + (24 if prefix else 0)
            if prefix:
                push_el(
                    1, bx, by + 2, 24, 16,
                    color=_safe_hex(blk.get("pill_bg"), "#FF0000") if blk.get("pill_prefix", True) else fg,
                    content=prefix,
                    fontSize=10,
                    fontType="Arial",
                    ifBold=1,
                )
            push_el(
                1, int_x, by, int_w, bh,
                color=fg,
                content=inteiro,
                fieldCode=f"{base_fc}_1",
                fontSize=fsz,
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                ifBold=1,
                horizontalAlign=2,
            )
            push_el(
                1, int_x + int_w + 2, by, cent_w, max(16, bh // 2),
                color=fg,
                content=f",{cents}",
                fieldCode=f"{base_fc}_2",
                fontSize=max(10, round(fsz * 0.45)),
                fontType=_FONT_NAME_MAP.get(fid, "Arial"),
                ifBold=1,
                horizontalAlign=0,
            )

        elif btype == "barcode":
            push_el(
                6, bx, by, bw, bh,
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
                fillColor=_safe_hex(blk.get("bg_color"), "#FFFFFF"),
                content=str(blk.get("text") or "https://gondolprice.vercel.app"),
                fieldCode=fc or "qrCode",
                barcodeType=0,
                angle=rot,
            )

        else:
            b64, ix, iy, iw, ih = _render_single_block_png_b64(blk, paleta, w, h)
            push_el(4, ix, iy, iw, ih, content=b64)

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
