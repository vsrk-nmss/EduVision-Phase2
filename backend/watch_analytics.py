
import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "watch_time.json"


def load_data():
    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as file:
            return json.load(file)
    return {}


def save_watch_time(student_id, lesson_id, seconds):
    data = load_data()

    data.setdefault(student_id, {})
    data[student_id].setdefault(lesson_id, 0)

    data[student_id][lesson_id] += seconds

    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=4)

    return True


def get_watch_time(student_id):
    data = load_data()
    return data.get(student_id, {})
def get_watch_time_alerts(watch_data):
    alerts = []

    for student_id, lessons in watch_data.items():
        for lesson_id, seconds in lessons.items():
            if seconds < 1800:
                alerts.append({
                    "student_id": student_id,
                    "lesson_id": lesson_id,
                    "watch_time": seconds,
                    "message": "Watch time is below 50%"
                })

    return alerts