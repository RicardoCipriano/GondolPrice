"""Camada de persistencia SQLite e autenticacao do GondolPrice."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

from studio_models import HARDWARE_CATALOG

BASE_DIR = Path(__file__).resolve().parent
IS_VERCEL = bool(os.environ.get("VERCEL"))
DB_PATH = Path("/tmp/gondolprice.db") if IS_VERCEL else (BASE_DIR / "gondolprice.db")
LEGACY_TEMPLATES_DIR = BASE_DIR / "templates_studio"

SESSION_COOKIE_NAME = "gp_session"
PBKDF2_ITERATIONS = 180_000
_SESSION_SECRET = (
    os.environ.get("GP_SESSION_SECRET")
    or "gp-studio-session-key-2026-gondolprice-v2"
).encode("utf-8")


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


# ---------------- MOTOR DE BANCO (SQLite local / Postgres Neon na nuvem) ----------------

def _pg_url() -> str:
    for key in (
        "DATABASE_URL_UNPOOLED",
        "POSTGRES_URL_NON_POOLING",
        "DATABASE_URL",
        "POSTGRES_URL",
    ):
        val = (os.environ.get(key) or "").strip()
        if val.startswith(("postgres://", "postgresql://")):
            return val
    return ""


PG_URL = _pg_url()
PG_SCHEMA = "gondolprice"  # schema isolado: nao conflita com tabelas de outros apps no mesmo banco
DB_ENGINE = "postgres" if PG_URL else "sqlite"
DB_ERROR = ""
_PG_DB_OVERRIDE: Dict[str, str] = {}


class _PgRow(dict):
    """Linha compativel com sqlite3.Row: acesso por nome ou por indice."""

    def __init__(self, cols: List[str], values: List[Any]):
        super().__init__(zip(cols, values))
        self._values = list(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


class _PgCursor:
    def __init__(self, cur):
        self._cur = cur

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def _cols(self) -> List[str]:
        return [d[0] for d in (self._cur.description or [])]

    def fetchone(self):
        if self._cur.description is None:
            return None
        row = self._cur.fetchone()
        return _PgRow(self._cols(), row) if row is not None else None

    def fetchall(self):
        if self._cur.description is None:
            return []
        cols = self._cols()
        return [_PgRow(cols, r) for r in self._cur.fetchall()]


def _to_pg_sql(sql: str) -> str:
    s = sql
    s = s.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    s = s.replace("code TEXT PRIMARY KEY,", "code TEXT PRIMARY KEY,\n                seq SERIAL,")
    s = s.replace("rowid ASC", "seq ASC")
    if re.search(r"INSERT\s+OR\s+IGNORE\s+INTO", s, re.I):
        s = re.sub(r"INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", s, flags=re.I).rstrip().rstrip(";")
        s += " ON CONFLICT DO NOTHING"
    return s.replace("?", "%s")


class _PgConn:
    """Adaptador minimo que imita a API de sqlite3.Connection usada neste modulo."""

    def __init__(self, url: str):
        import ssl
        from urllib.parse import parse_qs, unquote, urlparse

        import pg8000.dbapi

        u = urlparse(url)
        params = parse_qs(u.query)
        sslmode = (params.get("sslmode") or ["require"])[0]
        ctx = None
        if sslmode != "disable":
            ctx = ssl.create_default_context()
        ctx_kwargs = dict(
            user=unquote(u.username or ""),
            password=unquote(u.password or ""),
            host=u.hostname,
            port=u.port or 5432,
            ssl_context=ctx,
            timeout=20,
        )
        dbname = _PG_DB_OVERRIDE.get("name") or (u.path or "/").lstrip("/") or "postgres"
        try:
            self._conn = pg8000.dbapi.connect(database=dbname, **ctx_kwargs)
        except Exception as exc:
            info = exc.args[0] if exc.args and isinstance(exc.args[0], dict) else {}
            if info.get("C") != "3D000":  # 3D000 = banco inexistente
                raise
            # Banco do endereco nao existe (ex.: store Neon antigo): procura um banco do usuario ou cria um
            admin = pg8000.dbapi.connect(database="postgres", **ctx_kwargs)
            try:
                admin.autocommit = True
                cur = admin.cursor()
                cur.execute(
                    "SELECT datname FROM pg_database WHERE NOT datistemplate AND datname <> 'postgres' "
                    "AND has_database_privilege(datname, 'CREATE') ORDER BY datname"
                )
                found = [r[0] for r in cur.fetchall()]
                safe_db = found[0] if found else ""
                if not safe_db:
                    safe_db = re.sub(r"[^A-Za-z0-9_]", "", dbname) or "gondolprice"
                    try:
                        cur.execute(f'CREATE DATABASE "{safe_db}"')
                    except Exception as cexc:
                        raise RuntimeError(f"Nenhum banco disponivel e CREATE DATABASE falhou: {cexc}")
            finally:
                admin.close()
            _PG_DB_OVERRIDE["name"] = safe_db
            self._conn = pg8000.dbapi.connect(database=safe_db, **ctx_kwargs)
        cur = self._conn.cursor()
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {PG_SCHEMA}")
        cur.execute(f"SET search_path TO {PG_SCHEMA}")

    def execute(self, sql: str, params: tuple = ()) -> _PgCursor:
        cur = self._conn.cursor()
        cur.execute(_to_pg_sql(sql), tuple(params))
        return _PgCursor(cur)

    def executescript(self, script: str) -> None:
        cur = self._conn.cursor()
        for stmt in script.split(";"):
            if stmt.strip():
                cur.execute(_to_pg_sql(stmt))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self._conn.commit()
            else:
                self._conn.rollback()
        finally:
            try:
                self._conn.close()
            except Exception:
                pass
        return False


def _sqlite_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def get_conn():
    if DB_ENGINE == "postgres":
        return _PgConn(PG_URL)
    return _sqlite_conn()


def get_db_engine_label() -> str:
    if DB_ENGINE == "postgres":
        return "PostgreSQL (Neon)"
    if DB_ERROR:
        return f"SQLite (fallback: {DB_ERROR[:400]})"
    return "SQLite WAL"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iters_s, salt, digest_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iters_s))
        return hmac.compare_digest(dk.hex(), digest_hex)
    except Exception:
        return False


def init_db() -> None:
    """Inicializa o banco; se o Postgres falhar, cai para SQLite para o sistema nao sair do ar."""
    global DB_ENGINE, DB_ERROR
    try:
        _init_db_impl()
    except Exception as exc:
        if DB_ENGINE != "postgres":
            raise
        DB_ERROR = f"{type(exc).__name__}: {exc}"
        print(f"[GondolPrice] Falha ao conectar no Postgres, usando SQLite: {DB_ERROR}")
        DB_ENGINE = "sqlite"
        _init_db_impl()


def _init_db_impl() -> None:
    """Cria tabelas, semeia usuario admin, catalogo de etiquetas e migra templates legados."""
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'admin',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS label_models (
                code TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                family TEXT NOT NULL,
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                paleta TEXT NOT NULL,
                is_custom INTEGER NOT NULL DEFAULT 0,
                extra_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                model_code TEXT NOT NULL DEFAULT '',
                width INTEGER NOT NULL,
                height INTEGER NOT NULL,
                paleta TEXT NOT NULL,
                blocks_count INTEGER NOT NULL DEFAULT 0,
                template_json TEXT NOT NULL,
                created_by TEXT NOT NULL DEFAULT 'gondolprice',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT UNIQUE NOT NULL,
                category TEXT NOT NULL DEFAULT 'upload',
                url TEXT NOT NULL,
                uploaded_by TEXT NOT NULL DEFAULT 'gondolprice',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_expires ON sessions(expires_at);
            CREATE INDEX IF NOT EXISTS idx_templates_updated ON templates(updated_at DESC);
            """
        )

        now = _now_iso()

        # 1. Semeia usuario administrador padrao (gondolprice / gondoladmin)
        existing_admin = conn.execute(
            "SELECT id FROM users WHERE username = ?", ("gondolprice",)
        ).fetchone()
        if not existing_admin:
            conn.execute(
                """
                INSERT INTO users (username, password_hash, display_name, role, active, created_at)
                VALUES (?, ?, ?, 'admin', 1, ?)
                """,
                ("gondolprice", hash_password("gondoladmin"), "Administrador GondolPrice", now),
            )

        # 2. Semeia modelos de etiquetas do catalogo padrao (pula se ja estiverem todos no banco)
        seeded_codes = {r["code"] for r in conn.execute("SELECT code FROM label_models").fetchall()}
        for m in HARDWARE_CATALOG:
            if m["code"] in seeded_codes:
                continue
            extra = {k: v for k, v in m.items() if k not in ("code", "label", "family", "width", "height", "paleta")}
            conn.execute(
                """
                INSERT OR IGNORE INTO label_models
                (code, label, family, width, height, paleta, is_custom, extra_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
                """,
                (
                    m["code"],
                    m.get("label", m["code"]),
                    m.get("family", "Hypoink"),
                    int(m["width"]),
                    int(m["height"]),
                    m["paleta"],
                    json.dumps(extra, ensure_ascii=False),
                    now,
                    now,
                ),
            )

        # 3. Migra templates JSON legados de templates_studio/ para o SQLite (sem sobrescrever)
        if LEGACY_TEMPLATES_DIR.exists():
            existing_slugs = {r["slug"] for r in conn.execute("SELECT slug FROM templates").fetchall()}
            for p in sorted(LEGACY_TEMPLATES_DIR.glob("*.json")):
                if p.name in existing_slugs:
                    continue
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    slug = p.name
                    conn.execute(
                        """
                        INSERT OR IGNORE INTO templates
                        (slug, name, model_code, width, height, paleta, blocks_count, template_json, created_by, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'gondolprice', ?, ?)
                        """,
                        (
                            slug,
                            str(data.get("name") or p.stem),
                            str(data.get("model_code") or data.get("model") or ""),
                            int(data.get("width") or 250),
                            int(data.get("height") or 128),
                            str(data.get("paleta") or "BWRY"),
                            len(data.get("blocks", [])),
                            json.dumps(data, ensure_ascii=False),
                            now,
                            now,
                        ),
                    )
                except Exception:
                    continue


