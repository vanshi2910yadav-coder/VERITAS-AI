"""Email and password login with private history. Off unless VERITAS_SECRET_KEY is set."""
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse, Response

from app.config import get_settings
from app.database.sqlite import get_connection

_failures = {}
_scans = {}


def _db():
    return get_connection(get_settings().database_path)


def _setup(db):
    db.execute("CREATE TABLE IF NOT EXISTS veritas_users (id TEXT PRIMARY KEY, email TEXT UNIQUE, password_hash TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS veritas_scan_owners (scan_id TEXT PRIMARY KEY, user_id TEXT)")


def _setup_account(db):
    db.execute("CREATE TABLE IF NOT EXISTS veritas_profiles (user_id TEXT PRIMARY KEY, name TEXT, phone TEXT)")
    db.execute("CREATE TABLE IF NOT EXISTS veritas_library (id TEXT PRIMARY KEY, user_id TEXT, kind TEXT, "
               "label TEXT, result TEXT, created_at TEXT)")


def _save_profile(db, user_id, data):
    _setup_account(db)
    name, phone = (str(data.get(k) or "").strip() for k in ("name", "phone"))
    db.execute("INSERT INTO veritas_profiles VALUES (?, ?, ?) ON CONFLICT (user_id) "
               "DO UPDATE SET name = excluded.name, phone = excluded.phone", (user_id, name[:60], phone[:20]))


async def _me(request, user_id, library):
    data = await request.json() if request.method == "POST" else None
    with _db() as db:
        _setup(db)
        _setup_account(db)
        if library:
            rows = db.execute("SELECT id, kind, label, result, created_at FROM veritas_library "
                              "WHERE user_id = ? ORDER BY created_at DESC LIMIT 100", (user_id,)).fetchall()
            return JSONResponse([dict(row) for row in rows])
        if isinstance(data, dict):
            _save_profile(db, user_id, data)
            db.commit()
        row = db.execute("SELECT u.email, p.name, p.phone FROM veritas_users u LEFT JOIN veritas_profiles p "
                         "ON p.user_id = u.id WHERE u.id = ?", (user_id,)).fetchone()
    return JSONResponse({"email": row["email"], "name": row["name"] or "", "phone": row["phone"] or ""})


