import re

from .inference import Scores, score_pairs
from .splitter import split_text

THRESHOLD = 0.8


STOP_WORDS = set("""
    a an the and or of for to on at by from in with within until after before
    am are is was were be been being do does did can could may must will would
    should have has had you your we our they their it its no not never
""".split())


def content_words(text: str) -> set[str]:
    return set(re.findall(r"[^\W\d_]+", text.casefold())) - STOP_WORDS


def decide(claim: str, evidence: list[str], scores: list[Scores]) -> dict:
    if len(scores) != len(evidence):
        raise ValueError("Expected one prediction per evidence sentence")
    support = max(range(len(scores)), key=lambda i: scores[i].entailment)
    # An unrelated premise can score near 1.0 for contradiction. Require
    # overlap before ranking negatives, while allowing paraphrased support.
    words = content_words(claim)
    candidates = [
        i for i, sentence in enumerate(evidence)
        if words and 2 * len(words & content_words(sentence)) >= len(words)
    ]
    conflict = max(candidates, key=lambda i: scores[i].contradiction, default=None)
    yes = scores[support].entailment
    no = scores[conflict].contradiction if conflict is not None else 0.0
    if min(yes, no) >= THRESHOLD:
        return dict(verdict="UNSUPPORTED", evidence=None, model_score=None,
                    warning="Conflicting evidence",
                    conflicting_evidence=[evidence[support], evidence[conflict]])
    if yes >= THRESHOLD:
        return dict(verdict="SUPPORTED", evidence=evidence[support], model_score=round(yes, 4))
    if no >= THRESHOLD:
        return dict(verdict="CONTRADICTED", evidence=evidence[conflict], model_score=round(no, 4))
    return dict(verdict="UNSUPPORTED", evidence=None, model_score=None)


def check_answer(reference: str, answer: str, *, scorer=score_pairs) -> dict:
    """Evaluate each claim independently against all policy sentences."""
    evidence = split_text(reference)
    claims = split_text(answer, claims=True)
    if not evidence or not claims:
        raise ValueError("Reference and answer must both contain text.")
    rows = []
    for i, claim in enumerate(claims, 1):
        decision = decide(claim, evidence, scorer(evidence, claim))
        rows.append({"id": i, "claim": claim, **decision})
    verdicts = [row["verdict"] for row in rows]
    summary = {v.lower(): verdicts.count(v) for v in
               ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED")}
    summary["total_claims"] = len(rows)
    summary["support_rate"] = round(summary["supported"] / len(rows), 4)
    return {"summary": summary, "claims": rows}
