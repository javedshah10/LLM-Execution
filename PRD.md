# PRD — CLI Task Specialist Agent
**Version:** 1.0  
**Status:** Ready for Development  
**Author:** Javed  
**Purpose:** Personal use → Open Source  

---

## 1. What Is This?

A focused Python-based execution controller that wraps AI-powered CLIs (Claude Code CLI, Codex CLI) so they can be driven autonomously by a main AI orchestrator (Gemini 2.5 Flash or similar).

**Simple flow:**
```
Main Agent → CLI Task Specialist → Claude Code / Codex CLI → Clean result
```

The CLI Task Specialist is **not** a replacement for Claude Code or Codex. It is the control layer between a main orchestrator and those tools. It handles the parts they were not designed for: programmatic prompt handling, token compression, and safe autonomous execution.

---

## 2. Problem Being Solved

AI CLI tools (Claude Code, Codex) are powerful but designed for humans in front of a terminal. When plugged into an automated agentic loop, three problems surface:

1. **Interactive blockers** — CLIs pause and ask for human approval (`y/N`, `Select option:`, `Overwrite?`). In automation, these hang indefinitely.
2. **Token exhaustion** — Raw `stdout` from CLIs is extremely verbose. Feeding it back to an LLM continuously burns the token budget and increases latency.
3. **Unsafe delegation** — Without a control layer, the main agent has no way to enforce command safety policies or recover from hung processes.

---

## 3. Goals

| Goal | Description |
|------|-------------|
| Automate interactive prompts | Detect and respond to known CLI prompts without human input |
| Compress output | Extract only the final result summary; discard execution noise |
| Inject strict personas | Pre-prompt the CLI to behave headlessly and structure its output |
| Enforce safety | Block destructive commands, apply timeouts, run inside a Docker sandbox |
| Clean delegation | Return a minimal, clean result string to the main agent |

---

## 4. Non-Goals (v1)

- No GUI or web interface
- No support for CLIs other than Claude Code and Codex in v1
- No distributed execution or multi-task parallelism
- No persistent memory or session history across tasks
- No cloud deployment — local execution only in v1

---

## 5. Architecture

### 5.1 Core Stack

- **Language:** Python 3.10+
- **PTY Handler:** `pexpect` (pseudo-terminal — required for TTY-based CLIs)
- **Sandbox:** Docker (restricted container)
- **Logging:** Python `logging` module, structured JSON output

### 5.2 Component Flow

```
┌─────────────────────────────────────────────────┐
│                  Main Agent                      │
│         (Gemini 2.5 Flash / Orchestrator)        │
└───────────────────┬─────────────────────────────┘
                    │ Delegated task (plain text goal)
                    ▼
┌─────────────────────────────────────────────────┐
│            CLI Task Specialist                   │
│                                                  │
│  1. Receives task from main agent                │
│  2. Injects pre-prompt persona                   │
│  3. Spawns CLI via pexpect inside Docker         │
│  4. Monitors stdout stream                       │
│  5. Auto-responds to known prompts               │
│  6. Enforces timeout                             │
│  7. Extracts summary from output                 │
│  8. Returns clean result to main agent           │
└───────────────────┬─────────────────────────────┘
                    │ Spawns subprocess (inside Docker)
                    ▼
┌─────────────────────────────────────────────────┐
│         Claude Code CLI / Codex CLI              │
└─────────────────────────────────────────────────┘
```

---

## 6. Functional Requirements

### FR1 — Interactive Prompt Handling

The system must detect and respond to known CLI prompts using `pexpect`. The prompt pattern list is hardcoded in v1 (not a config file).

**Known patterns to handle (v1 hardcoded list):**

| Pattern (regex) | Auto-response |
|-----------------|---------------|
| `Do you want to run this command\?` | `y` |
| `\[y/N\]` | `y` |
| `\[Y/n\]` | `y` |
| `Overwrite\?` | `n` (safe default — do not overwrite) |
| `Select option:` | `1` (first option — safe default) |
| `Are you sure\?` | `y` |

