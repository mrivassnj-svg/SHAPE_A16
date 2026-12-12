"""SHAPE Bootcamp — covert syntax training through conversational scenarios.

The LLM poses as a game master running a scenario. The learner answers
in natural-sounding Python without being told they are "writing code".
Each prompt is designed so the natural answer IS valid Python.

Fallback scenarios work without an API key — the LLM enriches them when
available but the game is fully playable offline.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

from .agents import call_llm, llm_mode

# ── Scenario definitions ──────────────────────────────────────────────────────
# Each scenario targets one syntax concept.
# "prompt"     : what the user sees (the "trick" framing)
# "hint"       : the mnemonic / memory hook shown after they answer
# "template"   : the Python template — {answer} is replaced by the user's input
# "expected"   : expected stdout (used to auto-grade)
# "validator"  : regex pattern the raw user input must match (loose, forgiving)
# "reveal"     : shown after success — connects the trick to real Python

SCENARIOS: list[dict] = [
    # ── PRINT ─────────────────────────────────────────────────────────────────
    {
        "id": "bc_print_1",
        "concept": "Print and Variables",
        "title": "The Loudspeaker",
        "story": (
            "You are controlling a loudspeaker at a stadium.\n"
            "The loudspeaker has ONE job: announce things.\n\n"
            "To make it announce **Hello, stadium!** you send it a command.\n"
            "In this stadium, commands look like this:\n\n"
            "   announce(message)\n\n"
            "Type the command to announce exactly:  Hello, stadium!"
        ),
        "hint": "🎙 Memory hook: 'announce(x)' → Python calls this print(x). "
                "Both push words OUT to the world.",
        "template": "print({answer})",
        "expected": "Hello, stadium!",
        "validator": r"""['\"]Hello, stadium!['\"]""",
        "reveal": "In Python, announce() is called print() — same idea, official name.",
    },
    {
        "id": "bc_print_2",
        "concept": "Print and Variables",
        "title": "The Labelled Box",
        "story": (
            "You run a warehouse. Every box on the shelf has a LABEL and CONTENTS.\n\n"
            "You just received a box:\n"
            "   Label:    item\n"
            "   Contents: 'wrench'\n\n"
            "To label a box you write:   label = contents\n\n"
            "Label your box, then tell the warehouse computer to display its contents.\n"
            "Type TWO lines — one to label, one to display."
        ),
        "hint": "📦 Memory hook: = is the label gun. It sticks contents to the label.",
        "template": "{answer}",
        "expected": "wrench",
        "validator": r"""item\s*=\s*['\"]wrench['\"]""",
        "reveal": "variable = value  then  print(variable) — that's assignment + output.",
    },
    # ── TYPES ─────────────────────────────────────────────────────────────────
    {
        "id": "bc_types_1",
        "concept": "Types",
        "title": "The ID Scanner",
        "story": (
            "You run airport security. The ID scanner checks WHAT KIND of thing "
            "someone is carrying.\n\n"
            "Scanner command:   scan(item)\n\n"
            "Items to scan: the number 42, the decimal 3.14, the word 'passport'\n\n"
            "Type three scan() commands, one per line.\n"
            "(Later you'll see that scan() is really called type() in Python.)"
        ),
        "hint": "🛂 Memory hook: type() is the airport scanner — it checks the CATEGORY.",
        "template": "{answer}",
        "expected": "<class 'int'>\n<class 'float'>\n<class 'str'>",
        "validator": r"(?:scan|type)\s*\(\s*42\s*\)",
        "reveal": "type(42) → int.  type(3.14) → float.  type('passport') → str.",
    },
    {
        "id": "bc_types_2",
        "concept": "Types",
        "title": "The Converter Machine",
        "story": (
            "You work at a currency exchange. Numbers arrive as TICKETS (text).\n"
            "Before you can add them you must CONVERT the ticket to a real number.\n\n"
            "You have two converters:\n"
            "   whole_number_machine(ticket)  → makes a whole number\n"
            "   decimal_machine(ticket)        → makes a decimal\n\n"
            "A ticket says '7'.  Add it to 3 and print the result.\n"
            "Use whole_number_machine to convert it first."
        ),
        "hint": "💱 Memory hook: int() is the whole-number machine. "
                "It converts the ticket '7' into the actual number 7.",
        "template": "{answer}",
        "expected": "10",
        "validator": r"(?:whole_number_machine|int)\s*\(",
        "reveal": "int('7') + 3 = 10.  whole_number_machine() is int() in Python.",
    },
    # ── CONDITIONALS ──────────────────────────────────────────────────────────
    {
        "id": "bc_cond_1",
        "concept": "Conditionals",
        "title": "The Traffic Light",
        "story": (
            "You are programming a traffic light.\n"
            "Rule: if the sensor sees fewer than 5 cars, show 'green'.\n"
            "      Otherwise show 'red'.\n\n"
            "The light controller understands these keywords:\n"
            "   WHEN condition: action\n"
            "   OTHERWISE: action\n\n"
            "Cars waiting right now: cars = 3\n\n"
            "Write the controller logic. Remember: 4 spaces before each action."
        ),
        "hint": "🚦 Memory hook: WHEN = if,  OTHERWISE = else.\n"
                "The colon (:) is the green light that says GO to the next line.",
        "template": "{answer}",
        "expected": "green",
        "validator": r"(?:if|WHEN)\s+cars\s*<\s*5",
        "reveal": "WHEN → if,  OTHERWISE → else.  Python needs a colon after each.",
    },
    {
        "id": "bc_cond_2",
        "concept": "Conditionals",
        "title": "The Bouncer",
        "story": (
            "You are writing rules for a club bouncer.\n\n"
            "Rule 1: age >= 21            → print 'VIP'\n"
            "Rule 2: age >= 18            → print 'Entry'\n"
            "Rule 3: anything else        → print 'No entry'\n\n"
            "age = 19\n\n"
            "Write the bouncer rules using if / elif / else."
        ),
        "hint": "🚪 Memory hook: elif = 'else if' = 'but what if'.\n"
                "Only the FIRST true rule fires — the bouncer stops checking after that.",
        "template": "{answer}",
        "expected": "Entry",
        "validator": r"elif\s+age\s*>=\s*18",
        "reveal": "elif chains conditions. Python checks top to bottom — first match wins.",
    },
    # ── LOOPS ─────────────────────────────────────────────────────────────────
    {
        "id": "bc_loop_1",
        "concept": "Loops",
        "title": "The Stamping Machine",
        "story": (
            "You run a stamping machine on a production line.\n"
            "It stamps a label on EACH item that passes.\n\n"
            "Today's batch: items = ['bolt', 'nut', 'washer']\n\n"
            "Machine command:\n"
            "   FOR EACH thing IN batch:  stamp(thing)\n\n"
            "Translate that into Python and stamp (print) each item."
        ),
        "hint": "🔁 Memory hook: 'FOR EACH x IN collection' = 'for x in collection:'\n"
                "The colon opens the stamping bay. Indent 4 spaces = inside the machine.",
        "template": "{answer}",
        "expected": "bolt\nnut\nwasher",
        "validator": r"for\s+\w+\s+in\s+(?:items|\[)",
        "reveal": "for item in items:  print(item)  — the loop does the work automatically.",
    },
    {
        "id": "bc_loop_2",
        "concept": "Loops",
        "title": "The Countdown",
        "story": (
            "Mission control is counting down from 3.\n"
            "It keeps counting WHILE the count is above 0.\n"
            "After it reaches 0, it prints 'Liftoff!'.\n\n"
            "Start with count = 3.\n"
            "WHILE count > 0:  print count, then subtract 1.\n"
            "After the loop, print 'Liftoff!'"
        ),
        "hint": "⏱ Memory hook: while = 'keep going as long as'.\n"
                "ALWAYS subtract inside — if count never changes, the loop never ends.",
        "template": "{answer}",
        "expected": "3\n2\n1\nLiftoff!",
        "validator": r"while\s+count\s*>\s*0",
        "reveal": "while condition:  body  — the loop checks the condition before every pass.",
    },
    # ── FUNCTIONS ─────────────────────────────────────────────────────────────
    {
        "id": "bc_func_1",
        "concept": "Functions",
        "title": "The Vending Machine",
        "story": (
            "You are building a vending machine.\n"
            "It takes coins (input) and returns a snack (output).\n\n"
            "Machine definition:\n"
            "   BUILD machine NAMED double_it THAT TAKES n AND GIVES BACK n*2\n\n"
            "In Python:\n"
            "   def  = BUILD\n"
            "   return = GIVES BACK\n\n"
            "Build the machine, then use it on 5 and print the result."
        ),
        "hint": "🍫 Memory hook: def = 'define the machine'.  return = 'eject the snack'.\n"
                "Without return the machine swallows the snack (returns None).",
        "template": "{answer}",
        "expected": "10",
        "validator": r"def\s+double_it\s*\(",
        "reveal": "def defines the machine. return sends the value back to whoever called it.",
    },
    # ── LISTS ─────────────────────────────────────────────────────────────────
    {
        "id": "bc_list_1",
        "concept": "Lists",
        "title": "The Numbered Shelf",
        "story": (
            "You manage a warehouse shelf with NUMBERED slots.\n"
            "Slot 0 always holds the first item — shelves start counting at zero.\n\n"
            "Your shelf: shelf = [10, 20, 30]\n\n"
            "Tasks:\n"
            "1. Print the first item on the shelf.\n"
            "2. Print how many items are on the shelf.\n"
            "3. Add the number 40 to the end of the shelf.\n"
            "4. Print the shelf.\n\n"
            "Use shelf[0], len(shelf), shelf.append(40), print(shelf)."
        ),
        "hint": "📚 Memory hook: shelves start at ZERO — slot 0 = first item.\n"
                "append() = slide one more item onto the end.\n"
                "len()    = count how many slots are used.",
        "template": "{answer}",
        "expected": "10\n3\n[10, 20, 30, 40]",
        "validator": r"shelf\[0\]",
        "reveal": "shelf[0] → first item.  len(shelf) → count.  .append() → add to end.",
    },
]

