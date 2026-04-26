"""
Configuration constants for CLI Task Specialist v1.
All values are hardcoded as per PRD v1 requirements.
"""

import re

# ============================================================================
# Prompt Patterns & Responses
# ============================================================================

# Regex patterns for known CLI prompts (from PRD Table in FR1)
PROMPT_PATTERNS = [
    (r'Do you want to run this command\?', 'y'),
    (r'\[y/N\]', 'y'),
    (r'\[Y/n\]', 'y'),
    (r'Overwrite\?', 'n'),
    (r'Select option:', '1'),
    (r'Are you sure\?', 'y'),
]

# Compiled regex patterns for efficiency
PROMPT_REGEX = [(re.compile(pattern), response) for pattern, response in PROMPT_PATTERNS]

# Special markers for output extraction
FINAL_OUTPUT_START = r'<FINAL_OUTPUT>'
FINAL_OUTPUT_END = r'</FINAL_OUTPUT>'
SUMMARY_MARKER = r'=== SUMMARY ==='

# ============================================================================
# Timeout Settings
# ============================================================================

# Global task timeout (seconds) - FR4
GLOBAL_TIMEOUT = 300

# Unrecognized prompt timeout (seconds) - FR1 fallback
UNRECOGNIZED_PROMPT_TIMEOUT = 10

# ============================================================================
# Safety Blocklist
# ============================================================================

# Command blocklist (partial matches) - FR4
COMMAND_BLOCKLIST = [
    'rm -rf',
    'dd if=',
    'mkfs',
    'chmod 777 /',
    ':(){ :|:& };:',  # fork bomb
]

# ============================================================================
# CLI Configuration
# ============================================================================

# CLI command paths (will be detected or configured)
CLI_COMMANDS = {
    'claude_code': 'claude --model qwen/qwen3.5-9b',
    'codex': 'codex',
}

# Pre-prompt persona template - FR2
PERSONA_TEMPLATE = """You are running in a fully automated headless environment.
No human is present.
Execute the following task completely.
Suppress all conversational text, progress commentary, and intermediate steps.
When finished, output your final result inside <FINAL_OUTPUT> XML tags only.
Nothing outside those tags will be read.

TASK: {user_goal}"""

# ============================================================================
# Logging Configuration
# ============================================================================

# Log file path (for Phase 2)
LOG_FILE_PATH = './logs/cli_specialist.jsonl'

# ============================================================================
# Docker Configuration (Phase 2)
# ============================================================================

# Docker image to use for sandbox
DOCKER_IMAGE = 'python:3.10-slim'

# Container workspace path
CONTAINER_WORKSPACE = '/workspace'

# Whether to use Docker sandbox (default False for Phase 1)
USE_DOCKER_SANDBOX = False