import os
import hmac
import hashlib
import base64
import sqlite3
from flask import Flask, request, jsonify, send_from_directory, abort
from dotenv import load_dotenv

load_dotenv()

SECRET = os.getenv("SECRET", "super_secret_key_12345")
DB_PATH = os.getenv("DB_PATH", "db.sqlite3")
WEB_DIR = os.path.join(os.path.dirname(__file__), "web")

app = Flask(__name__, static_folder=WEB_DIR)

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                uid INTEGER PRIMARY KEY,
                name TEXT,
                coins INTEGER NOT NULL DEFAULT 0,
                click_power INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        conn.commit()

def verify(uid: str, name: str, sig: str) -> bool:
    msg = f"uid={uid}&name={name}".encode()
    expected = hmac.new(SECRET.encode(), msg, hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected).decode().rstrip("=")
    return hmac.compare_digest(expected_b64, sig)

@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")

@app.route("/script.js")
def script_js():
    return send_from_directory(WEB_DIR, "script.js")

@app.route("/style.css")
def style_css():
    return send_from_directory(WEB_DIR, "style.css")

@app.post("/api/state")
def api_state():
    data = request.get_json(force=True, silent=True) or {}
    uid = str(data.get("uid"))
    name = str(data.get("name", "player"))
    sig = str(data.get("sig", ""))

    if not (uid and sig and verify(uid, name, sig)):
        return abort(401)

    with db() as conn:
        row = conn.execute("SELECT uid, name, coins, click_power FROM users WHERE uid=?", (uid,)).fetchone()
        if not row:
            conn.execute("INSERT INTO users(uid, name, coins, click_power) VALUES(?,?,0,1)", (uid, name))
            conn.commit()
            row = conn.execute("SELECT uid, name, coins, click_power FROM users WHERE uid=?", (uid,)).fetchone()
        return jsonify(dict(row))

@app.post("/api/mine")
def api_mine():
    data = request.get_json(force=True, silent=True) or {}
    uid = str(data.get("uid"))
    name = str(data.get("name", "player"))
    sig = str(data.get("sig", ""))

    if not (uid and sig and verify(uid, name, sig)):
        return abort(401)

    with db() as conn:
        row = conn.execute("SELECT coins, click_power FROM users WHERE uid=?", (uid,)).fetchone()
        if not row:
            conn.execute("INSERT INTO users(uid, name, coins, click_power) VALUES(?,?,0,1)", (uid, name))
            row = {"coins": 0, "click_power": 1}
        coins = row["coins"] + row["click_power"]
        conn.execute("UPDATE users SET coins=? WHERE uid=?", (coins, uid))
        conn.commit()
        return jsonify({"coins": coins})

@app.post("/api/buy")
def api_buy():
    data = request.get_json(force=True, silent=True) or {}
    uid = str(data.get("uid"))
    name = str(data.get("name", "player"))
    sig = str(data.get("sig", ""))
    item = str(data.get("item", ""))

    if not (uid and sig and verify(uid, name, sig)):
        return abort(401)

    COSTS = {"pickaxe": 50, "drill": 250}
    POWER = {"pickaxe": 1, "drill": 5}

    if item not in COSTS:
        return abort(400)

    with db() as conn:
        row = conn.execute("SELECT coins, click_power FROM users WHERE uid=?", (uid,)).fetchone()
        if not row:
            return abort(404)
        coins, power = row["coins"], row["click_power"]
        cost = COSTS[item]
        inc = POWER[item]
        if coins < cost:
            return jsonify({"ok": False, "error": "Недостаточно коинов"}), 200
        coins -= cost
        power += inc
        conn.execute("UPDATE users SET coins=?, click_power=? WHERE uid=?", (coins, power, uid))
        conn.commit()
        return jsonify({"ok": True, "coins": coins, "click_power": power})

if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
