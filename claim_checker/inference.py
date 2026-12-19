"""CPU inference. Model dependencies are loaded only when scoring begins."""
from dataclasses import dataclass
from functools import lru_cache

MODEL = "cross-encoder/nli-deberta-v3-small"


@dataclass(frozen=True)
class Scores:
    entailment: float
    contradiction: float
    neutral: float


@lru_cache(maxsize=1)
def load_model():
    from transformers import AutoTokenizer
    # Direct import preserves the original error if a dependency fails to load.
    from transformers.models.deberta_v2.modeling_deberta_v2 import (
        DebertaV2ForSequenceClassification,
    )

    tokenizer = AutoTokenizer.from_pretrained(MODEL, use_fast=False)
    model = DebertaV2ForSequenceClassification.from_pretrained(MODEL).eval()
    labels = {name.lower(): i for i, name in model.config.id2label.items()}
    if set(labels) != {"entailment", "contradiction", "neutral"}:
        raise ValueError("Unexpected NLI model labels")
    return tokenizer, model, labels


def score_pairs(evidence: list[str], claim: str) -> list[Scores]:
    import torch

    tokenizer, model, labels = load_model()
    results = []
    with torch.inference_mode():
        for offset in range(0, len(evidence), 16):
            batch = evidence[offset:offset + 16]
            inputs = tokenizer(batch, [claim] * len(batch), padding=True,
                               truncation=False, return_tensors="pt")
            if inputs["input_ids"].shape[1] > model.config.max_position_embeddings:
                raise ValueError("Evidence and claim exceed the model limit. Use shorter sentences.")
            probabilities = model(**inputs).logits.softmax(dim=-1)
            for row in probabilities.tolist():
                results.append(Scores(**{name: row[i] for name, i in labels.items()}))
    return results
