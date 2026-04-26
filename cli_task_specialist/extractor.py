"""
Output extraction logic for CLI Task Specialist.
Phase 1: Basic XML tag extraction only.
Phase 2: Will add fallback chain (XML → summary marker → exit code).
"""

import re
from typing import Optional

from .config import FINAL_OUTPUT_START, FINAL_OUTPUT_END, SUMMARY_MARKER


def extract_output(raw_output: str) -> str:
    """
    Extract the final output from raw CLI stdout.

    Phase 1 implementation: Only extracts content between <FINAL_OUTPUT> tags.
    Phase 2 will add fallback to summary marker and exit code.

    Args:
        raw_output: Raw stdout from CLI execution

    Returns:
        Extracted output string, or fallback message if no structured output found
    """
    # Try primary extraction: XML tags
    extracted = extract_xml_output(raw_output)
    if extracted is not None:
        return extracted

    # Phase 1: No fallback, just return minimal message
    # Phase 2 will add: summary marker extraction, then exit code fallback
    return 'TASK_COMPLETE — no structured output found'


def extract_xml_output(raw_output: str) -> Optional[str]:
    """
    Extract content between <FINAL_OUTPUT> tags.

    Args:
        raw_output: Raw stdout string

    Returns:
        Content inside XML tags, or None if not found
    """
    # Escape special regex characters in the markers
    start = re.escape(FINAL_OUTPUT_START)
    end = re.escape(FINAL_OUTPUT_END)

    # Pattern to match content between tags (non-greedy with DOTALL)
    pattern = rf'{start}(.*?){end}'

    match = re.search(pattern, raw_output, re.DOTALL)
    if match:
        return match.group(1).strip()

    return None


def extract_summary_output(raw_output: str) -> Optional[str]:
    """
    Extract content after summary marker (for Phase 2).

    Args:
        raw_output: Raw stdout string

    Returns:
        Content after summary marker, or None if marker not found
    """
    if SUMMARY_MARKER in raw_output:
        parts = raw_output.split(SUMMARY_MARKER)
        if len(parts) > 1:
            return parts[-1].strip()

    return None


def estimate_token_savings(raw_output: str, extracted_output: str) -> int:
    """
    Estimate token savings by comparing raw vs extracted output lengths.

    Note: This is a rough estimate based on character count.
    Actual token count would require a tokenizer.

    Args:
        raw_output: Raw stdout string
        extracted_output: Extracted output string

    Returns:
        Estimated token savings (positive number)
    """
    raw_len = len(raw_output)
    extracted_len = len(extracted_output)

    if raw_len == 0:
        return 0

    # Simple character-based estimation (4 chars ≈ 1 token approximation)
    savings = raw_len - extracted_len
    return max(0, savings)


# Phase 1 simple test
if __name__ == '__main__':
    # Test XML extraction
    test_output = """Some preliminary output
    <FINAL_OUTPUT>
    This is the final result.
    It has multiple lines.
    </FINAL_OUTPUT>
    Some trailing output"""

    result = extract_output(test_output)
    print(f"Test 1 - XML extraction: {result}")

    # Test no XML tags
    test_output2 = "Just some output without tags"
    result2 = extract_output(test_output2)
    print(f"Test 2 - No XML tags: {result2}")