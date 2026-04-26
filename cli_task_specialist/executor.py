"""
Interactive CLI executor using pexpect.

Handles prompt detection, auto-response, timeout enforcement, and process management.
"""

import platform
import subprocess
import pexpect
import time
from typing import List, Tuple, Optional, Any, Union
from enum import Enum

from .config import (
    PROMPT_REGEX,
    GLOBAL_TIMEOUT,
    UNRECOGNIZED_PROMPT_TIMEOUT,
    FINAL_OUTPUT_START,
    FINAL_OUTPUT_END,
)

# Determine appropriate spawn class for platform
if platform.system() == 'Windows':
    from pexpect.popen_spawn import PopenSpawn
    SpawnClass = PopenSpawn
else:
    SpawnClass = pexpect.spawn


class ExecutorStatus(Enum):
    """Status of executor execution."""
    SUCCESS = "success"
    TIMEOUT = "timeout"
    PROMPT_TIMEOUT = "prompt_timeout"
    ERROR = "error"


class CLIExecutor:
    """
    Executes CLI commands interactively using pexpect.

    Features:
    - Detects and responds to known prompts automatically
    - Enforces global and per-prompt timeouts
    - Captures all output for later extraction
    - Handles process lifecycle (spawn, monitor, terminate)
    """

    def __init__(self, cli_command: str = "claude"):
        """
        Initialize executor.

        Args:
            cli_command: CLI command to execute (e.g., "claude")
        """
        self.cli_command = cli_command
        self.child: Optional[SpawnClass] = None
        self.output_buffer = ""
        self.prompts_handled: List[str] = []
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None

    def execute(self, prompt: str) -> Tuple[ExecutorStatus, str, List[str]]:
        """
        Execute CLI with given prompt.

        Args:
            prompt: Full prompt to send to CLI (including persona)

        Returns:
            Tuple of (status, output, prompts_handled)
        """
        self.start_time = time.time()
        self.output_buffer = ""
        self.prompts_handled = []

        try:
            pythoncmd_parts = self.cli_command.split()
            cmd = pythoncmd_parts + ['-p', prompt]

            import subprocess
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            stdout, stderr = proc.communicate(timeout=GLOBAL_TIMEOUT)
            self.output_buffer = stdout + stderr
            self.end_time = time.time()
            return ExecutorStatus.SUCCESS, self.output_buffer, self.prompts_handled

        except pexpect.exceptions.TIMEOUT:
            self.end_time = time.time()
            return ExecutorStatus.TIMEOUT, self.output_buffer, self.prompts_handled
        except Exception as e:
            self.end_time = time.time()
            print(f"Executor error: {e}")
            return ExecutorStatus.ERROR, self.output_buffer, self.prompts_handled
        finally:
            self._terminate_process()

    def _monitor_process(self) -> ExecutorStatus:
        """
        Monitor process for prompts and handle them.

        Returns:
            Execution status
        """
        if not self.child:
            return ExecutorStatus.ERROR

        patterns = self._build_pattern_list()

        while True:
            try:
                # Wait for next prompt or output
                index = self.child.expect(patterns, timeout=UNRECOGNIZED_PROMPT_TIMEOUT)

                # Collect output before the match
                self._collect_output()

                # Handle the match
                if index < len(PROMPT_REGEX):
                    # Known prompt detected
                    pattern, response = PROMPT_REGEX[index]
                    self.prompts_handled.append(pattern.pattern)
                    self.child.sendline(response)
                elif patterns[index] == FINAL_OUTPUT_START:
                    # Start of final output - collect until end tag
                    if self._collect_until_final_output_end():
                        return ExecutorStatus.SUCCESS
                elif patterns[index] == FINAL_OUTPUT_END:
                    # End tag found
                    return ExecutorStatus.SUCCESS
                elif patterns[index] == pexpect.EOF:
                    # Process ended
                    return ExecutorStatus.SUCCESS
                elif patterns[index] == pexpect.TIMEOUT:
                    # Unrecognized prompt timeout
                    return ExecutorStatus.PROMPT_TIMEOUT

            except pexpect.exceptions.TIMEOUT:
                # Unrecognized prompt hung
                return ExecutorStatus.PROMPT_TIMEOUT
            except pexpect.exceptions.EOF:
                # Process ended
                return ExecutorStatus.SUCCESS

    def _build_pattern_list(self) -> List[Any]:
        """
        Build list of patterns for pexpect to match.

        Returns:
            List of patterns (regex strings or special constants)
        """
        patterns = []

        # Add regex patterns for known prompts
        for pattern, _ in PROMPT_REGEX:
            patterns.append(pattern)

        # Add special markers
        patterns.append(FINAL_OUTPUT_START)
        patterns.append(FINAL_OUTPUT_END)
        patterns.append(pexpect.EOF)
        patterns.append(pexpect.TIMEOUT)

        return patterns

    def _collect_output(self) -> None:
        """Collect output from child process buffer."""
        if self.child:
            # Get everything before the match
            self.output_buffer += self.child.before

    def _collect_until_final_output_end(self) -> bool:
        """
        Collect output until </FINAL_OUTPUT> tag is found.

        Returns:
            True if end tag found, False if timeout/EOF
        """
        if not self.child:
            return False

        try:
            # Look for the end tag with a reasonable timeout
            self.child.expect(FINAL_OUTPUT_END, timeout=30)
            self._collect_output()
            # Also collect the end tag itself
            self.output_buffer += self.child.after
            return True
        except (pexpect.exceptions.TIMEOUT, pexpect.exceptions.EOF):
            self._collect_output()
            return False

    def _is_child_alive(self) -> bool:
        """Check if child process is still alive."""
        if not self.child:
            return False
        if hasattr(self.child, 'isalive'):
            return self.child.isalive()
        # PopenSpawn: check via proc attribute
        if hasattr(self.child, 'proc'):
            return self.child.proc.poll() is None
        # Fallback: assume alive if we don't know
        return True

    def _terminate_child(self) -> None:
        """Terminate child process."""
        if not self.child:
            return
        try:
            if hasattr(self.child, 'terminate'):
                self.child.terminate(force=True)
            elif hasattr(self.child, 'kill'):
                self.child.kill()
                # Wait for process to terminate
                if hasattr(self.child, 'wait'):
                    self.child.wait()
                elif hasattr(self.child, 'proc'):
                    self.child.proc.wait()
        except:
            pass

    def _terminate_process(self) -> None:
        """Terminate child process if still running."""
        if self.child and self._is_child_alive():
            self._terminate_child()
        self.child = None

    def get_duration(self) -> float:
        """
        Get execution duration in seconds.

        Returns:
            Duration in seconds, or 0 if not started
        """
        if self.start_time is None:
            return 0.0

        end = self.end_time or time.time()
        return end - self.start_time


