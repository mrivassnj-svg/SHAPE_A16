"""SHAPE Agent 16 — tools.

Tool 1: run_code_tool — controlled Python exercise runner.
Tool 2: retrieve_lesson_tool — lesson / HCC resource retrieval.

Execution model: learner code is passed to a fresh child process via
subprocess.run() with a hard 5-second timeout. The parent process is
never at risk from infinite loops. The AST pre-check runs first as an
additional layer to block obvious bad submissions before they reach the
child process. Neither layer is a hardened OS-level sandbox; do not use
this runner for untrusted public code.
"""
import ast
import subprocess
import sys
import tempfile
import textwrap

from .store import LESSONS, RESOURCES, get_lesson

# AST pre-check constants (Olu, @bukolakuks)
ALLOWED_IMPORTS = {"math", "random"}
BANNED_NAMES = {"open", "eval", "exec", "compile", "__import__", "input",
                "os", "sys", "subprocess", "socket", "pathlib", "globals",
                "locals", "vars", "getattr", "setattr", "delattr", "breakpoint"}

EXEC_TIMEOUT = 5   # hard kill after N seconds (enforced by subprocess)
OUTPUT_CAP   = 4096  # max stdout bytes returned


def _check_code(code):
    """Return an error string, or None if the code passes the checks."""
    if not isinstance(code, str) or not code.strip():
        return "No code submitted. Write some Python code first."
    if len(code) > 5000:
        return "Code is too long (over 5000 characters)."
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return f"SyntaxError: {e.msg} (line {e.lineno})"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    return f"Import not allowed: '{alias.name}'. Only math and random are allowed."
        if isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                return f"Import not allowed: '{node.module}'. Only math and random are allowed."
        if isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            return f"Not allowed in exercises: '{node.id}'."
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return "Dunder (double-underscore) access is not allowed."
        if isinstance(node, (ast.Global, ast.Nonlocal)):
            return "global / nonlocal are not allowed in exercises."
    return None


def run_code_tool(code, expected_output=None):
    """Run learner code in a child process with a hard timeout.

    Steps:
      1. AST pre-check rejects banned names/imports before execution.
      2. Code is written to a temp file and run via subprocess.run()
         with a EXEC_TIMEOUT-second hard kill — infinite loops cannot
         hang the application.
      3. stdout is compared to expected_output.

    Returns dict: passed, stdout, expected, error, hint.
    """
    # Step 1 — AST pre-check
    ast_error = _check_code(code)
    if ast_error:
        return {"passed": False, "stdout": "", "expected": expected_output or "",
                "error": ast_error, "hint": "Fix the problem above, then submit again."}

    # Step 2 — Write to temp file and execute in child process
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                     delete=False, encoding="utf-8") as tf:
        tf.write(code)
        tmp_path = tf.name

    try:
        result = subprocess.run(
            [sys.executable, tmp_path],
            capture_output=True, text=True,
            timeout=EXEC_TIMEOUT,
        )
        stdout = result.stdout[:OUTPUT_CAP]
        stderr = result.stderr[:512].strip()
    except subprocess.TimeoutExpired:
        return {"passed": False, "stdout": "", "expected": expected_output or "",
                "error": f"Timed out after {EXEC_TIMEOUT}s — check for an infinite loop.",
                "hint": "Make sure every loop has a condition that eventually becomes False."}
    except Exception as e:
        return {"passed": False, "stdout": "", "expected": expected_output or "",
                "error": f"Runner error: {e}",
                "hint": "Try again or simplify your code."}
    finally:
        try:
            import os as _os
            _os.unlink(tmp_path)
        except OSError:
            pass

    if result.returncode != 0 and stderr:
        return {"passed": False, "stdout": stdout, "expected": expected_output or "",
                "error": stderr,
                "hint": "Read the error message: it usually names the line and the problem."}

    # Step 3 — Compare output
    if expected_output is None:
        return {"passed": True, "stdout": stdout, "expected": "",
                "error": "", "hint": "It ran without an error."}
    passed = stdout.strip() == str(expected_output).strip()
    hint = ""
    if not passed:
        hint = (f"Your output was {stdout.strip()!r}, expected {str(expected_output).strip()!r}. "
                "Check spelling, spacing and line breaks — they must match exactly.")
    return {"passed": passed, "stdout": stdout, "expected": str(expected_output),
            "error": "", "hint": hint}


def retrieve_lesson_tool(query):
    """Search the curated lesson + HCC resource index by keyword.

    Returns dict: found, lesson (or None), resources (list), message.
    No web access is used; this searches only the project's own index.
    """
    if not isinstance(query, str) or not query.strip():
        return {"found": False, "lesson": None, "resources": [],
                "message": "Give me a topic to look up, e.g. 'loops' or 'functions'."}
    q = query.strip().lower()
    lesson = None
    for item in LESSONS:
        hay = (item["id"] + " " + item["title"] + " " + item["concept"]).lower()
        if q in hay or any(word in hay for word in q.split() if len(word) > 3):
            lesson = {"id": item["id"], "title": item["title"],
                      "concept": item["concept"], "example": item["example"]}
            break
    resources = [r for r in RESOURCES if q in (r["title"] + " " + r["topic"]).lower()
                 or any(word in (r["title"] + " " + r["topic"]).lower()
                        for word in q.split() if len(word) > 3)]
    if lesson is None and not resources:
        return {"found": False, "lesson": None, "resources": [],
                "message": f"No lesson or HCC resource matched '{query}'. Try: print, variables, loops, functions, lists, CNN, transformers, reinforcement learning."}
    return {"found": True, "lesson": lesson, "resources": resources,
            "message": "Found in the SHAPE lesson / HCC resource index (HCC pages may need an HCC login)."}
