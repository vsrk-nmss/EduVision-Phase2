
import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "dropoff_data.json"


def record_dropoff(student_id, lesson_id, video_position):
    data = {}

    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as file:
            data = json.load(file)

    data.setdefault(student_id, {})
    data[student_id].setdefault(lesson_id, [])

    data[student_id][lesson_id].append({
        "dropoff_seconds": video_position
    })

    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=4)

    return True


def get_dropoff_points(student_id):
    if not DATA_FILE.exists():
        return {}

    with open(DATA_FILE, "r") as file:
        data = json.load(file)

    return data.get(student_id, {})
