import base64
import binascii
import logging
import os
import sqlite3
import secrets
import smtplib
import json
import urllib.request
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from contextlib import asynccontextmanager
from urllib.parse import unquote, urlencode, urlsplit

import bcrypt
import jwt
from fastapi import FastAPI, Request, Form, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

SECRET_KEY = os.environ["SECRET_KEY"]
DB_PATH = "/app/data/auth.db"
TOKEN_EXPIRE_DAYS = 30
RESET_EXPIRE_HOURS = 1

REVIEW_KEY = os.environ.get("AUTH_REVIEW_KEY", "")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "")
logger = logging.getLogger(__name__)
SMTP_HOST = os.environ.get("SMTP_HOST", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
SMTP_FROM = os.environ.get("SMTP_FROM", "")
SITE_URL = os.environ.get("SITE_URL", "https://localhost")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS pending_requests (
                approve_token       TEXT PRIMARY KEY,
                reject_token        TEXT NOT NULL,
                email               TEXT NOT NULL,
                full_name           TEXT NOT NULL,
                apostolate_location TEXT NOT NULL,
                parish_email        TEXT NOT NULL,
                password_hash       TEXT NOT NULL,
                requested_at        TEXT NOT NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS reset_tokens (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)


def get_user(email: str):
    with get_db() as db:
        return db.execute("SELECT * FROM users WHERE email = ?", (email.lower(),)).fetchone()


def review_origin() -> "str | None":
    try:
        parts = urlsplit(SITE_URL)
        port = parts.port
    except ValueError:
        return None
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.password is not None or parts.path not in ("", "/")
            or parts.query or parts.fragment):
        return None
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    return f"https://{host}" + (f":{port}" if port not in (None, 443) else "")


def review_configured():
    return (32 <= len(REVIEW_KEY) <= 256 and REVIEW_KEY.isascii()
            and REVIEW_KEY.isprintable() and review_origin() is not None)


def reviewer_allowed(request: Request) -> bool:
    if not review_configured():
        return False
    scheme, _, value = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "basic" or len(value) > 1024:
        return False
    try:
        user, separator, password = base64.b64decode(value, validate=True).partition(b":")
    except (ValueError, binascii.Error):
        return False
    return bool(separator and user == b"reviewer"
                and secrets.compare_digest(password, REVIEW_KEY.encode("ascii")))


def is_review_intent_valid(request: Request) -> bool:
    return request.headers.get("Origin") == review_origin()


REVIEW_HEADERS = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                  "X-Frame-Options": "DENY"}


def reviewer_error(request: Request) -> "Response | None":
    if not review_configured():
        return Response("Access review is not configured.", status_code=503, headers=REVIEW_HEADERS)
    if not reviewer_allowed(request):
        return Response(status_code=401, headers={
            **REVIEW_HEADERS, "WWW-Authenticate": 'Basic realm="Divinum Officium Access Review"',
        })
    return None


def safe_next(value: str) -> str:
    """Return an application-relative target, never another origin."""
    if not value or len(value) > 4096 or any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return "/"
    try:
        parts = urlsplit(value)
    except ValueError:
        return "/"
    if parts.scheme or parts.netloc or not value.startswith("/") or value.startswith("//"):
        return "/"
    path = parts.path
    for _ in range(4):
        if (not path.startswith("/") or path.startswith("//") or "\\" in path
                or any(ord(ch) < 32 or ord(ch) == 127 for ch in path)):
            return "/"
        decoded = unquote(path)
        if decoded == path:
            return value
        path = decoded
    return "/"


def decide_request(token: str, decision: str) -> bool:
    token_column = {"approve": "approve_token", "reject": "reject_token"}[decision]
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute(
            f"SELECT email, password_hash FROM pending_requests WHERE {token_column} = ?", (token,)
        ).fetchone()
        if not row:
            return False
        if decision == "approve":
            db.execute(
                "INSERT OR IGNORE INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
                (row["email"], row["password_hash"], datetime.utcnow().isoformat()),
            )
        db.execute(f"DELETE FROM pending_requests WHERE {token_column} = ?", (token,))
        return True


