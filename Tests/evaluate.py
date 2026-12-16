from semantic_cache.embedder import embed
from semantic_cache.guard import conflicts
from semantic_cache.embedder import embed

pairs = [
    # same meaning (should be HIT)
    ("What is a stock dividend?", "Explain dividends in shares", True),
    ("How do I open a savings account?", "Steps to start a savings account", True),
    ("What is compound interest?", "How does compounding interest work?", True),
    ("What is a mutual fund?", "Explain mutual funds to me", True),
    ("How do I check my account balance?", "Where can I see my balance?", True),
    ("What is a credit score?", "Explain what a credit score means", True),
    ("How do I close a savings account?", "Steps to shut down my savings account", True),
    ("What is inflation?", "Can you explain what inflation is?", True),
    ("How do I apply for a home loan?", "What is the process to get a home loan?", True),
    ("What is a fixed deposit?", "Explain fixed deposits", True),

    # different meaning (should be MISS)
    ("How do I open a savings account?", "How do I close a savings account?", False),
    ("What is compound interest?", "What is simple interest?", False),
    ("What is a stock dividend?", "What is a stock split?", False),
    ("What is a mutual fund?", "What is a bond?", False),
    ("How do I buy a stock?", "How do I sell a stock?", False),
    ("How do I deposit money?", "How do I withdraw money?", False),
    ("What is a credit card?", "What is a debit card?", False),
    ("What is a fixed deposit?", "What is a recurring deposit?", False),
    ("How do I apply for a home loan?", "How do I repay a home loan early?", False),
    ("What is inflation?", "What is deflation?", False),
    ("What is a stock dividend?", "Tell me about the weather today", False),
    ("What is a bond?", "How do I open a savings account?", False),
]

scored = []
for a, b, same in pairs:
    score = 0.0 if conflicts(a, b) else float(embed(a) @ embed(b))
    scored.append((score, same, a, b))

print("\n--- Pair scores (sorted) ---")
for score, same, a, b in sorted(scored, reverse=True):
    label = "SAME" if same else "DIFF"
    print(f"{score:.2f} | {label} | {a}  <->  {b}") 

print("\n--- Threshold results ---")
print("thresh | precision | recall | false hits | missed hits")
for t in [0.60, 0.65, 0.70, 0.75, 0.78, 0.80, 0.85, 0.90]:
    tp = sum(1 for s, same, _, _ in scored if s >= t and same)
    fp = sum(1 for s, same, _, _ in scored if s >= t and not same)
    fn = sum(1 for s, same, _, _ in scored if s < t and same)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    print(f"{t:.2f}   | {precision:.2f}      | {recall:.2f}   | {fp:<10} | {fn}")