"""Loose word comparison: case-insensitive and tolerant of simple inflections,
so "forced" or "forcing" count as a match for "force"."""
import re

FILLER_WORDS = frozenset("""
a an the of to in on at by for from with into onto upon about over through off as than
and or but nor so that which who whom whose when it its is are be was were this these those
one one's not no
""".split())


def is_filler(word: str) -> bool:
    return word.lower() in FILLER_WORDS


def normalize(word: str | None) -> str:
    return re.sub(r"[^a-z']", "", (word or "").strip().lower())


def stem(word: str) -> str:
    w = normalize(word)
    if w.endswith("'s"):
        w = w[:-2]
    w = w.replace("'", "")
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    # "stopped" -> "stopp" -> "stop"
    if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouls":
        w = w[:-1]
    return w


def matches(guess: str | None, answer: str) -> bool:
    g = normalize(guess)
    return bool(g) and (g == normalize(answer) or stem(g) == stem(answer))
