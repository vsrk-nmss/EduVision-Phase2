
import json
from pathlib import Path

# Offline data storage location
DATA_DIR = Path(__file__).parent / "data"
PROGRESS_FILE = DATA_DIR / "offline_progress.json"

# Create data folder automatically
DATA_DIR.mkdir(exist_ok=True)


# Save student learning progress
def save_progress(student_id, lesson_id, progress):

    data = {}

    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r") as file:
            data = json.load(file)

    data.setdefault(student_id, {})

    data[student_id][lesson_id] = {
        "progress": progress,
        "status": "completed" if progress >= 100 else "in_progress"
    }

    with open(PROGRESS_FILE, "w") as file:
        json.dump(data, file, indent=4)

    return True


# Get student offline progress
def get_progress(student_id):

    if not PROGRESS_FILE.exists():
        return {}

    with open(PROGRESS_FILE, "r") as file:
        data = json.load(file)

    return data.get(student_id, {})


# List available offline lessons
def get_offline_lessons():

    lessons = [
        {
            "id": 1,
            "title": "Python Basics",
            "type": "Video"
        },
        {
            "id": 2,
            "title": "Database Management",
            "type": "PDF"
        },
        {
            "id": 3,
            "title": "Web Development",
            "type": "Video"
        }
    ]

    return lessons
