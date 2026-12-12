# SHAPE A16 — Step-by-Step Agent Execution Sequence

**Course:** ITAI2376 — Artificial Intelligence, Section 14562  
**Project Option:** Option 4 — Interactive Learning Companion  
**Authority:** This document reflects the submitted proposal
(`FN_Proposal_MichaelRivas_Group3_ITAI2376_14562.pdf`) and the
implementation in `shape/agents.py` (`orchestrate()`).

---

## Overview

Every learner interaction runs through an 8-step cycle implemented in
`shape/agents.py::orchestrate()`. The steps below map one-to-one to the
numbered `log` entries the Agent Workspace tab displays in real time.

```
Learner input
      │
      ▼
  Step 1: Receive & validate
      │
      ▼
  Step 2: Retrieve lesson + prior memory
      │
      ▼
  Step 3: Route intent → select teaching strategy  ◄── RL policy runs HERE
      │                                                  (before response)
      ▼
  Step 4: Select and invoke tool (if needed)
      │
      ▼
  Step 5: Execute tool / build detail string
      │
      ▼
  Step 6: Evaluate result
      │
      ▼
  Step 7: Reward selected strategy → update Q-table → log episode
      │
      ▼
  Step 8: Generate and deliver response (LLM or local fallback)
```

---

## Step-by-Step Description

### Step 1 — Receive and validate learner input
**Code:** `orchestrate()`, lines 1–4 of log  
**What happens:** The orchestrator checks that the message is a non-empty
string. Empty or whitespace-only input is rejected immediately with a
prompt to the learner; the LLM is never called for empty input.  
**Assignment connection:** Input Processing requirement.

---

### Step 2 — Retrieve lesson context and prior memory
**Code:** `get_lesson(lesson_id)`, `get_distilled_memory(learner_id)`  
**What happens:** The current lesson object is fetched from `LESSONS`
(title, concept, example, exercise, expected output, hints). Up to 3
prior distilled memory entries for this learner are retrieved from
`shape.db` and formatted as context strings.  
**Assignment connection:** Memory System requirement.

---

### Step 3 — Route intent and select teaching strategy
**Code:** `route_intent(message)`, `select_strategy(q_table)`  
**What happens (two sub-steps):**

1. **Routing** — `route_intent()` classifies the message into one of four
   agent roles by keyword pattern:
   - Error/debug keywords → **Debugger**
   - Check/evaluate keywords → **Evaluator**
   - Next/strategy keywords → **Learning Strategist**
   - Everything else → **Instructor**

2. **Strategy selection** — `select_strategy(q_table)` runs the ε-greedy
   policy *before* any response is generated. The selected strategy
   (`Worked example`, `Concept explanation`, `Small hint`,
   `Simpler practice`, or `Challenge exercise`) is recorded and passed
   into the LLM context in Step 8, and rewarded in Step 7.

**Why order matters:** The strategy is selected here, not after the
response, so the reward in Step 7 credits the strategy that actually
produced the instruction the learner received.  
**Assignment connection:** Reasoning Component + RL Policy requirements.

---

### Step 4 — Select and invoke tool
**Code:** `run_code_tool()` or `retrieve_lesson_tool()`  
**What happens:**
- If `code` was submitted → `run_code_tool()` is called (Tool 1)
- If the message contains topic keywords → `retrieve_lesson_tool()` is
  called (Tool 2)
- Otherwise → no tool call; lesson concept is used directly

**Tool 1 — Python exercise runner:**
Runs in a child subprocess (`subprocess.run`) with a 5-second hard
timeout. An AST pre-check runs first to block banned imports and
dangerous builtins. Returns `passed`, `stdout`, `expected`, `error`,
`hint`.

**Tool 2 — Curriculum retrieval:**
Keyword-searches `LESSONS` and `RESOURCES`. Returns the matching lesson
object and any HCC resource records. Returns `found=False` with an
explanation rather than inventing content.

**Assignment connection:** Tool Integration requirement (≥ 2 tools,
each with error handling and fallback).

---

