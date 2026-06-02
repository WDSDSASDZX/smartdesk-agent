"""
reranker.py - Simple reranker (English)

Function:
- rerank(query: str, docs: List[dict]) -> List[dict]

Parameters:
- query: query string
- docs: list of retrieved documents (each must include 'text')

Returns:
- list of documents with added 'score' key sorted by score desc

Notes:
- This implementation uses a simple token count heuristic. Replace with a cross-encoder for production.
"""
import re
from typing import List


def score_simple(query: str, text: str) -> float:
    """Score based on token occurrences - fast but very approximate."""
    q_tokens = re.findall(r"\w+", query.lower())
    if not q_tokens:
        return 0.0
    cnt = sum(text.lower().count(t) for t in q_tokens)
    return float(cnt)


def rerank(query: str, docs: List[dict]) -> List[dict]:
    """Attach heuristic scores and return docs sorted from best to worst."""
    scored = []
    for d in docs:
        s = score_simple(query, d.get('text', ''))
        d_copy = dict(d)
        d_copy['score'] = s
        scored.append(d_copy)
    scored.sort(key=lambda x: x['score'], reverse=True)
    return scored
