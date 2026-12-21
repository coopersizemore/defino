"""The Defino API. On Vercel, api/index.py exposes this app and public/ is served statically;
locally, `uvicorn defino.app:app` serves both."""
from datetime import date as Date
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import game
from .embed import Embedder
from .puzzles import MODES, Puzzle, load
from .reverse import ReverseDictionary

PUZZLES = load()  # {"easy": [...], "hard": [...]}
GAME = game.Game(ReverseDictionary(), Embedder())

app = FastAPI(title="Defino", docs_url="/api/docs", openapi_url="/api/openapi.json")


class GuessRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200, pattern=r"[A-Za-z]")


Mode = Literal[MODES]


def view(puzzle: Puzzle, number: int | None = None) -> dict:
    return {"id": puzzle.id, "mode": puzzle.mode, "number": number, "word": puzzle.word,
            "partOfSpeech": puzzle.part_of_speech}


def find(puzzle_id: str) -> Puzzle:
    mode, _, index = puzzle_id.partition("-")
    if mode not in PUZZLES or not index.isdigit() or int(index) >= len(PUZZLES[mode]):
        raise HTTPException(404, "No such puzzle")
    return PUZZLES[mode][int(index)]


@app.get("/api/puzzles/daily")
def daily(mode: Mode = "easy", date: Date | None = None) -> dict:
    """Today's puzzle in the given mode. Pass the player's local date so "today" follows their
    time zone. Each mode has its own daily puzzle; both share the day's number."""
    number = game.daily_number(date or Date.today())
    return view(game.daily(PUZZLES[mode], number), number)


@app.get("/api/puzzles/random")
def random_puzzle(mode: Mode = "easy", exclude: str | None = None) -> dict:
    return view(game.pick_random(PUZZLES[mode], exclude))


@app.get("/api/puzzles/{puzzle_id}")
def get_puzzle(puzzle_id: str) -> dict:
    return view(find(puzzle_id))


@app.post("/api/puzzles/{puzzle_id}/guess")
def guess(puzzle_id: str, request: GuessRequest) -> dict:
    return GAME.evaluate(find(puzzle_id), request.text.strip())


@app.get("/api/puzzles/{puzzle_id}/hints/{number}")
def hint(puzzle_id: str, number: int) -> dict:
    """Hint `number` (from 1) of the puzzle's hints, one at a time so the rest stay hidden."""
    hints = game.hints(find(puzzle_id))
    if not 1 <= number <= len(hints):
        raise HTTPException(404, "No such hint")
    return {"hint": hints[number - 1], "number": number, "total": len(hints)}


@app.post("/api/puzzles/{puzzle_id}/reveal")
def reveal(puzzle_id: str) -> dict:
    p = find(puzzle_id)
    return {"word": p.word, "partOfSpeech": p.part_of_speech, "definition": p.definition}


# Local development: serve the frontend too. (On Vercel the CDN serves public/.)
_public = Path(__file__).resolve().parent.parent / "public"
if _public.is_dir():
    app.mount("/", StaticFiles(directory=_public, html=True), name="public")
