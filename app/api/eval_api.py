"""Evaluation API endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.evaluation.evaluator import run_eval

router = APIRouter()


@router.get("/run_eval")
def run_eval_endpoint(dataset_path: str):
    """Execute the evaluation runner for the dataset path provided by caller."""
    return run_eval(dataset_path)
