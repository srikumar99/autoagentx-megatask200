"""
scripts/load_tasks.py

Python API for loading MegaTask-200 tasks.

Usage:
    from scripts.load_tasks import load_all_tasks, load_domain, load_by_difficulty

    tasks = load_all_tasks()
    web_tasks = load_domain("web_automation")
    hard_tasks = load_by_difficulty("hard")
"""

from __future__ import annotations

import json
from pathlib import Path

TASKS_FILE = Path(__file__).parent.parent / "data" / "megatask200_v1.json"

VALID_DOMAINS = [
    "web_automation",
    "scientific_reasoning",
    "software_engineering",
    "data_analysis",
    "multi_api",
]

VALID_DIFFICULTIES = ["easy", "medium", "hard"]


def load_all_tasks() -> list[dict]:
    """Load all 200 tasks from the corpus."""
    with open(TASKS_FILE) as f:
        return json.load(f)


def load_domain(domain: str) -> list[dict]:
    """Load tasks for a specific domain."""
    if domain not in VALID_DOMAINS:
        raise ValueError(f"Unknown domain {domain!r}. Choose from {VALID_DOMAINS}")
    return [t for t in load_all_tasks() if t["domain"] == domain]


def load_by_difficulty(difficulty: str) -> list[dict]:
    """Load tasks filtered by difficulty level."""
    if difficulty not in VALID_DIFFICULTIES:
        raise ValueError(f"Unknown difficulty {difficulty!r}. Choose from {VALID_DIFFICULTIES}")
    return [t for t in load_all_tasks() if t["difficulty"] == difficulty]


def load_tasks(
    domains: list[str] | None = None,
    difficulty: list[str] | None = None,
    max_tasks: int | None = None,
) -> list[dict]:
    """
    Flexible loader with optional domain and difficulty filters.

    Parameters
    ----------
    domains    : list of domain strings to include; None = all domains
    difficulty : list of difficulty strings to include; None = all levels
    max_tasks  : cap on number of returned tasks

    Returns
    -------
    list of task dicts
    """
    tasks = load_all_tasks()
    if domains:
        tasks = [t for t in tasks if t["domain"] in domains]
    if difficulty:
        tasks = [t for t in tasks if t["difficulty"] in difficulty]
    if max_tasks is not None:
        tasks = tasks[:max_tasks]
    return tasks


def task_summary() -> None:
    """Print a summary table of the benchmark corpus."""
    tasks = load_all_tasks()
    print(f"\nMegaTask-200 Corpus Summary")
    print(f"{'─'*50}")
    print(f"{'Domain':<28} {'Easy':>6} {'Medium':>7} {'Hard':>6} {'Total':>7}")
    print(f"{'─'*50}")
    for domain in VALID_DOMAINS:
        d_tasks = [t for t in tasks if t["domain"] == domain]
        easy   = sum(1 for t in d_tasks if t["difficulty"] == "easy")
        medium = sum(1 for t in d_tasks if t["difficulty"] == "medium")
        hard   = sum(1 for t in d_tasks if t["difficulty"] == "hard")
        print(f"{domain:<28} {easy:>6} {medium:>7} {hard:>6} {len(d_tasks):>7}")
    print(f"{'─'*50}")
    easy_t = sum(1 for t in tasks if t["difficulty"] == "easy")
    med_t  = sum(1 for t in tasks if t["difficulty"] == "medium")
    hard_t = sum(1 for t in tasks if t["difficulty"] == "hard")
    print(f"{'TOTAL':<28} {easy_t:>6} {med_t:>7} {hard_t:>6} {len(tasks):>7}")
    print()


if __name__ == "__main__":
    task_summary()