def make_session_token(email: str) -> str:
    payload = {
        "email": email,
        "exp": datetime.utcnow() + timedelta(days=TOKEN_EXPIRE_DAYS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def verify_session_token(token: str) -> "str | None":
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["email"]
    except Exception:
        return None


def set_session_cookie(response: Response, email: str):
    token = make_session_token(email)
    response.set_cookie(
        "session", token,
        httponly=True, secure=True, samesite="lax",
        max_age=TOKEN_EXPIRE_DAYS * 86400,
    )


def send_ntfy():
    if not NTFY_TOPIC:
        return
    payload = {
        "topic": NTFY_TOPIC,
        "title": "Divinum Officium access request",
        "message": "A request is ready for review in the administrator queue.",
        "priority": 3,
    }
    req = urllib.request.Request(
        "https://ntfy.sh",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10):
            pass
    except Exception:
        # The request is still present in the local review queue.
        logger.warning("Could not send the generic access-review notification.")


def send_email(to: str, subject: str, body: str):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SMTP_FROM
    msg["To"] = to
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASS)
        s.send_message(msg)


def _check_reset_token(token: str) -> "str | None":
    if not token:
        return None
    with get_db() as db:
        row = db.execute(
            "SELECT email, expires_at FROM reset_tokens WHERE token = ?", (token,)
        ).fetchone()
    if not row:
        return None
    if datetime.fromisoformat(row["expires_at"]) < datetime.utcnow():
        return None
    return row["email"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)
templates = Jinja2Templates(directory="/app/templates")


# ── Auth check (called by Caddy forward_auth) ─────────────────────────────────

@app.get("/auth/check")
async def auth_check(request: Request):
    token = request.cookies.get("session")
    email = verify_session_token(token) if token else None
    if not email:
        next_url = safe_next(request.headers.get("X-Forwarded-Uri", "/"))
        return RedirectResponse("/auth/login?" + urlencode({"next": next_url}), status_code=302)
    return Response(status_code=200, headers={"X-Auth-Email": email})


# ── Login / Logout ─────────────────────────────────────────────────────────────

@app.get("/auth/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/", message: str = ""):
    return templates.TemplateResponse(
        "login.html", {"request": request, "next": safe_next(next), "message": message, "error": None}
    )


@app.post("/auth/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: str = Form("/"),
):
    user = get_user(email)
    if user and bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        response = RedirectResponse(url=safe_next(next), status_code=303)
        set_session_cookie(response, email.lower())
        return response
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "next": safe_next(next), "message": "", "error": "Invalid email or password."},
        status_code=401,
    )


@app.get("/auth/logout")
async def logout():
    response = RedirectResponse(url="/auth/login", status_code=303)
    response.delete_cookie("session")
    return response


# ── Request access ─────────────────────────────────────────────────────────────

@app.get("/auth/signup", response_class=HTMLResponse)
async def signup_page(request: Request):
    return RedirectResponse("/auth/signup/request", status_code=303)


@app.post("/auth/signup", response_class=HTMLResponse)
async def signup_check(request: Request, email: str = Form(...)):
    return templates.TemplateResponse(
        request=request, name="signup_request.html",
        context={"email": email.lower().strip()[:254], "error": None,
                 "review_ready": review_configured()},
        status_code=200 if review_configured() else 503,
    )


@app.post("/auth/signup/ordo")
async def signup_ordo():
    # Old bookmarked/cached forms cannot create an account.
    return RedirectResponse("/auth/signup/request", status_code=303)


@app.get("/auth/signup/request", response_class=HTMLResponse)
async def signup_request_page(request: Request):
    return templates.TemplateResponse(
        request=request, name="signup_request.html",
        context={"email": "", "error": None, "review_ready": review_configured()},
        status_code=200 if review_configured() else 503
    )


