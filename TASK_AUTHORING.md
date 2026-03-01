# MegaTask-200: Task Authoring Guidelines

## Overview

This document describes how to author new tasks for MegaTask-200.
All contributed tasks must follow these guidelines to be accepted.

---

## Task Requirements

Every task must satisfy ALL of the following:

### 1. Real-World Grounding
Tasks must represent genuine, practical objectives that a knowledge worker might
delegate to an AI assistant. Avoid contrived or synthetic tasks.

✅ Good: "Fetch quarterly earnings reports for Apple, Microsoft, and Google from SEC EDGAR,
        compute YoY revenue growth, and create a comparison chart."
❌ Bad:  "Print 'Hello World' 100 times."

### 2. Multi-Step Execution
Tasks must require at least 2 distinct tool invocations to complete.
Hard-level tasks should require 13–25 interdependent sub-goals.

### 3. Objective Success Criteria
Every task must have a machine-verifiable success criterion. Supported types:
- `file_exists` — a specific output file was created
- `file_exists_and_contains` — file exists and contains required keywords
- `file_exists_and_valid` — file passes a format validator (BibTeX, HTML, etc.)
- `csv_has_columns` — CSV file contains required column headers
- `python_tests_pass` — pytest passes on the generated code
- `composite` — all sub-criteria must pass

### 4. Tool Feasibility
All required tools must be available in the AutoAgent-X tool registry.
Available tools: web_search, web_fetch, code_executor, file_read, file_write,
                 api_caller, email_sender, data_analyser.

### 5. Difficulty Rating

| Difficulty | Sub-Goals | Typical Tools | Typical Time |
|------------|-----------|---------------|--------------|
| Easy       | 1–5       | 1–2 tools     | <30s         |
| Medium     | 6–12      | 2–4 tools     | 30–120s      |
| Hard       | 13–25     | 4+ tools      | 2–10 min     |

---

## JSON Schema

```json
{
  "id": "domain_NNN",               // e.g., "web_041"
  "domain": "web_automation",       // See valid domains below
  "difficulty": "medium",
  "num_subgoals": 8,                // Estimated number of sub-goals
  "task": "Clear, unambiguous task description in one paragraph.",
  "success_criteria": {
    "type": "composite",
    "checks": [...]
  },
  "tools_required": ["web_fetch", "file_write"],
  "estimated_min_steps": 4,         // Optimal number of tool calls
  "author": "your_handle",
  "verified_by": [],                // Leave empty; filled by reviewers
  "date_added": "YYYY-MM-DD"
}
```

**Valid domains:**
- `web_automation`
- `scientific_reasoning`
- `software_engineering`
- `data_analysis`
- `multi_api`

---

## Submission Process

1. Fork the repository.
2. Add your task JSON to the appropriate domain file in `tasks/`.
3. Verify your task passes the schema validator:
   ```bash
   python scripts/validate_task.py --file tasks/web_automation/web_041.json
   ```
4. Open a pull request with the title `[New Task] <task_id>: <one-line description>`.

Two independent reviewers will verify your task before merging.

---

## Anti-Patterns to Avoid

- **Ambiguous success criteria**: "Write a good summary" is not verifiable.
  Use word-count minimums, keyword checks, or file format validators.
- **API-key-dependent tasks**: All required APIs must have a free tier or be
  mocked in the evaluation harness.
- **Tasks requiring real email delivery**: Use dry-run mode.
- **Duplicate tasks**: Check existing tasks before submitting.
- **Tasks with a single correct answer**: Prefer tasks that allow multiple valid
  approaches (the evaluator checks outputs, not intermediate steps).
