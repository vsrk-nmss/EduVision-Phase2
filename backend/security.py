
from functools import wraps
from flask import session, jsonify
from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_PATH = BASE_DIR / "database" / "edustream.db"


def role_required(*allowed_roles):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):

            user_id = session.get("user_id")

            if not user_id:
                return jsonify({
                    "error": "Please log in first"
                }), 401

            connection = sqlite3.connect(DATABASE_PATH)

            try:
                user = connection.execute(
                    "SELECT role FROM users WHERE id = ?",
                    (user_id,)
                ).fetchone()
            finally:
                connection.close()

            if user is None:
                session.clear()
                return jsonify({
                    "error": "Invalid user session"
                }), 401

            role = user[0]

            if role not in allowed_roles:
                return jsonify({
                    "error": "Access forbidden"
                }), 403

            return function(*args, **kwargs)

        return wrapper
    return decorator
