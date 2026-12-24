import statistics
import time

from semantic_cache import store
from semantic_cache.cache import ask
from semantic_cache.embedder import embed
from semantic_cache.llm import LLMError, current_model

BASE = [
    "What is a stock dividend?",
    "How does compound interest work?",
    "What is a mutual fund?",
    "What is inflation?",
    "What is a credit score?",
    "What is a fixed deposit?",
    "How do I open a savings account?",
    "What is a bond?",
    "What is diversification in investing?",
    "What is an index fund?"
    "How do I buy a stock?",
    "How do I deposit money?",
    "What is a credit card?",
    "How do I check my account balance?",
]

PARAPHRASES = [
    "Explain dividends in shares",
    "How does compounding interest work?",
    "Explain mutual funds to me",
    "Can you explain what inflation is?",
    "Explain what a credit score means",
    "Explain fixed deposits",
    "Steps to start a savings account",
    "What exactly is a bond?",
    "What does diversification mean in investing?",
    "Explain what an index fund is",
    "Where can I see my balance?",
]

TRAPS = [   # look-alikes with a different meaning: these must NOT hit
    "How do I close a savings account?",
    "What is simple interest?",
    "What is a stock split?",
    "How do I sell a stock?",
    "How do I withdraw money?",
    "What is a debit card?",
    "What is a recurring deposit?",   
]


def timed_ask(query):
    t = time.perf_counter()
    status, _answer, score, _matched = ask(query)
    return status, score, (time.perf_counter() - t) * 1000


def run_phase(queries):
    results = []
    for q in queries:
        try:
            status, score, ms = timed_ask(q)
        except LLMError as e:
            print(f"  skipped (LLM error): {q} -> {e}")
            continue
        results.append((q, status, score, ms))
        print(f"  {status:4} {ms:8.0f} ms  score={score:.2f}  {q}")
    return results


def summarize(label, values):
    if not values:
        print(f"{label:<20} no data")
        return None
    med = statistics.median(values)
    print(f"{label:<20} n={len(values):<3} median={med:8.0f} ms  "
          f"mean={statistics.mean(values):8.0f} ms  max={max(values):8.0f} ms")
    return med


def main():
    model = current_model()
    embed("warm up")                 # load the embedding model before timing starts
    store.clear()
    store.reset_stats()
    print("LLM model:", model)

    print("\nPhase 1: new questions (expected: all MISS)")
    p1 = run_phase(BASE)
    print("\nPhase 2: paraphrases (expected: mostly HIT)")
    p2 = run_phase(PARAPHRASES)
    print("\nPhase 3: look-alike traps (expected: all MISS)")
    p3 = run_phase(TRAPS)

    everything = p1 + p2 + p3
    miss_ms = [ms for _, s, _, ms in everything if s == "MISS"]
    hit_ms = [ms for _, s, _, ms in everything if s == "HIT"]

    print("\n=== Summary ===")
    med_miss = summarize("MISS (LLM called)", miss_ms)
    med_hit = summarize("HIT (from cache)", hit_ms)
    if med_miss and med_hit:
        print(f"Typical speed-up: {med_miss / med_hit:.1f}x faster on a HIT")
    if p2:
        hits2 = sum(1 for _, s, _, _ in p2 if s == "HIT")
        print(f"Paraphrases that hit: {hits2} of {len(p2)}")
    if p3:
        false_hits = sum(1 for _, s, _, _ in p3 if s == "HIT")
        print(f"False hits on traps: {false_hits} of {len(p3)}")
    print(f"LLM calls avoided: {len(hit_ms)} of {len(everything)}")
    print(f"\nProvider/model: {model}. {len(everything)} questions, one PC, one run.")


if __name__ == "__main__":
    main()