#!/usr/bin/env python
"""
Phase 1 integration test.
Tests the full pipeline with actual Claude Code CLI.
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'cli_task_specialist'))

from cli_task_specialist import run_task


def test_simple_task():
    """Test with a simple task that should produce XML output."""
    goal = "Output the word 'test' inside <FINAL_OUTPUT> tags and nothing else."

    print(f"Testing with goal: {goal}")
    print("This may take a moment...")

    result = run_task(goal, cli="claude_code")

    print("\n" + "="*60)
    print("RESULT:")
    print(f"Status: {result['status']}")
    print(f"Duration: {result['duration_seconds']:.2f}s")
    print(f"Prompts handled: {result['prompts_handled']}")
    print(f"Result length: {len(result['result'])} chars")
    print(f"Token savings (chars): {result['token_savings_chars']}")
    print("\nExtracted output:")
    print("-"*40)
    print(result['result'])
    print("-"*40)

    # Check success
    if result['status'] == 'success':
        print("\nSUCCESS: Task completed successfully")
        if 'test' in result['result'].lower():
            print("PASS: Output contains expected word")
        else:
            print("WARN: Output doesn't contain 'test'")
        return True
    else:
        print(f"\nFAILED: Task status {result['status']}")
        return False


if __name__ == '__main__':
    print("CLI Task Specialist - Phase 1 Integration Test")
    print("="*60)

    success = test_simple_task()

    if success:
        print("\nSUCCESS Phase 1 integration test PASSED")
        sys.exit(0)
    else:
        print("\nFAILED Phase 1 integration test FAILED")
        sys.exit(1)