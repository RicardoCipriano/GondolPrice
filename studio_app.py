"""Servidor FastAPI do GondolPrice (Editor Standalone de Templates ESL com SQLite e Auth)."""
import base64
import io
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel

from studio_db import (
    SESSION_COOKIE_NAME,
    authenticate_user,
    create_session,
    delete_label_model,
    delete_session,
    delete_template_db,
    get_db_stats,
    get_db_engine_label,
    get_label_model,
    get_session_user,
    get_template_db,
    init_db,
    list_label_models,
    list_templates_db,
    register_asset_db,
    register_user,
    save_template_db,
    upsert_label_model,
)
from studio_cartazista import build_cartazista_item, list_cartazista_items
from studio_exporters import export_hypoink_zip, export_zkong_zip
from studio_hardware import build_hardware_frame
from studio_models import (
    BIND_FIELDS,
    FONT_CATALOG,
    FONTS_BY_ID,
    GONDOLTONE_PALETTE,
    MODELS_BY_CODE,
)
from studio_presets import (
    ASSETS_DIR,
    LIB_DIR,
    UPLOADS_DIR,
    build_preset,
    ensure_studio_assets,
)
from studio_renderer import image_to_base64_png, quantize_to_palette, render_template, render_template_hd

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
HYPOINK_BG_DIR = BASE_DIR / "modelos_hypoink_limpos"

ensure_studio_assets()
init_db()
if not os.environ.get("VERCEL"):
    STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="GondolPrice", version="2.0.0")

PUBLIC_API_PATHS = {
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/logout",
    "/api/auth/me",
    "/api/system/status",
}


@app.middleware("http")
async def auth_and_cache_middleware(request: Request, call_next):
    path = request.url.path
    token = request.cookies.get(SESSION_COOKIE_NAME)
    user = get_session_user(token)
    request.state.user = user

    # Protege endpoints /api/* (exceto auth e status publico)
    if path.startswith("/api/") and path not in PUBLIC_API_PATHS and not user:
        return JSONResponse({"detail": "Sessao expirada ou nao autenticada."}, status_code=401)

    response = await call_next(request)
    if path in ("/", "/login") or path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
if os.environ.get("VERCEL") and UPLOADS_DIR.exists():
    app.mount("/assets/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
if HYPOINK_BG_DIR.exists():
    app.mount("/hypoink-bg", StaticFiles(directory=str(HYPOINK_BG_DIR)), name="hypoink-bg")


# ---------------- SCHEMAS ----------------

class LoginRequest(BaseModel):
    username: str
    password: str
    remember: bool = False


class RegisterRequest(BaseModel):
    display_name: str
    username: str
    password: str
    remember: bool = True


class RenderRequest(BaseModel):
    template: Dict[str, Any]
    product_id: Optional[str] = None
    product: Optional[Dict[str, Any]] = None
    use_bind_data: bool = True
    scale: int = 2
    hd_edit: bool = True


class SaveTemplateRequest(BaseModel):
    filename: Optional[str] = None
    template: Dict[str, Any]


class LabelModelRequest(BaseModel):
    code: str
    label: Optional[str] = None
    family: str = "Personalizado"
    width: int
    height: int
    paleta: str = "BWRY"


# ---------------- PAGES ----------------

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    if getattr(request.state, "user", None):
        return RedirectResponse(url="/", status_code=302)
    f = STATIC_DIR / "login.html"
    if not f.exists():
        return HTMLResponse("<h1>GondolPrice Login</h1><p>login.html nao encontrado.</p>", status_code=200)
    return HTMLResponse(f.read_text(encoding="utf-8"))


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    if not getattr(request.state, "user", None):
        return RedirectResponse(url="/login", status_code=302)
    idx_file = STATIC_DIR / "index.html"
    if not idx_file.exists():
        return HTMLResponse("<h1>GondolPrice</h1><p>Frontend ainda nao criado.</p>", status_code=200)
    return HTMLResponse(idx_file.read_text(encoding="utf-8"))


# ---------------- AUTH API ----------------

@app.post("/api/auth/login")
def api_login(req: LoginRequest) -> JSONResponse:
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Usuário ou senha inválidos.")
    token = create_session(user["id"], remember=req.remember, user=user)
    resp = JSONResponse({"ok": True, "user": user})
    max_age = 60 * 60 * 24 * 30 if req.remember else 60 * 60 * 12
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=bool(os.environ.get("VERCEL")),
        max_age=max_age,
        path="/",
    )
    return resp


