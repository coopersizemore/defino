"""Word embeddings (GloVe, trimmed and quantised by scripts/build_vectors.py) for measuring
how close in meaning two words are, Semantle-style."""
import gzip
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np

from .matching import normalize

MAGIC = 0x44454631
RANKED = 1000  # only a target's 1000 nearest words get a rank, like Semantle


class WordVectors:
    def __init__(self, path: Path = Path(__file__).parent / "data" / "vectors.bin.gz"):
        raw = gzip.decompress(path.read_bytes())
        magic, count, dim = struct.unpack_from(">iii", raw, 0)
        if magic != MAGIC:
            raise ValueError(f"Not a vectors file: {path}")
        words, rows, pos = [], bytearray(), 12
        for _ in range(count):
            (n,) = struct.unpack_from(">H", raw, pos)
            pos += 2
            words.append(raw[pos:pos + n].decode("utf-8"))
            pos += n
            rows += raw[pos:pos + dim]
            pos += dim
        matrix = np.frombuffer(bytes(rows), dtype=np.int8).reshape(count, dim).astype(np.float32)
        self.matrix = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
        self.index = {w: i for i, w in enumerate(words)}
        self.words = words
        self._ranks = lru_cache(maxsize=512)(self._nearest)

    def canonical(self, word: str) -> str | None:
        """The vocabulary entry for a word, trying simple base forms ("ships" -> "ship") if needed."""
        w = normalize(word)
        w = (w[:-2] if w.endswith("'s") else w).replace("'", "")
        candidates = [w]
        if w.endswith("ies"):
            candidates.append(w[:-3] + "y")
        if w.endswith("es"):
            candidates.append(w[:-2])
        if w.endswith("s"):
            candidates.append(w[:-1])
        if w.endswith("ed"):
            candidates += [w[:-2], w[:-1]]
        if w.endswith("ing"):
            candidates += [w[:-3], w[:-3] + "e"]
        return next((c for c in candidates if c in self.index), None)

    def knows(self, word: str) -> bool:
        return self.canonical(word) is not None

    def similarity(self, a: str, b: str) -> float | None:
        """Cosine similarity in [-1, 1], or None if either word is unknown."""
        ca, cb = self.canonical(a), self.canonical(b)
        if ca is None or cb is None:
            return None
        return float(self.matrix[self.index[ca]] @ self.matrix[self.index[cb]])

    def rank(self, word: str, target: str) -> int | None:
        """Where `word` falls among the words nearest to `target` (1 = nearest), if in the top 1000."""
        cw, ct = self.canonical(word), self.canonical(target)
        if cw is None or ct is None:
            return None
        return self._ranks(self.index[ct]).get(self.index[cw])

    def _nearest(self, target: int) -> dict[int, int]:
        sims = self.matrix @ self.matrix[target]
        sims[target] = -np.inf
        top = np.argpartition(-sims, RANKED)[:RANKED]
        top = top[np.argsort(-sims[top])]
        return {int(i): r + 1 for r, i in enumerate(top)}
