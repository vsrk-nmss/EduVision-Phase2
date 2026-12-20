from flask import Blueprint, jsonify, request, session

from security import role_required
from offline import save_progress, get_progress, get_offline_lessons
from watch_analytics import save_watch_time, get_watch_time
from quiz_analytics import save_quiz_score, get_all_quiz_scores
from dropoff_analytics import record_dropoff, get_dropoff_points
from license_renewal import renew_license
from offline_license import load_license, verify_license

r3_bp = Blueprint("r3", __name__)


def student_id():
    return str(session["user_id"])


def read_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


@r3_bp.route("/api/r3/offline-lessons", methods=["GET"])
@role_required("student")
def offline_lessons():
    return jsonify({"lessons": get_offline_lessons()}), 200


@r3_bp.route("/api/r3/progress", methods=["GET"])
@role_required("student")
def read_progress():
    return jsonify({"progress": get_progress(student_id())}), 200


@r3_bp.route("/api/r3/progress", methods=["POST"])
@role_required("student")
def write_progress():
    data = read_json()
    if data is None:
        return jsonify({"error": "JSON object required"}), 400

    lesson_id = data.get("lesson_id")
    progress = data.get("progress")

    if not isinstance(lesson_id, str) or not lesson_id.strip():
        return jsonify({"error": "Valid lesson_id required"}), 400
    if isinstance(progress, bool) or not isinstance(progress, (int, float)):
        return jsonify({"error": "Progress must be numeric"}), 400
    if not 0 <= progress <= 100:
        return jsonify({"error": "Progress must be between 0 and 100"}), 400

    save_progress(student_id(), lesson_id.strip(), progress)
    return jsonify({"message": "Progress saved"}), 200


@r3_bp.route("/api/r3/watch-time", methods=["GET"])
@role_required("student")
def read_watch_time():
    return jsonify({"watch_time": get_watch_time(student_id())}), 200


@r3_bp.route("/api/r3/watch-time", methods=["POST"])
@role_required("student")
def write_watch_time():
    data = read_json()
    if data is None:
        return jsonify({"error": "JSON object required"}), 400

    lesson_id = data.get("lesson_id")
    seconds = data.get("seconds")

    if not isinstance(lesson_id, str) or not lesson_id.strip():
        return jsonify({"error": "Valid lesson_id required"}), 400
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        return jsonify({"error": "Seconds must be an integer"}), 400
    if not 0 < seconds <= 86400:
        return jsonify({"error": "Seconds must be between 1 and 86400"}), 400

    save_watch_time(student_id(), lesson_id.strip(), seconds)
    return jsonify({"message": "Watch time saved"}), 200


@r3_bp.route("/api/r3/quiz-score", methods=["GET"])
@role_required("student")
def read_quiz_score():
    scores = get_all_quiz_scores()
    return jsonify({"score": scores.get(student_id())}), 200


@r3_bp.route("/api/r3/quiz-score", methods=["POST"])
@role_required("student")
def write_quiz_score():
    data = read_json()
    if data is None:
        return jsonify({"error": "JSON object required"}), 400

    score = data.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        return jsonify({"error": "Score must be numeric"}), 400
    if not 0 <= score <= 100:
        return jsonify({"error": "Score must be between 0 and 100"}), 400

    save_quiz_score(student_id(), score)
    return jsonify({"message": "Quiz score saved"}), 200


@r3_bp.route("/api/r3/dropoff/<lesson_id>", methods=["GET"])
@role_required("student")
def read_dropoff(lesson_id):
    return jsonify({
        "dropoff_points": get_dropoff_points(student_id()).get(lesson_id, [])
    }), 200


@r3_bp.route("/api/r3/dropoff", methods=["POST"])
@role_required("student")
def write_dropoff():
    data = read_json()
    if data is None:
        return jsonify({"error": "JSON object required"}), 400

    lesson_id = data.get("lesson_id")
    position = data.get("video_position")

    if not isinstance(lesson_id, str) or not lesson_id.strip():
        return jsonify({"error": "Valid lesson_id required"}), 400
    if isinstance(position, bool) or not isinstance(position, (int, float)):
        return jsonify({"error": "Video position must be numeric"}), 400
    if position < 0:
        return jsonify({"error": "Video position cannot be negative"}), 400

    record_dropoff(student_id(), lesson_id.strip(), position)
    return jsonify({"message": "Drop-off recorded"}), 200


@r3_bp.route("/api/r3/license/renew", methods=["POST"])
@role_required("student")
def renew_offline_license():
    data = read_json()
    if data is None:
        return jsonify({"error": "JSON object required"}), 400

    device_id = data.get("device_id")
    if not isinstance(device_id, str) or not device_id.strip():
        return jsonify({"error": "Device ID required"}), 400

    result = renew_license(
        student_id(),
        internet_available=True,
        device_id=device_id.strip()
    )
    return jsonify(result), 200 if result["success"] else 400


@r3_bp.route("/api/r3/license/verify", methods=["GET"])
@role_required("student")
def verify_offline_license():
    device_id = request.args.get("device_id", "").strip()
    if not device_id:
        return jsonify({"error": "Device ID required"}), 400

    license_data = load_license(student_id(), device_id)
    valid = verify_license(license_data, student_id(), device_id)

    if not valid:
        return jsonify({"valid": False, "message": "Licence invalid or expired"}), 403

    return jsonify({
        "valid": True,
        "expiry_date": license_data["expiry_date"]
    }), 200
