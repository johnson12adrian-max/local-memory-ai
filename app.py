import hmac
import os
import secrets
import sqlite3
from functools import wraps
from pathlib import Path

import requests
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("DATABASE_PATH", BASE_DIR / "localproof.sqlite3"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "")
MAX_PROMPT_CHARS = 4000
CONTEXT_MESSAGES = 20

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
)


def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect_db() as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE, "
            "password_hash TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, "
            "role TEXT NOT NULL CHECK(role IN ('user', 'assistant')), content TEXT NOT NULL, "
            "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
            "FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE)"
        )


def user_count():
    with connect_db() as conn:
        return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def current_user():
    user_id = session.get("user_id")
    if user_id is None:
        return None
    with connect_db() as conn:
        return conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            if request.path.startswith("/api/"):
                return jsonify(error="Please sign in."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def valid_csrf():
    submitted = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
    expected = session.get("csrf_token", "")
    return bool(submitted and expected and hmac.compare_digest(submitted, expected))


@app.before_request
def protect_posts():
    if request.method == "POST" and not valid_csrf():
        abort(400, description="Invalid or missing CSRF token.")


@app.context_processor
def inject_template_values():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return {"csrf_token": session["csrf_token"], "signed_in_user": current_user()}


def installed_models():
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        response.raise_for_status()
        return [model["name"] for model in response.json().get("models", []) if model.get("name")]
    except (requests.RequestException, ValueError):
        return []


@app.get("/")
@login_required
def index():
    user = current_user()
    with connect_db() as conn:
        messages = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE user_id = ? ORDER BY id",
            (user["id"],),
        ).fetchall()
    return render_template("index.html", messages=messages, models=installed_models(), default_model=DEFAULT_MODEL)


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not (3 <= len(username) <= 32) or not username.replace("_", "").replace("-", "").isalnum():
            flash("Use a 3–32 character username containing letters, numbers, - or _.", "error")
        elif len(password) < 12:
            flash("Use a password with at least 12 characters.", "error")
        else:
            try:
                with connect_db() as conn:
                    conn.execute("BEGIN IMMEDIATE")
                    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                    if count >= 2:
                        flash("This private instance already has its two accounts.", "error")
                    else:
                        cursor = conn.execute(
                            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                            (username, generate_password_hash(password)),
                        )
                        session.clear()
                        session["user_id"] = cursor.lastrowid
                        session["csrf_token"] = secrets.token_urlsafe(32)
                        return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("That username is already taken.", "error")
    return render_template("auth.html", mode="register", registrations_open=user_count() < 2)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with connect_db() as conn:
            user = conn.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            return redirect(url_for("index"))
        flash("Incorrect username or password.", "error")
    return render_template("auth.html", mode="login", registrations_open=user_count() < 2)


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/api/models")
@login_required
def models():
    available = installed_models()
    return jsonify(models=available, default=DEFAULT_MODEL, ollama_online=bool(available))


@app.post("/api/chat")
@login_required
def chat():
    data = request.get_json(silent=True) or {}
    prompt = data.get("message", "")
    model = data.get("model", "")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_CHARS:
        return jsonify(error=f"Enter a message between 1 and {MAX_PROMPT_CHARS} characters."), 400
    available = installed_models()
    if not available:
        return jsonify(error="Ollama is unavailable or has no models. Start Ollama and install a model first."), 503
    if not model:
        model = DEFAULT_MODEL if DEFAULT_MODEL in available else available[0]
    if model not in available:
        return jsonify(error="Select a model installed in your Ollama instance."), 400

    user = current_user()
    with connect_db() as conn:
        history = conn.execute(
            "SELECT role, content FROM messages WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user["id"], CONTEXT_MESSAGES),
        ).fetchall()
    conversation = [{"role": row["role"], "content": row["content"]} for row in reversed(history)]
    conversation.append({"role": "user", "content": prompt.strip()})
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={"model": model, "messages": conversation, "stream": False},
            timeout=(5, 180),
        )
        response.raise_for_status()
        answer = response.json().get("message", {}).get("content", "").strip()
        if not answer:
            raise ValueError("The model returned an empty response.")
    except requests.RequestException:
        return jsonify(error="Could not reach Ollama. Check that it is running and try again."), 503
    except (ValueError, KeyError):
        return jsonify(error="Ollama returned an invalid response."), 502

    with connect_db() as conn:
        conn.executemany(
            "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
            [(user["id"], "user", prompt.strip()), (user["id"], "assistant", answer)],
        )
    return jsonify(reply=answer, model=model)


@app.post("/api/clear")
@login_required
def clear_history():
    user = current_user()
    with connect_db() as conn:
        conn.execute("DELETE FROM messages WHERE user_id = ?", (user["id"],))
    return jsonify(ok=True)


init_db()

if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")), debug=False)
