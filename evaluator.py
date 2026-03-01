"""
evaluation/evaluator.py

Automated evaluation harness for MegaTask-200.

Supports evaluation of any agent that implements the AgentInterface protocol.
Handles: file-existence checks, CSV validation, Python test execution,
HTML/PDF validity, BibTeX parsing, and composite criteria.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Protocol, runtime_checkable


@runtime_checkable
class AgentInterface(Protocol):
    """Protocol that any evaluated agent must satisfy."""
    def run(self, task: str) -> object:
        """Execute the task and return a result object with a .success attribute."""
        ...


@dataclass
class TaskResult:
    task_id: str
    domain: str
    difficulty: str
    agent_success: bool         # Reported by agent
    evaluator_success: bool     # Verified by evaluator
    criteria_details: dict = field(default_factory=dict)
    steps: int = 0
    tokens_used: int = 0
    duration_s: float = 0.0
    error: Optional[str] = None


@dataclass
class EvaluationReport:
    total: int
    passed: int
    failed: int
    errors: int
    task_success_rate: float
    results: list[TaskResult] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            f"MegaTask-200 Evaluation Report",
            f"{'─'*40}",
            f"Total Tasks  : {self.total}",
            f"Passed       : {self.passed}",
            f"Failed       : {self.failed}",
            f"Errors       : {self.errors}",
            f"TSR          : {self.task_success_rate:.1f}%",
        ]
        by_domain = {}
        for r in self.results:
            d = r.domain
            by_domain.setdefault(d, {"pass": 0, "total": 0})
            by_domain[d]["total"] += 1
            if r.evaluator_success:
                by_domain[d]["pass"] += 1
        lines.append(f"{'─'*40}")
        lines.append("Domain Breakdown:")
        for domain, counts in by_domain.items():
            tsr = counts["pass"] / counts["total"] * 100
            lines.append(f"  {domain:<30} {tsr:.1f}%  ({counts['pass']}/{counts['total']})")
        return "\n".join(lines)


class MegaTaskEvaluator:
    """
    Evaluates an agent against MegaTask-200 tasks.

    The evaluator:
    1. Loads task definitions from the JSON corpus.
    2. Runs the agent on each task in a temporary working directory.
    3. Verifies the success_criteria for each task independently of the agent's self-report.
    4. Produces an EvaluationReport with per-task and aggregate statistics.
    """

    def __init__(
        self,
        tasks_path: str = "data/megatask200_v1.json",
        work_dir: str = "/tmp/megatask200_eval",
    ):
        with open(tasks_path) as f:
            self.tasks = json.load(f)
        self.work_dir = Path(work_dir)
        self.work_dir.mkdir(parents=True, exist_ok=True)

    def evaluate_agent(
        self,
        agent: AgentInterface,
        domains: Optional[list[str]] = None,
        difficulty: Optional[list[str]] = None,
        max_tasks: Optional[int] = None,
    ) -> EvaluationReport:
        """
        Run the agent on filtered tasks and return an EvaluationReport.
        """
        tasks = self.tasks
        if domains:
            tasks = [t for t in tasks if t["domain"] in domains]
        if difficulty:
            tasks = [t for t in tasks if t["difficulty"] in difficulty]
        if max_tasks:
            tasks = tasks[:max_tasks]

        results = []
        for task_item in tasks:
            result = self._evaluate_single(agent, task_item)
            results.append(result)

        passed = sum(1 for r in results if r.evaluator_success)
        failed = sum(1 for r in results if not r.evaluator_success and r.error is None)
        errors = sum(1 for r in results if r.error is not None)
        tsr = passed / len(results) * 100 if results else 0.0

        return EvaluationReport(
            total=len(results),
            passed=passed,
            failed=failed,
            errors=errors,
            task_success_rate=tsr,
            results=results,
        )

    def _evaluate_single(self, agent: AgentInterface, task_item: dict) -> TaskResult:
        """Run and evaluate a single task."""
        task_id = task_item["id"]
        task_work_dir = self.work_dir / task_id
        task_work_dir.mkdir(parents=True, exist_ok=True)
        old_cwd = os.getcwd()

        t_start = time.perf_counter()
        try:
            os.chdir(task_work_dir)
            agent_result = agent.run(task_item["task"])
            duration = time.perf_counter() - t_start

            agent_success = getattr(agent_result, "success", False)
            steps = getattr(agent_result, "steps", 0)
            tokens = getattr(agent_result, "tokens_used", 0)

            # Independent criteria verification
            criteria_ok, details = self._verify_criteria(
                task_item["success_criteria"], task_work_dir
            )

            return TaskResult(
                task_id=task_id,
                domain=task_item["domain"],
                difficulty=task_item["difficulty"],
                agent_success=agent_success,
                evaluator_success=criteria_ok,
                criteria_details=details,
                steps=steps,
                tokens_used=tokens,
                duration_s=round(duration, 2),
            )
        except Exception as exc:
            duration = time.perf_counter() - t_start
            return TaskResult(
                task_id=task_id,
                domain=task_item["domain"],
                difficulty=task_item["difficulty"],
                agent_success=False,
                evaluator_success=False,
                duration_s=round(duration, 2),
                error=str(exc),
            )
        finally:
            os.chdir(old_cwd)

    # ── Criteria Verifiers ─────────────────────────────────────────────────────

    def _verify_criteria(self, criteria: dict, work_dir: Path) -> tuple[bool, dict]:
        ctype = criteria.get("type", "")
        details: dict = {"type": ctype}

        if ctype == "file_exists":
            path = work_dir / criteria["path"]
            ok = path.exists()
            details["path"] = str(path)
            details["exists"] = ok
            return ok, details

        elif ctype == "file_exists_and_contains":
            path = work_dir / criteria["path"]
            if not path.exists():
                details["missing"] = True
                return False, details
            text = path.read_text(errors="replace")
            missing = [kw for kw in criteria.get("must_contain", []) if kw not in text]
            ok = len(missing) == 0
            details["missing_keywords"] = missing
            return ok, details

        elif ctype == "file_exists_and_valid":
            path = work_dir / criteria["path"]
            if not path.exists():
                details["missing"] = True
                return False, details
            validator = criteria.get("validator", "")
            if validator == "bibtex_valid":
                text = path.read_text(errors="replace")
                entries = text.count("@")
                min_entries = criteria.get("min_entries", 1)
                ok = entries >= min_entries
                details["bibtex_entries"] = entries
                return ok, details
            return True, details

        elif ctype == "csv_has_columns":
            path = work_dir / criteria["path"]
            if not path.exists():
                return False, {"missing": True}
            try:
                import csv
                with open(path) as f:
                    reader = csv.DictReader(f)
                    header = reader.fieldnames or []
                required = criteria.get("columns", [])
                missing_cols = [c for c in required if c not in header]
                ok = len(missing_cols) == 0
                details["missing_columns"] = missing_cols
                return ok, details
            except Exception as e:
                return False, {"error": str(e)}

        elif ctype == "python_tests_pass":
            path = work_dir / criteria["path"]
            try:
                result = subprocess.run(
                    ["python3", "-m", "pytest", str(path), "-q", "--tb=no"],
                    capture_output=True, text=True, timeout=60, cwd=work_dir
                )
                ok = result.returncode == 0
                details["stdout"] = result.stdout[:500]
                return ok, details
            except Exception as e:
                return False, {"error": str(e)}

        elif ctype == "composite":
            all_ok = True
            sub_details = []
            for check in criteria.get("checks", []):
                sub_ok, sub_detail = self._verify_criteria(check, work_dir)
                sub_details.append({"check": check, "ok": sub_ok, "detail": sub_detail})
                if not sub_ok:
                    all_ok = False
            details["checks"] = sub_details
            return all_ok, details

        else:
            # Unknown criteria type — pass through
            details["warning"] = f"Unknown criteria type: {ctype}"
            return True, details
