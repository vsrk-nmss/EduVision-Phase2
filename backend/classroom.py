
import os
import csv
import io

import psycopg2
from psycopg2.extras import RealDictCursor

from flask import Blueprint, jsonify, request, make_response


# =====================================
# CREATE CLASSROOM BLUEPRINT
# =====================================

classroom_bp = Blueprint(
    "classroom",
    __name__,
    url_prefix="/api/classroom"
)


# =====================================
# POSTGRESQL DATABASE CONNECTION
# =====================================

def get_db_connection():
    password = os.environ.get("EDUSTREAM_DB_PASSWORD")

    if not password:
        raise ValueError("EDUSTREAM_DB_PASSWORD is not set.")

    return psycopg2.connect(
        host="localhost",
        database="edustream",
        user="postgres",
        password=password,
        port=5432
    )


# =====================================
# CLASSROOM STATUS
# =====================================

@classroom_bp.route("/status", methods=["GET"])
def classroom_status():
    return jsonify({
        "status": "success",
        "message": "EduStream classroom API is running"
    }), 200


# =====================================
# GET ATTENDANCE RECORDS
# =====================================

@classroom_bp.route("/attendance", methods=["GET"])
def get_attendance():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, participant_id, participant_name,
                       room_name, join_time, leave_time,
                       duration_seconds
                FROM attendance
                ORDER BY join_time DESC
            """)

            records = cursor.fetchall()

        return jsonify(records), 200

    except Exception as error:
        print("ATTENDANCE DATABASE ERROR:", repr(error))

        return jsonify({
            "error": "Unable to retrieve attendance records"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# RECORD PARTICIPANT JOINING
# =====================================

@classroom_bp.route("/attendance/join", methods=["POST"])
def attendance_join():
    connection = None

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "JSON data is required"
            }), 400

        participant_id = data.get("participant_id")
        participant_name = data.get("participant_name")
        room_name = data.get("room_name")

        if not participant_id or not room_name:
            return jsonify({
                "error": "Participant ID and room name are required"
            }), 400

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                INSERT INTO attendance
                    (participant_id, participant_name, room_name)
                VALUES (%s, %s, %s)
                RETURNING id, join_time
            """, (
                participant_id,
                participant_name,
                room_name
            ))

            record = cursor.fetchone()

        connection.commit()

        return jsonify({
            "message": "Attendance recorded",
            "attendance_id": record["id"],
            "join_time": record["join_time"].isoformat()
        }), 201

    except Exception as error:
        if connection:
            connection.rollback()

        print("ATTENDANCE JOIN ERROR:", repr(error))

        return jsonify({
            "error": "Unable to record attendance"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# RECORD PARTICIPANT LEAVING
# =====================================

@classroom_bp.route("/attendance/leave", methods=["POST"])
def attendance_leave():
    connection = None

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "JSON data is required"
            }), 400

        attendance_id = data.get("attendance_id")

        if not attendance_id:
            return jsonify({
                "error": "Attendance ID is required"
            }), 400

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                UPDATE attendance
                SET leave_time = CURRENT_TIMESTAMP,
                    duration_seconds = EXTRACT(
                        EPOCH FROM (
                            CURRENT_TIMESTAMP - join_time
                        )
                    )::INTEGER
                WHERE id = %s
                  AND leave_time IS NULL
                RETURNING id, leave_time, duration_seconds
            """, (attendance_id,))

            record = cursor.fetchone()

        connection.commit()

        if not record:
            return jsonify({
                "error": "Attendance record not found or already closed"
            }), 404

        return jsonify({
            "message": "Leave time recorded",
            "attendance_id": record["id"],
            "leave_time": record["leave_time"].isoformat(),
            "duration_seconds": record["duration_seconds"]
        }), 200

    except Exception as error:
        if connection:
            connection.rollback()

        print("ATTENDANCE LEAVE ERROR:", repr(error))

        return jsonify({
            "error": "Unable to record attendance leave"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# EXPORT ATTENDANCE AS CSV
# =====================================

@classroom_bp.route("/attendance/export", methods=["GET"])
def export_attendance():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id, participant_id, participant_name,
                       room_name, join_time, leave_time,
                       duration_seconds
                FROM attendance
                ORDER BY join_time DESC
            """)

            records = cursor.fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "ID",
            "Participant ID",
            "Participant Name",
            "Room Name",
            "Join Time",
            "Leave Time",
            "Duration (Seconds)",
            "Duration (Minutes)"
        ])

        for record in records:
            duration_seconds = record["duration_seconds"]

            duration_minutes = (
                round(duration_seconds / 60, 2)
                if duration_seconds is not None
                else None
            )

            writer.writerow([
                record["id"],
                record["participant_id"],
                record["participant_name"],
                record["room_name"],
                record["join_time"],
                record["leave_time"],
                duration_seconds,
                duration_minutes
            ])

        response = make_response(output.getvalue())

        response.headers["Content-Disposition"] = (
            "attachment; filename=attendance.csv"
        )

        response.headers["Content-Type"] = (
            "text/csv; charset=utf-8"
        )

        return response, 200

    except Exception as error:
        print("CSV EXPORT ERROR:", repr(error))

        return jsonify({
            "error": "Unable to export attendance"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# CREATE CLASSROOM CHAPTER
# =====================================

@classroom_bp.route("/chapters", methods=["POST"])
def create_chapter():
    connection = None

    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "error": "JSON data is required"
            }), 400

        room_name = data.get("room_name")
        chapter_title = data.get("chapter_title")
        slide_number = data.get("slide_number")
        timestamp_seconds = data.get("timestamp_seconds")

        if not all([
            room_name,
            chapter_title,
            slide_number is not None,
            timestamp_seconds is not None
        ]):
            return jsonify({
                "error": "All chapter fields are required"
            }), 400

        if (
            type(slide_number) is not int
            or slide_number < 1
            or type(timestamp_seconds) is not int
            or timestamp_seconds < 0
        ):
            return jsonify({
                "error": "Invalid slide number or timestamp"
            }), 400

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                INSERT INTO classroom_chapters (
                    room_name,
                    chapter_title,
                    slide_number,
                    timestamp_seconds
                )
                VALUES (%s, %s, %s, %s)
                RETURNING *
            """, (
                room_name,
                chapter_title,
                slide_number,
                timestamp_seconds
            ))

            chapter = cursor.fetchone()

        connection.commit()

        return jsonify({
            "message": "Chapter created successfully",
            "chapter": dict(chapter)
        }), 201

    except Exception as error:
        if connection:
            connection.rollback()

        print("CHAPTER CREATE ERROR:", repr(error))

        return jsonify({
            "error": "Unable to create chapter"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# GET CLASSROOM CHAPTERS
# =====================================

@classroom_bp.route("/chapters", methods=["GET"])
def get_chapters():
    connection = None

    try:
        room_name = request.args.get(
            "room_name",
            "EduStream-R1-Classroom-Demo"
        )

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT *
                FROM classroom_chapters
                WHERE room_name = %s
                ORDER BY timestamp_seconds ASC
            """, (room_name,))

            chapters = cursor.fetchall()

        return jsonify(chapters), 200

    except Exception as error:
        print("CHAPTER FETCH ERROR:", repr(error))

        return jsonify({
            "error": "Unable to retrieve chapters"
        }), 500

    finally:
        if connection:
            connection.close()