def _remember(db, user_id, path, data):
    _setup_account(db)
    parsed, meta = data.get("parsed") or {}, data.get("metadata") or {}
    label = (data.get("filename") or parsed.get("canonical_url") or parsed.get("normalized_url")
             or meta.get("original_filename") or meta.get("filename") or meta.get("canonical_url") or "Scan")
    kind = data.get("media_type") or path.rsplit("/", 1)[-1]
    threat = data.get("threat_analysis") or {}
    result = (data.get("ai_image_verdict") if data.get("ai_image_model_available") else None) \
        or data.get("risk_level") or threat.get("risk_level") or data.get("verdict") or "checked"
    db.execute("INSERT INTO veritas_library VALUES (?, ?, ?, ?, ?, ?)",
               (uuid.uuid4().hex, user_id, str(kind), str(label)[:300], str(result),
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000).hex()


def _sign(key, data):
    return hmac.new(key.encode(), data.encode(), hashlib.sha256).hexdigest()


def _user(key, header):
    try:
        user_id, expires, signature = header.removeprefix("Bearer ").split(".")
        valid = hmac.compare_digest(signature, _sign(key, f"{user_id}.{expires}"))
        return user_id if valid and int(expires) > time.time() else None
    except (ValueError, TypeError):
        return None


def _error(code, detail):
    return JSONResponse({"detail": detail}, status_code=code)


async def _account(request, key, register):
    try:
        data = await request.json()
        email, password = data["email"].strip().lower(), data["password"]
        assert "@" in email and len(email) <= 254 and 8 <= len(password) <= 128
    except Exception:
        return _error(422, "Enter a valid email and a password of at least 8 characters.")
    recent = [t for t in _failures.get(email, []) if time.time() - t < 900]
    if len(recent) >= 5:
        return _error(429, "Too many attempts. Try again in 15 minutes.")
    with _db() as db:
        _setup(db)
        row = db.execute("SELECT id, password_hash FROM veritas_users WHERE email = ?", (email,)).fetchone()
        if register:
            if row:
                return _error(409, "That email is already registered.")
            user_id, salt = uuid.uuid4().hex, secrets.token_hex(16)
            db.execute("INSERT INTO veritas_users VALUES (?, ?, ?)", (user_id, email, f"{salt}:{_hash(password, salt)}"))
            _save_profile(db, user_id, data)
        else:
            salt, stored = row["password_hash"].split(":") if row else ("00", "")
            if not hmac.compare_digest(stored, _hash(password, salt)):
                _failures[email] = recent + [time.time()]
                return _error(401, "Wrong email or password.")
            user_id = row["id"]
        db.commit()
    body = f"{user_id}.{int(time.time()) + 7 * 86400}"
    return JSONResponse({"token": f"{body}.{_sign(key, body)}"})


def install_auth(app):
    @app.middleware("http")
    async def auth(request: Request, call_next):
        key = os.getenv("VERITAS_SECRET_KEY", "")
        path = request.url.path.rstrip("/")
        if path == "/api/auth/status":
            return JSONResponse({"enabled": bool(key)})
        if not key or request.method == "OPTIONS":
            return await call_next(request)
        if path in ("/api/auth/register", "/api/auth/login") and request.method == "POST":
            return await _account(request, key, path.endswith("register"))
        if path == "/api/auth/delete" and request.method == "POST":
            user_id = _user(key, request.headers.get("authorization", ""))
            if not user_id:
                return _error(401, "Please log in.")
            try:
                password = str((await request.json())["password"])[:128]
            except Exception:
                return _error(422, "Enter your password.")
            with _db() as db:
                _setup(db)
                _setup_account(db)
                row = db.execute("SELECT password_hash FROM veritas_users WHERE id = ?", (user_id,)).fetchone()
                salt, stored = row["password_hash"].split(":") if row else ("00", "")
                if not hmac.compare_digest(stored, _hash(password, salt)):
                    return _error(403, "Wrong password.")
                for table in ("veritas_library", "veritas_profiles", "veritas_scan_owners"):
                    db.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
                db.execute("DELETE FROM veritas_users WHERE id = ?", (user_id,))
                db.commit()
            return JSONResponse({"deleted": True})
        if path in ("/api/auth/me", "/api/auth/library"):
            user_id = _user(key, request.headers.get("authorization", ""))
            if not user_id:
                return _error(401, "Please log in.")
            return await _me(request, user_id, path.endswith("library"))
        if not path.startswith(("/api/scan", "/api/intake")):
            return await call_next(request)

        user_id = _user(key, request.headers.get("authorization", ""))
        if not user_id:
            return _error(401, "Please log in.")
        if request.method == "POST":
            recent = [t for t in _scans.get(user_id, []) if time.time() - t < 600]
            if len(recent) >= 30:
                return _error(429, "Too many scans. Please wait a few minutes.")
            _scans[user_id] = recent + [time.time()]
        listing = path in ("/api/scans/history", "/api/scans/recent")
        if listing:
            request.scope["query_string"] = b"limit=50"
        response = await call_next(request)
        if response.status_code >= 300:
            return response
        raw = b"".join([chunk async for chunk in response.body_iterator])
        data = json.loads(raw)
        with _db() as db:
            _setup(db)
            if listing:
                rows = db.execute("SELECT scan_id FROM veritas_scan_owners WHERE user_id = ?", (user_id,)).fetchall()
                owned = {row["scan_id"] for row in rows}
                data = [item for item in data if item["scan_id"] in owned or item.get("intake_id") in owned][:10]
                raw = json.dumps(data).encode()
            else:
                for field in ("scan_id", "intake_id"):
                    if isinstance(data, dict) and data.get(field):
                        db.execute("INSERT INTO veritas_scan_owners VALUES (?, ?) ON CONFLICT (scan_id) DO NOTHING",
                                   (str(data[field]), user_id))
                if request.method == "POST" and isinstance(data, dict):
                    _remember(db, user_id, path, data)
                db.commit()
        headers = {k: v for k, v in response.headers.items() if k.lower() != "content-length"}
        return Response(raw, status_code=response.status_code, headers=headers)
