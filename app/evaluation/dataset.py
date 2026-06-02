"""
dataset.py - Evaluation dataset loader (English)

Function:
- load_dataset(path: str) -> List[dict]

Expect JSON list of objects: {"question":"..","answer":"..","doc":".."}
"""
from typing import List, Dict

from app.utils.json_utils import load_json_file


def load_dataset(path: str) -> List[Dict]:
    """Load a JSON evaluation dataset from disk."""
    return load_json_file(path, default=[])
