"""Puzzles from data/puzzles.txt: one `word | part of speech | definition` per line.
Filler words in a definition are shown to the player; every other word is a blank."""
import re
from dataclasses import dataclass
from pathlib import Path

from .matching import is_filler

DATA = Path(__file__).parent / "data"
TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z\s]+")


@dataclass(frozen=True)
class Token:
    text: str
    slot: int | None  # blank number, or None for visible tokens

    @property
    def hidden(self) -> bool:
        return self.slot is not None


@dataclass(frozen=True)
class Puzzle:
    id: int
    word: str
    part_of_speech: str
    definition: str
    tokens: tuple[Token, ...]
    answers: tuple[str, ...]

    @classmethod
    def of(cls, id: int, word: str, part_of_speech: str, definition: str) -> "Puzzle":
        tokens, answers = [], []
        for text in TOKEN.findall(definition):
            if text[0].isalpha() and not is_filler(text):
                tokens.append(Token(text, len(answers)))
                answers.append(text)
            else:
                tokens.append(Token(text, None))
        return cls(id, word, part_of_speech, definition, tuple(tokens), tuple(answers))

    @property
    def slot_count(self) -> int:
        return len(self.answers)


def load(path: Path = DATA / "puzzles.txt") -> list[Puzzle]:
    puzzles = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) != 3:
            raise ValueError(f"Malformed puzzle line: {line}")
        puzzles.append(Puzzle.of(len(puzzles), *parts))
    if not puzzles:
        raise ValueError(f"No puzzles in {path}")
    return puzzles
