"""
CLI Task Specialist - Execution controller for AI-powered CLIs.

Phase 1: Core execution engine.
"""

from .cli_specialist import run_task, build_prompt
from .executor import CLIExecutor, execute_cli, ExecutorStatus
from .extractor import extract_output, extract_xml_output, estimate_token_savings

__version__ = "0.1.0"
__author__ = "Javed"
__all__ = [
    "run_task",
    "build_prompt",
    "CLIExecutor",
    "execute_cli",
    "ExecutorStatus",
    "extract_output",
    "extract_xml_output",
    "estimate_token_savings",
]