# ---------------- AUTH & SESSIONS ----------------

def register_user(username: str, password: str, display_name: str) -> Dict[str, Any]:
    uname = (username or "").strip().lower()
    dname = (display_name or "").strip()
    pwd = password or ""

    if len(dname) < 2:
        raise ValueError("Informe seu nome (mínimo 2 caracteres).")
    if len(uname) < 3 or not re.match(r"^[a-z0-9._@-]{3,64}$", uname):
        raise ValueError("O usuário deve ter entre 3 e 64 caracteres (letras, números, ponto, @, - ou _).")
    if len(pwd) < 6:
        raise ValueError("A senha deve ter pelo menos 6 caracteres.")

    now = _now_iso()
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT id FROM users WHERE lower(username) = ?", (uname,)
        ).fetchone()
        if exists:
            raise ValueError("Este usuário já está em uso. Escolha outro ou faça login.")

        conn.execute(
            """
            INSERT INTO users (username, password_hash, display_name, role, active, created_at, last_login_at)
            VALUES (?, ?, ?, 'operator', 1, ?, ?)
            """,
            (uname, hash_password(pwd), dname, now, now),
        )
        new_row = conn.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
        uid = int(new_row["id"])

    return {
        "id": uid,
        "username": uname,
        "display_name": dname,
        "role": "operator",
    }


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    uname = (username or "").strip().lower()
    if not uname or not password:
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE lower(username) = ? AND active = 1", (uname,)
        ).fetchone()
        if not row or not verify_password(password, row["password_hash"]):
            return None
        conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (_now_iso(), row["id"]))
        return {
            "id": row["id"],
            "username": row["username"],
            "display_name": row["display_name"],
            "role": row["role"],
        }


