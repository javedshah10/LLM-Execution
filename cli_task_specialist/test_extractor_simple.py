#!/usr/bin/env python
"""
Simple test for extractor module.
Run from cli_task_specialist directory.
"""

import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from extractor import extract_output, extract_xml_output
    print("OK Modules imported successfully")
except ImportError as e:
    print(f"X Import error: {e}")
    sys.exit(1)


def test_xml_extraction():
    """Test XML tag extraction."""
    # Basic case
    output = "Prelude<FINAL_OUTPUT>Result</FINAL_OUTPUT>Trailer"
    result = extract_xml_output(output)
    assert result == "Result", f"Expected 'Result', got {result}"
    print("OK Basic XML extraction")

    # Multi-line
    output = """Start
    <FINAL_OUTPUT>
    Line 1
    Line 2
    </FINAL_OUTPUT>
    End"""
    result = extract_xml_output(output)
    expected = "Line 1\n    Line 2"
    assert result == expected, f"Expected multi-line output, got {result}"
    print("OK Multi-line XML extraction")

    # No tags
    result = extract_xml_output("No tags here")
    assert result is None, f"Expected None, got {result}"
    print("OK No tags handled")

    # Only start tag
    result = extract_xml_output("<FINAL_OUTPUT>No end")
    assert result is None, f"Expected None, got {result}"
    print("OK Missing end tag handled")


def test_main_extraction():
    """Test main extract_output function."""
    # With XML tags
    output = "Text<FINAL_OUTPUT>Success</FINAL_OUTPUT>More"
    result = extract_output(output)
    assert result == "Success", f"Expected 'Success', got {result}"
    print("OK extract_output with XML tags")

    # Without XML tags (Phase 1 fallback)
    output = "Just some output"
    result = extract_output(output)
    expected = "TASK_COMPLETE — no structured output found"
    assert result == expected, f"Expected fallback message, got {result}"
    print("OK extract_output fallback")


if __name__ == '__main__':
    print("Running extractor tests...")
    try:
        test_xml_extraction()
        test_main_extraction()
        print("\nSUCCESS All tests passed!")
    except AssertionError as e:
        print(f"\nFAILED Test failed: {e}")
        sys.exit(1)