**Fallback behavior:** If an unrecognized prompt hangs for more than 10 seconds, the process is terminated and the main agent is notified with: `UNHANDLED_PROMPT — task aborted after timeout`.

**Implementation sketch:**

```python
import pexpect

def run_cli_task(goal: str) -> str:
    prompt = build_preprompt(goal)
    child = pexpect.spawn(f'claude "{prompt}"', timeout=300)
    
    patterns = [
        r'Do you want to run this command\?',
        r'\[y/N\]',
        r'\[Y/n\]',
        r'Overwrite\?',
        r'Select option:',
        r'Are you sure\?',
        r'<FINAL_OUTPUT>',
        pexpect.EOF,
        pexpect.TIMEOUT,
    ]
    
    while True:
        index = child.expect(patterns, timeout=10)
        if index in (0, 1, 2, 5):   # yes prompts
            child.sendline('y')
        elif index == 3:              # overwrite — default no
            child.sendline('n')
        elif index == 4:              # select — default first
            child.sendline('1')
        elif index == 6:              # found output marker
            break
        elif index in (7, 8):         # EOF or timeout
            break
    
    return extract_output(child.before)
```

---

### FR2 — Pre-Prompt Persona Injection

Before spawning the CLI, the Specialist prepends a strict system persona to the task. This instructs the CLI to behave headlessly and format its output predictably.

**Injected persona template:**

```
You are running in a fully automated headless environment. 
No human is present. 
Execute the following task completely. 
Suppress all conversational text, progress commentary, and intermediate steps. 
When finished, output your final result inside <FINAL_OUTPUT> XML tags only. 
Nothing outside those tags will be read.

TASK: {user_goal}
```

---

### FR3 — Token Saver (Output Extraction)

The raw `stdout` is never passed to the main agent. Instead:

1. Parse the full output buffer for `<FINAL_OUTPUT>...</FINAL_OUTPUT>` tags.
2. If found: return only the content inside those tags.
3. If not found: fall back to extracting text after `=== SUMMARY ===` (secondary marker).
4. If neither found: return a minimal exit status string: `TASK_COMPLETE — exit code 0` or `TASK_FAILED — exit code {n}`.

**Extraction function:**

```python
import re

def extract_output(raw: str) -> str:
    # Primary: XML tags
    match = re.search(r'<FINAL_OUTPUT>(.*?)</FINAL_OUTPUT>', raw, re.DOTALL)
    if match:
        return match.group(1).strip()
    
    # Secondary: summary marker
    if '=== SUMMARY ===' in raw:
        return raw.split('=== SUMMARY ===')[-1].strip()
    
    # Fallback: exit code only
    return 'TASK_COMPLETE — no structured output found'
```

---

### FR4 — Timeout and Safety Guardrails

| Guardrail | Implementation |
|-----------|----------------|
| Global task timeout | 300 seconds per task (hard kill via `pexpect.TIMEOUT`) |
| Unrecognized prompt timeout | 10 seconds before abort |
| Command blocklist | Block `rm -rf`, `dd if=`, `mkfs`, `chmod 777 /`, `:(){ :\|:& };:` and similar |
| Docker sandbox | All CLI execution inside a restricted Docker container (no network by default, read-only filesystem except `/workspace`) |

**Blocklist check (runs before CLI spawn):**

```python
BLOCKLIST = ['rm -rf /', 'dd if=', 'mkfs', ':(){ :|:& };:']

def is_safe_task(goal: str) -> bool:
    return not any(bad in goal for bad in BLOCKLIST)
```

If `is_safe_task` returns `False`, the task is rejected immediately and the main agent receives: `TASK_REJECTED — blocked command detected`.

---

### FR5 — Logging

Every task execution must produce a structured log entry:

