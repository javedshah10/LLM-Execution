# CLI Task Specialist Agent

A Python-based execution controller that wraps AI-powered CLIs (Claude Code CLI, Codex CLI) for autonomous operation by a main AI orchestrator.

## Phase 1: Core Execution Engine

This is the initial release with basic functionality:

- Interactive prompt handling using `pexpect`
- Pre-prompt persona injection
- Basic XML tag output extraction
- Global timeout enforcement
- Console logging

## File Structure

```
cli_task_specialist/
├── cli_specialist.py       # Main orchestration module
├── executor.py             # Interactive CLI executor (pexpect wrapper)
├── extractor.py            # Output parsing (XML tag extraction)
├── config.py               # Hardcoded constants and patterns
├── __init__.py             # Public API
├── requirements.txt        # Dependencies
├── tests/                  # Unit tests
│   ├── __init__.py
│   └── test_extractor.py
└── README.md
```

## Installation

1. Ensure Python 3.10+ is installed.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Ensure Claude Code CLI is installed and configured properly.
   - Windows: `winget install Anthropic.ClaudeCode`
   - Mac/Linux: Follow Claude Code installation instructions.

## Quick Start

```python
from cli_task_specialist import run_task

result = run_task(
    goal="Create a Python function that calculates Fibonacci sequence",
    cli="claude_code"
)

print(f"Status: {result['status']}")
print(f"Result: {result['result']}")
```

## API (Phase 1)

```python
def run_task(goal: str, cli: str = "claude_code") -> dict:
    """
    Args:
        goal: Plain text task description
        cli: "claude_code" (only supported in Phase 1)
    
    Returns:
        {
            "status": "success" | "failed" | "rejected" | "timeout" | "unhandled_prompt",
            "result": "extracted output string",
            "duration_seconds": float,
            "prompts_handled": list[str],
            "raw_output_length": int,
            "extracted_output_length": int,
            "token_savings_chars": int,
            "exit_code": int
        }
    """
```

## How It Works

1. **Persona Injection**: The system prepends a strict persona to your goal:
   ```
   You are running in a fully automated headless environment.
   No human is present.
   Execute the following task completely.
   Suppress all conversational text, progress commentary, and intermediate steps.
   When finished, output your final result inside <FINAL_OUTPUT> XML tags only.
   Nothing outside those tags will be read.
   
   TASK: {user_goal}
   ```

2. **Interactive Execution**: Uses `pexpect` to spawn the CLI, detect prompts (like `[y/N]`, `Overwrite?`), and automatically respond.

3. **Output Extraction**: Parses stdout for `<FINAL_OUTPUT>...</FINAL_OUTPUT>` tags and returns only the content inside.

4. **Safety**: Basic command blocklist and timeout enforcement.

## Known Issues

- Windows compatibility: Uses `pexpect.popen_spawn.PopenSpawn` which may have different behavior.
- Claude Code CLI configuration required: Ensure `claude` command works and is authenticated.
- The LLM may ignore XML tag instructions; Phase 2 will add fallback extraction.

## Development Plan

### Phase 2 (Token Optimization + Safety)
- Enhanced output extraction with fallback chain (XML → summary marker → exit code)
- Command blocklist enforcement
- Docker sandbox integration
- Structured JSON logging

### Phase 3 (Orchestration Integration)
- Multi-CLI support (Codex)
- Comprehensive error recovery
- Production-ready API
- Full test suite and documentation

## Testing

Run the extractor unit tests:
```bash
cd cli_task_specialist
python tests/test_extractor.py
```

Run integration test (requires working Claude CLI):
```bash
cd ..
python test_phase1.py
```

## License

Built for personal use. Open source release after Phase 3 validation.