@app.post("/api/auth/register")
def api_register(req: RegisterRequest) -> JSONResponse:
    try:
        user = register_user(req.username, req.password, req.display_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    token = create_session(user["id"], remember=req.remember, user=user)
    resp = JSONResponse({"ok": True, "user": user})
    max_age = 60 * 60 * 24 * 30 if req.remember else 60 * 60 * 12
    resp.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=bool(os.environ.get("VERCEL")),
        max_age=max_age,
        path="/",
    )
    return resp


@app.post("/api/auth/logout")
def api_logout(request: Request) -> JSONResponse:
    token = request.cookies.get(SESSION_COOKIE_NAME)
    delete_session(token)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return resp


@app.get("/api/auth/me")
def api_me(request: Request) -> Dict[str, Any]:
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Não autenticado")
    return {"user": user}


@app.get("/api/system/status")
def api_system_status() -> Dict[str, Any]:
    stats = get_db_stats()
    return {
        "brand": "GondolPrice",
        "engine": get_db_engine_label(),
        "users_count": stats["users"],
        "models_count": stats["models"],
        "templates_count": stats["templates"],
    }


# ---------------- CATALOG & MODELS API ----------------

@app.get("/api/catalog")
def get_catalog(request: Request) -> Dict[str, Any]:
    fonts = [f for f in FONT_CATALOG if f["id"] in FONTS_BY_ID]
    db_models = list_label_models()
    models_with_hw = [{**m, "hardware": build_hardware_frame(m)} for m in db_models]
    return {
        "brand": "GondolPrice",
        "user": getattr(request.state, "user", None),
        "models": models_with_hw,
        "fonts": fonts,
        "bind_fields": BIND_FIELDS,
        "gondoltone": GONDOLTONE_PALETTE,
    }


@app.get("/api/cartazista")
def api_list_cartazista() -> Dict[str, Any]:
    return {"items": list_cartazista_items()}


@app.get("/api/cartazista/{item_id}")
def api_get_cartazista(
    item_id: str,
    width: int = 400,
    height: int = 300,
    paleta: str = "BWRY",
    model_code: str = "ESL-42BWRY",
) -> Dict[str, Any]:
    res = build_cartazista_item(item_id, width=width, height=height, paleta=paleta, model_code=model_code)
    if not res:
        raise HTTPException(status_code=404, detail="Modelo Cartazista BR nao encontrado")
    return res


@app.get("/api/models")
def api_list_models() -> Dict[str, Any]:
    db_models = list_label_models()
    return {"models": [{**m, "hardware": build_hardware_frame(m)} for m in db_models]}


@app.post("/api/models")
def api_save_model(req: LabelModelRequest) -> Dict[str, Any]:
    try:
        saved = upsert_label_model(req.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"model": {**saved, "hardware": build_hardware_frame(saved)}}


@app.delete("/api/models/{code}")
def api_delete_model(code: str) -> Dict[str, Any]:
    ok = delete_label_model(code)
    if not ok:
        raise HTTPException(status_code=400, detail="Apenas modelos personalizados podem ser removidos.")
    return {"status": "deleted"}


@app.get("/api/fonts/{font_id}")
def serve_font(font_id: str) -> FileResponse:
    path = FONTS_BY_ID.get(font_id)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Fonte nao encontrada")
    return FileResponse(str(path), media_type="font/ttf")


