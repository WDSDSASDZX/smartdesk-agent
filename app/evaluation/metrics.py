"""
metrics.py - Evaluation metrics (English)

Function:
- accuracy(preds: List[str], golds: List[str]) -> float

Notes:
- Accuracy here is strict equality per example. Add fuzzy metrics as needed.
"""
from typing import List


def accuracy(preds: List[str], golds: List[str]) -> float:
    """Compute strict exact-match accuracy over paired predictions and labels."""
    if not preds:
        return 0.0
    correct = sum(1 for p,g in zip(preds,golds) if p.strip() == g.strip())
    return correct / len(preds)
