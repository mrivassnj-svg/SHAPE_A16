"""SHAPE — Personalized exercise notebook generator.

After a learner completes the post-test, this module:
  1. Analyses their performance (attempt history + assessment scores).
  2. Identifies weak topics (low accuracy, high hint usage).
  3. Calls the LLM to write targeted exercises — or falls back to
     deterministic templates when no API key is present.
  4. Serialises a valid Jupyter notebook (.ipynb) and returns its path.

The notebook is self-contained: each cell includes instructions, a
starter code block, and an expected output comment so the learner can
work offline.
"""
from __future__ import annotations

import json
import os
import textwrap
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .agents import call_llm, llm_mode
from .store import LESSONS, get_attempts, get_lesson

# ── Notebook skeleton helpers ─────────────────────────────────────────────────

def _md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source,
    }


def _code_cell(source: str, cell_id: str | None = None) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source,
        "id": cell_id or uuid.uuid4().hex[:8],
    }


def _notebook(cells: list[dict], title: str) -> dict:
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10.0"},
            "title": title,
        },
        "cells": cells,
    }


# ── Performance analysis ──────────────────────────────────────────────────────

def _analyse(learner_id: str, db_path: str,
             pre_score: int | None, post_score: int | None,
             answers: list[str]) -> dict:
    """Return a performance summary dict used to target notebook content."""
    attempts = get_attempts(db_path, learner_id)

    # Per-lesson accuracy and hint usage
    lesson_stats: dict[str, dict] = {}
    for a in attempts:
        lid = a["lesson_id"]
        if lid not in lesson_stats:
            lesson_stats[lid] = {"attempts": 0, "correct": 0, "hints": 0}
        lesson_stats[lid]["attempts"] += 1
        lesson_stats[lid]["correct"]  += int(a["passed"])
        lesson_stats[lid]["hints"]    += a["hints_used"]

    # Weak lessons: accuracy < 60 % OR average hints > 1
    weak: list[str] = []
    for lid, s in lesson_stats.items():
        acc = s["correct"] / s["attempts"] if s["attempts"] else 0
        avg_hints = s["hints"] / s["attempts"] if s["attempts"] else 0
        if acc < 0.6 or avg_hints > 1:
            weak.append(lid)

    # Assessment gaps — which questions were answered wrong
    from .store import ASSESSMENT
    wrong_qs: list[str] = []
    for ans, item in zip(answers, ASSESSMENT):
        if ans != item["answer"]:
            wrong_qs.append(item["q"])

    gain = None
    if pre_score is not None and post_score is not None:
        gain = post_score - pre_score

    return {
        "learner_id":  learner_id,
        "total_attempts": len(attempts),
        "weak_lessons":   weak,
        "wrong_questions": wrong_qs,
        "pre_score":   pre_score,
        "post_score":  post_score,
        "gain":        gain,
        "lesson_stats": lesson_stats,
    }


# ── LLM exercise generation ───────────────────────────────────────────────────

_SYSTEM_PROMPT = """\
You are SHAPE's exercise notebook generator. You write clear, runnable Python
exercises for a student who has just completed a programming assessment.

Rules:
- Each exercise must be self-contained and runnable in a Jupyter cell.
- Include a starter code block with blanks (# YOUR CODE HERE) where appropriate.
- End every exercise cell with a comment: # Expected output: <value>
- Keep exercises concise — 5-15 lines of code each.
- Difficulty must match the learner's level and weak areas.
- Never fabricate expected outputs — only use outputs you are certain about.
- Output ONLY a JSON array of exercise objects. No prose, no markdown fences.
  Each object: { "title": str, "instructions": str, "starter_code": str,
                 "expected_output": str, "difficulty": "easy"|"medium"|"hard" }
"""


def _llm_exercises(perf: dict, level_label: str, n: int = 6) -> list[dict] | None:
    """Ask the LLM for n targeted exercises. Returns list or None on failure."""
    _, has_key = llm_mode()
    if not has_key:
        return None

    weak_titles = []
    for lid in perf["weak_lessons"]:
        lesson = get_lesson(lid)
        weak_titles.append(lesson["title"])

    user_prompt = (
        f"Learner level: {level_label}\n"
        f"Weak topics: {', '.join(weak_titles) or 'general review'}\n"
        f"Wrong assessment questions:\n"
        + "\n".join(f"  - {q}" for q in perf["wrong_questions"])
        + f"\n\nGenerate {n} Python exercises targeting these gaps. "
        "Mix easy warm-ups with medium challenges. "
        "Return only the JSON array."
    )

    raw = call_llm(_SYSTEM_PROMPT, user_prompt)
    if not raw:
        return None
    try:
        # Strip markdown fences if the LLM included them
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = "\n".join(cleaned.split("\n")[1:])
            cleaned = cleaned.rsplit("```", 1)[0]
        return json.loads(cleaned)
    except Exception:
        return None


# ── Deterministic fallback exercises ─────────────────────────────────────────

