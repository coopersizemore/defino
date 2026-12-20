"""A reverse dictionary: given a definition, which word does it describe best?

Built by scripts/build_index.py. Each candidate word has up to three WordNet senses embedded as
"word: definition", plus an embedding of the word itself. A guess scores against a word as
    (1 - WORD_WEIGHT) * best matching sense + WORD_WEIGHT * the word itself
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

WORD_WEIGHT = 0.2


@dataclass(frozen=True)
class Match:
    word: str
    definition: str  # the WordNet sense the guess matched best


class ReverseDictionary:
    def __init__(self, path: Path = Path(__file__).parent / "data" / "index.npz"):
        with np.load(path, allow_pickle=False) as data:
            self.words: list[str] = data["words"].tolist()
            self.word_pos = data["word_pos"]
            self.sense_word = data["sense_word"]
            self.glosses: list[str] = data["glosses"].tolist()
            self.sense_emb = data["sense_emb"].astype(np.float32) / 127
            self.word_emb = data["word_emb"].astype(np.float32) / 127
        self.index = {(w, str(p)): i for i, (w, p) in enumerate(zip(self.words, self.word_pos))}
        self.pos_counts = {str(p): int(n) for p, n in zip(*np.unique(self.word_pos, return_counts=True))}

    def find(self, word: str, pos: str) -> int | None:
        return self.index.get((word.lower(), pos))

    def count(self, pos: str) -> int:
        return self.pos_counts.get(pos, 0)

    def scores(self, query: np.ndarray, pos: str, exclude_stems: set[str] = frozenset()) -> np.ndarray:
        """A score per word (higher = better match); words of other parts of speech, or whose
        stem is in `exclude_stems`, get -inf."""
        from .matching import stem

        sense = np.full(len(self.words), -1.0, dtype=np.float32)
        np.maximum.at(sense, self.sense_word, self.sense_emb @ query)
        scores = (1 - WORD_WEIGHT) * sense + WORD_WEIGHT * (self.word_emb @ query)
        scores[self.word_pos != pos] = -np.inf
        if exclude_stems:
            for i in np.flatnonzero(np.isfinite(scores)):
                if stem(self.words[i]) in exclude_stems:
                    scores[i] = -np.inf
        return scores

    def similarity(self, word_index: int, query: np.ndarray) -> float:
        """How close the query is to the word's best-matching sense (cosine similarity)."""
        return float((self.sense_emb[self.sense_word == word_index] @ query).max())

    def best_sense(self, word_index: int, query: np.ndarray) -> str:
        senses = np.flatnonzero(self.sense_word == word_index)
        return self.glosses[senses[np.argmax(self.sense_emb[senses] @ query)]]

    def match(self, word_index: int, query: np.ndarray) -> Match:
        return Match(self.words[word_index], self.best_sense(word_index, query))
