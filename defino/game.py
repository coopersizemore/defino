"""Scoring a guessed definition, and choosing the daily puzzle."""
import random
from datetime import date

import numpy as np

from .embed import Embedder
from .matching import WORD, stem, word_stems
from .puzzles import Puzzle
from .reverse import ReverseDictionary

LAUNCH = date(2026, 12, 1)  # puzzle #1; one new puzzle per day after it
NEARBY = 4                  # how many runner-up words to show

# A guess is judged by how close it is to the target's own dictionary senses (cosine similarity
# of the embeddings), not by whether it beats every other word: near-synonyms like mundane /
# commonplace / everyday share definitions, so "which word fits best" is a coin toss between them.
# Calibrated on hand-labelled guesses: good definitions mostly land at 0.70-0.91, vague or partial
# ones at 0.55-0.71, unrelated ones below 0.63.
WIN = 0.70    # similarity that counts as a correct definition (closeness 100)
FLOOR = 0.50  # similarity at or below which closeness is 0

# A definition needs at least MIN_WORDS words besides these, so a lone synonym ("postpone" for
# procrastinate) can get close but can't win.
FILLER = {"a", "an", "the", "to", "be", "is", "of", "or", "and", "it", "that", "in", "on", "for",
          "with", "by", "very", "something", "someone", "somebody", "thing", "things", "person"}
MIN_WORDS = 2


def daily_number(today: date) -> int:
    return max(1, (today - LAUNCH).days + 1)


def daily(puzzles: list[Puzzle], number: int) -> Puzzle:
    return puzzles[(number - 1) % len(puzzles)]


def pick_random(puzzles: list[Puzzle], exclude: str | None = None) -> Puzzle:
    return random.choice([p for p in puzzles if p.id != exclude] or puzzles)


def hints(puzzle: Puzzle) -> list[str]:
    """The puzzle's synonyms and short glosses, revealed one at a time; any that contain the word
    itself ("tell a lie" for lie) are left out."""
    target = stem(puzzle.word)
    return [h for h in puzzle.synonyms if target not in word_stems(h)]


def closeness(similarity: float) -> int:
    """Similarity on a 0-100 scale, where 100 is the winning threshold."""
    return int(np.clip(np.floor(100 * (similarity - FLOOR) / (WIN - FLOOR)), 0, 100))


def content_words(text: str) -> list[str]:
    return [w for w in (m.group().lower() for m in WORD.finditer(text)) if w not in FILLER]


class Game:
    def __init__(self, dictionary: ReverseDictionary, embedder: Embedder):
        self.dictionary = dictionary
        self.embedder = embedder

    def evaluate(self, puzzle: Puzzle, text: str) -> dict:
        """Scores how close the guessed definition is to the puzzle word's meaning; 100 wins.
        Also names the other word the guess describes best, as a hint. A definition can't use the
        word it defines, and words used in the guess can't be that hint."""
        used = word_stems(text)
        target_stem = stem(puzzle.word)
        if target_stem in used:
            return {"usedWord": True}

        target = self.dictionary.find(puzzle.word, puzzle.part_of_speech)
        query = self.embedder.embed_query(text)
        score = closeness(self.dictionary.similarity(target, query))
        too_short = len(content_words(text)) < MIN_WORDS
        correct = score >= 100 and not too_short

        others = self.dictionary.scores(query, puzzle.part_of_speech, used | {target_stem})
        order = np.argsort(-others)[:1 + NEARBY]
        closest = self.dictionary.match(int(order[0]), query)
        return {
            "usedWord": False,
            "correct": correct,
            "score": score if correct else min(score, 99),
            "tooShort": too_short and score >= 100,
            "closest": {"word": closest.word, "definition": closest.definition},
            "nearby": [self.dictionary.words[int(i)] for i in order[1:]],
            "definition": puzzle.definition if correct else None,
        }
