# Simple Task: Fix the Broken Log Analyzer

A learning example that demonstrates every component of a Harbor task. This task has 3 intentional bugs in a Python log parser that need to be found and fixed.

## The scenario

A Python script (`log_analyzer.py`) is supposed to parse an nginx access log and produce a JSON report with request statistics. The script has 3 bugs. An AI agent (or the golden solution) must find and fix them.

## File-by-file breakdown

### task.toml - Task configuration

```toml
[environment.runtime]
python = "3.12"
```

This tells Harbor what runtime the task needs. It also defines resource limits (CPU, memory, storage), timeouts for the agent and verifier, and metadata about the task.

Timeouts matter: if your solution or the agent takes longer than `timeout_sec`, the run is killed and scored as 0.

### instruction.md - The agent's prompt

This is the only guidance the AI agent receives. It describes:
- What the script should do
- What the expected output format looks like
- How to run the script

The key rule: **be descriptive about the goal, but never reveal the fix.** Say "the script has bugs" not "change parts[9] to parts[8]."

### environment/ - The Docker world

Everything in this directory gets copied into `/app/` inside the Docker container. This is what the agent can see and modify.

#### Dockerfile

```dockerfile
FROM ubuntu:24.04
RUN apt-get update && apt-get install -y python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY * /app/
```

This builds the container image. Key points:
- Start from a base OS image
- Install only what the task needs (python3 here)
- Copy environment files into `/app/`
- Never include solution or test files here

#### log_analyzer.py (the buggy code)

This is what the agent must fix. It contains 3 bugs:

**Bug 1 - Wrong array index (line 16):**
```python
status = parts[9]  # Extract the HTTP status code
```

A nginx log line split by whitespace looks like:
```
192.168.1.1 - - [01/Jan/2024:10:00:00 +0000] "GET /index.html HTTP/1.1" 200 1234 "-" "Mozilla/5.0"
parts[0]    [1][2][3]              [4]     [5] [6]         [7]        [8] [9]  [10] [11]
```

`parts[8]` is the status code (`200`), but the code uses `parts[9]` which is the response size (`1234`). Classic off-by-one.

**Bug 2 - Sort direction (line 23):**
```python
sorted_ips = sorted(ip_counts.items(), key=lambda x: x[1])
```

Python's `sorted()` defaults to ascending order. Taking `[:3]` gives the 3 **least** requested IPs. The fix is adding `reverse=True` to get the top 3.

**Bug 3 - Wrong output path (line 32):**
```python
with open("/tmp/report.json", "w") as f:
```

The function signature accepts `output_path` and gets called with `/app/report.json`, but the hardcoded path writes to `/tmp/report.json`. The tests look for the file at `/app/report.json`.

#### access.log (the data)

10 nginx access log entries with 4 unique IPs and 5 different status codes. Small enough to reason about manually, which makes debugging straightforward.

### solution/solve.sh - The golden solution

This is the human-written fix. Harbor runs this in **oracle mode** to validate your task works before testing it with an AI agent.

```bash
#!/bin/bash
# Fix Bug 1: parts[9] -> parts[8]
sed -i 's/parts\[9\]/parts[8]/' /app/log_analyzer.py

# Fix Bug 2: add reverse=True
sed -i 's/key=lambda x: x\[1\])/key=lambda x: x[1], reverse=True)/' /app/log_analyzer.py

# Fix Bug 3: /tmp/report.json -> /app/report.json
sed -i 's|/tmp/report.json|/app/report.json|' /app/log_analyzer.py

# Run the fixed script
python3 /app/log_analyzer.py
```

The solution uses `sed` for surgical text replacements. It doesn't need to be elegant. It just needs to be deterministic and correct. You could also write a Python script that rewrites the file, or any other approach.

Important: `solve.sh` must also **run** the fixed code, not just patch it. The tests check outputs, not source code.

### tests/test.sh - Test runner (don't modify)

This is the Harbor-standard test runner. It:
1. Installs `curl` and `uv`
2. Runs `pytest` via `uvx` with the CTRF reporting plugin
3. Writes `1` to `/logs/verifier/reward.txt` if all tests pass, `0` otherwise

You generally don't touch this file. It's scaffolded by `harbor tasks init`.

### tests/test_outputs.py - Your verification logic

5 pytest functions that check the output:

| Test | What it verifies |
|------|-----------------|
| `test_report_file_exists` | `/app/report.json` was created (catches Bug 3) |
| `test_report_is_valid_json` | File is parseable JSON with expected keys |
| `test_total_requests` | Counted all 10 log entries |
| `test_status_code_counts` | Status codes are correct: 200x6, 302x1, etc. (catches Bug 1) |
| `test_top_3_ips_correct` | Top 3 IPs in descending order (catches Bug 2) |

