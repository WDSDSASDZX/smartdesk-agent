"""Command-line entry point for evaluation runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.evaluation.evaluator import run_eval


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate SmartDesk Agent on a JSON dataset.")
    parser.add_argument("dataset_path", help="Path to a JSON list with question/answer items")
    args = parser.parse_args()
    result = run_eval(args.dataset_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