# =====================================
# RECORD OFFLINE DOWNLOAD
# =====================================

@classroom_bp.route("/downloads", methods=["POST"])
def record_download():
    connection = None

    try:
        data = request.get_json(silent=True) or {}

        participant_id = data.get("participant_id")
        material_name = data.get("material_name")
        file_path = data.get("file_path")

        if not all([participant_id, material_name, file_path]):
            return jsonify({
                "error": "Participant ID, material name and file path are required"
            }), 400

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                INSERT INTO offline_downloads
                    (participant_id, material_name, file_path)
                VALUES (%s, %s, %s)
                RETURNING id, downloaded_at, download_status
            """, (participant_id, material_name, file_path))

            record = cursor.fetchone()

        connection.commit()

        return jsonify({
            "message": "Download record saved",
            "download": dict(record)
        }), 201

    except Exception as error:
        if connection:
            connection.rollback()

        print("DOWNLOAD ERROR:", repr(error))

        return jsonify({
            "error": "Unable to save download record"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# GET DOWNLOAD HISTORY
# =====================================

@classroom_bp.route("/downloads", methods=["GET"])
def get_downloads():
    connection = None

    try:
        participant_id = request.args.get("participant_id")

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            if participant_id:
                cursor.execute("""
                    SELECT id, participant_id, material_name,
                           downloaded_at, access_expires_at,
                           download_status
                    FROM offline_downloads
                    WHERE participant_id = %s
                    ORDER BY downloaded_at DESC
                """, (participant_id,))
            else:
                cursor.execute("""
                    SELECT id, participant_id, material_name,
                           downloaded_at, access_expires_at,
                           download_status
                    FROM offline_downloads
                    ORDER BY downloaded_at DESC
                """)

            records = cursor.fetchall()

        return jsonify(records), 200

    except Exception as error:
        print("DOWNLOAD HISTORY ERROR:", repr(error))

        return jsonify({
            "error": "Unable to retrieve download history"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# RECORD ENGAGEMENT EVENT
# =====================================

@classroom_bp.route("/engagement", methods=["POST"])
def record_engagement():
    connection = None

    try:
        data = request.get_json(silent=True) or {}

        participant_id = data.get("participant_id")
        room_name = data.get("room_name")
        event_type = data.get("event_type")
        participant_name = data.get("participant_name")
        duration_seconds = data.get("duration_seconds", 0)

        if not all([participant_id, room_name, event_type]):
            return jsonify({
                "error": "Participant ID, room name and event type are required"
            }), 400

        if type(duration_seconds) is not int or duration_seconds < 0:
            return jsonify({
                "error": "Duration must be a non-negative integer"
            }), 400

        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                INSERT INTO engagement_analytics (
                    participant_id,
                    participant_name,
                    room_name,
                    event_type,
                    duration_seconds
                )
                VALUES (%s, %s, %s, %s, %s)
                RETURNING *
            """, (
                participant_id,
                participant_name,
                room_name,
                event_type,
                duration_seconds
            ))

            record = cursor.fetchone()

        connection.commit()

        return jsonify({
            "message": "Engagement event recorded",
            "event": dict(record)
        }), 201

    except Exception as error:
        if connection:
            connection.rollback()

        print("ENGAGEMENT ERROR:", repr(error))

        return jsonify({
            "error": "Unable to record engagement"
        }), 500

    finally:
        if connection:
            connection.close()


# =====================================
# GET ENGAGEMENT ANALYTICS
# =====================================

@classroom_bp.route("/engagement", methods=["GET"])

# =====================================
# GET ENGAGEMENT ANALYTICS
# =====================================

@classroom_bp.route("/engagement", methods=["GET"])
def get_engagement():
    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT
                    participant_id,
                    participant_name,
                    room_name,
                    COUNT(*) AS total_events,
                    COALESCE(SUM(duration_seconds), 0)
                        AS total_duration_seconds
                FROM engagement_analytics
                GROUP BY participant_id, participant_name, room_name
                ORDER BY total_duration_seconds DESC
            """)

            records = cursor.fetchall()

        return jsonify(records), 200

    except Exception as error:
        print("ENGAGEMENT ANALYTICS ERROR:", repr(error))

        return jsonify({
            "error": "Unable to retrieve engagement analytics",
            "details": str(error)
        }), 500

    finally:
        if connection:
            connection.close()
