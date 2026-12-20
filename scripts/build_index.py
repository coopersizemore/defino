"""Builds defino/data/index.npz: the reverse-dictionary index used to find which word a guessed
definition is closest to.

For every common English word in WordNet (plus every puzzle word), embeds up to three of its
senses as "word: definition" with the model in defino/data/model, and also embeds the word itself.

Puzzle words also get their puzzle definition as an extra sense, since WordNet's top senses
sometimes miss the everyday meaning.

    python scripts/build_index.py GLOVE NLTK_DATA [vocab_size] [model_dir] [output]

GLOVE      glove-wiki-gigaword-100.gz (only used for word frequency order):
           https://github.com/RaRe-Technologies/gensim-data/releases
NLTK_DATA  a directory containing corpora/wordnet (WordNet 3.0, e.g. from nltk.download("wordnet"))
"""
import gzip
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from defino.embed import Embedder  # noqa: E402
from defino.puzzles import all_puzzles  # noqa: E402

from defino.embed import MODEL_DIR  # noqa: E402

OUTPUT = ROOT / "defino/data/index.npz"
SENSES_PER_WORD = 3
WORDNET_POS = {"noun": ["n"], "verb": ["v"], "adjective": ["a", "s"], "adverb": ["r"]}


def frequent_words(glove: Path, n: int) -> set[str]:
    words = set()
    with gzip.open(glove, "rt", encoding="utf-8") as f:
        for i, line in enumerate(f):
            word = line.split(" ", 1)[0]
            if i == 0 and re.fullmatch(r"\d+", word):
                continue
            if re.fullmatch(r"[a-z]+", word):
                words.add(word)
                if len(words) >= n:
                    break
    return words


def main():
    glove, nltk_data = Path(sys.argv[1]), sys.argv[2]
    vocab_size = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
    model_dir = Path(sys.argv[4]) if len(sys.argv) > 4 else MODEL_DIR
    output = Path(sys.argv[5]) if len(sys.argv) > 5 else OUTPUT

    import nltk
    nltk.data.path.insert(0, nltk_data)
    from nltk.corpus import wordnet as wn

    common = frequent_words(glove, vocab_size)
    puzzles = all_puzzles()
    targets = {(p.word.lower(), p.part_of_speech) for p in puzzles}
    puzzle_defs = {}
    for p in puzzles:
        puzzle_defs.setdefault((p.word.lower(), p.part_of_speech), []).append(p.definition)

    words, word_pos, sense_word, glosses = [], [], [], []
    for pos, tags in WORDNET_POS.items():
        lemmas = {name for tag in tags for s in wn.all_synsets(tag) for name in s.lemma_names()
                  if re.fullmatch(r"[a-z]+", name) and name in common}
        lemmas |= {w for w, p in targets if p == pos}
        for w in sorted(lemmas):
            synsets = [s for s in wn.synsets(w) if s.pos() in tags][:SENSES_PER_WORD]
            if not synsets:
                raise SystemExit(f"'{w}' has no {pos} sense in WordNet")
            for gloss in [s.definition() for s in synsets] + puzzle_defs.get((w, pos), []):
                sense_word.append(len(words))
                glosses.append(gloss)
            words.append(w)
            word_pos.append(pos)
        print(f"{pos}: {len(lemmas)} words")

    embedder = Embedder(model_dir)
    start = time.time()

    def embed_all(texts):
        out = []
        for i in range(0, len(texts), 256):
            out.append(embedder.embed(texts[i:i + 256]))
            print(f"\r  {min(i + 256, len(texts))}/{len(texts)} ({time.time() - start:.0f}s)", end="")
        print()
        return np.vstack(out)

    print(f"embedding {len(glosses)} senses")
    sense_emb = embed_all([f"{words[w]}: {g}" for w, g in zip(sense_word, glosses)])
    print(f"embedding {len(words)} words")
    word_emb = embed_all([("to " if p == "verb" else "") + w for w, p in zip(words, word_pos)])

    quantize = lambda m: np.round(m * 127).astype(np.int8)  # noqa: E731
    np.savez_compressed(
        output,
        words=np.array(words), word_pos=np.array(word_pos),
        sense_word=np.array(sense_word, dtype=np.int32), glosses=np.array(glosses),
        sense_emb=quantize(sense_emb), word_emb=quantize(word_emb),
    )
    print(f"wrote {output} ({output.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
