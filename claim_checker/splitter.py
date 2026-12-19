"""Conservative segmentation for short policy text."""
import re

_MARKER = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
_CLAUSE = re.compile(
    r",?\s+(?:and|but)\s+(?=(?:you|we|they|customers|users|refunds|returns|shipping)"
    r"\s+(?:can|may|must|will|is|are|do|does|have|has)\b)", re.I
)


def split_text(text: str, *, claims: bool = False) -> list[str]:
    result = []
    for line in text.splitlines():
        line = _MARKER.sub("", line).strip()
        for sentence in re.split(r"(?<=[.!?])\s+|;\s*", line):
            pieces = _CLAUSE.split(sentence) if claims else [sentence]
            result.extend(p.strip() for p in pieces if re.search(r"\w", p))
    return result
