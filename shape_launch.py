import sys, os, socket, getpass

# resolve project root regardless of cwd
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

# ── Terminal cutscene ─────────────────────────────────────────────────────────
from shape.cutscene import play as _cutscene
_cutscene(fast="--fast" in sys.argv)

# ── API key prompt ────────────────────────────────────────────────────────────
_KEY_VARS = ["SHAPE_API_KEY", "GROQ_API_KEY", "OPENAI_API_KEY"]

def _has_key():
    return any(os.environ.get(v, "").strip() for v in _KEY_VARS)

def _prompt_key():
    """Ask the user for an API key once, at startup, before the browser opens.
    Accepts Groq (gsk_...) or OpenAI (sk-...) keys.
    Pressing Enter with no input skips — the app runs in local fallback mode.
    Key is set in the environment for this process only. Never written to disk.
    """
    _COLOR = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    def _c(code, t): return f"\033[{code}m{t}\033[0m" if _COLOR else t

    print()
    print(_c("96", "  ┌─ SHAPE API Key ──────────────────────────────────────┐"))
    print(_c("96", "  │") + "  Enter your Groq or OpenAI key to enable LLM mode.  " + _c("96", "│"))
    print(_c("96", "  │") + _c("2",  "  Get a free Groq key at: https://console.groq.com") + "  " + _c("96", "│"))
    print(_c("96", "  │") + "  Press Enter to skip — app works without a key.      " + _c("96", "│"))
    print(_c("96", "  └──────────────────────────────────────────────────────┘"))
    print()

    try:
        key = getpass.getpass(_c("93", "  SHAPE_API_KEY (hidden): ")).strip()
    except (KeyboardInterrupt, EOFError):
        key = ""

    if not key:
        print(_c("2", "  Skipped — running in local fallback mode.\n"))
        return

    # Detect key type and set the right env var
    if key.startswith("gsk_"):
        os.environ["GROQ_API_KEY"]  = key
        os.environ["SHAPE_API_KEY"] = key
        print(_c("92", "  ✓ Groq key accepted — LLM mode active.\n"))
    elif key.startswith("sk-"):
        os.environ["OPENAI_API_KEY"] = key
        os.environ["SHAPE_API_KEY"]  = key
        print(_c("92", "  ✓ OpenAI key accepted — LLM mode active.\n"))
    else:
        # Accept anything — user may have a custom proxy key
        os.environ["SHAPE_API_KEY"]  = key
        os.environ["OPENAI_API_KEY"] = key
        print(_c("93", "  ✓ Key set (unrecognised prefix — using as OpenAI-compatible).\n"))

if not _has_key() and "--fast" not in sys.argv:
    _prompt_key()

# ── Port discovery ────────────────────────────────────────────────────────────
def _free_port(start=8502, end=8600):
    for p in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    raise RuntimeError(f"No free port found in {start}-{end}")

PORT = _free_port()

# ── App init ──────────────────────────────────────────────────────────────────
from shape.store import init_db
init_db("shape.db")

from shape.ui import build_demo
import gradio as gr

demo = build_demo()

print(f"\n  ┌{'─'*51}┐")
print(f"  │  SHAPE  ·  http://localhost:{PORT:<22}│")
print(f"  │  Share URL printed below by Gradio           │")
print(f"  └{'─'*51}┘\n")

demo.launch(
    server_name="127.0.0.1",
    server_port=PORT,
    share=True,
    theme=gr.themes.Soft(),
    quiet=False,
)
