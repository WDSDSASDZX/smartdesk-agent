"""Command-line entry point for data ingestion."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.ingestion.pipeline import IngestionPipeline


def iter_files(path: Path):
    """Yield supported files from a file or directory path."""
    supported = {".txt", ".md", ".pdf", ".csv", ".json"}
    if path.is_file() and path.suffix.lower() in supported:
        yield path
    elif path.is_dir():
        for item in path.rglob("*"):
            if item.is_file() and item.suffix.lower() in supported:
                yield item


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest files into SmartDesk knowledge base.")
    parser.add_argument("path", help="File or directory to ingest")
    parser.add_argument("--force", action="store_true", help="Re-ingest files that were already registered")
    args = parser.parse_args()

    pipeline = IngestionPipeline()
    total = 0
    for file_path in iter_files(Path(args.path)):
        result = pipeline.ingest_file(str(file_path), force=args.force)
        total += result.stored_count
        status = "skipped" if result.skipped else "ingested"
        print(f"{status}: {file_path} chunks={result.chunk_count} stored={result.stored_count}")
    print(f"done: stored_chunks={total}")


if __name__ == "__main__":
    main()
