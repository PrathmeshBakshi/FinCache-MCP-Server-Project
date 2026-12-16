import re

# each group = words that look similar to the model but mean different things
CONTRAST_GROUPS = [
    ["open", "clos"],
    ["buy", "sell"],
    ["deposit", "withdraw"],
    ["credit", "debit"],
    ["fixed", "recurring"],
    ["simple", "compound"],
    ["dividend", "split"],
    ["inflation", "deflation"],
    ["apply", "repay"],
]

def _present(text: str, group: list[str]) -> set[str]:
    words = re.findall(r"[a-z]+", text.lower())
    return {stem for stem in group if any(w.startswith(stem) for w in words)}

def conflicts(a: str, b: str) -> bool:
    """True if the two queries use different members of the same contrast group."""
    for group in CONTRAST_GROUPS:
        pa, pb = _present(a, group), _present(b, group)
        if pa and pb and pa.isdisjoint(pb):
            return True
    return False