"""Puzzles from data/easy.txt and data/hard.txt: one `word | part of speech | definition | synonyms`
per line, where synonyms (optional) are everyday synonyms and short glosses separated by ";".
Easy puzzles use everyday words; hard ones use words people know but find hard to pin down.
The definition is the "official" one shown once the puzzle is solved or revealed. File order is
daily order, so append new puzzles at the end."""
from dataclasses import dataclass
from pathlib import Path

DATA = Path(__file__).parent / "data"
PARTS_OF_SPEECH = ("noun", "verb", "adjective", "adverb")
MODES = ("easy", "hard")


@dataclass(frozen=True)
class Puzzle:
    id: str  # "<mode>-<index>", e.g. "hard-12"
    mode: str
    word: str
    part_of_speech: str
    definition: str
    synonyms: tuple[str, ...] = ()


def load_mode(mode: str, path: Path | None = None) -> list[Puzzle]:
    path = path or DATA / f"{mode}.txt"
    puzzles = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", 3)]
        if len(parts) not in (3, 4) or parts[1] not in PARTS_OF_SPEECH:
            raise ValueError(f"Malformed puzzle line in {path.name}: {line}")
        synonyms = tuple(s.strip() for s in parts[3].split(";") if s.strip()) if len(parts) == 4 else ()
        puzzles.append(Puzzle(f"{mode}-{len(puzzles)}", mode, parts[0].lower(), parts[1], parts[2], synonyms))
    if not puzzles:
        raise ValueError(f"No puzzles in {path}")
    return puzzles


def load() -> dict[str, list[Puzzle]]:
    return {mode: load_mode(mode) for mode in MODES}


def all_puzzles() -> list[Puzzle]:
    return [p for puzzles in load().values() for p in puzzles]
