"""Puzzles from data/puzzles.txt: one `word | part of speech | definition` per line.
The definition is the "official" one shown once the puzzle is solved or revealed."""
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data"
PARTS_OF_SPEECH = ("noun", "verb", "adjective", "adverb")


@dataclass(frozen=True)
class Puzzle:
    id: int
    word: str
    part_of_speech: str
    definition: str


def load(path: Path = DATA / "puzzles.txt") -> list[Puzzle]:
    puzzles = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) != 3 or parts[1] not in PARTS_OF_SPEECH:
            raise ValueError(f"Malformed puzzle line: {line}")
        puzzles.append(Puzzle(len(puzzles), parts[0].lower(), parts[1], parts[2]))
    if not puzzles:
        raise ValueError(f"No puzzles in {path}")
    return puzzles
