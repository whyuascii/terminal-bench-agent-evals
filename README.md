# Terminal Bench & Harbor - Learning Repository

## What is Terminal Bench?

Terminal Bench is a benchmark for evaluating how well AI agents can solve real-world tasks in a Linux terminal. Instead of testing whether an AI can answer trivia or write code in isolation, Terminal Bench drops an agent into a realistic environment (a Docker container) and says: "something is broken, fix it."

The benchmark contains tasks across domains like DevOps, backend engineering, data science, and systems administration. Each task is a self-contained scenario with a broken environment, a description of what's wrong, and automated tests that verify whether the fix actually works.

**Terminal Bench 2.0** is the current version, containing 92 curated tasks that have been validated for solvability and realism.

## What is Harbor?

Harbor is the framework that runs Terminal Bench tasks. Think of it as the test harness. It handles:

- Building Docker containers for each task
- Injecting the AI agent (or a golden solution) into the container
- Running verification tests after the agent finishes
- Reporting scores (pass/fail per task, aggregate statistics)

Harbor is a CLI tool installed via `uv tool install harbor`.

## Why learn this?

1. **Task design** - Understanding how to create realistic, well-scoped debugging scenarios for AI agents
2. **Evaluation methodology** - Learning how agent benchmarks work: isolated environments, automated scoring, reproducibility
3. **DevOps thinking** - Each task is essentially a production incident simulation: something broke, diagnose it, fix it, verify the fix
4. **RL environment design** - Harbor tasks can serve as reinforcement learning environments for training AI agents

## Core concepts

### Task structure

Every Harbor task follows the same pattern:

```
my-task/
├── task.toml              # Configuration (timeouts, resources, metadata)
├── instruction.md         # What the agent sees (the problem description)
├── environment/           # Files baked into the Docker image at /app/
│   ├── Dockerfile         # Container definition
│   └── ...                # Buggy code, configs, data files
├── solution/
│   └── solve.sh           # Golden solution (human-written fix)
└── tests/
    ├── test.sh            # Test runner (installs pytest, runs tests)
    └── test_outputs.py    # Pytest tests that verify the fix
```

### Separation of concerns

- **environment/** - What the agent can see and modify (the "broken production system")
- **solution/** - What the correct fix looks like (never visible to the agent)
- **tests/** - How to verify the fix worked (never visible to the agent)

### Two run modes

| Mode | Command | What happens |
|------|---------|-------------|
| Oracle | `harbor run -p "./task" -a oracle` | Runs your `solve.sh`, then tests. Validates your task works. |
| Agent | `harbor run -p "./task" -a terminus-2 --model groq/... -k 10` | AI agent reads `instruction.md`, tries to fix things, then tests run. |

### Scoring

Tests produce a reward file: `1` for pass, `0` for fail. When running multiple attempts (`-k 10`), Harbor reports the mean success rate across all runs.

## Getting started

### Prerequisites

- Docker installed and running
- Python 3.12
- UV package manager

### Installation

```bash
# Install UV
curl -LsSf https://astral.sh/uv/install.sh | sh

# Create environment
uv init
uv venv --python 3.12
source .venv/bin/activate

# Install Harbor
uv tool install harbor

# Verify
harbor --version
```

### LLM setup (for agent runs)

```bash
# Create account at console.groq.com and get an API key
export GROQ_API_KEY="your_key_here"
```

## Example

See [simple-task/](./simple-task/) for a complete walkthrough of a basic task with detailed explanations of every component.

## Project structure

```
.
├── README.md                    # This file
├── BRAINSTORM_HARD_TASK.md      # Design doc for the actual submission task
├── simple-task/                 # Learning example (broken log parser)
└── ...                          # Submission task (to be built)
```

## Resources

- [Harbor Framework Docs](https://harborframework.com/docs/)
- [Terminal Bench 2.0 Tasks](https://github.com/harbor-framework/terminal-bench-2)
- [Harbor GitHub](https://github.com/laude-institute/harbor)
- [Harbor on PyPI](https://pypi.org/project/harbor/)
