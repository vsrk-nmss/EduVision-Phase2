
def calculate_wer(reference, hypothesis):
    reference_words = reference.lower().split()
    hypothesis_words = hypothesis.lower().split()

    rows = len(reference_words) + 1
    cols = len(hypothesis_words) + 1

    dp = [[0] * cols for _ in range(rows)]

    for i in range(rows):
        dp[i][0] = i

    for j in range(cols):
        dp[0][j] = j

    for i in range(1, rows):
        for j in range(1, cols):
            if reference_words[i - 1] == hypothesis_words[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(
                    dp[i - 1][j],
                    dp[i][j - 1],
                    dp[i - 1][j - 1]
                )

    errors = dp[-1][-1]
    total_words = len(reference_words)

    wer = errors / total_words if total_words else 0

    return {
        "word_errors": errors,
        "total_words": total_words,
        "wer_percentage": round(wer * 100, 2)
    }
