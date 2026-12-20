import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "quiz_scores.json"


def save_quiz_score(student_id, score):
    data = {}

    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as file:
            data = json.load(file)

    data[student_id] = score

    with open(DATA_FILE, "w") as file:
        json.dump(data, file, indent=4)

    return True


def get_all_quiz_scores():
    if not DATA_FILE.exists():
        return {}

    with open(DATA_FILE, "r") as file:
        return json.load(file)