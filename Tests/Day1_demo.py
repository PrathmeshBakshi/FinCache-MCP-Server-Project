from semantic_cache.cache import ask

queries = [
    "What is a stock dividend?",
    "Explain dividends in shares",
    "How do I open a savings account?",
    "Steps to start a savings account",
    "What is compound interest?",
    "How does compounding interest work?",
    "What is a mutual fund?",
    "Tell me about the weather today",
    "What is a stock split?",
    "What is a bond?",
    "How do I close a savings account?",
    "What is simple interest?",
]
for q in queries:
    status, answer, score, matched = ask(q)
    print(f"{status:4} | score={score:.2f} | {q}")
    if matched:
        print(f"       nearest: {matched}")