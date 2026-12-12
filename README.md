# SHAPE A16 — Interactive Learning Companion

**Course:** ITAI2376 — Artificial Intelligence
**Section:** 14562
**Institution:** Houston Community College
**Project Option:** Option 4 — Interactive Learning Companion

---

## Team Members

| Full Name | GitHub | Role |
|---|---|---|
| **Michael Rivas** | [mrivassnj-svg](https://github.com/mrivassnj-svg) | Integration, Project Coordination, System Architecture |
| **Cherluk Sumdin** | [yu-cyber01](https://github.com/yu-cyber01) | Learning Design and Instructional Experience |
| **Olubukola Kukoyi** | [bukolakuks](https://github.com/bukolakuks) | Agent Behavior, Interaction Engineering, Tool Integration |
| **Taki Eddine Boubekri** | [Anis93u](https://github.com/Anis93u) | Evaluation, Testing, and Learning Analytics |

---

## Project Overview

SHAPE Agent 16 is a multi-agent interactive learning companion that teaches programming
and AI concepts to students at any level.  The system adapts its communication style
and teaching strategy to each individual learner, supports live curriculum authoring by
non-coding team members through a Gradio web interface, and applies reinforcement learning
(contextual bandit with ε-greedy policy) to improve its instructional choices over time.

### Key Features

- **Multi-agent architecture** — four specialised sub-agent personas: Instructor, Debugger,
  Evaluator, Learning Strategist
- **8-Step Reasoning Cycle** — ReAct pattern with Chain-of-Thought scratchpad
- **Tool 1: Python Classroom Exercise Runner** — AST pre-check + subprocess execution with 5-second hard timeout
- **Tool 2: Local Keyword Retrieval** — searches instructor-curated curriculum in SQLite
- **RL Policy** — contextual bandit over 5 teaching strategies with Q-value updates
- **Live Lesson Builder** — Gradio UI tab lets non-coders add curriculum entries instantly
- **Safety layer** — prompt injection detection, sandbox enforcement, fallback strategies

---

## Repository Structure

```
SHAPE_Agent16/
├── shape/
│   ├── agents.py      ← 8-step orchestrator + four sub-agent personas
│   ├── store.py       ← SQLite layer (shape.db) + episodic memory functions
│   ├── tools.py       ← Tool 1 (Python runner, subprocess+timeout) + Tool 2 (lesson retrieval)
│   ├── policy.py      ← ε-greedy contextual bandit (Q-value RL policy)
│   └── ui.py          ← Gradio interface (learner tabs + dev panel)
├── src/               ← Memory lifecycle (shape_memory, shape_consolidate, shape_recall_probe, shape_stability_check)
├── shape_launch.py    ← Entry point — run this to start the app
├── tests/             ← 38 tests (shape/ package, no deps) + src/ memory tests
├── docs/              ← Proposal PDF, final report PDF, architecture docs
├── SHAPE_A16_Execution_Sequence.md  ← 8-step execution sequence (required final project doc)
├── requirements.txt
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Python 3.10 or newer
- A **Groq API key** (free, no credit card) — optional. Without one the app runs in mock mode and labels all responses clearly.
  Get one at: https://console.groq.com

---

### Local setup (Linux / macOS / Kali)

```bash
git clone https://github.com/mrivassnj-svg/SHAPE_A16.git
cd SHAPE_Agent16
pip install -r requirements.txt
python shape_launch.py
# Opens at http://localhost:8502 (or next free port)
```

---

### With an OpenAI API key (enables LLM responses)

```bash
export OPENAI_API_KEY="sk-..."      # add to ~/.zshrc to make permanent
python shape_launch.py
```

The app reads the key from the environment. Never paste it into source code.

---

### Google Colab Quick Start

```python
# Cell 1 — install
!pip install gradio matplotlib pandas

# Cell 2 — clone repo
!git clone https://github.com/mrivassnj-svg/SHAPE_Agent16.git
%cd SHAPE_Agent16

# Cell 3 — set key via Colab Secrets (optional)
import os
from google.colab import userdata
os.environ["OPENAI_API_KEY"] = userdata.get("OPENAI_API_KEY")

# Cell 4 — launch (follow the public share URL printed)
!python shape_launch.py
```

---

## Running the tests (no API key required)

```bash
pip install pytest
python -m pytest tests/test_shape_package.py -v
# 38 tests covering shape/ package — no API key, no network required
```

To run the full suite including the `src/` memory lifecycle modules:

```bash
python -m pytest tests/ -v
# test_shape_package.py: 38 tests (shape/ package — fast, no deps)
# test_shape.py + test_memory_protocol.py: cover src/ modules
```

---

## Naming Convention Compliance

All deliverables follow the required convention `TypeOfDeliverable_NameOfStudent_Group_ITAI2376_14562.FileExtension`:

| File | Deliverable type | Status |
|---|---|---|
| `docs/FN_Proposal_MichaelRivas_Group3_ITAI2376_14562.pdf` | Project Proposal | ✓ Submitted |
| `docs/FN_Report_MichaelRivas_Group3_ITAI2376_14562.pdf` | Final Report | ✓ Submitted |
| `FN_Demo_MichaelRivas_Group3_ITAI2376_14562_(FINAL).mp4` | Demo Video | ✓ Submitted Dec 7 |

---

## 4-Step Episodic Memory Demo Protocol

SHAPE Agent 16 implements a concrete, testable memory lifecycle that mirrors
how biological memory moves from short-term episodes to durable, consolidated
recall — without mutating the base model's weights.

### Protocol Overview

```
Session A (Wake Phase)
  │
  ├── log_episode()      ← shape_memory.py
  │   Facts / prefs / corrections → episodes table
  │
  └── [session closes]
        │
        ▼
  Offline Consolidation  ← shape_consolidate.py
  (run_consolidation / consolidate_all)
  Score → Filter → Replay → Prune
        │
        ▼
  Cross-Session Recall Probe  ← shape_recall_probe.py
  (new session, zero preamble)
  Direct · Implicit · Contradiction
        │
        ▼
  Stability / Anti-Forgetting  ← shape_stability_check.py
  Capability checks + Policy Q-values + Recall pass-rate
```

---

### Step 1 — Wake Phase (Episodic Encoding)

**File:** [`src/shape_memory.py`](src/shape_memory.py)

During a session each meaningful turn is logged as an *episode*:

```python
from shape_memory import log_episode

# Encode a user fact
log_episode(session_id, learner_id, turn_number=1,
            episode_type="fact",
            subject="preferred_language",
            content="Python",
            confidence="high")

# Mid-session correction (automatically supersedes the old entry)
log_episode(session_id, learner_id, turn_number=5,
            episode_type="correction",
            subject="preferred_language",
            content="JavaScript")   # salience auto-set to 1.0

# Distractor / small-talk (low salience, pruned in consolidation)
log_episode(session_id, learner_id, turn_number=3,
            episode_type="distractor",
            subject="weather_comment",
            content="User mentioned it is raining.")
```

Each episode carries:
- `salience` (0 – 1): auto-scored from type, overridable
- `confidence` (`high` | `medium` | `low`)
- `contradiction_of`: FK to the episode it supersedes

---

### Step 2 — Offline Consolidation / Replay Pass

**File:** [`src/shape_consolidate.py`](src/shape_consolidate.py)

Run between sessions (cron, APScheduler, end-of-session hook):

```python
from shape_consolidate import run_consolidation, consolidate_all

# Single learner
report = run_consolidation("alice")
print(report.summary())

# All learners with pending episodes
for report in consolidate_all():
    print(report.summary())
```

What it does:
| Phase | Action |
|-------|--------|
| A — Score | Re-evaluate each un-replayed episode |
| B — Filter | High-salience → replay queue; ephemeral (< 0.2) → prune |
| C — Replay | Write best-value-per-subject to `distilled_memory` table |
| D — Prune | Mark superseded / low-salience episodes `replayed=1` |

> **Design principle:** base weights are never mutated.  `distilled_memory`
> acts as a soft key-value "LoRA adapter" injected at session start.

---

### Step 3 — Cross-Session Recall & Transfer Probe

**File:** [`src/shape_recall_probe.py`](src/shape_recall_probe.py)

Start a fresh session with **zero prompt preamble** and verify three things:

```bash
# CLI — run all probe types for a learner
python src/shape_recall_probe.py --learner alice

# Programmatic
from shape_recall_probe import run_all_probes, print_probe_report
print_probe_report(run_all_probes("alice"))
```

| Probe type | What it tests |
|------------|---------------|
| `direct` | Distilled memory returns the correct persistent attribute value |
| `implicit` | High/medium-confidence entry exists and can be injected naturally |
| `contradiction` | Stale (superseded) values do **not** appear in distilled memory |

---

### Step 4 — Stability / Anti-Forgetting Check

**File:** [`src/shape_stability_check.py`](src/shape_stability_check.py)

Re-run standard capability probes to confirm consolidation didn't degrade
general agent performance:

```bash
python src/shape_stability_check.py --learner alice
```

Checks performed (no API key required):
- Safety layer blocks injections / passes legit input
- Python exercise runner executes and blocks correctly
- RL reward function returns correct values
- Curriculum retrieval doesn't crash on unknown queries
- Distilled memory contains no injected/adversarial content
- RL policy Q-values remain above the floor threshold
- Cross-session recall pass-rate ≥ 80 %

Overall result is `STABLE` or `UNSTABLE` — suitable for CI/CD gating.

---

### New Database Tables

Two tables are added to `shape.db` (migration-safe — `IF NOT EXISTS`):

| Table | Purpose |
|-------|---------|
| `episodes` | Raw episodic log with salience, confidence, contradiction links |
| `distilled_memory` | Consolidated key-value store (one row per learner × subject) |

---

## License

For educational use only — Houston Community College ITAI2376.

---

## Resource Requirements

| Resource | Specification |
|---|---|
| Compute | Google Colab (CPU runtime) or any laptop with Python 3.10+ |
| LLM API | Groq API key (free, no credit card) **or** OpenAI gpt-3.5-turbo (~$0.002/1K tokens; dev budget < $5). Without any key: local fallback mode, all features work. |
| Storage | SQLite `shape.db` < 10 MB for 1,000 turns |
| Dependencies | `gradio>=4.36`, `openai>=1.30`, Python 3.10+ — see `requirements.txt` |
| Token budget | Curriculum context capped at 3 × 600 chars; tool output capped at 2,000 chars; `max_tokens=600` per LLM call |

API key stored only in environment variable or Colab Secrets — never in source code.

---

## Development Milestones

| Milestone | Owner | Date |
|---|---|---|
| Proposal submitted | Michael Rivas | Nov 13, 2026 |
| DB schema + safety layer | Michael Rivas / Olu | Nov 17 |
| Tool 1 (runner) + Tool 2 (retrieval) | Olu | Nov 20 |
| RL policy module | Taki | Nov 22 |
| Orchestrator 8-step loop | Michael Rivas | Nov 26 |
| Gradio UI + Lesson Builder | Cherluk | Nov 28 |
| Curriculum seeded (6 lessons) | Cherluk / Olu | Nov 30 |
| Assessment module | Taki | Dec 2 |
| End-to-end testing (113 tests) | All | Dec 3–4 |
| Demo video | All | Dec 5 |
| Final report | All | Dec 6 |
| Final submission | Michael Rivas | Dec 7 |

---

## Risk Assessment

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| OpenAI cost overrun | Medium | High | Use Groq (free); billing cap $10 |
| Learner code crashes runner | High | Low | 5s subprocess timeout; AST scan |
| Gradio session loss | Medium | Medium | All state in SQLite; survives refresh |
| LLM hallucination | Medium | Medium | Tool 2 injects authoritative curriculum |
| Team availability | Low | High | Each module is independent + testable |
| RL policy slow to converge | Low | Low | Optimistic init Q=0.0; ε=0.10 |

---

## Execution Sequence

See [`SHAPE_A16_Execution_Sequence.md`](SHAPE_A16_Execution_Sequence.md) for the full
8-step documented sequence, proposal ↔ implementation cross-reference, and known gaps.

