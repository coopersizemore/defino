"""Sentence embeddings (a quantised ONNX model in data/model), so whole definitions can be
compared by meaning. Used both at play time (for guesses) and by scripts/build_index.py.

data/model/embedder.json says how the model pools token vectors ("mean" or "cls") and what
prefix, if any, goes in front of queries (guesses) as opposed to dictionary entries."""
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

MODEL_DIR = Path(__file__).parent / "data" / "model"
MAX_TOKENS = 64


class Embedder:
    def __init__(self, model_dir: Path = MODEL_DIR):
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(MAX_TOKENS)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(str(model_dir / "model.onnx"), options,
                                            providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}
        config_file = model_dir / "embedder.json"
        config = json.loads(config_file.read_text()) if config_file.exists() else {}
        self.pooling = config.get("pooling", "mean")
        self.query_prefix = config.get("query_prefix", "")

    def embed_query(self, text: str) -> np.ndarray:
        """Embeds a guessed definition, to compare against dictionary entries."""
        return self.embed([self.query_prefix + text])[0]

    def embed(self, texts: list[str]) -> np.ndarray:
        """Unit-length vectors, one per text, pooled the way the model was trained."""
        encodings = self.tokenizer.encode_batch(texts)
        ids = np.array([e.ids for e in encodings], dtype=np.int64)
        mask = np.array([e.attention_mask for e in encodings], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = self.session.run(None, feed)[0]
        if self.pooling == "cls":
            pooled = hidden[:, 0]
        else:
            summed = (hidden * mask[..., None]).sum(axis=1)
            pooled = summed / np.maximum(mask.sum(axis=1, keepdims=True), 1)
        return pooled / np.linalg.norm(pooled, axis=1, keepdims=True)