@app.get("/api/preset/{preset_id}")
def get_preset(preset_id: str, model_code: str = "ESL-42BWRY", width: Optional[int] = None,
               height: Optional[int] = None, paleta: Optional[str] = None) -> Dict[str, Any]:
    info = get_label_model(model_code) or MODELS_BY_CODE.get(model_code) or MODELS_BY_CODE["ESL-42BWRY"]
    w = int(width or info["width"])
    h = int(height or info["height"])
    pal = paleta or info["paleta"]
    return build_preset(preset_id, info["code"], w, h, pal)


# ---------------- RENDER & EXPORT ----------------

def _pick_product(req: RenderRequest) -> Optional[Dict[str, Any]]:
    if not req.use_bind_data:
        return None
    return req.product or None


@app.get("/api/icon-preview/{icon_name}")
def icon_preview(icon_name: str, frame: str = "circle", paleta: str = "BWRY") -> Response:
    tpl = {
        "model_code": "ESL-42BWRY",
        "width": 120,
        "height": 120,
        "paleta": paleta if paleta in ("BW", "BWR", "BWRY", "6C") else "BWRY",
        "bg_mode": "solid",
        "bg_color": "#FFFFFF",
        "blocks": [
            {
                "id": "ico_prev",
                "type": "icon",
                "x": 6, "y": 6, "w": 108, "h": 108,
                "icon_name": icon_name,
                "icon_frame": frame,
                "color": "#000000",
                "bg_color": "#FFFF00" if paleta in ("BWRY", "6C") else ("#FF0000" if paleta == "BWR" else "#FFFFFF"),
            }
        ],
    }
    res = render_template(tpl, None)
    buf = io.BytesIO()
    res["image"].save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


@app.post("/api/render")
def api_render(req: RenderRequest) -> Dict[str, Any]:
    t0 = time.perf_counter()
    prod = _pick_product(req)
    res = render_template(req.template, prod)
    preview_hd = None
    if req.hd_edit:
        hd_img = render_template_hd(req.template, prod)
        preview_hd = image_to_base64_png(hd_img, scale=1)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    return {
        "preview_1x": image_to_base64_png(res["image"], scale=1),
        "preview_hd": preview_hd,
        "preview_zoom": image_to_base64_png(res["image"], scale=max(1, min(4, req.scale))),
        "width": res["width"],
        "height": res["height"],
        "paleta": res["paleta"],
        "colors_count": res["colors_count"],
        "rule_result": res["rule_result"],
        "render_ms": elapsed_ms,
    }


