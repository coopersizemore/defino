# Defino

You know the word. Now define it.

Each puzzle gives you a word and its part of speech. Write a definition for it in your own words.
Defino scores how close your definition is to the word's meaning, from 0 to 100; reach 100 and
you win. Below that, it also names the other word your definition sounds more like, with the
dictionary sense that matched, so you can see what to fix:

> **procrastinate** *verb*
> “to waste time” → 78, sounds more like **dawdle** (*waste time*).
> “to delay tasks you should be doing” → **procrastinate** ✓

You can't use the word itself, and a one-word synonym can get close but can't win.

Stuck? Hints reveal the word's synonyms and short glosses one at a time (the fourth column of
`defino/data/easy.txt` and `hard.txt`; any that contain the word itself are skipped). Practice
mode serves random puzzles, and stays on when you switch between Easy and Hard.

## How it works

- Every candidate word's top three WordNet senses (plus, for puzzle words, the puzzle definition)
  are embedded ahead of time as `word: definition` with the model in `defino/data/model`
  (`defino/data/index.npz`).
- A guess is embedded with the same model at play time (quantised ONNX, run with onnxruntime).
- Its closeness is the cosine similarity to the target's best-matching sense, rescaled so 0.50 is
  0 and 0.70 is 100 (`WIN` and `FLOOR` in `defino/game.py`). It's an absolute score, not a rank, so
  a definition that fits near-synonyms (mundane / commonplace / everyday) equally well still wins.
- The "sounds more like" hint is the best other word, scoring each as
  `0.8 × its best-matching sense + 0.2 × the word itself`.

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

- `defino/data/puzzles.txt`: the puzzles, one `word | part of speech | definition` per line. The
  definition is shown once the puzzle is solved or revealed.
- `defino/data/index.npz`: the reverse-dictionary index (about 22 MB). Rebuild it after adding a
  puzzle whose word isn't already in it (a test checks this):
  `pip install nltk`, then `python scripts/build_index.py glove-wiki-gigaword-100.gz NLTK_DATA_DIR`.
  [GloVe](https://github.com/RaRe-Technologies/gensim-data/releases) is used only for word-frequency
  order; NLTK_DATA_DIR must contain WordNet (`nltk.download("wordnet")`).
- `defino/data/model/`: the sentence-embedding model (Apache-2.0).
- `defino/embed.py`: sentence embeddings. `defino/reverse.py`: the reverse dictionary.
- `defino/game.py`: scoring a guess and choosing the daily puzzle.
- `defino/app.py`: FastAPI routes under `/api/puzzles`: `daily`, `random`, `{id}`, `{id}/guess`,
  `{id}/reveal`. The official definition is only sent once the puzzle is solved or revealed.
- `public/`: the frontend (plain HTML/CSS/JS, no build step). Progress is saved in `localStorage`.

WordNet 3.0 is © Princeton University and used under the
[WordNet license](https://wordnet.princeton.edu/license-and-commercial-use).
