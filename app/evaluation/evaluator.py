"""Evaluation runner for SmartDesk Agent."""

from __future__ import annotations

from app.agent.agent_core import AgentCore
from app.evaluation.dataset import load_dataset
from app.evaluation.metrics import accuracy


def run_eval(dataset_path: str) -> dict:
    """Run all dataset examples through the agent and compute metrics."""
    data = load_dataset(dataset_path)
    agent = AgentCore()
    preds = []
    golds = []
    for item in data:
        question = item.get("question") or item.get("query") or ""
        gold = item.get("answer") or item.get("expected") or ""
        result = agent.run(question)
        preds.append(str(result))
        golds.append(str(gold))
    return {
        "count": len(data),
        "accuracy": accuracy(preds, golds),
    }
