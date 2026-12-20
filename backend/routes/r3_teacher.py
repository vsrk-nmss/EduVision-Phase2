import json
import sqlite3
from pathlib import Path

from flask import Blueprint, jsonify, request
from security import role_required
from watch_analytics import load_data
from quiz_analytics import get_all_quiz_scores

teacher_r3_bp = Blueprint("teacher_r3", __name__)

BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BASE_DIR / "database" / "edustream.db"
DURATION_FILE = BASE_DIR / "backend" / "video_durations.json"


def get_durations():
    if not DURATION_FILE.exists():
        return {}
    with open(DURATION_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


@teacher_r3_bp.route("/api/r3/teacher/video-duration", methods=["POST"])
@role_required("teacher")
def save_video_duration():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "JSON object required"}), 400

    lesson_id = data.get("lesson_id")
    duration = data.get("duration_seconds")

    if not isinstance(lesson_id, str) or not lesson_id.strip():
        return jsonify({"error": "Valid lesson_id required"}), 400

    if isinstance(duration, bool) or not isinstance(duration, int) or duration <= 0:
        return jsonify({"error": "Duration must be a positive integer"}), 400

    durations = get_durations()
    durations[lesson_id.strip()] = duration

    DURATION_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DURATION_FILE, "w", encoding="utf-8") as file:
        json.dump(durations, file, indent=4)

    return jsonify({"message": "Video duration saved"}), 200


@teacher_r3_bp.route("/api/r3/teacher/dashboard", methods=["GET"])
@role_required("teacher")
def teacher_dashboard():
    scores = get_all_quiz_scores()
    watch_data = load_data()
    durations = get_durations()

    connection = sqlite3.connect(DATABASE_PATH)
    try:
        users = {
            str(row[0]): row[1]
            for row in connection.execute(
                "SELECT id, username FROM users"
            ).fetchall()
        }
    finally:
        connection.close()

    quiz_alerts = []
    watch_alerts = []
    missing_durations = []

    for student_id, score in scores.items():
        if float(score) < 40:
            quiz_alerts.append({
                "student_id": student_id,
                "username": users.get(str(student_id), "Unknown"),
                "quiz_score": score,
                "message": "Quiz score is below 40%"
            })

    for student_id, lessons in watch_data.items():
        for lesson_id, seconds in lessons.items():
            duration = durations.get(lesson_id)

            if not duration:
                missing_durations.append({
                    "student_id": student_id,
                    "lesson_id": lesson_id,
                    "watch_seconds": seconds,
                    "message": "Video duration must be configured"
                })
                continue

            percentage = round((seconds / duration) * 100, 2)

            if percentage < 50:
                watch_alerts.append({
                    "student_id": student_id,
                    "username": users.get(str(student_id), "Unknown"),
                    "lesson_id": lesson_id,
                    "watch_percentage": percentage,
                    "message": "Watch percentage is below 50%"
                })

    return jsonify({
        "quiz_alerts": quiz_alerts,
        "watch_alerts": watch_alerts,
        "missing_video_durations": missing_durations,
        "at_risk_count": len({
            item["student_id"] for item in quiz_alerts + watch_alerts
        })
    }), 200
