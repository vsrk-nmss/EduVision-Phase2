from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from pathlib import Path
from rate_limit import rate_limit
from audit import log_action

auth_bp = Blueprint("auth", __name__)

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BASE_DIR / "database" / "edustream.db"


def get_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def validate_credentials(data):
    if not isinstance(data, dict):
        return None, None, "Request must contain JSON data"

    username = data.get("username")
    password = data.get("password")

    if not isinstance(username, str) or not isinstance(password, str):
        return None, None, "Username and password must be text"

    username = username.strip()

    if not username or not password:
        return None, None, "Username and password are required"

    if len(username) < 3 or len(username) > 30:
        return None, None, "Username must be 3 to 30 characters"

    if len(password) < 8 or len(password) > 128:
        return None, None, "Password must be 8 to 128 characters"

    return username, password, None


# REGISTER STUDENT
@auth_bp.route("/register", methods=["POST"])
@rate_limit(5, 60)
def register():
    data = request.get_json(silent=True)
    username, password, error = validate_credentials(data)

    if error:
        return jsonify({"error": error}), 400

    password_hash = generate_password_hash(password)
    connection = get_db()

    try:
        connection.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, "student")
        )
        connection.commit()

        return jsonify({"message": "User registered successfully"}), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Username already exists"}), 409

    finally:
        connection.close()


# LOGIN
@auth_bp.route("/login", methods=["POST"])
@rate_limit(5, 60)
def login():
    data = request.get_json(silent=True)
    username, password, error = validate_credentials(data)

    if error:
        return jsonify({"error": error}), 400

    connection = get_db()

    try:
        user = connection.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()
    finally:
        connection.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password"}), 401

    session.clear()
    session["user_id"] = user["id"]
    session["role"] = user["role"]
    session["username"] = user["username"]

    log_action("LOGIN")

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }
    }), 200


# LOGOUT
@auth_bp.route("/logout", methods=["POST"])
def logout():
    if session.get("user_id"):
        log_action("LOGOUT")

    session.clear()

    return jsonify({"message": "Logout successful"}), 200