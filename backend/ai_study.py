
import os
from flask import Blueprint, request, jsonify
from google import genai

ai_bp = Blueprint("ai_study", __name__)


@ai_bp.route("/api/ai/study-aids", methods=["POST"])
def generate_study_aids():

    # Read lecture text
    data = request.get_json(silent=True) or {}
    lecture_text = data.get("lecture_text", "").strip()

    # Validate lecture text
    if not lecture_text:
        return jsonify({
            "success": False,
            "error": "Please provide lecture text."
        }), 400

    if len(lecture_text) > 50000:
        return jsonify({
            "success": False,
            "error": "Lecture text is too long. Maximum 50,000 characters."
        }), 400

    # Read Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return jsonify({
            "success": False,
            "error": "Gemini API key is not configured."
        }), 500

    try:
        # Connect to Gemini
        client = genai.Client(api_key=api_key)

        # Generate study materials
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=f"""
You are an educational AI assistant.

Create study materials from the following lecture.

Return these sections:

1. SHORT LECTURE SUMMARY
Explain the lecture in simple language.

2. IMPORTANT NOTES
Provide clear bullet points.

3. MULTIPLE CHOICE QUESTIONS
Create five questions.
Each question must have four options (A, B, C, D).
Identify the correct answer and explain it briefly.

4. KEY CONCEPTS
List and explain the important concepts.

Use simple, student-friendly English.

LECTURE:
{lecture_text}
"""
        )

        # Validate AI response
        if not response.text:
            return jsonify({
                "success": False,
                "error": "Gemini returned an empty response."
            }), 500

        return jsonify({
            "success": True,
            "message": "Study materials generated successfully.",
            "study_aids": response.text
        }), 200

    except Exception as e:

        # Print error in Flask terminal
        print("GEMINI ERROR:", str(e))

        # Return error details for debugging
        return jsonify({
            "success": False,
            "error": "AI generation failed.",
            "details": str(e)
        }), 500
