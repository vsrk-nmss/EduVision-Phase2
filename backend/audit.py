import sqlite3
from pathlib import Path
from flask import session

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "database" / "edustream.db"


def log_action(action):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute(
            """
            INSERT INTO audit_logs (user_id, username, action)
            VALUES (?, ?, ?)
            """,
            (
                session.get("user_id"),
                session.get("username"),
                action
            )
        )
        connection.commit()
    finally:
        connection.close()