def _sign_session_payload(payload: Dict[str, Any]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(_SESSION_SECRET, b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def _verify_session_token(token: str) -> Optional[Dict[str, Any]]:
    if "." not in token:
        return None
    try:
        b64, sig = token.split(".", 1)
        expected = hmac.new(_SESSION_SECRET, b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        padded = b64 + "=" * (-len(b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if int(payload.get("exp", 0)) <= int(dt.datetime.now(dt.timezone.utc).timestamp()):
            return None
        return {
            "id": int(payload.get("uid", 1)),
            "username": str(payload.get("un", "gondolprice")),
            "display_name": str(payload.get("dn", "Administrador GondolPrice")),
            "role": str(payload.get("role", "admin")),
        }
    except Exception:
        return None


def create_session(user_id: int, remember: bool = False, user: Optional[Dict[str, Any]] = None) -> str:
    now = dt.datetime.now(dt.timezone.utc)
    ttl_hours = 24 * 30 if remember else 12
    expires = now + dt.timedelta(hours=ttl_hours)

    if user is None:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT id, username, display_name, role FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            user = dict(row) if row else {"id": user_id, "username": "gondolprice", "display_name": "Administrador GondolPrice", "role": "admin"}

    token = _sign_session_payload({
        "uid": user["id"],
        "un": user["username"],
        "dn": user["display_name"],
        "role": user["role"],
        "exp": int(expires.timestamp()),
        "jti": secrets.token_hex(8),
    })

    try:
        with get_conn() as conn:
            conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now.isoformat(),))
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token, user_id, now.isoformat(), expires.isoformat()),
            )
    except Exception:
        pass
    return token


def get_session_user(token: Optional[str]) -> Optional[Dict[str, Any]]:
    if not token:
        return None
    # 1. Validacao stateless HMAC (funciona entre multiplas instancias Serverless na Vercel)
    stateless_user = _verify_session_token(token)
    if stateless_user:
        return stateless_user
    # 2. Fallback para sessoes legadas no SQLite local
    now_iso = _now_iso()
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT u.id, u.username, u.display_name, u.role
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ? AND s.expires_at > ? AND u.active = 1
            """,
            (token, now_iso),
        ).fetchone()
        return dict(row) if row else None


def delete_session(token: Optional[str]) -> None:
    if not token:
        return
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


# ---------------- LABEL MODELS ----------------

def list_label_models() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM label_models ORDER BY is_custom ASC, rowid ASC"
        ).fetchall()
    out: List[Dict[str, Any]] = []
    for r in rows:
        extra = {}
        try:
            extra = json.loads(r["extra_json"] or "{}")
        except Exception:
            pass
        item = {
            **extra,
            "code": r["code"],
            "label": r["label"],
            "family": r["family"],
            "width": r["width"],
            "height": r["height"],
            "paleta": r["paleta"],
            "is_custom": bool(r["is_custom"]),
        }
        out.append(item)
    return out


def get_label_model(code: str) -> Optional[Dict[str, Any]]:
    with get_conn() as conn:
        r = conn.execute("SELECT * FROM label_models WHERE code = ?", (code,)).fetchone()
    if not r:
        return None
    extra = json.loads(r["extra_json"] or "{}")
    return {
        **extra,
        "code": r["code"],
        "label": r["label"],
        "family": r["family"],
        "width": r["width"],
        "height": r["height"],
        "paleta": r["paleta"],
        "is_custom": bool(r["is_custom"]),
    }


def upsert_label_model(data: Dict[str, Any]) -> Dict[str, Any]:
    code = re.sub(r"[^A-Za-z0-9_-]+", "", str(data.get("code") or "")).upper()
    if not code:
        raise ValueError("Codigo do modelo obrigatorio")
    now = _now_iso()
    width = max(64, int(data.get("width") or 250))
    height = max(64, int(data.get("height") or 128))
    paleta = str(data.get("paleta") or "BWRY").upper()
    if paleta not in ("BW", "BWR", "BWRY", "6C"):
        paleta = "BWRY"
    label = str(data.get("label") or f"{code} ({width}×{height} • {paleta})")
    family = str(data.get("family") or "Personalizado")
    extra = {k: v for k, v in data.items() if k not in ("code", "label", "family", "width", "height", "paleta", "is_custom")}
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO label_models (code, label, family, width, height, paleta, is_custom, extra_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                label = excluded.label,
                family = excluded.family,
                width = excluded.width,
                height = excluded.height,
                paleta = excluded.paleta,
                extra_json = excluded.extra_json,
                updated_at = excluded.updated_at
            """,
            (code, label, family, width, height, paleta, json.dumps(extra, ensure_ascii=False), now, now),
        )
    return get_label_model(code) or {}


