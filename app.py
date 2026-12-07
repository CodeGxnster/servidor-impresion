"""Servidor central de impresion (Practica - Integrante 2).

Aplicacion Flask sencilla:
- Login con usuario y contrasena.
- Subida de archivos PDF o TXT.
- Cola de impresion con estados: pendiente, imprimiendo, impreso, cancelado, fallido.
- Pausar / reanudar la cola y cancelar trabajos.
- API para que el agente de la PC del Integrante 1 recoja los trabajos.
"""

import os
import secrets
import sqlite3
import time
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "printjobs.db"

ALLOWED_EXTENSIONS = {".pdf", ".txt"}
MAX_UPLOAD_MB = 10

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "practica-impresion-cambiar")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024

# Token que usa el agente del Integrante 1 para autenticarse contra la API.
AGENT_TOKEN = os.environ.get("AGENT_TOKEN", "token-agente-123")

# Usuarios en formato "usuario:clave,usuario2:clave2".
# El usuario "admin" tiene permisos de administrador (reintentar trabajos).
USERS = {}
for item in os.environ.get(
    "APP_USERS", "admin:admin123,cliente1:cliente123,cliente2:cliente123"
).split(","):
    if ":" in item:
        user, _, password = item.partition(":")
        USERS[user.strip()] = password.strip()


# ---------------------------------------------------------------------------
# Base de datos
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                stored_name TEXT NOT NULL,
                username TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                error TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        db.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('queue_paused', '0')"
        )


init_db()


def now_text():
    return datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")


def queue_paused(db):
    row = db.execute(
        "SELECT value FROM settings WHERE key = 'queue_paused'"
    ).fetchone()
    return bool(row and row["value"] == "1")


def is_admin():
    return session.get("user") == "admin"


# ---------------------------------------------------------------------------
# Autenticacion
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return jsonify(error="No autorizado"), 401
            flash("Debes iniciar sesion para continuar.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapper


def agent_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        token = request.headers.get("X-Agent-Token", "")
        if not secrets.compare_digest(token, AGENT_TOKEN):
            return jsonify(error="Token de agente invalido"), 401
        return view(*args, **kwargs)

    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if username in USERS and secrets.compare_digest(USERS[username], password):
            session["user"] = username
            return redirect(url_for("index"))
        flash("Usuario o contrasena incorrectos.", "error")

    return render_template("login.html")


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Interfaz web
# ---------------------------------------------------------------------------
@app.get("/")
@login_required
def index():
    db = get_db()
    jobs = db.execute("SELECT * FROM jobs ORDER BY id DESC").fetchall()
    return render_template("index.html", jobs=jobs, paused=queue_paused(db))


@app.post("/upload")
@login_required
def upload():
    file = request.files.get("file")
    if file is None or not file.filename:
        flash("Selecciona un archivo PDF o TXT.", "error")
        return redirect(url_for("index"))

    extension = Path(file.filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        flash("Solo se permiten archivos PDF o TXT.", "error")
        return redirect(url_for("index"))

    original_name = secure_filename(file.filename) or f"documento{extension}"
    stored_name = f"{int(time.time())}_{secrets.token_hex(4)}{extension}"
    file.save(UPLOAD_DIR / stored_name)

    timestamp = now_text()
    db = get_db()
    db.execute(
        """INSERT INTO jobs
           (filename, stored_name, username, status, created_at, updated_at)
           VALUES (?, ?, ?, 'pending', ?, ?)""",
        (original_name, stored_name, session["user"], timestamp, timestamp),
    )
    db.commit()

    flash(f'"{original_name}" se agrego a la cola de impresion.', "ok")
    return redirect(url_for("index"))


@app.post("/queue/toggle")
@login_required
def toggle_queue():
    db = get_db()
    paused = queue_paused(db)
    db.execute(
        "UPDATE settings SET value = ? WHERE key = 'queue_paused'",
        ("0" if paused else "1",),
    )
    db.commit()
    flash("Cola reanudada." if paused else "Cola pausada.", "ok")
    return redirect(url_for("index"))


@app.post("/jobs/<int:job_id>/cancel")
@login_required
def cancel_job(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if job is None:
        abort(404)

    if job["status"] in ("printed", "cancelled"):
        flash("Ese trabajo ya termino y no se puede cancelar.", "error")
        return redirect(url_for("index"))

    if job["username"] != session["user"] and not is_admin():
        flash("Solo puedes cancelar tus propios trabajos.", "error")
        return redirect(url_for("index"))

    db.execute(
        "UPDATE jobs SET status = 'cancelled', updated_at = ? WHERE id = ?",
        (now_text(), job_id),
    )
    db.commit()
    flash(f"Trabajo #{job_id} cancelado.", "ok")
    return redirect(url_for("index"))


@app.post("/jobs/<int:job_id>/retry")
@login_required
def retry_job(job_id):
    if not is_admin():
        flash("Solo el administrador puede reintentar trabajos.", "error")
        return redirect(url_for("index"))

    db = get_db()
    db.execute(
        """UPDATE jobs SET status = 'pending', error = '', updated_at = ?
           WHERE id = ? AND status IN ('failed', 'cancelled')""",
        (now_text(), job_id),
    )
    db.commit()
    flash(f"Trabajo #{job_id} devuelto a la cola.", "ok")
    return redirect(url_for("index"))


@app.get("/healthz")
def healthz():
    return "ok"


# ---------------------------------------------------------------------------
# API para el agente de impresion
# ---------------------------------------------------------------------------
@app.get("/api/jobs/next")
@agent_required
def api_next_job():
    db = get_db()
    if queue_paused(db):
        return "", 204

    job = db.execute(
        "SELECT * FROM jobs WHERE status = 'pending' ORDER BY id LIMIT 1"
    ).fetchone()
    if job is None:
        return "", 204

    db.execute(
        "UPDATE jobs SET status = 'printing', updated_at = ? WHERE id = ?",
        (now_text(), job["id"]),
    )
    db.commit()

    return jsonify(
        id=job["id"],
        filename=job["filename"],
        download_url=url_for("api_download", job_id=job["id"], _external=True),
    )


@app.get("/api/jobs/<int:job_id>/download")
@agent_required
def api_download(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if job is None:
        abort(404)
    return send_from_directory(
        UPLOAD_DIR,
        job["stored_name"],
        as_attachment=True,
        download_name=job["filename"],
    )


@app.post("/api/jobs/<int:job_id>/status")
@agent_required
def api_status(job_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("printed", "failed"):
        return jsonify(error="Estado invalido"), 400

    db = get_db()
    job = db.execute("SELECT id FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if job is None:
        abort(404)

    db.execute(
        "UPDATE jobs SET status = ?, error = ?, updated_at = ? WHERE id = ?",
        (status, str(data.get("error", ""))[:300], now_text(), job_id),
    )
    db.commit()
    return jsonify(ok=True)


@app.errorhandler(413)
def too_large(_error):
    flash(f"El archivo supera el limite de {MAX_UPLOAD_MB} MB.", "error")
    return redirect(url_for("index")), 303


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
