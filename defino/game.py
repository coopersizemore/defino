"""Scoring a guessed definition, and choosing the daily puzzle."""
import random
from datetime import date

import numpy as np

from .embed import Embedder
from .matching import stem, word_stems
from .puzzles import Puzzle
from .reverse import ReverseDictionary

LAUNCH = date(2026, 12, 1)  # puzzle #1; one new puzzle per day after it
NEARBY = 4                  # how many runner-up words to show
# A guess counts for the target if it scores within this much of the best word, so a good
# definition isn't lost to a near-synonym by a hair (vague definitions miss by far more).
TARGET_MARGIN = 0.03


def daily_number(today: date) -> int:
    return max(1, (today - LAUNCH).days + 1)


def daily(puzzles: list[Puzzle], number: int) -> Puzzle:
    return puzzles[(number - 1) % len(puzzles)]


def pick_random(puzzles: list[Puzzle], exclude: str | None = None) -> Puzzle:
    return random.choice([p for p in puzzles if p.id != exclude] or puzzles)


class Game:
    def __init__(self, dictionary: ReverseDictionary, embedder: Embedder):
        self.dictionary = dictionary
        self.embedder = embedder

    def evaluate(self, puzzle: Puzzle, text: str) -> dict:
        """Finds the word the guessed definition describes best. You're right when it's the puzzle's
        word. Words used in the guess can't be the answer (a definition can't use the word it defines)."""
        used = word_stems(text)
        if stem(puzzle.word) in used:
            return {"usedWord": True}

        target = self.dictionary.find(puzzle.word, puzzle.part_of_speech)
        query = self.embedder.embed_query(text)
        scores = self.dictionary.scores(query, puzzle.part_of_speech, used)
        if scores[target] >= scores.max() - TARGET_MARGIN:
            scores[target] = np.inf
        order = np.argsort(-scores)
        top = int(order[0])
        closest = self.dictionary.match(top, query)
        rank = int(np.flatnonzero(order == target)[0]) + 1
        return {
            "usedWord": False,
            "correct": top == target,
            "closest": {"word": closest.word, "definition": closest.definition},
            "nearby": [self.dictionary.words[int(i)] for i in order[1:1 + NEARBY] if int(i) != target],
            "rank": rank,
            "outOf": self.dictionary.count(puzzle.part_of_speech),
            "definition": puzzle.definition if top == target else None,
        }