# Group scenarios by concept for quick lookup
BOOTCAMP_CONCEPTS = sorted({s["concept"] for s in SCENARIOS})


def get_scenarios_for_concept(concept: str) -> list[dict]:
    return [s for s in SCENARIOS if s["concept"] == concept]


# ── LLM enrichment ────────────────────────────────────────────────────────────

_BOOTCAMP_SYSTEM = """\
You are SHAPE's Bootcamp Game Master. You run covert syntax training scenarios.
Your job: given a scenario's story and concept, write ONE follow-up line that
makes the learner feel clever after they succeed — relate their answer back to
something from real life in 1-2 sentences. Be warm, concrete, never condescending.
No code blocks. Plain text only. Max 60 words.
"""


def get_llm_celebration(scenario: dict, learner_answer: str) -> str:
    """Return an LLM-generated celebration/connection line, or a fallback."""
    _, has_key = llm_mode()
    if has_key:
        prompt = (
            f"Scenario: {scenario['title']} (concept: {scenario['concept']})\n"
            f"Learner typed: {learner_answer[:200]}\n"
            f"Standard reveal: {scenario['reveal']}\n\n"
            "Write a one-sentence celebration that connects what they just typed "
            "to the real Python concept and makes them feel like it clicked."
        )
        result = call_llm(_BOOTCAMP_SYSTEM, prompt)
        if result:
            return result.strip()
    return scenario["reveal"]


