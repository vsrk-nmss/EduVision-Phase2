
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

from routes.auth import auth_bp
from routes.r3 import r3_bp
from routes.r3_teacher import teacher_r3_bp
from security import role_required
from classroom import classroom_bp
from ai_study import ai_bp

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

# Create Flask application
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

# Register backend blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(r3_bp)
app.register_blueprint(teacher_r3_bp)
app.register_blueprint(classroom_bp)
app.register_blueprint(ai_bp)


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Health check
@app.route("/health")
def health():
    return jsonify({
        "project": "EduVision",
        "application": "EduStream",
        "status": "healthy"
    })


# Live classroom page
@app.route("/classroom")
def classroom():
    return render_template("classroom.html")


# Admin access test
@app.route("/admin-test")
@role_required("admin")
def admin_test():
    return jsonify({"message": "Admin access granted"})


# Teacher access test
@app.route("/teacher-test")
@role_required("teacher")
def teacher_test():
    return jsonify({"message": "Teacher access granted"})


# Admin audit logs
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


# Start Flask server
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
