
from flask import Flask, jsonify, render_template

app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend",
    static_url_path="/static"
)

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
