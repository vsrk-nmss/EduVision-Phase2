
from flask import Blueprint, request, jsonify
import tempfile
import os
import json
from datetime import datetime

from ai.summary import generate_summary
from ai.quiz import generate_quiz
from ai.search import search_lecture
from ai.transcription import transcribe_audio
from ai.wer import calculate_wer

from backend.database import get_connection

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


# 1. Lecture Summary API
@ai_bp.route("/summary", methods=["POST"])
def summary():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Lecture text is required"}), 400

    try:
        result = generate_summary(text)
        return jsonify({"summary": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 2. Quiz Generation API
@ai_bp.route("/quiz", methods=["POST"])
def quiz():
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Lecture text is required"}), 400

    try:
        result = generate_quiz(text)
        return jsonify({"quiz": result})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 3. Lecture Keyword Search API
@ai_bp.route("/search", methods=["POST"])
def search():
    data = request.get_json(silent=True) or {}
    segments = data.get("segments", [])
    keyword = data.get("keyword", "")

    if not isinstance(segments, list) or not segments:
        return jsonify({"error": "Transcription segments are required"}), 400

    if not isinstance(keyword, str) or not keyword.strip():
        return jsonify({"error": "A keyword is required"}), 400

    try:
        results = search_lecture(segments, keyword)
        return jsonify({
            "keyword": keyword,
            "results": results
        })
    except (KeyError, TypeError, AttributeError):
        return jsonify({
            "error": "Invalid transcription segment format"
        }), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 4. Audio Transcription API
@ai_bp.route("/transcribe", methods=["POST"])
def transcribe():
    if "file" not in request.files:
        return jsonify({"error": "Audio file is required"}), 400

    audio_file = request.files["file"]

    if not audio_file.filename:
        return jsonify({"error": "Please select an audio file"}), 400

    temp_path = None

    try:
        suffix = os.path.splitext(audio_file.filename)[1] or ".wav"

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp:
            audio_file.save(temp.name)
            temp_path = temp.name

        result = transcribe_audio(temp_path)
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# 5. WER Accuracy Report API
@ai_bp.route("/wer", methods=["POST"])
def wer_report():
    data = request.get_json(silent=True) or {}

    reference = data.get("reference", "")
    hypothesis = data.get("hypothesis", "")

    if not isinstance(reference, str) or not reference.strip():
        return jsonify({
            "error": "Reference transcript is required"
        }), 400

    if not isinstance(hypothesis, str) or not hypothesis.strip():
        return jsonify({
            "error": "Hypothesis transcript is required"
        }), 400

    try:
        result = calculate_wer(reference, hypothesis)

        return jsonify({
            "message": "WER report generated successfully",
            "report": result
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 6. Save Study Material
@ai_bp.route("/materials", methods=["POST"])
def save_material():
    data = request.get_json(silent=True) or {}

    title = data.get("title", "")
    material_type = data.get("material_type", "")
    content = data.get("content")

    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Material title is required"}), 400

    if material_type not in ["summary", "quiz"]:
        return jsonify({
            "error": "Type must be summary or quiz"
        }), 400

    if content is None or content == "":
        return jsonify({"error": "Material content is required"}), 400

    if not isinstance(content, str):
        content = json.dumps(content)

    connection = get_connection()

    try:
        cursor = connection.execute("""
            INSERT INTO study_materials
            (title, material_type, content)
            VALUES (?, ?, ?)
        """, (title.strip(), material_type, content))

        connection.commit()

        return jsonify({
            "message": "Study material submitted for teacher review",
            "id": cursor.lastrowid,
            "status": "pending"
        }), 201

    finally:
        connection.close()


# 7. View Study Materials
@ai_bp.route("/materials", methods=["GET"])
def get_materials():
    status = request.args.get("status")

    allowed_statuses = ["pending", "approved", "rejected"]

    if status and status not in allowed_statuses:
        return jsonify({"error": "Invalid status"}), 400

    connection = get_connection()

    try:
        if status:
            rows = connection.execute("""
                SELECT * FROM study_materials
                WHERE status = ?
                ORDER BY created_at DESC
            """, (status,)).fetchall()
        else:
            rows = connection.execute("""
                SELECT * FROM study_materials
                ORDER BY created_at DESC
            """).fetchall()

        return jsonify({
            "materials": [dict(row) for row in rows]
        })

    finally:
        connection.close()


# 8. Teacher Review API
@ai_bp.route("/materials/<int:material_id>/review", methods=["PATCH"])
def review_material(material_id):
    data = request.get_json(silent=True) or {}

    status = data.get("status")
    comment = data.get("comment", "")

    if status not in ["approved", "rejected"]:
        return jsonify({
            "error": "Status must be approved or rejected"
        }), 400

    if not isinstance(comment, str):
        return jsonify({"error": "Comment must be text"}), 400

    connection = get_connection()

    try:
        material = connection.execute("""
            SELECT id FROM study_materials WHERE id = ?
        """, (material_id,)).fetchone()

        if material is None:
            return jsonify({
                "error": "Study material not found"
            }), 404

        connection.execute("""
            UPDATE study_materials
            SET status = ?, review_comment = ?, reviewed_at = ?
            WHERE id = ?
        """, (
            status,
            comment.strip(),
            datetime.now().isoformat(timespec="seconds"),
            material_id
        ))

        connection.commit()

        return jsonify({
            "message": "Study material review completed",
            "id": material_id,
            "status": status,
            "comment": comment.strip()
        })

    finally:
        connection.close()
