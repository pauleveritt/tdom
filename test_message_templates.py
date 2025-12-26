#!/usr/bin/env python3
"""Test script to demonstrate message template usage with .format()"""

import json
from pathlib import Path


def main():
    # Load the spec
    spec_path = Path(__file__).parent / "tdom_spec.json"
    spec = json.loads(spec_path.read_text())

    print("TDOM Diagnostic Message Templates Demo")
    print("=" * 60)
    print()

    # Demonstrate each diagnostic with example formatting
    test_cases = [
        {
            "rule_id": "E001",
            "severity": "errors",
            "params": {"tag": "br"},
            "description": "Void element error",
        },
        {
            "rule_id": "E002",
            "severity": "errors",
            "params": {"closing_tag": "OtherComponent", "opening_component": "Heading"},
            "description": "Mismatched component closing tag",
        },
        {
            "rule_id": "E003",
            "severity": "errors",
            "params": {"component": "Heading"},
            "description": "Missing component braces",
        },
        {
            "rule_id": "W001",
            "severity": "warnings",
            "params": {"tag": "script"},
            "description": "Content element without :safe",
        },
        {
            "rule_id": "W002",
            "severity": "warnings",
            "params": {"variable": "user_input"},
            "description": "Unescaped user input",
        },
        {
            "rule_id": "W003",
            "severity": "warnings",
            "params": {"component": "Heading"},
            "description": "Component missing children parameter",
        },
        {
            "rule_id": "I001",
            "severity": "info",
            "params": {"attribute": "disabled", "value": "true"},
            "description": "Boolean attribute with string value",
        },
        {
            "rule_id": "I002",
            "severity": "info",
            "params": {},
            "description": "Empty fragment",
        },
    ]

    for test in test_cases:
        # Find the rule
        rule = next(
            r for r in spec["diagnostics"][test["severity"]] if r["rule_id"] == test["rule_id"]
        )

        # Format the message with test parameters
        message = rule["message"].format(**test["params"])

        # Display
        print(f"{test['rule_id']} - {test['description']}")
        print(f"  Template: {rule['message']}")
        print(f"  Formatted: {message}")
        print()


if __name__ == "__main__":
    main()