The tests are **functional** - they verify the output, not the implementation. An AI agent could completely rewrite `log_analyzer.py` from scratch and still pass, as long as the output is correct.

## How Harbor runs it

### The full execution flow

```
harbor run -p "./simple-task" -a oracle
  |
  |  BUILD PHASE
  |  ├── Read environment/Dockerfile
  |  ├── docker build (Ubuntu + python3)
  |  └── COPY environment/* into /app/
  |
  |  AGENT/ORACLE PHASE
  |  ├── Mount solution/solve.sh at /solution/solve.sh
  |  ├── Run /solution/solve.sh inside the container
  |  │   ├── sed patches fix the 3 bugs
  |  │   └── python3 /app/log_analyzer.py creates /app/report.json
  |  └── Container state is preserved for testing
  |
  |  VERIFICATION PHASE
  |  ├── Mount tests/* at /tests/
  |  ├── Run /tests/test.sh
  |  │   ├── Install pytest via uvx
  |  │   ├── Run /tests/test_outputs.py
  |  │   │   ├── test_report_file_exists      ✓
  |  │   │   ├── test_report_is_valid_json    ✓
  |  │   │   ├── test_total_requests          ✓
  |  │   │   ├── test_status_code_counts      ✓
  |  │   │   └── test_top_3_ips_correct       ✓
  |  │   └── Write "1" to /logs/verifier/reward.txt
  |  └── Harbor reads reward.txt → score = 1.0
  |
  └── Report: Mean = 1.000
```

### What the container filesystem looks like at runtime

```
/
├── app/                          ← Built into image from environment/
│   ├── log_analyzer.py           ← The buggy script (agent modifies this)
│   ├── access.log                ← Input data
│   └── report.json               ← Created after script runs successfully
├── solution/                     ← Mounted at runtime (oracle mode only)
│   └── solve.sh
├── tests/                        ← Mounted at runtime (verification phase)
│   ├── test.sh
│   └── test_outputs.py
└── logs/
    └── verifier/
        ├── reward.txt            ← "1" or "0" (the final score)
        └── ctrf.json             ← Detailed test report
```

The agent **never sees** `/solution/` or `/tests/`. It only has access to `/app/` and the `instruction.md` content.

### Oracle mode vs Agent mode

In **oracle mode** (`-a oracle`):
- Harbor runs `solve.sh` directly
- Used to validate your task is solvable
- Should always score 1.0 if your task is correct

In **agent mode** (`-a terminus-2`):
- An AI agent receives `instruction.md` as its prompt
- The agent gets terminal access to the container
- It reads files, runs commands, edits code - whatever it decides to do
- After the agent timeout, tests run against whatever state the agent left

## Running the task

### Step 1: Validate with oracle (run from the project root, NOT from inside simple-task/)

```bash
harbor run -p "./simple-task" -a oracle
```

Expected output:
```
        oracle on adhoc
┏━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━┓
┃ Metric              ┃ Value  ┃
┡━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━┩
│ Mean                │ 1.000  │
│ Reward Distribution │        │
│   reward = 1.0      │ 1      │
└─────────────────────┴────────┘
```

If you get `Mean: 0.000`, check the logs in `jobs/<timestamp>/<task>/verifier/test-stdout.txt` to see which tests failed and why.

### Step 2: Test with an AI agent

```bash
# Quick test (1 attempt)
harbor run -p "./simple-task" -a terminus-2 --model groq/moonshotai/kimi-k2-instruct-0905 -k 1

# Full evaluation (10 attempts, 10 concurrent)
harbor run -p "./simple-task" -a terminus-2 --model groq/moonshotai/kimi-k2-instruct-0905 -k 10 -n 10
```

The `-k` flag controls how many times the agent attempts the task. The `-n` flag controls concurrency. For difficulty calibration, the take-home requires `-k 10`.

### Debugging a failed run

Logs are saved under `jobs/<timestamp>/<task-name>/`:

```bash
# See test output (what passed/failed and why)
cat jobs/<timestamp>/<task>/verifier/test-stdout.txt

# See agent actions (what the AI tried)
cat jobs/<timestamp>/<task>/agent/*.log

# See the overall trial result
cat jobs/<timestamp>/<task>/result.json
```

## Key takeaways for building your own tasks

1. **Test outputs, not implementation** - Your tests should verify the end result, not check if a specific line was changed
2. **instruction.md describes the goal, not the steps** - "Fix the build" not "Change line 42 to..."
3. **The environment should look realistic** - Real file names, real log formats, no "FIXME" comments pointing at the answer
4. **solve.sh must produce the output** - Don't just patch code, also run it
5. **Run oracle first, always** - If oracle fails, your task is broken regardless of how good the AI agent is
6. **Pin your versions** - Use exact package versions in Dockerfile and requirements.txt for reproducibility
