"""The Defino API. On Vercel, api/index.py exposes this app and public/ is served statically;
locally, `uvicorn defino.app:app` serves both."""
from datetime import date as Date
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import game
from .puzzles import Puzzle, load
from .vectors import WordVectors

PUZZLES = load()
SCORER = game.Scorer(WordVectors())

app = FastAPI(title="Defino", docs_url="/api/docs", openapi_url="/api/openapi.json")


class GuessRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300, pattern=r"\S")


def view(puzzle: Puzzle, number: int | None = None) -> dict:
    """What the player sees: the word, filler words, punctuation, and numbered blanks."""
    return {
        "id": puzzle.id,
        "number": number,
        "word": puzzle.word,
        "partOfSpeech": puzzle.part_of_speech,
        "slotCount": puzzle.slot_count,
        "tokens": [{"text": None, "slot": t.slot} if t.hidden else {"text": t.text, "slot": None}
                   for t in puzzle.tokens],
    }


def find(puzzle_id: int) -> Puzzle:
    if not 0 <= puzzle_id < len(PUZZLES):
        raise HTTPException(404, "No such puzzle")
    return PUZZLES[puzzle_id]


@app.get("/api/puzzles/daily")
def daily(date: Date | None = None) -> dict:
    """Today's puzzle. Pass the player's local date so "today" follows their time zone."""
    number = game.daily_number(date or Date.today())
    return view(game.daily(PUZZLES, number), number)


@app.get("/api/puzzles/random")
def random_puzzle(exclude: int | None = None) -> dict:
    return view(game.pick_random(PUZZLES, exclude))


@app.get("/api/puzzles/{puzzle_id}")
def get_puzzle(puzzle_id: int) -> dict:
    return view(find(puzzle_id))


@app.post("/api/puzzles/{puzzle_id}/guess")
def guess(puzzle_id: int, request: GuessRequest) -> dict:
    return SCORER.evaluate(find(puzzle_id), request.text)


@app.post("/api/puzzles/{puzzle_id}/reveal")
def reveal(puzzle_id: int) -> dict:
    p = find(puzzle_id)
    return {"word": p.word, "partOfSpeech": p.part_of_speech, "definition": p.definition}


# Local development: serve the frontend too. (On Vercel the CDN serves public/.)
_public = Path(__file__).resolve().parent.parent / "public"
if _public.is_dir():
    app.mount("/", StaticFiles(directory=_public, html=True), name="public")
