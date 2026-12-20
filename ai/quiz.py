
import re
import random


STOP_WORDS = {
    "the", "is", "a", "an", "and", "or", "to", "of",
    "in", "on", "for", "with", "that", "this", "it",
    "are", "was", "were", "be", "as", "by", "from",
    "can", "which", "their", "they", "normally"
}


def generate_quiz(text):
    if not text or not text.strip():
        return []

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    questions = []
    used_answers = set()

    for sentence in sentences:
        words = re.findall(r'\b[A-Za-z]+\b', sentence)

        if len(words) < 6:
            continue

        candidates = [
            word for word in words
            if word.lower() not in STOP_WORDS and len(word) > 3
        ]

        if not candidates:
            continue

        answer = random.choice(candidates)

        if answer.lower() in used_answers:
            continue

        question_text = re.sub(
            rf'\b{re.escape(answer)}\b',
            "________",
            sentence,
            count=1,
            flags=re.IGNORECASE
        )

        wrong_options = [
            word for word in candidates
            if word.lower() != answer.lower()
        ]

        random.shuffle(wrong_options)

        options = [answer] + wrong_options[:3]
        random.shuffle(options)

        questions.append({
            "question": "Fill in the blank: " + question_text,
            "options": options,
            "answer": answer
        })

        used_answers.add(answer.lower())

        if len(questions) == 10:
            break

    return questions
