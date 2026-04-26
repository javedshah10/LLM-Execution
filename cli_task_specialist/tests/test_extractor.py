"""
Unit tests for extractor module.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from extractor import extract_output, extract_xml_output, extract_summary_output


def test_extract_xml_output():
    """Test XML tag extraction."""
    # Basic case
    output = "Prelude<FINAL_OUTPUT>Result</FINAL_OUTPUT>Trailer"
    assert extract_xml_output(output) == "Result"

    # Multi-line
    output = """Start
    <FINAL_OUTPUT>
    Line 1
    Line 2
    </FINAL_OUTPUT>
    End"""
    assert extract_xml_output(output) == "Line 1\n    Line 2"

    # No tags
    assert extract_xml_output("No tags here") is None

    # Only start tag
    assert extract_xml_output("<FINAL_OUTPUT>No end") is None

    # Nested tags (should not happen but handle gracefully)
    output = "<FINAL_OUTPUT>Outer<FINAL_OUTPUT>Inner</FINAL_OUTPUT></FINAL_OUTPUT>"
    # Non-greedy should match "Outer<FINAL_OUTPUT>Inner"
    result = extract_xml_output(output)
    assert result is not None
    assert "Outer" in result and "Inner" in result


def test_extract_output():
    """Test main extraction function."""
    # With XML tags
    output = "Text<FINAL_OUTPUT>Success</FINAL_OUTPUT>More"
    assert extract_output(output) == "Success"

    # Without XML tags (Phase 1 fallback)
    output = "Just some output"
    assert extract_output(output) == "TASK_COMPLETE — no structured output found"


def test_extract_summary_output():
    """Test summary marker extraction."""
    # With marker
    output = "Start\n=== SUMMARY ===\nSummary content\nEnd"
    assert extract_summary_output(output) == "Summary content\nEnd"

    # No marker
    assert extract_summary_output("No marker") is None

    # Multiple markers
    output = "First\n=== SUMMARY ===\nMiddle\n=== SUMMARY ===\nLast"
    assert extract_summary_output(output) == "Last"


if __name__ == '__main__':
    test_extract_xml_output()
    print("✓ test_extract_xml_output passed")

    test_extract_output()
    print("✓ test_extract_output passed")

    test_extract_summary_output()
    print("✓ test_extract_summary_output passed")

    print("\nAll extractor tests passed!")