```json
{
  "task_id": "uuid",
  "timestamp": "ISO8601",
  "goal_summary": "first 100 chars of goal",
  "cli_used": "claude_code | codex",
  "prompts_handled": ["[y/N]", "Do you want to run..."],
  "exit_code": 0,
  "output_method": "xml_tags | summary_marker | fallback",
  "token_estimate_saved": 1240,
  "duration_seconds": 47
}
```

Logs are written to `./logs/cli_specialist.jsonl` (append mode).

---

## 7. Build Phases

### Phase 1 — Core Execution Engine *(Build this first)*

**Deliverables:**
- `cli_specialist.py` — main module
- `pexpect` wrapper with hardcoded prompt patterns
- Pre-prompt persona injection
- Basic XML tag extraction
- 300s global timeout
- Console logging only (no JSON yet)

**Done when:** You can pass a plain-text task string, have it execute inside Claude Code CLI, and get back a clean extracted result — end to end.

---

### Phase 2 — Token Optimization + Safety

**Deliverables:**
- Full output extraction with fallback chain (XML → summary marker → exit code)
- Command blocklist enforcement
- Docker container integration
- Structured JSON logging to file

**Done when:** Raw stdout never reaches the main agent; blocked commands are rejected cleanly; every run produces a log entry.

---

### Phase 3 — Orchestration Integration

**Deliverables:**
- Clean Python API / function interface for the main agent to call
- Error recovery: if task fails, return structured error dict (not an exception)
- Codex CLI support added alongside Claude Code
- README with usage examples

**Done when:** The Gemini 2.5 Flash main agent can call `run_task(goal, cli="claude_code")` and receive a clean result dict in all success and failure scenarios.

---

## 8. API Contract (Phase 3 Target)

The Specialist exposes one function:

```python
def run_task(goal: str, cli: str = "claude_code") -> dict:
    """
    Args:
        goal: Plain text task description
        cli:  "claude_code" | "codex"
    
    Returns:
        {
            "status": "success" | "failed" | "rejected" | "timeout",
            "result": "extracted output string",
            "duration_seconds": 47,
            "prompts_handled": ["[y/N]"],
            "exit_code": 0
        }
    """
```

---

## 9. File Structure

```
cli_task_specialist/
├── cli_specialist.py       # Main module (FR1–FR4)
├── extractor.py            # Output parsing (FR3)
├── safety.py               # Blocklist + Docker wrapper (FR4)
├── logger.py               # Structured JSON logging (FR5)
├── config.py               # Prompt patterns, timeouts, blocklist constants
├── logs/
│   └── cli_specialist.jsonl
├── tests/
│   ├── test_extractor.py
│   ├── test_safety.py
│   └── test_pexpect_mock.py
├── Dockerfile              # Restricted sandbox container
├── requirements.txt        # pexpect, docker-py
└── README.md
```

---

## 10. Known Risks & Mitigations

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Claude Code updates CLI prompt text, breaking regex patterns | Medium | 10s unrecognized prompt timeout → abort + alert. Review patterns on CLI updates. |
| LLM ignores pre-prompt and does not output XML tags | Medium | Fallback chain in FR3 handles this gracefully |
| Docker not available in dev environment | Low | Make Docker optional in Phase 1 — add a `--no-sandbox` flag for local dev |
| pexpect not available on Windows | Medium | Document Linux/macOS requirement. Future: use `winpty` wrapper for Windows |
| Blocklist incomplete — destructive command slips through | Low | Docker filesystem isolation is the real safety net; blocklist is defense-in-depth |

---

## 11. Success Metrics (Personal Use)

| Metric | Target |
|--------|--------|
| Token savings vs raw stdout | > 70% reduction per task |
| Task success rate (no hang, no crash) | > 90% on known task types |
| Unhandled prompt rate | < 5% of runs |
| Phase 1 build time | < 1 day |

---

## 12. Dependencies

```
pexpect>=4.8.0
docker>=6.0.0      # Phase 2+
pytest>=7.0.0      # Testing
```

Python 3.10+ required. Linux or macOS. Docker Desktop for Phase 2 sandbox.

---

*Built for personal use. Open source release after Phase 3 validation.*
