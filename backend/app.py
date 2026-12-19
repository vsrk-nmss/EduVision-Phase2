
import os
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, jsonify, render_template
from routes.auth import auth_bp
from security import role_required
import sqlite3
from pathlib import Path
app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend",
    static_url_path="/static"
)

# Secure session configuration
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is missing")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Register authentication routes
app.register_blueprint(auth_bp)

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({
        "project": "EduVision",
        "application": "EduStream",
        "status": "healthy"
    })

@app.route("/admin-test")
@role_required("admin")
def admin_test():
    return jsonify({"message": "Admin access granted"})


@app.route("/teacher-test")
@role_required("teacher")
def teacher_test():
    return jsonify({"message": "Teacher access granted"})
@app.route("/admin/audit-logs")
@role_required("admin")
def get_audit_logs():
    base_dir = Path(__file__).resolve().parent.parent
    database_path = base_dir / "database" / "edustream.db"

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row

    try:
        logs = connection.execute("""
            SELECT username, action, timestamp
            FROM audit_logs
            ORDER BY id DESC
        """).fetchall()

        return jsonify({
            "audit_logs": [dict(log) for log in logs]
        }), 200
    finally:
        connection.close()
if __name__ == "__main__":
    app.run(debug=True)
