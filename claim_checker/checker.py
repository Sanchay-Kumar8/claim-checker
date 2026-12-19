from .inference import Scores, score_pairs
from .splitter import split_text

THRESHOLD = 0.8


def decide(evidence: list[str], scores: list[Scores]) -> dict:
    if len(scores) != len(evidence):
        raise ValueError("Expected one prediction per evidence sentence")
    support = max(range(len(scores)), key=lambda i: scores[i].entailment)
    conflict = max(range(len(scores)), key=lambda i: scores[i].contradiction)
    yes = scores[support].entailment
    no = scores[conflict].contradiction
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
        decision = decide(evidence, scorer(evidence, claim))
        rows.append({"id": i, "claim": claim, **decision})
    verdicts = [row["verdict"] for row in rows]
    summary = {v.lower(): verdicts.count(v) for v in
               ("SUPPORTED", "UNSUPPORTED", "CONTRADICTED")}
    summary["total_claims"] = len(rows)
    summary["support_rate"] = round(summary["supported"] / len(rows), 4)
    return {"summary": summary, "claims": rows}