### Step 5 — Execute the action and build detail string
**Code:** conditional block after tool call  
**What happens:** The detail string passed to the LLM in Step 8 is
constructed here. It always begins with `"Learner asked: {message}"` so
the LLM receives the actual question, not just a generic lesson summary.
Tool results are appended. If no tool was called, the lesson concept
provides the grounding context.

---

### Step 6 — Evaluate the result
**Code:** `role` override logic  
**What happens:** If the tool returned an error, the role is overridden
to `Debugger` regardless of the Step 3 routing decision. The Evaluator
role handles concept-check answers.

---

### Step 7 — Reward, update policy, persist episode
**Code:** `reward_for()`, `update_q()`, `log_episode()`  
**What happens (three sub-steps):**

1. **Reward** — computed from the code-run outcome:
   - Correct, no hints: **+10**
   - Correct, 1 hint: **+7**
   - Correct, 2+ hints: **+4**
   - Failed: **−3**
   - Concept-check failed: **−1**

2. **Q-update** — applied to the strategy selected in Step 3:
   `Q[s] += 0.2 × (reward − Q[s])`  
   The strategy that produced the instruction is the one credited —
   not a randomly chosen strategy after the fact.

3. **Episode log** — `log_episode()` writes the turn type (`skill` or
   `correction`), subject (lesson title), and learner message to the
   `episodes` table. Between sessions, `run_consolidation()` promotes
   high-salience episodes into `distilled_memory` for cross-session
   recall.

**Assignment connection:** Reinforcement Learning requirement (feedback
mechanism, reward system, policy improvement).

---

### Step 8 — Generate and deliver response
**Code:** `agent_reply(role, detail, context=_ctx)`  
**What happens:** The selected agent role's system prompt is combined
with:
- The detail string from Step 5 (includes learner's original message)
- The lesson + strategy context string
- Prior distilled memory

This is sent to the LLM (Groq or OpenAI). If no API key is available or
the call fails, the role-specific fallback template is filled and
returned, labelled "Local fallback".

The response dict returned to the UI includes: `agent`, `decision`,
`tool_calls`, `response`, `strategy`, `mode`, and `log`.  
**Assignment connection:** Output Generation requirement.

---

## Proposal ↔ Implementation cross-reference

| Proposal feature | Implemented in | Status |
|---|---|---|
| Learner profile building | `shape/store.py` — `learners` table, level field | ✅ |
| Personalised content generation | `agent_reply()` — LLM with lesson + strategy context | ✅ |
| Progress assessment and feedback | `shape/store.py` — `attempts` table; `ASSESSMENT` MCQ | ✅ |
| Learning path adjustment | `select_strategy()` ε-greedy; Evaluator/Strategist roles | ✅ |
| RL teaching strategy selection | `shape/policy.py` — `select_strategy()` pre-response | ✅ (fixed) |
| RL reward attribution | `update_q()` on strategy chosen in Step 3 | ✅ (fixed) |
| Original message passed to LLM | `detail = f"Learner asked: {message}\n..."` | ✅ (fixed) |
| Python execution tool | `shape/tools.py` — subprocess, 5s timeout, AST pre-check | ✅ |
| Curriculum retrieval tool | `shape/tools.py` — `retrieve_lesson_tool()` | ✅ |
| Episodic memory across sessions | `shape/store.py` — `episodes`, `distilled_memory` tables | ✅ |
| Pre/post MCQ assessment | `shape/store.py` — `ASSESSMENT` list | ✅ |
| Gradio interface | `shape/ui.py` — 6 tabs | ✅ |
| Local fallback (no API key) | `shape/agents.py` — `agent_reply()` fallback branch | ✅ |

---

## Known gaps (documented honestly)

| Gap | Reason | Status |
|---|---|---|
| Adaptive vs fixed controlled experiment | Insufficient learner sample before deadline | Not completed |
| Delayed retention check (≥7 days) | Cannot be run before December 7, 2026 | Not completed |
| Level promotion after 3 consecutive high-reward turns | Proposal milestone not yet wired | Partial |
| Gradio public sharing disabled by default | Proposal said local-first; `share=True` still set | Known issue |

---

*SHAPE A16 — ITAI2376, Group 3, Houston Community College*
