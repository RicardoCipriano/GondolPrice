"""Gerador de carcasas/mockups fisicos realistas (3D-shaded) para cada modelo Hypoink, Zkong e Spectra 6."""
import math
from pathlib import Path
from typing import Any, Dict, Tuple

from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path(__file__).resolve().parent
HW_DIR = BASE_DIR / "studio_assets" / "hardware"

# Dimensoes fisicas aproximadas (mm) baseadas nos datasheets oficiais Hypoink e Zkong
PHYSICAL_MM: Dict[str, str] = {
    '1.54"': "48 × 35 mm",
    '2.13"': "70 × 35 mm",
    '2.66"': "82 × 42 mm",
    '2.9"':  "85 × 41 mm",
    '3.5"':  "100 × 52 mm",
    '3.52"': "98 × 66 mm",
    '3.7"':  "104 × 58 mm",
    '4.0"':  "96 × 138 mm",
    '4.2"':  "103 × 92 mm",
    '5.8"':  "133 × 112 mm",
    '7.3"':  "174 × 118 mm",
    '7.5"':  "178 × 123 mm",
    '10.2"': "238 × 162 mm",
    '13.3"': "298 × 226 mm",
}


def get_chassis_profile(model: Dict[str, Any]) -> Dict[str, Any]:
    """Define o perfil visual fisico real da carcaca conforme fabricante e polegada."""
    code = model["code"].upper()
    prov = model.get("provider", "HYPOINK").upper()
    inch = model.get("inch", '2.13"')
    w, h = int(model["width"]), int(model["height"])

    is_freezer = code in ("ESL-21BW", "ESL-21MBW") and prov == "HYPOINK"
    is_small = inch in ('1.54"', '2.13"', '2.66"', '2.9"')

    if prov == "ZKONG":
        return {
            "family": "zkong_valley",
            "brand_label": "ZKONG Valley",
            "body_top": (48, 52, 60),
            "body_bot": (26, 29, 36),
            "rim_light": (92, 99, 112),
            "rim_dark": (14, 16, 22),
            "bezel_l": 0.085 if is_small else 0.055,
            "bezel_r": 0.055 if is_small else 0.055,
            "bezel_t": 0.095 if is_small else 0.065,
            "bezel_b": 0.095 if is_small else 0.065,
            "led_pos": "top-left",
            "led_color": (34, 211, 238),  # LED RGB Zkong caracteristico
            "nfc": True,
            "mm": PHYSICAL_MM.get(inch, ""),
        }

    if prov == "SPECTRA6":
        return {
            "family": "spectra6",
            "brand_label": "Spectra 6 Full-Color",
            "body_top": (250, 251, 253),
            "body_bot": (229, 234, 240),
            "rim_light": (255, 255, 255),
            "rim_dark": (175, 184, 196),
            "bezel_l": 0.055,
            "bezel_r": 0.055,
            "bezel_t": 0.070,
            "bezel_b": 0.060,
            "led_pos": "top-center",
            "led_color": (16, 185, 129),
            "nfc": False,
            "mm": PHYSICAL_MM.get(inch, ""),
        }

    if is_freezer:
        return {
            "family": "hypoink_freezer",
            "brand_label": "Hypoink Freezer IP67",
            "body_top": (232, 241, 248),
            "body_bot": (203, 217, 230),
            "rim_light": (255, 255, 255),
            "rim_dark": (145, 165, 184),
            "bezel_l": 0.135,
            "bezel_r": 0.065,
            "bezel_t": 0.115,
            "bezel_b": 0.115,
            "led_pos": "left-top",
            "led_color": (59, 130, 246),
            "nfc": True,
            "mm": PHYSICAL_MM.get(inch, ""),
        }

    # Hypoink padrao (pequena com aba esquerda de bateria/NFC ou media/grande slim)
    return {
        "family": "hypoink_small" if is_small else "hypoink_slim",
        "brand_label": f"Hypoink {inch}",
        "body_top": (248, 249, 251),
        "body_bot": (226, 230, 236),
        "rim_light": (255, 255, 255),
        "rim_dark": (172, 179, 190),
        "bezel_l": 0.130 if is_small else 0.060,
        "bezel_r": 0.060 if is_small else 0.060,
        "bezel_t": 0.110 if is_small else 0.075,
        "bezel_b": 0.110 if is_small else 0.068,
        "led_pos": "left-top" if is_small else "top-center",
        "led_color": (239, 68, 68),
        "nfc": is_small,
        "mm": PHYSICAL_MM.get(inch, ""),
    }