def delete_label_model(code: str) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM label_models WHERE code = ? AND is_custom = 1", (code,))
        return cur.rowcount > 0


# ---------------- TEMPLATES ----------------

def list_templates_db(username: Optional[str] = None, is_admin: bool = False) -> List[Dict[str, Any]]:
    uname = (username or "").strip().lower()
    with get_conn() as conn:
        if is_admin or not uname:
            rows = conn.execute(
                """
                SELECT id, slug, name, model_code, width, height, paleta, blocks_count, created_by, created_at, updated_at
                FROM templates
                ORDER BY updated_at DESC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, slug, name, model_code, width, height, paleta, blocks_count, created_by, created_at, updated_at
                FROM templates
                WHERE lower(created_by) = ?
                ORDER BY updated_at DESC
                """,
                (uname,),
            ).fetchall()
    return [
        {
            "id": r["id"],
            "filename": r["slug"],
            "name": r["name"],
            "model_code": r["model_code"],
            "width": r["width"],
            "height": r["height"],
            "paleta": r["paleta"],
            "blocks_count": r["blocks_count"],
            "created_by": r["created_by"],
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        }
        for r in rows
    ]


def get_template_db(slug: str, username: Optional[str] = None, is_admin: bool = False) -> Optional[Dict[str, Any]]:
    safe = Path(slug).name
    uname = (username or "").strip().lower()
    with get_conn() as conn:
        if is_admin or not uname:
            row = conn.execute("SELECT template_json FROM templates WHERE slug = ?", (safe,)).fetchone()
        else:
            row = conn.execute(
                "SELECT template_json FROM templates WHERE slug = ? AND lower(created_by) = ?",
                (safe, uname),
            ).fetchone()
    if not row:
        return None
    return json.loads(row["template_json"])


