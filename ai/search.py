
def search_lecture(segments, keyword):
    results = []

    if not keyword or not keyword.strip():
        return results

    keyword = keyword.strip().lower()

    for segment in segments:
        if keyword in segment["text"].lower():
            results.append({
                "timestamp": segment["start"],
                "end": segment["end"],
                "text": segment["text"]
            })

    return results
