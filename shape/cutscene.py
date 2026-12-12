"""SHAPE — terminal cutscene played before Gradio launches.

No third-party dependencies. Pure stdlib: time, sys, os.
Call play() from shape_launch.py before build_demo().
"""
import sys
import time
import os

# ── ANSI helpers ──────────────────────────────────────────────────────────────

def _supports_color():
    """True when stdout is a real terminal that understands ANSI codes."""
    if not (hasattr(sys.stdout, "isatty") and sys.stdout.isatty()):
        return False
    # Konsole, xterm, and most Linux terminals work fine.
    # Explicitly disable for 'dumb' terminals.
    term = os.environ.get("TERM", "")
    return term != "dumb"

_COLOR = _supports_color()

def _c(code, text):
    return f"\033[{code}m{text}\033[0m" if _COLOR else text

def cyan(t):   return _c("96", t)
def green(t):  return _c("92", t)
def yellow(t): return _c("93", t)
def bold(t):   return _c("1",  t)
def dim(t):    return _c("2",  t)
def white(t):  return _c("97", t)

# ── ASCII logo ────────────────────────────────────────────────────────────────

LOGO = r"""
  ███████╗██╗  ██╗ █████╗ ██████╗ ███████╗
  ██╔════╝██║  ██║██╔══██╗██╔══██╗██╔════╝
  ███████╗███████║███████║██████╔╝█████╗
  ╚════██║██╔══██║██╔══██║██╔═══╝ ██╔══╝
  ███████║██║  ██║██║  ██║██║     ███████╗
  ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚══════╝
"""

TAGLINE = "Student-centered Handheld Architecture for Programming Education"
VERSION = "Agent 16  ·  ITAI2376 / 14562  ·  Houston Community College"
TEAM    = "Michael Rivas · Cherluk Sumdin · Olubukola Kukoyi · Taki Eddine Boubekri"

# ── Boot sequence lines ───────────────────────────────────────────────────────

BOOT_STEPS = [
    ("CORE",    "Loading SHAPE Core engine …",              0.10),
    ("DB",      "Initialising shape.db (SQLite) …",         0.08),
    ("MEMORY",  "Restoring episodic memory tables …",       0.08),
    ("POLICY",  "Loading ε-greedy RL policy …",             0.08),
    ("TOOLS",   "Arming Tool 1 (code runner) …",            0.07),
    ("TOOLS",   "Arming Tool 2 (lesson retrieval) …",       0.07),
    ("SAFETY",  "Safety layer online …",                    0.06),
    ("AGENTS",  "Spawning sub-agents: Instructor …",        0.07),
    ("AGENTS",  "Spawning sub-agents: Debugger …",          0.07),
    ("AGENTS",  "Spawning sub-agents: Evaluator …",         0.07),
    ("AGENTS",  "Spawning sub-agents: Learning Strategist …", 0.07),
    ("UI",      "Building Gradio interface …",              0.09),
    ("LAUNCH",  "Handing off to web server …",              0.05),
]

# ── Helpers ───────────────────────────────────────────────────────────────────

def _typewrite(text, delay=0.025, end="\n"):
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write(end)
    sys.stdout.flush()

def _spinner_line(label, message, duration=0.4, frames="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
    """Show a spinner next to a boot message, then replace with a tick."""
    interval = 0.08
    steps    = max(1, int(duration / interval))
    tag      = f"[{label:7s}]"
    for i in range(steps):
        frame = frames[i % len(frames)]
        line  = f"  {dim(tag)} {cyan(frame)} {message}"
        sys.stdout.write(f"\r{line}   ")
        sys.stdout.flush()
        time.sleep(interval)
    tick = green("✓")
    sys.stdout.write(f"\r  {dim(tag)} {tick} {message}   \n")
    sys.stdout.flush()

def _plain_line(label, message, duration=0.4):
    """Fallback for non-color terminals: just print with a small delay."""
    time.sleep(duration)
    print(f"  [{label:7s}] OK  {message}")

# ── Public API ────────────────────────────────────────────────────────────────

def play(fast=False):
    """Play the terminal cutscene.

    Parameters
    ----------
    fast : bool
        Skip all delays (useful for CI or when --fast flag is passed).
    """
    if fast:
        _fast_banner()
        return

    if _COLOR:
        os.system("clear" if os.name != "nt" else "cls")

    # Logo — print line by line with a slight stagger
    for line in LOGO.splitlines():
        print(cyan(bold(line)))
        time.sleep(0.04)

    time.sleep(0.1)
    print()
    _typewrite(bold(white(f"  {TAGLINE}")), delay=0.018)
    print(dim(f"  {VERSION}"))
    print(dim(f"  {TEAM}"))
    print()

    # Divider
    width = min(os.get_terminal_size().columns, 60) if _COLOR else 60
    print(dim("  " + "─" * (width - 2)))
    print()

    # Boot steps
    for label, msg, dur in BOOT_STEPS:
        if _COLOR:
            _spinner_line(label, msg, duration=dur)
        else:
            _plain_line(label, msg, duration=dur * 0.5)

    print()
    print(dim("  " + "─" * (width - 2)))
    print()
    _typewrite(green(bold("  ● SHAPE is ready.")), delay=0.03)
    print()
    time.sleep(0.3)


def _fast_banner():
    """One-shot banner with no delays — used when stdout is not a tty."""
    print()
    print(bold("  SHAPE — Interactive Learning Companion"))
    print(f"  {VERSION}")
    print(f"  {TEAM}")
    print()
