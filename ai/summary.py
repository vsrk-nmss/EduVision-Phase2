
import re


def generate_summary(text):
    if not text or not text.strip():
        return "No lecture content available."

    # Split lecture text into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    # Remove empty sentences
    sentences = [sentence.strip() for sentence in sentences if sentence.strip()]

    # Select important sentences using simple keyword scoring
    keywords = [
        "important", "artificial intelligence", "machine learning",
        "education", "technology", "example", "because",
        "used", "system", "computer"
    ]

    scored_sentences = []

    for sentence in sentences:
        score = sum(
            1 for keyword in keywords
            if keyword in sentence.lower()
        )
        scored_sentences.append((score, sentence))

    # Select the most relevant sentences
    scored_sentences.sort(key=lambda item: item[0], reverse=True)
    selected = scored_sentences[:5]

    # Restore original sentence order
    selected.sort(key=lambda item: sentences.index(item[1]))

    return " ".join(sentence for score, sentence in selected)
