"""Builds src/main/resources/vectors.bin.gz, the word vectors used to score guesses.

Input: GloVe vectors in word2vec text format (optionally gzipped), e.g.
glove-wiki-gigaword-100.gz from https://github.com/RaRe-Technologies/gensim-data/releases
(GloVe: https://nlp.stanford.edu/projects/glove/, public domain / PDDL).

Keeps the most frequent words (GloVe files are frequency-ordered) plus every word
used in puzzles.txt, normalises each vector to unit length and quantises it to int8.

    python scripts/build_vectors.py path/to/glove-wiki-gigaword-100.gz [vocab_size]

Output format (gzipped, big-endian): int magic 0x44454631, int count, int dim, then per
word: Java writeUTF string, dim signed bytes.
"""
import gzip
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUZZLES = ROOT / "src/main/resources/puzzles.txt"
OUTPUT = ROOT / "src/main/resources/vectors.bin.gz"
WORD = re.compile(r"^[a-z]+$")
TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def puzzle_words():
    words = set()
    for line in PUZZLES.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            word, _, definition = (p.strip() for p in line.split("|", 2))
            for w in TOKEN.findall(definition) + [word]:
                words.add(re.sub(r"'s$", "", w.lower()).replace("'", ""))
    return words


def main():
    source = Path(sys.argv[1])
    vocab_size = int(sys.argv[2]) if len(sys.argv) > 2 else 40000
    wanted = puzzle_words()
    opener = gzip.open if source.suffix == ".gz" else open

    kept, dim = {}, None
    with opener(source, "rt", encoding="utf-8") as f:
        for i, line in enumerate(f):
            parts = line.rstrip().split(" ")
            if i == 0 and len(parts) == 2:
                continue  # word2vec header
            word = parts[0]
            if not WORD.match(word) or word in kept:
                continue
            if len(kept) < vocab_size or word in wanted:
                values = [float(x) for x in parts[1:]]
                dim = dim or len(values)
                norm = math.sqrt(sum(v * v for v in values)) or 1.0
                kept[word] = bytes((round(v / norm * 127) & 0xFF) for v in values)
            if len(kept) >= vocab_size and wanted <= kept.keys():
                break

    missing = sorted(wanted - kept.keys())
    if missing:
        print("not in GloVe (only exact matches will count):", ", ".join(missing))

    with gzip.open(OUTPUT, "wb", compresslevel=9) as out:
        out.write(struct.pack(">iii", 0x44454631, len(kept), dim))
        for word, vec in kept.items():
            encoded = word.encode("utf-8")
            out.write(struct.pack(">H", len(encoded)) + encoded + vec)
    print(f"wrote {len(kept)} words x {dim} dims to {OUTPUT} ({OUTPUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