def _fallback_exercises(perf: dict) -> list[dict]:
    """
    Build exercises from the LESSONS curriculum targeting the learner's
    weak lessons. No LLM required.
    """
    exercises: list[dict] = []

    # Always include a warm-up
    exercises.append({
        "title": "Warm-up: Variables and Print",
        "instructions": (
            "Create three variables: name (your learner ID), score (your post-test "
            "score), and subject ('Python'). Print them all on one line."
        ),
        "starter_code": (
            "# YOUR CODE HERE\n"
            "name    = ___\n"
            "score   = ___\n"
            "subject = ___\n"
            "print(name, score, subject)"
        ),
        "expected_output": "learner-01 5 Python  # (varies with your values)",
        "difficulty": "easy",
    })

    # Exercises for each weak lesson
    seen = set()
    for lid in (perf["weak_lessons"] or [l["id"] for l in LESSONS[:3]]):
        if lid in seen:
            continue
        seen.add(lid)
        lesson = get_lesson(lid)
        exercises.append({
            "title": f"Practice: {lesson['title']}",
            "instructions": lesson["exercise"],
            "starter_code": "# YOUR CODE HERE\n",
            "expected_output": lesson["expected_output"],
            "difficulty": "medium",
        })
        if len(exercises) >= 6:
            break

    # Always end with a challenge
    exercises.append({
        "title": "Challenge: Putting it all together",
        "instructions": (
            "Write a function summary(scores) that takes a list of integers and "
            "returns a dict with keys 'count', 'total', 'average', 'highest', 'lowest'.\n"
            "Test it with scores = [85, 92, 78, 95, 60]."
        ),
        "starter_code": (
            "def summary(scores):\n"
            "    # YOUR CODE HERE\n"
            "    pass\n"
            "\n"
            "scores = [85, 92, 78, 95, 60]\n"
            "result = summary(scores)\n"
            "print(result)"
        ),
        "expected_output": (
            "{'count': 5, 'total': 410, 'average': 82.0, 'highest': 95, 'lowest': 60}"
        ),
        "difficulty": "hard",
    })

    return exercises


# ── Notebook assembly ─────────────────────────────────────────────────────────

def build_notebook(
    learner_id: str,
    db_path: str,
    pre_score: int | None,
    post_score: int | None,
    answers: list[str],
    level_label: str = "Somewhat familiar",
    output_dir: str = ".",
) -> str:
    """
    Build and save a personalised .ipynb exercise notebook.
    Returns the path to the saved file.
    """
    perf = _analyse(learner_id, db_path, pre_score, post_score, answers)

    # Try LLM first, fall back to deterministic
    exercises = _llm_exercises(perf, level_label) or _fallback_exercises(perf)

    now     = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    gain_md = ""
    if perf["gain"] is not None:
        sign = "+" if perf["gain"] >= 0 else ""
        gain_md = f"**Score change:** {sign}{perf['gain']} question(s)\n\n"

    weak_md = ""
    if perf["weak_lessons"]:
        titles = [get_lesson(lid)["title"] for lid in perf["weak_lessons"]]
        weak_md = "**Topics to focus on:** " + ", ".join(titles) + "\n\n"

    cells: list[dict] = []

    # ── Title cell ────────────────────────────────────────────────────────────
    cells.append(_md_cell(
        f"# SHAPE — Personalised Exercise Notebook\n\n"
        f"**Learner:** `{learner_id}`  \n"
        f"**Generated:** {now}  \n"
        f"**Level:** {level_label}  \n\n"
        f"**Pre-test:** {perf['pre_score']}/5  \n"
        f"**Post-test:** {perf['post_score']}/5  \n"
        f"{gain_md}"
        f"{weak_md}"
        f"---\n\n"
        f"These exercises were generated based on your assessment results. "
        f"Work through them in order. Run each cell, check the expected output, "
        f"and edit until it matches.\n\n"
        f"> **Tip:** if you get stuck, re-read the concept in the SHAPE Learn tab "
        f"and use the 💡 hint button."
    ))

    # ── Setup cell ────────────────────────────────────────────────────────────
    cells.append(_code_cell(
        "# Run this cell first — no installs needed, just standard Python.\n"
        "print('Notebook ready. Work through each exercise below.')\n"
        f"print('Learner: {learner_id} | Level: {level_label}')"
    ))

    # ── One cell per exercise ─────────────────────────────────────────────────
    for i, ex in enumerate(exercises, 1):
        diff_badge = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}.get(
            ex.get("difficulty", "medium"), "🟡")

        cells.append(_md_cell(
            f"## Exercise {i}: {ex.get('title', f'Exercise {i}')}  "
            f"{diff_badge} {ex.get('difficulty', 'medium').capitalize()}\n\n"
            f"{ex.get('instructions', '')}"
        ))

        expected = ex.get("expected_output", "")
        code = ex.get("starter_code", "# YOUR CODE HERE\n")
        if expected:
            code = code.rstrip("\n") + f"\n\n# Expected output: {expected}\n"

        cells.append(_code_cell(code))

    # ── Reflection cell ───────────────────────────────────────────────────────
    cells.append(_md_cell(
        "---\n\n"
        "## Reflection\n\n"
        "Answer these in a new code cell using `print()` statements:\n\n"
        "1. Which exercise was hardest and why?\n"
        "2. What is one thing you now understand that you did not before?\n"
        "3. What would you tweak in the challenge exercise to make it harder?"
    ))
    cells.append(_code_cell(
        "# YOUR REFLECTION HERE\n"
        "print('Hardest exercise:')\n"
        "print('New understanding:')\n"
        "print('Tweak idea:')"
    ))

    # ── Save ──────────────────────────────────────────────────────────────────
    nb = _notebook(cells, f"SHAPE Exercise Notebook — {learner_id}")
    fname = (
        f"SHAPE_Notebook_{learner_id.replace('-', '_')}_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.ipynb"
    )
    out_path = Path(output_dir) / fname
    out_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    return str(out_path)