def _lerp_rgb(a: Tuple[int, int, int], b: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    return (
        round(a[0] + (b[0] - a[0]) * t),
        round(a[1] + (b[1] - a[1]) * t),
        round(a[2] + (b[2] - a[2]) * t),
    )


def build_hardware_frame(model: Dict[str, Any]) -> Dict[str, Any]:
    """Gera (ou reaproveita) o PNG da carcaca fisica com recorte transparente na tela e retorna metadados."""
    HW_DIR.mkdir(parents=True, exist_ok=True)
    code = model["code"]
    prof = get_chassis_profile(model)
    sw_orig, sh_orig = int(model["width"]), int(model["height"])

    # Normaliza o tamanho do mockup para ~480px no maior lado (leve e super nitido)
    target_long = 440
    scale = target_long / max(sw_orig, sh_orig)
    scr_w = max(80, round(sw_orig * scale))
    scr_h = max(60, round(sh_orig * scale))

    bl = max(14, round(scr_w * prof["bezel_l"]))
    br = max(12, round(scr_w * prof["bezel_r"]))
    bt = max(14, round(scr_h * prof["bezel_t"]))
    bb = max(14, round(scr_h * prof["bezel_b"]))

    pad_shadow = 16
    body_w = scr_w + bl + br
    body_h = scr_h + bt + bb
    total_w = body_w + pad_shadow * 2
    total_h = body_h + pad_shadow * 2

    fname = f"frame_{code}.png"
    out_path = HW_DIR / fname

    if not out_path.exists():
        im = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        rad = max(10, min(22, round(min(body_w, body_h) * 0.08)))
        bx0, by0 = pad_shadow, pad_shadow
        bx1, by1 = bx0 + body_w - 1, by0 + body_h - 1

        # 1. Sombra suave realista de contato
        sh_im = Image.new("RGBA", (total_w, total_h), (0, 0, 0, 0))
        ImageDraw.Draw(sh_im).rounded_rectangle(
            (bx0 + 2, by0 + 5, bx1 + 2, by1 + 6), radius=rad, fill=(15, 23, 42, 72)
        )
        sh_im = sh_im.filter(ImageFilter.GaussianBlur(radius=7))
        im = Image.alpha_composite(im, sh_im)

        # 2. Corpo plastico ABS com degradê vertical suave (iluminacao de estudio)
        body_grad = Image.new("RGBA", (body_w, body_h), (0, 0, 0, 0))
        dg = ImageDraw.Draw(body_grad)
        for yy in range(body_h):
            col = _lerp_rgb(prof["body_top"], prof["body_bot"], yy / max(1, body_h - 1))
            dg.line((0, yy, body_w - 1, yy), fill=(*col, 255))
        body_mask = Image.new("L", (body_w, body_h), 0)
        ImageDraw.Draw(body_mask).rounded_rectangle((0, 0, body_w - 1, body_h - 1), radius=rad, fill=255)
        body_grad.putalpha(body_mask)
        im.paste(body_grad, (bx0, by0), body_grad)

        # 3. Chanfro 3D externo (highlight superior + sombra inferior)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((bx0, by0, bx1, by1), radius=rad, outline=(*prof["rim_dark"], 220), width=2)
        d.rounded_rectangle((bx0 + 2, by0 + 2, bx1 - 2, by1 - 2), radius=max(4, rad - 2), outline=(*prof["rim_light"], 190), width=1)

        # 4. Rebaixo (bezel interno) ao redor da janela da tela
        sx0, sy0 = bx0 + bl, by0 + bt
        sx1, sy1 = sx0 + scr_w - 1, sy0 + scr_h - 1
        d.rounded_rectangle((sx0 - 3, sy0 - 3, sx1 + 3, sy1 + 3), radius=4, outline=(*prof["rim_dark"], 170), width=2)
        d.rectangle((sx0 - 1, sy0 - 1, sx1 + 1, sy1 + 1), outline=(30, 35, 44, 210), width=1)

        # 5. LED indicador fisico (lente embutida)
        if prof["led_pos"] == "top-center":
            lx, ly = bx0 + body_w // 2, by0 + bt // 2
        elif prof["led_pos"] == "top-left":
            lx, ly = bx0 + max(10, bl // 2), by0 + max(10, bt // 2)
        else:  # left-top
            lx, ly = bx0 + bl // 2, sy0 + max(10, round(scr_h * 0.16))

        lr = max(3, min(5, round(min(body_w, body_h) * 0.016)))
        d.ellipse((lx - lr - 1, ly - lr - 1, lx + lr + 1, ly + lr + 1), fill=(*prof["rim_dark"], 210))
        d.ellipse((lx - lr, ly - lr, lx + lr, ly + lr), fill=(*prof["led_color"], 240))
        d.ellipse((lx - lr + 1, ly - lr + 1, lx - 1, ly - 1), fill=(255, 255, 255, 200))

        # 6. Simbolo sutil NFC na aba esquerda (modelos pequenos / Zkong)
        if prof["nfc"] and bl >= 24:
            nx, ny = bx0 + bl // 2, sy0 + round(scr_h * 0.62)
            nfc_col = (148, 163, 184, 150) if prof["family"] != "zkong_valley" else (148, 163, 184, 110)
            for rr in (4, 7, 10):
                d.arc((nx - rr, ny - rr, nx + rr, ny + rr), start=-45, end=45, fill=nfc_col, width=1)

        # 7. Recorta a janela exata da tela para 100% transparente (onde o template ao vivo aparece!)
        px = im.load()
        for yy in range(sy0, sy1 + 1):
            for xx in range(sx0, sx1 + 1):
                px[xx, yy] = (0, 0, 0, 0)

        try:
            im.save(out_path, "PNG")
        except OSError:
            pass

    sx0, sy0 = pad_shadow + bl, pad_shadow + bt
    return {
        "frame_url": f"/assets/hardware/{fname}",
        "brand_label": prof["brand_label"],
        "family": prof["family"],
        "mm": prof["mm"],
        "total_w": total_w,
        "total_h": total_h,
        "screen": {
            "left_pct": round(sx0 / total_w * 100, 4),
            "top_pct": round(sy0 / total_h * 100, 4),
            "width_pct": round(scr_w / total_w * 100, 4),
            "height_pct": round(scr_h / total_h * 100, 4),
        },
    }