def save_template_db(
    template: Dict[str, Any],
    filename: Optional[str] = None,
    username: str = "gondolprice",
    is_admin: bool = False,
) -> str:
    uname = (username or "gondolprice").strip().lower()
    name = str(template.get("name") or "template")
    if filename:
        slug = Path(filename).name
        if not slug.endswith(".json"):
            slug += ".json"
    else:
        base_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_").lower() or "template"
        slug = f"{base_slug}.json"

    now = _now_iso()
    model_code = str(template.get("model_code") or template.get("model") or "")
    width = int(template.get("width") or 250)
    height = int(template.get("height") or 128)
    paleta = str(template.get("paleta") or "BWRY")
    blocks_count = len(template.get("blocks", []))
    raw_json = json.dumps(template, ensure_ascii=False)

    with get_conn() as conn:
        # Evita colisao de slug entre usuarios diferentes (ex.: usuario comum salvando com mesmo nome de outro)
        existing = conn.execute("SELECT created_by FROM templates WHERE slug = ?", (slug,)).fetchone()
        if existing and not is_admin and str(existing["created_by"] or "").strip().lower() != uname:
            user_tag = re.sub(r"[^a-z0-9]+", "", uname)[:12] or "user"
            stem = slug[:-5] if slug.endswith(".json") else slug
            slug = f"{stem}__{user_tag}.json"

        conn.execute(
            """
            INSERT INTO templates (slug, name, model_code, width, height, paleta, blocks_count, template_json, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(slug) DO UPDATE SET
                name = excluded.name,
                model_code = excluded.model_code,
                width = excluded.width,
                height = excluded.height,
                paleta = excluded.paleta,
                blocks_count = excluded.blocks_count,
                template_json = excluded.template_json,
                updated_at = excluded.updated_at
            """,
            (slug, name, model_code, width, height, paleta, blocks_count, raw_json, uname, now, now),
        )
    return slug


def delete_template_db(slug: str, username: Optional[str] = None, is_admin: bool = False) -> bool:
    safe = Path(slug).name
    uname = (username or "").strip().lower()
    with get_conn() as conn:
        if is_admin or not uname:
            cur = conn.execute("DELETE FROM templates WHERE slug = ?", (safe,))
        else:
            cur = conn.execute(
                "DELETE FROM templates WHERE slug = ? AND lower(created_by) = ?",
                (safe, uname),
            )
        return cur.rowcount > 0


# ---------------- ASSETS ----------------

def register_asset_db(filename: str, url: str, category: str = "upload", username: str = "gondolprice") -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO assets (filename, category, url, uploaded_by, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(filename) DO UPDATE SET
                category = excluded.category,
                url = excluded.url,
                uploaded_by = excluded.uploaded_by,
                created_at = excluded.created_at
            """,
            (filename, category, url, username, _now_iso()),
        )


def get_db_stats() -> Dict[str, int]:
    with get_conn() as conn:
        return {
            "templates": conn.execute("SELECT COUNT(*) FROM templates").fetchone()[0],
            "models": conn.execute("SELECT COUNT(*) FROM label_models").fetchone()[0],
            "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "assets": conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0],
        }