@app.post("/api/export")
def api_export(req: RenderRequest) -> Response:
    prod = _pick_product(req)
    res = render_template(req.template, prod)
    buf = io.BytesIO()
    res["image"].save(buf, format="PNG", optimize=True)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", req.template.get("name", "template")).strip("_") or "template"
    filename = f"{safe_name}_{res['width']}x{res['height']}_{res['paleta']}.png"
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/export/hypoink")
def api_export_hypoink(req: RenderRequest) -> Response:
    raw_zip, filename = export_hypoink_zip(req.template)
    return Response(
        content=raw_zip,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/export/zkong")
def api_export_zkong(req: RenderRequest) -> Response:
    raw_zip, filename = export_zkong_zip(req.template)
    return Response(
        content=raw_zip,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------- LIBRARY & UPLOADS ----------------

@app.get("/api/library")
def get_library() -> Dict[str, Any]:
    library: List[Dict[str, str]] = []
    uploads: List[Dict[str, str]] = []
    hypoink_bgs: List[Dict[str, str]] = []

    if LIB_DIR.exists():
        for p in sorted(LIB_DIR.glob("*.png")):
            library.append({"name": p.stem.replace("_", " ").title(), "file": p.name, "url": f"/assets/library/{p.name}"})
    if UPLOADS_DIR.exists():
        for p in sorted(UPLOADS_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
                uploads.append({"name": p.name, "file": p.name, "url": f"/assets/uploads/{p.name}"})
    if HYPOINK_BG_DIR.exists():
        for p in sorted(HYPOINK_BG_DIR.glob("*.png")):
            if not p.name.startswith("_"):
                hypoink_bgs.append({"name": p.stem, "file": p.name, "url": f"/hypoink-bg/{p.name}"})

    return {"library": library, "uploads": uploads, "hypoink_bgs": hypoink_bgs}


@app.post("/api/library/upload")
async def upload_library_image(request: Request, file: UploadFile = File(...)) -> Dict[str, Any]:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Arquivo vazio")
    try:
        im = Image.open(io.BytesIO(raw))
        im.verify()
    except Exception:
        raise HTTPException(status_code=400, detail="Imagem invalida")

    orig = Path(file.filename or "upload.png").stem
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", orig).strip("_") or "img"
    fname = f"{safe}_{int(time.time())}.png"
    out_path = UPLOADS_DIR / fname
    im_rgba = Image.open(io.BytesIO(raw)).convert("RGBA")
    if im_rgba.width > 1600 or im_rgba.height > 1200:
        im_rgba.thumbnail((1600, 1200), Image.Resampling.LANCZOS)
    im_rgba.save(out_path, "PNG")

    buf = io.BytesIO()
    im_rgba.save(buf, format="PNG", optimize=True)
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    url = f"/assets/uploads/{fname}"
    uname = (getattr(request.state, "user", None) or {}).get("username", "gondolprice")
    register_asset_db(fname, url, category="upload", username=uname)
    return {
        "name": fname,
        "file": fname,
        "url": url,
        "data_url": data_url,
        "serverless": bool(os.environ.get("VERCEL")),
    }


@app.post("/api/dither-preview")
async def dither_preview(
    file: UploadFile = File(...),
    paleta: str = Form("BWRY"),
    method: str = Form("floyd_steinberg"),
    max_w: int = Form(400),
    max_h: int = Form(300),
) -> Dict[str, Any]:
    raw = await file.read()
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    im.thumbnail((max(16, max_w), max(16, max_h)), Image.Resampling.LANCZOS)
    q_p, mask = quantize_to_palette(im, paleta, method=method)
    rgba = q_p.convert("RGBA")
    if mask is not None:
        rgba.putalpha(mask)
    buf = io.BytesIO()
    rgba.save(buf, format="PNG")
    b64 = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return {"dithered": b64, "width": rgba.width, "height": rgba.height, "paleta": paleta, "method": method}


# ---------------- TEMPLATES (SQLITE / NEON) ----------------

def _user_ctx(request: Request) -> tuple[str, bool]:
    u = getattr(request.state, "user", None) or {}
    uname = str(u.get("username") or "").strip().lower()
    is_admin = (u.get("role") == "admin" or uname == "gondolprice")
    return uname, is_admin


@app.get("/api/templates")
def list_templates(request: Request) -> Dict[str, Any]:
    uname, is_admin = _user_ctx(request)
    return {"templates": list_templates_db(username=uname, is_admin=is_admin)}


@app.get("/api/templates/{filename}")
def load_template(request: Request, filename: str) -> JSONResponse:
    uname, is_admin = _user_ctx(request)
    data = get_template_db(filename, username=uname, is_admin=is_admin)
    if data is None:
        raise HTTPException(status_code=404, detail="Template nao encontrado")
    return JSONResponse(data)


@app.post("/api/templates")
def save_template(request: Request, req: SaveTemplateRequest) -> Dict[str, str]:
    uname, is_admin = _user_ctx(request)
    slug = save_template_db(req.template, filename=req.filename, username=uname or "gondolprice", is_admin=is_admin)
    return {"filename": slug, "status": "saved"}


@app.delete("/api/templates/{filename}")
def delete_template(request: Request, filename: str) -> Dict[str, Any]:
    uname, is_admin = _user_ctx(request)
    deleted = delete_template_db(filename, username=uname, is_admin=is_admin)
    return {"status": "deleted", "deleted": deleted}


if __name__ == "__main__":
    print("\n  GondolPrice Studio rodando em: http://127.0.0.1:8765\n")
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")
