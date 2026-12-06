# Defino

You know the word. Now define it.

Each puzzle gives you a word and its part of speech, plus the small connecting words of its
dictionary definition (*the, of, to, by…*). Every other word is a blank:

> **rob** *verb*
> 1. to \_\_\_ \_\_\_ \_\_\_ from \_\_\_ by \_\_\_

Type a definition in your own words. Every word you use is scored against every blank by how close
it is in meaning (0–100, Semantle-style, using GloVe word vectors). Each blank shows the closest word
you've tried so far, plus its rank among the answer's 1000 nearest words. A blank is solved when its
closest word *is* the answer. Word order doesn't matter, and close forms count (*forcing* = *force*).
Solve every blank to win.

## Running locally

Requires Python 3.12+.

```sh
python -m venv .venv
.venv/Scripts/pip install -r requirements-dev.txt     # .venv/bin/pip on macOS/Linux
.venv/Scripts/python -m uvicorn defino.app:app --reload --port 8080   # http://localhost:8080
.venv/Scripts/python -m pytest
```

## Deploying

The app deploys to Vercel as-is. `public/` is served as static files, and `api/index.py` is a
Python serverless function that handles `/api/*` (see `vercel.json`).

## Layout

- `defino/data/puzzles.txt`: the puzzles, one `word | part of speech | definition` per line.
- `defino/data/vectors.bin.gz`: GloVe 100d vectors for the 40,000 most common words, quantised to
  int8 (about 3 MB). Rebuild with `python scripts/build_vectors.py glove-wiki-gigaword-100.gz`
  ([source](https://github.com/RaRe-Technologies/gensim-data/releases), public domain). Run it again
  after adding puzzles that use rare words; a test fails if any blank has no vector.
- `defino/matching.py`: filler words and loose matching (case, simple plurals and tenses).
- `defino/vectors.py`: similarity and nearest-word ranks (numpy).
- `defino/game.py`: scoring a guess and choosing the daily puzzle.
- `defino/app.py`: FastAPI routes under `/api/puzzles`: `daily`, `random`, `{id}`, `{id}/guess`,
  `{id}/reveal`. The definition is never sent to the browser until it's solved or revealed.
- `public/`: the frontend (plain HTML/CSS/JS, no build step). Progress is saved in `localStorage`.
