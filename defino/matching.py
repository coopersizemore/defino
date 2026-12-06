"""Loose word comparison, so "forcing" counts as the same word as "force"."""
import re

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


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


def word_stems(text: str | None) -> set[str]:
    return {stem(m.group()) for m in WORD.finditer(text or "")}
