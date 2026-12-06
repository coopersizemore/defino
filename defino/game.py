"""Scoring a free-text guess at a definition, and choosing the daily puzzle."""
import random
import re
from datetime import date

from .matching import is_filler, matches
from .puzzles import Puzzle
from .vectors import WordVectors

LAUNCH = date(2026, 12, 1)  # puzzle #1; one new puzzle per day after it
MAX_WORDS = 30
WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def daily_number(today: date) -> int:
    return max(1, (today - LAUNCH).days + 1)


def daily(puzzles: list[Puzzle], number: int) -> Puzzle:
    return puzzles[(number - 1) % len(puzzles)]


def pick_random(puzzles: list[Puzzle], exclude: int | None = None) -> Puzzle:
    choices = [p for p in puzzles if p.id != exclude] or puzzles
    return random.choice(choices)


def content_words(text: str | None) -> list[str]:
    """The distinct content words of a guess, in order; filler words are dropped."""
    words: list[str] = []
    for m in WORD.finditer(text or ""):
        w = m.group().lower()
        if not is_filler(w) and w not in words:
            words.append(w)
            if len(words) == MAX_WORDS:
                break
    return words


class Scorer:
    def __init__(self, vectors: WordVectors):
        self.vectors = vectors

    def similarity(self, guess: str, answer: str) -> int | None:
        """100 for the word itself (allowing simple inflections), else cosine similarity as 0-99,
        or None if the guess isn't in the vocabulary."""
        if matches(guess, answer):
            return 100
        cos = self.vectors.similarity(guess, answer)
        return None if cos is None else max(0, min(99, round(cos * 100)))

    def evaluate(self, puzzle: Puzzle, text: str) -> dict:
        """Word order doesn't matter: each blank takes whichever guessed word is closest to it in
        meaning, and is solved when that word is the blank's own word."""
        words = content_words(text)
        answers = puzzle.answers
        sim = [[self.similarity(w, a) for a in answers] for w in words]

        # A word that *is* one blank's answer doesn't also count as "close" to the other blanks.
        exact = [{s for s in range(len(answers)) if sim[w][s] == 100} for w in range(len(words))]

        slots = []
        for s, answer in enumerate(answers):
            scored = [(sim[w][s], w) for w in range(len(words))
                      if sim[w][s] is not None and not (exact[w] - {s})]
            if not scored:
                slots.append({"slot": s, "closest": None, "similarity": 0, "rank": None,
                              "correct": False, "answer": None})
                continue
            best_sim, best = max(scored, key=lambda t: (t[0], -t[1]))  # ties go to the earlier word
            correct = best_sim == 100
            slots.append({
                "slot": s,
                "closest": words[best],
                "similarity": best_sim,
                "rank": None if correct else self.vectors.rank(words[best], answer),
                "correct": correct,
                "answer": answer if correct else None,
            })

        scores = []
        for w, word in enumerate(words):
            scored = [(sim[w][s], -s) for s in range(len(answers)) if sim[w][s] is not None]
            if scored:
                best_sim, neg_slot = max(scored)
                scores.append({"word": word, "known": self.vectors.knows(word),
                               "slot": -neg_slot, "similarity": best_sim})
            else:
                scores.append({"word": word, "known": False, "slot": None, "similarity": 0})
        return {"words": scores, "slots": slots}