@app.post("/auth/signup/request")
async def signup_request(
    request: Request,
    email: str = Form(...),
    full_name: str = Form(...),
    apostolate_location: str = Form(...),
    parish_email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
):
    if not review_configured():
        return Response("New access requests are temporarily unavailable.", status_code=503,
                        headers={"Cache-Control": "no-store"})
    email = email.lower().strip()
    parish_email = parish_email.lower().strip()
    full_name = full_name.strip()
    apostolate_location = apostolate_location.strip()

    def valid_email(value):
        return (0 < len(value) <= 254 and value.count("@") == 1
                and all(value.split("@")) and not any(c.isspace() or ord(c) < 32 for c in value))

    if (not valid_email(email) or not valid_email(parish_email)
            or not 0 < len(full_name) <= 160 or not 0 < len(apostolate_location) <= 200
            or len(password.encode()) > 72):
        return templates.TemplateResponse(
            request=request, name="signup_request.html",
            context={"email": email[:254], "review_ready": True,
             "error": "Check your contact information and use a password no longer than 72 bytes."},
            status_code=400,
        )

    if password != confirm_password:
        return templates.TemplateResponse(
            "signup_request.html",
            {"request": request, "email": email, "review_ready": True, "error": "Passwords do not match."},
            status_code=400,
        )
    if len(password) < 8:
        return templates.TemplateResponse(
            "signup_request.html",
            {"request": request, "email": email, "review_ready": True, "error": "Password must be at least 8 characters."},
            status_code=400,
        )
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    approve_token = secrets.token_urlsafe(32)
    reject_token = secrets.token_urlsafe(32)

    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        known = db.execute(
            "SELECT 1 FROM users WHERE email = ? UNION ALL SELECT 1 FROM pending_requests WHERE email = ?",
            (email, email),
        ).fetchone()
        if known:
            return templates.TemplateResponse(
                request=request, name="signup_request.html",
                context={"email": email, "review_ready": True,
                         "error": "An account or request already exists for this email."},
                status_code=409,
            )
        db.execute(
            """INSERT INTO pending_requests
               (approve_token, reject_token, email, full_name, apostolate_location,
                parish_email, password_hash, requested_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (approve_token, reject_token, email, full_name,
             apostolate_location, parish_email, pw_hash, datetime.utcnow().isoformat()),
        )

    send_ntfy()

    return templates.TemplateResponse(request=request, name="request_sent.html")


# ── Review queue ─────────────────────────────────────────────────────────────

@app.get("/auth/review", response_class=HTMLResponse)
def review_queue(request: Request):
    error = reviewer_error(request)
    if error is not None:
        return error
    with get_db() as db:
        rows = db.execute("""
            SELECT email, full_name, apostolate_location, parish_email, requested_at,
                   approve_token, reject_token
            FROM pending_requests ORDER BY requested_at LIMIT 100
        """).fetchall()
    return templates.TemplateResponse(
        request=request, name="review.html", context={"rows": rows}, headers=REVIEW_HEADERS,
    )


@app.post("/auth/review")
def review_submit(request: Request, decision: str = Form(...), token: str = Form(...),
                  ownership_verified: str = Form("")):
    error = reviewer_error(request)
    if error is not None:
        return error
    if not is_review_intent_valid(request):
        return Response("Cross-site review refused.", status_code=403, headers=REVIEW_HEADERS)
    if decision not in ("approve", "reject") or not token or len(token) > 128:
        return Response("Invalid review decision.", status_code=400, headers=REVIEW_HEADERS)
    if decision == "approve" and ownership_verified != "yes":
        return Response("Confirm the identity and login email before approving.",
                        status_code=400, headers=REVIEW_HEADERS)
    if not decide_request(token, decision):
        return Response("This request has already been handled.", status_code=404, headers=REVIEW_HEADERS)
    return RedirectResponse("/auth/review", status_code=303, headers=REVIEW_HEADERS)


# ── Forgot / Reset password ────────────────────────────────────────────────────

@app.get("/auth/forgot-password", response_class=HTMLResponse)
async def forgot_password_page(request: Request):
    return templates.TemplateResponse(
        "forgot_password.html", {"request": request, "message": None, "error": None}
    )


@app.post("/auth/forgot-password")
async def forgot_password(request: Request, email: str = Form(...)):
    user = get_user(email)
    if user and SMTP_HOST:
        token = secrets.token_urlsafe(32)
        expires = (datetime.utcnow() + timedelta(hours=RESET_EXPIRE_HOURS)).isoformat()
        with get_db() as db:
            db.execute(
                "INSERT OR REPLACE INTO reset_tokens (token, email, expires_at) VALUES (?, ?, ?)",
                (token, email.lower(), expires),
            )
        reset_url = f"{SITE_URL}/auth/reset-password?token={token}"
        try:
            send_email(
                email,
                "Password Reset — Divinum Officium",
                f"Click the link below to reset your password (expires in 1 hour):\n\n{reset_url}\n\n"
                "If you did not request this, please ignore this email.",
            )
        except Exception:
            pass
    return templates.TemplateResponse(
        "forgot_password.html",
        {
            "request": request,
            "message": "If your email is registered, a reset link has been sent.",
            "error": None,
        },
    )


@app.get("/auth/reset-password", response_class=HTMLResponse)
async def reset_password_page(request: Request, token: str = ""):
    valid = _check_reset_token(token) is not None
    return templates.TemplateResponse(
        "reset_password.html",
        {"request": request, "token": token, "valid": valid, "error": None},
    )


@app.post("/auth/reset-password")
async def reset_password(
    request: Request,
    token: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
):
    email = _check_reset_token(token)
    if not email:
        return templates.TemplateResponse(
            "reset_password.html",
            {"request": request, "token": token, "valid": False, "error": None},
        )
    if password != confirm_password:
        return templates.TemplateResponse(
            "reset_password.html",
            {"request": request, "token": token, "valid": True, "error": "Passwords do not match."},
            status_code=400,
        )
    if len(password) < 8:
        return templates.TemplateResponse(
            "reset_password.html",
            {
                "request": request, "token": token, "valid": True,
                "error": "Password must be at least 8 characters.",
            },
            status_code=400,
        )
    pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    with get_db() as db:
        db.execute("UPDATE users SET password_hash = ? WHERE email = ?", (pw_hash, email))
        db.execute("DELETE FROM reset_tokens WHERE token = ?", (token,))
    return RedirectResponse(url="/auth/login?message=Password+updated+successfully", status_code=303)