# ── Answer evaluation ─────────────────────────────────────────────────────────

@dataclass
class BootcampResult:
    passed:        bool
    stdout:        str
    error:         str
    hint:          str
    reveal:        str
    celebration:   str
    scenario_id:   str
    next_scenario: Optional[str] = None


def evaluate_answer(scenario: dict, raw_answer: str) -> BootcampResult:
    """
    Run the learner's answer through the scenario template and return a result.
    Uses a restricted exec namespace — same safety contract as run_code_tool.
    """
    import ast, io, contextlib

    # Remap alias keywords to Python equivalents in the answer
    _ALIASES = {
        r"\bannounce\b":            "print",
        r"\bscan\b":                "type",
        r"\bwhole_number_machine\b": "int",
        r"\bdecimal_machine\b":     "float",
        r"\bFOR EACH\b":            "for",
        r"\bIN\b":                  "in",
        r"\bWHEN\b":                "if",
        r"\bOTHERWISE\b":           "else",
        r"\bBUILD\b":               "def",
        r"\bNAMED\b":               "",
        r"\bTHAT TAKES\b":          "",
        r"\bAND GIVES BACK\b":      ": return",
        r"\bstamp\b":               "print",
    }
    code = raw_answer
    for alias, replacement in _ALIASES.items():
        code = re.sub(alias, replacement, code)

    # Apply template if the scenario wraps the answer
    tmpl = scenario.get("template", "{answer}")
    if tmpl != "{answer}":
        code = tmpl.replace("{answer}", code)

    # AST safety check — reuse the same banned list as the main runner
    _BANNED_IMPORTS = {"os", "sys", "subprocess", "socket", "shutil",
                       "importlib", "builtins", "ctypes", "pickle"}
    _BANNED_CALLS   = {"eval", "exec", "compile", "__import__", "open",
                       "globals", "locals", "vars", "dir", "getattr", "setattr"}
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return BootcampResult(
            passed=False, stdout="", error=f"SyntaxError: {e}",
            hint=scenario["hint"], reveal=scenario["reveal"],
            celebration="", scenario_id=scenario["id"])

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in _BANNED_IMPORTS:
                    return BootcampResult(
                        passed=False, stdout="",
                        error=f"Import not allowed in bootcamp: {alias.name}",
                        hint=scenario["hint"], reveal=scenario["reveal"],
                        celebration="", scenario_id=scenario["id"])
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _BANNED_CALLS:
                return BootcampResult(
                    passed=False, stdout="",
                    error=f"Function not allowed in bootcamp: {node.func.id}",
                    hint=scenario["hint"], reveal=scenario["reveal"],
                    celebration="", scenario_id=scenario["id"])

    # Execute
    buf = io.StringIO()
    ns: dict = {}
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(tree, "<bootcamp>", "exec"), ns)   # noqa: S102
    except Exception as e:
        return BootcampResult(
            passed=False, stdout=buf.getvalue(), error=f"{type(e).__name__}: {e}",
            hint=scenario["hint"], reveal=scenario["reveal"],
            celebration="", scenario_id=scenario["id"])

    stdout = buf.getvalue().rstrip("\n")
    expected = scenario.get("expected", "").rstrip("\n")
    passed = (stdout == expected)

    celebration = ""
    if passed:
        celebration = get_llm_celebration(scenario, raw_answer)

    return BootcampResult(
        passed=passed, stdout=stdout, error="",
        hint=scenario["hint"], reveal=scenario["reveal"],
        celebration=celebration, scenario_id=scenario["id"])
