import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, jsonify, render_template
from routes.auth import auth_bp
from routes.ai_routes import ai_bp

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend",
    static_url_path="/static"
)

app.register_blueprint(auth_bp)
app.register_blueprint(ai_bp)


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


if __name__ == "__main__":
    app.run(debug=True)