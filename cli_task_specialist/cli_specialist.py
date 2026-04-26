"""
Main orchestration module for CLI Task Specialist.

Phase 1: Core execution engine with persona injection and basic extraction.
"""

import time
from typing import Dict, Any

from .config import PERSONA_TEMPLATE, CLI_COMMANDS
from .executor import execute_cli, ExecutorStatus
from .extractor import extract_output, estimate_token_savings


def build_prompt(goal: str) -> str:
    """
    Inject persona template around user goal.

    Args:
        goal: User's task description

    Returns:
        Full prompt with persona instructions
    """
    return PERSONA_TEMPLATE.format(user_goal=goal)


def run_task(goal: str, cli: str = "claude_code") -> Dict[str, Any]:
    """
    Execute a task using the specified CLI.

    Phase 1: Basic implementation with console logging only.
    Phase 2: Will add safety checks, structured logging, error recovery.

    Args:
        goal: Plain text task description
        cli: CLI to use ("claude_code" or "codex")

    Returns:
        Dict with execution results (simplified Phase 1 format)
    """
    start_time = time.time()

    # Get CLI command
    cli_command = CLI_COMMANDS.get(cli)
    if not cli_command:
        return {
            "status": "error",
            "result": f"Unknown CLI: {cli}",
            "duration_seconds": 0,
            "prompts_handled": [],
            "exit_code": 1,
        }

    # Build prompt with persona
    prompt = build_prompt(goal)

    print(f"[CLI Task Specialist] Executing task with {cli}...")
    print(f"Goal preview: {goal[:100]}...")

    # Execute CLI
    raw_output, prompts_handled, duration = execute_cli(prompt, cli_command)

    # Extract final output
    extracted_output = extract_output(raw_output)

    # Estimate token savings
    token_savings = estimate_token_savings(raw_output, extracted_output)

    end_time = time.time()
    total_duration = end_time - start_time

    # Determine status (simplified for Phase 1)
    if "TIMEOUT" in raw_output:
        status = "timeout"
    elif "PROMPT_TIMEOUT" in raw_output:
        status = "unhandled_prompt"
    elif "ERROR" in raw_output:
        status = "failed"
    else:
        status = "success"

    # Debug output for non-success
    if status != "success":
        print(f"[DEBUG] Raw output (first 500 chars): {raw_output[:500]}")

    # Phase 1: Console logging only
    print(f"[CLI Task Specialist] Task completed with status: {status}")
    print(f"  Duration: {total_duration:.2f}s")
    print(f"  Prompts handled: {len(prompts_handled)}")
    print(f"  Raw output length: {len(raw_output)} chars")
    print(f"  Extracted output length: {len(extracted_output)} chars")
    print(f"  Estimated token savings: {token_savings} chars")

    # Return Phase 1 result structure
    return {
        "status": status,
        "result": extracted_output,
        "duration_seconds": total_duration,
        "prompts_handled": prompts_handled,
        "raw_output_length": len(raw_output),
        "extracted_output_length": len(extracted_output),
        "token_savings_chars": token_savings,
        "exit_code": 0 if status == "success" else 1,
    }


def main() -> None:
    """Simple command-line interface for testing."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python cli_specialist.py <task_goal>")
        print("Example: python cli_specialist.py \"Write a Python function to calculate factorial\"")
        sys.exit(1)

    goal = " ".join(sys.argv[1:])
    result = run_task(goal)

    print("\n" + "="*60)
    print("RESULT:")
    print("="*60)
    print(result["result"])
    print("="*60)
    print(f"Status: {result['status']}")
    print(f"Duration: {result['duration_seconds']:.2f}s")


if __name__ == '__main__':
    main()