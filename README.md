# Defino

You know the word. Now define it.

Each puzzle gives you a word and its part of speech. Write a definition for it in your own words.
Defino works like a reverse dictionary: it finds the word your definition describes best, out of
the ~30,000 common English words in its index with the same part of speech. If that's the word you
were given, you win. If not, it tells you which word your definition fits instead, shows the sense
that matched, and says where your target ranked:

> **procrastinate** *verb*
> “to waste time” → Not quite: that definition is closest to the word **wanton**
> (*waste time; spend one's time idly or inefficiently*). procrastinate ranked #5 of 4,655 verbs.
> “to delay tasks out of laziness” → **procrastinate** ✓

You can't use the word itself, and words in your definition can't be the answer.

## How it works

- Every candidate word's top three WordNet senses are embedded ahead of time as `word: definition`
  with [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
  (`defino/data/index.npz`).
- A guess is embedded with the same model at play time (quantised ONNX, run with onnxruntime). Each
  word scores `0.8 × its best-matching sense + 0.2 × the word itself`, and the highest-scoring word
  of the right part of speech is "closest".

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
