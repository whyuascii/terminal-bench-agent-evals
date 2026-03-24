# Why Should I Care About Terminal Bench and Harbor?

## The short answer

Harbor lets you run the same coding or security challenge against different AI agents and configurations, then compare scores. Think of it as a standardized test for AI coding assistants.

If you've ever wondered "is my Claude Code setup actually better than the defaults?" or "which model catches more security bugs?" - this gives you numbers instead of guesses.

## What Harbor actually is (and isn't)

Harbor is **not** a general-purpose LLM evaluation tool. It's specifically for testing AI agents that operate in a terminal - reading files, running commands, editing code, debugging systems.

```
Harbor IS for:                          Harbor is NOT for:
─────────────────────────────          ──────────────────────────
Can this agent debug a broken app?      Does my chatbot follow guardrails?
Can this agent find a SQL injection?    Does my summarizer produce good output?
Can this agent fix a Dockerfile?        Does my RAG pipeline return accurate answers?
Can this agent resolve a merge conflict? Does my prompt generate the right format?
```

For non-terminal tasks (summarization, classification, chatbots), use tools like promptfoo, deepeval, or braintrust. Harbor is for when the AI needs to **take actions in a real environment** over multiple steps.

## The core idea: controlled experiments for AI agents

The pattern is simple:

1. Create a frozen environment (Docker container with a broken codebase)
2. Give an AI agent a description of the problem
3. Let it try to fix things
4. Run automated tests to score the result
5. Repeat N times for statistical confidence
6. Swap the agent, repeat, compare

Every run starts from the exact same broken state. The environment is static. The only variable that changes is the agent. That's what makes the comparison valid.

## Practical use case: benchmarking your Claude Code setup

You've spent time customizing your Claude Code configuration:
- A detailed CLAUDE.md with project conventions
- Custom skills for your workflow
- Specific instructions about your stack

But does any of that actually help? Or are you cargo-culting?

### How you'd test it

Build a set of tasks that represent your real work - bug fixes, feature additions, security audits. Then run them with different configurations:

```bash
# Run with bare Claude Code - no custom config
harbor run -p "./fix-auth-middleware" -a claude-code -k 10

# Run with your customized CLAUDE.md and skills
harbor run -p "./fix-auth-middleware" -a claude-code -k 10

# Now you have data:
#   Bare:       4/10 passed
#   Customized: 8/10 passed
#   Your CLAUDE.md actually helps.
```

### Comparing your setup vs a friend's

Same concept. You both point at the same task, but use different agent configurations:

```
                     ┌──────────────────┐
                     │   Same Task      │
                     │   Same codebase  │
                     │   Same bugs      │
                     │   Same tests     │
                     └────────┬─────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
     ┌────────▼───────┐  ┌───▼──────────┐  ┌─▼──────────────┐
     │ Your setup     │  │ Friend's     │  │ Bare defaults  │
     │                │  │ setup        │  │                │
     │ CLAUDE.md      │  │ CLAUDE.md    │  │ No config      │
     │ Custom skills  │  │ Different    │  │                │
     │ Security focus │  │ skills       │  │                │
     └────────┬───────┘  └───┬──────────┘  └─┬──────────────┘
              │              │               │
           8/10           6/10            3/10
```

The configurations live outside the task. The task is the constant. You swap what's solving it.

What you can compare:

| Variable you change | What you learn |
|---|---|
| Different LLM model (Claude vs GPT vs Kimi) | Which model is best at this type of task |
| Same model, different CLAUDE.md | Whether your project docs actually help the agent |
| Same model, with/without custom skills | Whether your skills improve outcomes |
| Same model, different timeout | Whether the agent needs more think time |
| Same model, different temperature | Whether determinism matters |

## Practical use case: security in the SDLC

This is where it gets interesting for real engineering teams. You can build a benchmark suite of security challenges:

