# EduStream Analytics Module

def calculate_progress(completed_lessons, total_lessons):
    if total_lessons == 0:
        return 0

    return round((completed_lessons / total_lessons) * 100, 2)


def calculate_quiz_score(obtained_marks, total_marks):
    if total_marks == 0:
        return 0

    return round((obtained_marks / total_marks) * 100, 2)


def student_report(student_name, completed_lessons,
                   total_lessons, obtained_marks, total_marks):

    return {
        "student_name": student_name,
        "course_progress": calculate_progress(
            completed_lessons, total_lessons
        ),
        "quiz_score": calculate_quiz_score(
            obtained_marks, total_marks
        )
    }


def dashboard_analytics(total_students, total_courses,
                        completed_courses):

    return {
        "total_students": total_students,
        "total_courses": total_courses,
        "completed_courses": completed_courses
    }
def get_quiz_alerts(quiz_scores):
    alerts = []

    for student_id, score in quiz_scores.items():
        if score < 40:
            alerts.append({
                "student_id": student_id,
                "quiz_score": score,
                "message": "Quiz score is below 40%"
            })

    return alerts