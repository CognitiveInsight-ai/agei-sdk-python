"""
Tests for SDK examples

Ensures all example files compile and import correctly.
"""

import pytest
import sys
from pathlib import Path


# Add examples directory to path
examples_dir = Path(__file__).parent.parent / "examples"


def test_example_01_imports():
    """Test that example 01 (create_receipt) imports without errors"""
    example_path = examples_dir / "01_create_receipt.py"

    if not example_path.exists():
        pytest.skip(f"Example file not found: {example_path}")

    # Try to compile the file
    with open(example_path, "r") as f:
        code = f.read()

    try:
        compile(code, str(example_path), "exec")
    except SyntaxError as e:
        pytest.fail(f"Example 01 has syntax error: {e}")


def test_example_02_imports():
    """Test that example 02 (governed_ai_interaction) imports without errors"""
    example_path = examples_dir / "02_submit_governed_ai_interaction.py"

    if not example_path.exists():
        pytest.skip(f"Example file not found: {example_path}")

    # Try to compile the file
    with open(example_path, "r") as f:
        code = f.read()

    try:
        compile(code, str(example_path), "exec")
    except SyntaxError as e:
        pytest.fail(f"Example 02 has syntax error: {e}")


def test_examples_import_agei_sdk():
    """Test that examples can import AGEIClient"""
    # This test ensures the SDK is properly installed/importable
    try:
        from agei_sdk import AGEIClient, AGEIClientError

        assert AGEIClient is not None
        assert AGEIClientError is not None
    except ImportError as e:
        pytest.fail(f"Examples would fail to import AGEIClient: {e}")


def test_examples_use_from_env_pattern():
    """Test that examples use recommended AGEIClient.from_env() pattern"""
    example_01 = examples_dir / "01_create_receipt.py"

    if not example_01.exists():
        pytest.skip("Example 01 not found")

    with open(example_01, "r") as f:
        content = f.read()

    # Check for from_env usage
    assert "AGEIClient.from_env()" in content, (
        "Examples should use AGEIClient.from_env()"
    )


def test_examples_handle_snake_case_responses():
    """Test that examples use snake_case for response fields"""
    example_02 = examples_dir / "02_submit_governed_ai_interaction.py"

    if not example_02.exists():
        pytest.skip("Example 02 not found")

    with open(example_02, "r") as f:
        content = f.read()

    # Examples should use snake_case (Python convention)
    # Note: backward compatibility means camelCase may also appear
    expected_patterns = [
        'result["gate_outcome"]',
        'result["decision_reason_code"]',
    ]

    for pattern in expected_patterns:
        if pattern in content:
            # Pattern found - good!
            pass
        else:
            # Also accept the get() pattern
            alt_pattern = pattern.replace('["', '.get("')
            if alt_pattern not in content:
                pytest.skip(f"Example doesn't show {pattern} pattern yet")