# Convenience function
def execute_cli(prompt: str, cli_command: str = "claude") -> Tuple[str, List[str], float]:
    """
    Convenience function to execute CLI and return results.

    Args:
        prompt: Prompt to send to CLI
        cli_command: CLI command to execute

    Returns:
        Tuple of (output, prompts_handled, duration_seconds)
    """
    executor = CLIExecutor(cli_command)
    status, output, prompts = executor.execute(prompt)
    duration = executor.get_duration()

    if status == ExecutorStatus.TIMEOUT:
        output += "\n[TIMEOUT: Global task timeout exceeded]"
    elif status == ExecutorStatus.PROMPT_TIMEOUT:
        output += "\n[PROMPT_TIMEOUT: Unrecognized prompt hung]"
    elif status == ExecutorStatus.ERROR:
        output += "\n[ERROR: Execution failed]"

    return output, prompts, duration


if __name__ == '__main__':
    # Simple test
    test_prompt = "You are running headlessly. Output 'Hello, World!' inside <FINAL_OUTPUT> tags."

    print("Testing CLI executor...")
    output, prompts, duration = execute_cli(test_prompt)
    print(f"Duration: {duration:.2f}s")
    print(f"Prompts handled: {prompts}")
    print(f"Output length: {len(output)} chars")
    print(f"First 200 chars of output:\n{output[:200]}...")