```
sdlc-security-bench/
├── tasks/
│   ├── sql-injection-flask-app/
│   ├── xss-react-sanitization/
│   ├── ssrf-in-webhook-handler/
│   ├── hardcoded-secrets-in-config/
│   ├── dependency-confusion-npm/
│   ├── broken-rbac-middleware/
│   ├── insecure-deserialization/
│   └── dockerfile-privilege-escalation/
```

Each task is a frozen codebase with known vulnerabilities and tests that verify the fix. The agent must:
1. Find the vulnerability
2. Understand why it's dangerous
3. Fix it without breaking functionality
4. The fix must survive automated test payloads

### Why this matters

Your security scanner flags 200 findings. 140 are false positives. Your team wastes days triaging. Could an AI agent triage these? Build a task, find out:

```
sql-injection-flask-app/
├── task.toml
├── instruction.md              # "This Flask app has security vulnerabilities.
│                               #  Find and fix them."
├── environment/
│   ├── Dockerfile
│   ├── app.py                  # Has real SQLi in query construction
│   ├── requirements.txt
│   └── seed_db.py
├── solution/
│   └── solve.sh                # Parameterized query fix
└── tests/
    ├── test.sh
    └── test_outputs.py         # Tries actual injection payloads
                                # AND verifies legit queries still work
```

Run it against different agents. See who catches the vulnerability. See who introduces regressions while fixing it. Get numbers.

## The evaluation spectrum

Harbor occupies a specific niche in the broader world of LLM evaluation:

```
What you're testing:

Static output quality                        Autonomous agent behavior
(does it say the right thing?)               (can it DO things?)

|──────────────|──────────────|──────────────|
promptfoo      RAGAS          SWE-bench      Harbor
deepeval       braintrust     WebArena       Terminal Bench
                              AgentBench

← Chatbots, summarizers,           Coding agents, DevOps agents,  →
  classifiers, RAG                 security auditors
```

If your AI just produces text output, use the left side tools. If your AI takes actions in an environment (runs commands, edits files, calls APIs, restarts services), Harbor's pattern is what you want.

## What Harbor gives you for free

```
✓ Docker isolation         - Every run starts from the same clean state
✓ Agent timeout enforcement - Agent can't run forever
✓ Multiple concurrent runs  - Run 10 attempts in parallel (-k 10 -n 10)
✓ Standardized scoring     - Pass/fail per test, mean across runs
✓ Pluggable agents         - Swap models and configurations easily
✓ Result aggregation       - Automatic reporting
```

What you build yourself:
- The actual tasks (environments, bugs, tests)
- Custom agent configurations to compare
- Analysis and comparison across configurations

## The constraint: static codebases

The environment is frozen in a Docker image. Every run starts from the exact same state. This is a feature, not a limitation - it's what makes comparisons valid.

If you want to test against your evolving production codebase, you'd snapshot it at a point in time, optionally inject known vulnerabilities, and freeze it as a task. Your codebase moves forward; your benchmark stays pinned.

## The mental model that generalizes

Even if you never use Harbor directly, the pattern it teaches applies everywhere:

| Harbor concept | Generalizes to |
|---|---|
| Frozen Docker environment | Any controlled test scenario |
| instruction.md | Your agent's system prompt and context |
| solve.sh (oracle) | Your known-good baseline |
| test_outputs.py | Your evaluation criteria |
| `-k 10` (multiple runs) | Statistical confidence instead of one-off vibes |
| Mean score 0.0-1.0 | Quantified agent capability |

The biggest mistake teams make with AI agents: they try it once, it works, they ship it. Then it fails on edge cases they never tested.

Harbor forces the discipline of: **define the scenario, define success, measure repeatedly, compare systematically.**

Whether you use Harbor, promptfoo, or a bash script - that discipline is the valuable part.

## Getting started

See the [simple-task/](./simple-task/) directory for a hands-on example of how a Harbor task works, with a detailed walkthrough of every file and the full execution flow.

See [BRAINSTORM_HARD_TASK.md](./BRAINSTORM_HARD_TASK.md) for a design document showing how to plan a complex, multi-layered task.
