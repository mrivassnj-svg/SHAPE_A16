"""SHAPE Agent 16 — data store, lessons and HCC resource index.

SQLite database: shape.db (one name, used consistently everywhere).
Tables: learners, attempts, lessons_done, contributions, policy_state.
"""
import json
import sqlite3
from datetime import date, datetime, timezone

DB_PATH = "shape.db"

# ---------------------------------------------------------------------------
# HCC resource library — exact URLs/titles from the project brief.
# These pages may require an authenticated HCC account. SHAPE does NOT claim
# to have accessed or extracted content from any restricted page.
# ---------------------------------------------------------------------------
RESOURCES = [
    {"title": "DL Intro", "topic": "Deep Learning Introduction",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356286", "notes": "", "source": ""},
    {"title": "DL Toolkit", "topic": "Deep Learning Toolkit",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356292", "notes": "", "source": ""},
    {"title": "NN Basics", "topic": "Neural Network Basics",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356301", "notes": "", "source": ""},
    {"title": "CNN", "topic": "Convolutional Neural Networks",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/25011377", "notes": "", "source": ""},
    {"title": "Sequence Modeling and NLP", "topic": "Sequence Modeling and Natural Language Processing",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356319", "notes": "", "source": ""},
    {"title": "Applications of Transformers and Attention Mechanics", "topic": "Transformers and Attention",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356329", "notes": "", "source": ""},
    {"title": "Autoencoders and Applied Variational (VAEs)", "topic": "Autoencoders and VAEs",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/25301433", "notes": "", "source": ""},
    {"title": "Generative Adversarial Networks GANs", "topic": "GANs",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356349", "notes": "", "source": ""},
    {"title": "Gen AI with Diffusion Models", "topic": "Diffusion Models",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356356", "notes": "", "source": ""},
    {"title": "Reinforcement Learning in AI Agents", "topic": "Reinforcement Learning",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356369", "notes": "", "source": ""},
    {"title": "Advanced Agents and Reasoning Models", "topic": "Advanced Agents",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356381", "notes": "", "source": ""},
    {"title": "Agent Planning and Orchestration", "topic": "Agent Planning",
     "url": "https://eagleonline.hccs.edu/courses/340456/modules/items/24356400", "notes": "", "source": ""},
]

# Learning pathway (resources -> Agent 16 progression).
PATHWAY = [
    ("1. Deep learning foundations", ["DL Intro", "DL Toolkit"]),
    ("2. Neural networks and CNNs", ["NN Basics", "CNN"]),
    ("3. Sequence modeling and NLP", ["Sequence Modeling and NLP"]),
    ("4. Transformers and attention", ["Applications of Transformers and Attention Mechanics"]),
    ("5. Autoencoders and generative models", ["Autoencoders and Applied Variational (VAEs)", "Generative Adversarial Networks GANs"]),
    ("6. Diffusion models", ["Gen AI with Diffusion Models"]),
    ("7. Reinforcement learning", ["Reinforcement Learning in AI Agents"]),
    ("8. Advanced agents, reasoning, planning, and orchestration", ["Advanced Agents and Reasoning Models", "Agent Planning and Orchestration"]),
]

# ---------------------------------------------------------------------------
# Comprehension levels — shown to learner before material is revealed.
# ---------------------------------------------------------------------------
LEVELS = [
    {
        "id": "none",
        "label": "I know nothing",
        "description": "Start from scratch — every concept explained from zero.",
    },
    {
        "id": "some",
        "label": "Somewhat familiar",
        "description": "You've seen it before but it doesn't stick yet.",
    },
    {
        "id": "familiar",
        "label": "Familiar",
        "description": "You understand the basics and can use them with guidance.",
    },
    {
        "id": "advanced",
        "label": "I want more complex",
        "description": "You're solid on fundamentals — give me harder challenges.",
    },
    {
        "id": "fluent",
        "label": "I'll be doing it in my sleep",
        "description": "Near-fluent — focus on edge cases, optimisation, and mastery.",
    },
]

LEVEL_IDS   = [lv["id"]    for lv in LEVELS]
LEVEL_LABELS = [lv["label"] for lv in LEVELS]

# ---------------------------------------------------------------------------
# Courses — each groups related lessons and carries a probe question.
# The probe is shown BEFORE any material so SHAPE can gauge level first.
# ---------------------------------------------------------------------------
COURSES = [
    {
        "id": "python_basics",
        "title": "Python Fundamentals",
        "description": "Variables, types, control flow, functions, and lists.",
        "lesson_ids": ["L1", "L2", "L3", "L4", "L5", "L6"],
        # One example shown to the learner before level selection:
        "probe_example": 'name = "Ada"\nprint("Hello,", name)',
        "probe_question": "What do you think this code prints?",
        "probe_options": [
            "Hello, Ada",
            "name",
            "print Hello Ada",
            "I'm not sure",
        ],
        "probe_answer": "Hello, Ada",
    },
    {
        "id": "ai_concepts",
        "title": "AI Concepts",
        "description": "Neural networks, training loops, loss, and agents.",
        "lesson_ids": ["L1", "L2"],          # expand as new AI lessons are added
        "probe_example": "# A neuron computes: output = activation(weights · inputs + bias)",
        "probe_question": "What does a neuron do in a neural network?",
        "probe_options": [
            "Multiplies inputs by weights, adds a bias, then applies an activation",
            "Stores data permanently",
            "Sends emails",
            "I'm not sure",
        ],
        "probe_answer": "Multiplies inputs by weights, adds a bias, then applies an activation",
    },
    {
        "id": "rl_policy",
        "title": "Reinforcement Learning",
        "description": "Rewards, policies, Q-values, and the exploration/exploitation tradeoff.",
        "lesson_ids": ["L4", "L5"],          # placeholder — add RL-specific lessons later
        "probe_example": "# Q[s] += alpha * (reward - Q[s])",
        "probe_question": "What does this Q-update rule do?",
        "probe_options": [
            "Moves the Q-value toward the received reward by a fraction alpha",
            "Sets Q to the reward directly",
            "Resets the policy",
            "I'm not sure",
        ],
        "probe_answer": "Moves the Q-value toward the received reward by a fraction alpha",
    },
]

COURSE_CHOICES = [(c["title"], c["id"]) for c in COURSES]


def get_course(course_id: str) -> dict:
    for c in COURSES:
        if c["id"] == course_id:
            return c
    return COURSES[0]


def get_lessons_for_course(course_id: str) -> list:
    """Return lessons belonging to a course, in order."""
    course = get_course(course_id)
    ids = course["lesson_ids"]
    return [l for lid in ids for l in LESSONS if l["id"] == lid]


# ---------------------------------------------------------------------------
# Lessons — interactive, predictive, trace-based.
# Each lesson has: concept, worked example (runnable), exercise, hints,
# a concept-check question, and a "tweak challenge" for deeper exploration.
# ---------------------------------------------------------------------------
LESSONS = [
    {
        "id": "L1",
        "title": "Print and Variables — the labelled box",
        "concept": (
            "A variable is a labelled box. You put a value in with =, and "
            "print() shows what is inside.\n\n"
            "KEY RULE: Variables can be reassigned. Writing name = 'Grace' "
            "after name = 'Ada' replaces the old value — the box gets a new label.\n\n"
            "PREDICT BEFORE YOU RUN: look at the worked example and guess "
            "every line of output before you click Submit."
        ),
        "example": (
            "def show_box(**things):\n"
            "    for label, value in things.items():\n"
            "        print(f'  {label}  ->  [ {value!r} ]   (type: {type(value).__name__})')\n"
            "\n"
            "name = 'Ada'\n"
            "age  = 12\n"
            "show_box(name=name, age=age)\n"
            "print(name)   # Does this show the box, or what is inside?\n"
            "name = 'Grace'\n"
            "show_box(name=name, age=age)   # What changed?"
        ),
        "example_output": (
            "  name  ->  [ 'Ada' ]   (type: str)\n"
            "  age  ->  [ 12 ]   (type: int)\n"
            "Ada\n"
            "  name  ->  [ 'Grace' ]   (type: str)\n"
            "  age  ->  [ 12 ]   (type: int)"
        ),
        "exercise": (
            "Create two variables: city = 'Houston' and year = 2026.\n"
            "Print them on one line exactly like this:\n"
            "Houston 2026"
        ),
        "expected_output": "Houston 2026",
        "hints": [
            "Use print() with both variables separated by a comma: print(city, year)",
            "Make sure city = 'Houston' and year = 2026 come BEFORE the print.",
            "Full answer:\ncity = 'Houston'\nyear = 2026\nprint(city, year)",
        ],
        "concept_check_q": (
            "After running  name = 'Ada'  then  name = 'Grace',  "
            "what does print(name) show?"
        ),
        "concept_check_a": "Grace",
        "tweak": (
            "TWEAK CHALLENGE: add a third variable skill = 'Python' to the "
            "show_box call. What does Python display as its type?"
        ),
    },
    {
        "id": "L2",
        "title": "Types — the type detective and the input() trap",
        "concept": (
            "Every value has a type. The four main ones:\n"
            "  int   — whole number  e.g. 7\n"
            "  float — decimal       e.g. 3.14\n"
            "  str   — text          e.g. 'hello'\n"
            "  bool  — True / False\n\n"
            "THE TRAP: input() ALWAYS returns a str, even when the user "
            "types a number. '5' + '5' gives '55', not 10. "
            "Use int() or float() to convert before doing maths.\n\n"
            "PREDICT: what does '5' + '5' print — 10 or 55?"
        ),
        "example": (
            "fake_input = '5'          # input() always gives text\n"
            "print(fake_input + fake_input)          # Predict: 10 or 55?\n"
            "print(int(fake_input) + int(fake_input))  # Now predict\n"
            "\n"
            "for value in [7, 3.14, 'hi', True]:\n"
            "    print(f'{value!r:6} is a {type(value).__name__}')"
        ),
        "example_output": (
            "55\n"
            "10\n"
            "7      is a int\n"
            "3.14   is a float\n"
            "'hi'   is a str\n"
            "True   is a bool"
        ),
        "exercise": (
            "FIX THE BUG: this code crashes. Find the line that causes a "
            "TypeError and fix it so it prints the number 13.\n\n"
            "age = '12'   # pretend this came from input()\n"
            "print(age + 1)"
        ),
        "expected_output": "13",
        "hints": [
            "age is a str because it came from input(). You cannot add a str and an int.",
            "Wrap age with int() before the addition: int(age) + 1",
            "Full fix:\nage = '12'\nprint(int(age) + 1)",
        ],
        "concept_check_q": (
            "A user types '7' into input(). "
            "What does Python see — an int or a str?"
        ),
        "concept_check_a": "str",
        "tweak": (
            "TWEAK CHALLENGE: change fake_input to '3.5' and use float() "
            "instead of int(). What does float('3.5') + float('3.5') give?"
        ),
    },
    {
        "id": "L3",
        "title": "Conditionals — the decision path",
        "concept": (
            "if / elif / else makes code choose a branch. Only ONE branch runs "
            "— whichever condition is True first.\n\n"
            "INDENTATION IS THE RULE: 4 spaces in means 'this belongs to the "
            "branch above'. Wrong indentation = wrong branch, or a crash.\n\n"
            "PREDICT: for temp = 22, which branch runs — IF, ELIF, or ELSE?"
        ),
        "example": (
            "temp = 22   # Tweak me: try 5, 15, 30\n"
            "print(f'temp = {temp}')\n"
            "if temp < 10:\n"
            "    print('  Branch taken: IF   -> Wear a coat')\n"
            "elif temp < 20:\n"
            "    print('  Branch taken: ELIF -> Wear a jumper')\n"
            "else:\n"
            "    print('  Branch taken: ELSE -> T-shirt time')"
        ),
        "example_output": (
            "temp = 22\n"
            "  Branch taken: ELSE -> T-shirt time"
        ),
        "exercise": (
            "Write an if/elif/else that checks score = 85:\n"
            "  score >= 90  -> print 'A'\n"
            "  score >= 80  -> print 'B'\n"
            "  otherwise    -> print 'C'\n\n"
            "Expected output: B"
        ),
        "expected_output": "B",
        "hints": [
            "Start with score = 85, then if score >= 90:",
            "Add elif score >= 80: with print('B') indented 4 spaces under it.",
            "Full answer:\nscore = 85\nif score >= 90:\n    print('A')\nelif score >= 80:\n    print('B')\nelse:\n    print('C')",
        ],
        "concept_check_q": (
            "temp = 15. Which branch runs in the worked example — IF, ELIF, or ELSE?"
        ),
        "concept_check_a": "ELIF",
        "tweak": (
            "TWEAK CHALLENGE: add a fourth branch — elif temp > 35: "
            "print('Heat warning!'). Where does it belong in the chain?"
        ),
    },
    {
        "id": "L4",
        "title": "Loops — the trace table",
        "concept": (
            "A for loop runs a block once per item. range(3) produces 0, 1, 2.\n"
            "A while loop runs while a condition is True — it MUST have a way "
            "to become False, or it runs forever.\n\n"
            "TRACE TABLE: the best way to understand a loop is to track every "
            "variable on every pass. The worked example prints its own trace.\n\n"
            "PREDICT: what is total after the loop finishes?"
        ),
        "example": (
            "total = 0\n"
            "for i in range(3):\n"
            "    total = total + i\n"
            "    print(f'pass {i}: i={i}, total={total}')\n"
            "\n"
            "count = 3\n"
            "while count > 0:\n"
            "    print('count is', count)\n"
            "    count = count - 1   # Remove this line — why would it never stop?\n"
            "print('Liftoff!')"
        ),
        "example_output": (
            "pass 0: i=0, total=0\n"
            "pass 1: i=1, total=1\n"
            "pass 2: i=2, total=3\n"
            "count is 3\n"
            "count is 2\n"
            "count is 1\n"
            "Liftoff!"
        ),
        "exercise": (
            "Write a loop that prints a trace table for multiplying by 3.\n"
            "For i in range(1, 4), print:\n"
            "  i=1, result=3\n"
            "  i=2, result=6\n"
            "  i=3, result=9"
        ),
        "expected_output": "i=1, result=3\ni=2, result=6\ni=3, result=9",
        "hints": [
            "Use for i in range(1, 4): — range(1, 4) gives 1, 2, 3.",
            "Inside the loop, compute result = i * 3, then print(f'i={i}, result={result}')",
            "Full answer:\nfor i in range(1, 4):\n    result = i * 3\n    print(f'i={i}, result={result}')",
        ],
        "concept_check_q": (
            "In the worked example, what is total after all three passes of the for loop?"
        ),
        "concept_check_a": "3",
        "tweak": (
            "TWEAK CHALLENGE: change range(3) to range(5). "
            "Predict the new total before you run it."
        ),
    },
    {
        "id": "L5",
        "title": "Functions — the vending machine",
        "concept": (
            "A function is a named, reusable machine: coins in (parameters), "
            "snack out (return value).\n\n"
            "THE KEY DIFFERENCE:\n"
            "  return  — sends a value back to whoever called the function.\n"
            "  print() — only shows the value on screen; sends back None.\n\n"
            "PREDICT: what is b after b = double_and_print(4)? "
            "It prints 8, but what does b hold?"
        ),
        "example": (
            "def double(x):\n"
            "    return x * 2          # sends the result BACK\n"
            "\n"
            "def double_and_print(x):\n"
            "    print(x * 2)          # shows it, sends back nothing (None)\n"
            "\n"
            "a = double(4)\n"
            "b = double_and_print(4)  # prints 8 during the call\n"
            "print('a =', a)          # Predict: what is a?\n"
            "print('b =', b)          # Predict: what is b?"
        ),
        "example_output": "8\na = 8\nb = None",
        "exercise": (
            "Write a function greet(name) that RETURNS the string 'Hello, ' + name.\n"
            "Then print greet('SHAPE').\n\n"
            "Expected output: Hello, SHAPE"
        ),
        "expected_output": "Hello, SHAPE",
        "hints": [
            "Define the function: def greet(name):  then indented: return 'Hello, ' + name",
            "Call it after the definition: print(greet('SHAPE'))",
            "Full answer:\ndef greet(name):\n    return 'Hello, ' + name\n\nprint(greet('SHAPE'))",
        ],
        "concept_check_q": (
            "A function uses print(x * 2) instead of return x * 2. "
            "What does  result = that_function(4)  store in result?"
        ),
        "concept_check_a": "None",
        "tweak": (
            "TWEAK CHALLENGE: write a function add(a, b) that returns a + b. "
            "Call it and store the result, then print the result + 10."
        ),
    },
    {
        "id": "L6",
        "title": "Lists — the numbered shelf",
        "concept": (
            "A list stores items in order. Each item has an index starting at 0.\n"
            "  nums[0]  — first item\n"
            "  nums[-1] — last item (shortcut)\n"
            "  len()    — how many items\n"
            "  sum()    — total (numbers only)\n\n"
            "LISTS CAN CHANGE: append() adds to the end, assignment changes in place.\n\n"
            "PREDICT: before append(40), what does nums[3] give? "
            "After append(40), what does nums[3] give?"
        ),
        "example": (
            "nums = [10, 20, 30]\n"
            "for index, value in enumerate(nums):\n"
            "    print(f'index {index} -> {value}')\n"
            "print('len:', len(nums), '| first:', nums[0], '| sum:', sum(nums))\n"
            "\n"
            "nums.append(40)   # lists can change!\n"
            "nums[0] = 99\n"
            "print(nums)\n"
            "print('last item:', nums[-1])"
        ),
        "example_output": (
            "index 0 -> 10\n"
            "index 1 -> 20\n"
            "index 2 -> 30\n"
            "len: 3 | first: 10 | sum: 60\n"
            "[99, 20, 30, 40]\n"
            "last item: 40"
        ),
        "exercise": (
            "Create a list scores = [85, 92, 78, 95, 60].\n"
            "Print the number of scores, the highest, and the total.\n\n"
            "Expected output:\n"
            "count: 5\n"
            "highest: 95\n"
            "total: 410"
        ),
        "expected_output": "count: 5\nhighest: 95\ntotal: 410",
        "hints": [
            "len(scores) gives count, max(scores) gives highest, sum(scores) gives total.",
            "Use three separate print statements:\nprint('count:', len(scores))\nprint('highest:', max(scores))\nprint('total:', sum(scores))",
            "Full answer:\nscores = [85, 92, 78, 95, 60]\nprint('count:', len(scores))\nprint('highest:', max(scores))\nprint('total:', sum(scores))",
        ],
        "concept_check_q": (
            "nums = [10, 20, 30]. What does nums[0] give, and what does nums[-1] give?"
        ),
        "concept_check_a": "nums[0] gives 10, nums[-1] gives 30",
        "tweak": (
            "TWEAK CHALLENGE: add scores.sort() before printing. "
            "What order does the list print in now? What does scores[0] give after sorting?"
        ),
    },
]

# 5-question pre/post assessment (same questions both times, so change is measurable).
ASSESSMENT = [
    {"q": "What does print('Hi') output?", "options": ["Hi", "print", "'Hi'", "Nothing"], "answer": "Hi"},
    {"q": "What is the type of 42 in Python?", "options": ["str", "float", "int", "bool"], "answer": "int"},
    {"q": "x = 7. What does this print? if x > 5: print('big') else: print('small')", "options": ["small", "big", "7", "Error"], "answer": "big"},
    {"q": "How many times does for i in range(3): print(i) print?", "options": ["2", "3", "4", "0"], "answer": "3"},
    {"q": "def double(n): return n * 2 — what is double(4)?", "options": ["4", "6", "8", "n * 2"], "answer": "8"},
]

TEAM = [
    {"first": "Michael Rivas",    "full_name": "Michael Rivas",        "role": "Integration and Project Coordination"},
    {"first": "Cherluk Sumdin",   "full_name": "Cherluk Sumdin",       "role": "Learning Design and Instructional Experience"},
    {"first": "Olubukola Kukoyi", "full_name": "Olubukola Kukoyi",     "role": "Agent Behavior and Interaction Engineering"},
    {"first": "Taki Eddine Boubekri", "full_name": "Taki Eddine Boubekri", "role": "Evaluation, Testing, and Learning Analytics"},
]
MEMBER_NAMES = [m["first"] for m in TEAM]

CONTRIBUTION_FIELDS = ["member", "full_name", "date", "workstream", "category",
                       "task", "contribution", "evidence", "evidence_link",
                       "decisions", "challenges", "outcome", "reflection"]
CATEGORIES = ["Design", "Coding", "Testing", "Reflection"]


def get_lesson(lesson_id):
    for lesson in LESSONS:
        if lesson["id"] == lesson_id:
            return lesson
    return LESSONS[0]


def get_resource(title):
    for r in RESOURCES:
        if r["title"] == title:
            return r
    return None


def init_db(db_path=DB_PATH):
    """Create shape.db and all tables if they do not exist. Safe to re-run."""
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS learners
        (learner_id TEXT PRIMARY KEY, created TEXT, last_lesson TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS attempts
        (id INTEGER PRIMARY KEY AUTOINCREMENT, learner_id TEXT, lesson_id TEXT,
         code TEXT, passed INTEGER, hints_used INTEGER, reward REAL,
         strategy TEXT, created TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS lessons_done
        (learner_id TEXT, lesson_id TEXT, completed TEXT,
         PRIMARY KEY (learner_id, lesson_id))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS contributions
        (id INTEGER PRIMARY KEY AUTOINCREMENT, member TEXT, full_name TEXT,
         date TEXT, workstream TEXT, category TEXT, task TEXT, contribution TEXT,
         evidence TEXT, evidence_link TEXT, decisions TEXT, challenges TEXT,
         outcome TEXT, reflection TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS policy_state
        (strategy TEXT PRIMARY KEY, q REAL, updated TEXT)""")
    con.commit()
    con.close()
    return db_path


def record_attempt(db_path, learner_id, lesson_id, code, passed, hints_used, reward, strategy):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("INSERT OR IGNORE INTO learners VALUES (?,?,?)",
                (learner_id, date.today().isoformat(), lesson_id))
    cur.execute("""INSERT INTO attempts
        (learner_id, lesson_id, code, passed, hints_used, reward, strategy, created)
        VALUES (?,?,?,?,?,?,?,?)""",
                (learner_id, lesson_id, code, 1 if passed else 0, hints_used,
                 reward, strategy, date.today().isoformat()))
    if passed:
        cur.execute("INSERT OR IGNORE INTO lessons_done VALUES (?,?,?)",
                    (learner_id, lesson_id, date.today().isoformat()))
    con.commit()
    con.close()


def get_attempts(db_path, learner_id=None):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    if learner_id:
        cur.execute("SELECT * FROM attempts WHERE learner_id=? ORDER BY id", (learner_id,))
    else:
        cur.execute("SELECT * FROM attempts ORDER BY id")
    rows = [dict(r) for r in cur.fetchall()]
    con.close()
    return rows


def progress_summary(db_path, learner_id):
    attempts = get_attempts(db_path, learner_id)
    if not attempts:
        return {"attempts": 0, "correct": 0, "accuracy": 0.0, "hints": 0,
                "lessons_done": 0, "total_reward": 0.0}
    correct = sum(a["passed"] for a in attempts)
    return {"attempts": len(attempts), "correct": correct,
            "accuracy": round(100.0 * correct / len(attempts), 1),
            "hints": sum(a["hints_used"] for a in attempts),
            "lessons_done": len({a["lesson_id"] for a in attempts if a["passed"]}),
            "total_reward": round(sum(a["reward"] for a in attempts), 1)}


def save_contribution(db_path, record):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cols = [c for c in CONTRIBUTION_FIELDS if c in record]
    vals = [record.get(c, "") for c in cols]
    cur.execute(f"INSERT INTO contributions ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", vals)
    con.commit()
    row_id = cur.lastrowid
    con.close()
    return row_id


def get_contributions(db_path, member=None):
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    if member:
        cur.execute("SELECT * FROM contributions WHERE member=? ORDER BY id", (member,))
    else:
        cur.execute("SELECT * FROM contributions ORDER BY id")
    rows = [dict(r) for r in cur.fetchall()]
    con.close()
    return rows


def save_policy(db_path, q_table):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    for strategy, q in q_table.items():
        cur.execute("INSERT OR REPLACE INTO policy_state VALUES (?,?,?)",
                    (strategy, float(q), date.today().isoformat()))
    con.commit()
    con.close()


def load_policy(db_path, defaults):
    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("SELECT strategy, q FROM policy_state")
    loaded = dict(cur.fetchall())
    con.close()
    out = dict(defaults)
    out.update({k: float(v) for k, v in loaded.items() if k in out})
    return out


def to_json(obj):
    return json.dumps(obj, indent=2)

# ---------------------------------------------------------------------------
# Episodic memory tables — added to init_db below
# ---------------------------------------------------------------------------

_EPISODES_DDL = """
CREATE TABLE IF NOT EXISTS episodes (
    episode_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT    NOT NULL,
    learner_id      TEXT    NOT NULL,
    turn_number     INTEGER NOT NULL,
    episode_type    TEXT    NOT NULL,
    subject         TEXT    NOT NULL,
    content         TEXT    NOT NULL,
    salience        REAL    NOT NULL DEFAULT 0.5,
    confidence      TEXT    NOT NULL DEFAULT 'medium',
    contradiction_of INTEGER,
    superseded      INTEGER NOT NULL DEFAULT 0,
    replayed        INTEGER NOT NULL DEFAULT 0,
    timestamp       TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS distilled_memory (
    memory_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id      TEXT    NOT NULL,
    subject         TEXT    NOT NULL,
    content         TEXT    NOT NULL,
    source_ids      TEXT    NOT NULL DEFAULT '[]',
    confidence      TEXT    NOT NULL DEFAULT 'high',
    consolidated_at TEXT    NOT NULL,
    updated_at      TEXT    NOT NULL,
    UNIQUE(learner_id, subject)
);
"""

_TYPE_SALIENCE = {
    "correction": 1.0, "fact": 0.7, "preference": 0.8,
    "skill": 0.75,     "distractor": 0.1,
}
_REPLAY_THRESHOLD = 0.4
_PRUNE_CEILING    = 0.2


def _ensure_memory_tables(db_path):
    con = sqlite3.connect(db_path)
    con.executescript(_EPISODES_DDL)
    con.close()


def log_episode(session_id, learner_id, turn_number, episode_type,
                subject, content, salience=None, confidence="medium",
                db_path=DB_PATH):
    """Persist one conversational turn as an episode. Returns episode_id."""
    _ensure_memory_tables(db_path)
    sal = (max(0.0, min(1.0, salience)) if salience is not None
           else _TYPE_SALIENCE.get(episode_type, 0.5))
    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    contradiction_of = None

    if episode_type == "correction":
        prior = con.execute(
            "SELECT episode_id FROM episodes "
            "WHERE learner_id=? AND subject=? AND superseded=0 "
            "ORDER BY episode_id DESC LIMIT 1",
            (learner_id, subject),
        ).fetchone()
        if prior:
            contradiction_of = prior["episode_id"]
            con.execute(
                "UPDATE episodes SET superseded=1 WHERE learner_id=? AND subject=?",
                (learner_id, subject),
            )

    cur = con.execute(
        """INSERT INTO episodes
           (session_id, learner_id, turn_number, episode_type,
            subject, content, salience, confidence,
            contradiction_of, superseded, replayed, timestamp)
           VALUES (?,?,?,?,?,?,?,?,?,0,0,?)""",
        (session_id, learner_id, turn_number, episode_type,
         subject, content, sal, confidence, contradiction_of, now),
    )
    episode_id = cur.lastrowid
    con.commit()
    con.close()
    return episode_id


def get_active_episodes(learner_id, min_salience=0.0, db_path=DB_PATH):
    """Non-superseded episodes for a learner, ordered by salience desc."""
    _ensure_memory_tables(db_path)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT * FROM episodes "
        "WHERE learner_id=? AND superseded=0 AND salience>=? "
        "ORDER BY salience DESC, timestamp DESC",
        (learner_id, min_salience),
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def get_distilled_memory(learner_id, db_path=DB_PATH):
    """Consolidated memory entries for a learner, newest first."""
    _ensure_memory_tables(db_path)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT * FROM distilled_memory WHERE learner_id=? ORDER BY updated_at DESC",
        (learner_id,),
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


def run_consolidation(learner_id, db_path=DB_PATH):
    """Sleep-phase consolidation: score → filter → replay → prune.
    Returns { distilled_count, replayed_count, pruned_count, subjects }."""
    _ensure_memory_tables(db_path)
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    all_eps = [dict(r) for r in con.execute(
        "SELECT * FROM episodes WHERE learner_id=? AND replayed=0 "
        "ORDER BY salience DESC, timestamp ASC", (learner_id,),
    ).fetchall()]
    con.close()

    high_value, ephemeral_ids = [], []
    for ep in all_eps:
        if ep["superseded"] == 1 or ep["salience"] < _PRUNE_CEILING:
            ephemeral_ids.append(ep["episode_id"])
        elif ep["salience"] >= _REPLAY_THRESHOLD:
            high_value.append(ep)

    subject_map = {}
    for ep in high_value:
        s = ep["subject"]
        if s not in subject_map or ep["timestamp"] > subject_map[s]["timestamp"]:
            subject_map[s] = ep

    now = datetime.now(timezone.utc).isoformat()
    con = sqlite3.connect(db_path)
    for subj, ep in subject_map.items():
        conf = ("high" if ep["episode_type"] == "correction" or ep["confidence"] == "high"
                else ("low" if ep["salience"] < 0.35 or ep["confidence"] == "low"
                      else "medium"))
        con.execute(
            """INSERT INTO distilled_memory
               (learner_id, subject, content, source_ids, confidence,
                consolidated_at, updated_at)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(learner_id, subject) DO UPDATE SET
                   content=excluded.content, source_ids=excluded.source_ids,
                   confidence=excluded.confidence, updated_at=excluded.updated_at""",
            (learner_id, subj, ep["content"],
             json.dumps([ep["episode_id"]]), conf, now, now),
        )
    done_ids = [ep["episode_id"] for ep in high_value] + ephemeral_ids
    if done_ids:
        ph = ",".join("?" * len(done_ids))
        con.execute(f"UPDATE episodes SET replayed=1 WHERE episode_id IN ({ph})", done_ids)
    con.commit()
    con.close()
    return {
        "distilled_count": len(subject_map),
        "replayed_count":  len([ep for ep in high_value]),
        "pruned_count":    len(ephemeral_ids),
        "subjects":        list(subject_map.keys()),
    }
