#!/usr/bin/env python3
"""Generate tdom_spec.json from specification.md.

This script parses the specification.md file and generates a JSON dataset
that can be used by the TDOM LSP server for completions, hover, and other
language features.
"""

import json
from pathlib import Path

from spec_parser import SpecificationParser


def main():
    """Parse specification and generate JSON file."""
    # Paths
    spec_path = Path(__file__).parent / "specification.md"
    output_path = Path(__file__).parent / "tdom_spec.json"

    if not spec_path.exists():
        print(f"Error: Specification file not found: {spec_path}")
        return 1

    # Parse specification
    print(f"Parsing {spec_path}...")
    parser = SpecificationParser(spec_path)
    spec = parser.parse()

    # Convert to dict for JSON serialization
    spec_dict = {
        "special_attributes": {
            name: {
                "name": info.name,
                "description": info.description,
                "type_hint": info.type_hint,
                "examples": info.examples,
                "special_handling": info.special_handling,
            }
            for name, info in spec.special_attributes.items()
        },
        "void_elements": spec.void_elements,
        "content_elements": spec.content_elements,
        "format_specifiers": spec.format_specifiers,
        "component_syntax": spec.component_syntax,
        "attribute_patterns": spec.attribute_patterns,
        "boolean_attributes": spec.boolean_attributes,
        "text_content": spec.text_content,
        "comments": spec.comments,
        "doctype": spec.doctype,
        "kebab_case_conversion": spec.kebab_case_conversion,
        "short_circuit_evaluation": spec.short_circuit_evaluation,
        "component_examples": spec.component_examples,
        "diagnostics": spec.diagnostics,
    }

    # Write to file
    print(f"Writing {output_path}...")
    output_path.write_text(json.dumps(spec_dict, indent=2))

    # Print summary
    print("\n✅ Successfully generated tdom_spec.json")
    print(f"\nSummary:")
    print(f"  Special attributes: {len(spec.special_attributes)}")
    for name, info in spec.special_attributes.items():
        print(f"    - {name}: {len(info.examples)} examples")
    print(f"  Void elements: {len(spec.void_elements)}")
    print(f"  Content elements: {len(spec.content_elements)}")
    print(f"  Format specifiers: {len(spec.format_specifiers)}")
    print(f"  Component syntax rules: {len(spec.component_syntax)}")
    print(f"  Attribute patterns: {len(spec.attribute_patterns)}")
    if spec.boolean_attributes:
        print(f"  Boolean attributes: {len(spec.boolean_attributes.get('examples', []))} examples")
    if spec.text_content:
        print(f"  Text content: {len(spec.text_content.get('examples', []))} examples")
    if spec.comments:
        print(f"  Comments: {len(spec.comments.get('examples', []))} examples")
    if spec.doctype:
        print(f"  DOCTYPE: {len(spec.doctype.get('examples', []))} examples")
    if spec.kebab_case_conversion:
        print(f"  Kebab-case conversion: documented")
    if spec.short_circuit_evaluation:
        print(f"  Short-circuit evaluation: {len(spec.short_circuit_evaluation.get('examples', []))} examples")
    if spec.component_examples:
        print(f"  Component examples: {len(spec.component_examples)} types")
    if spec.diagnostics:
        print(f"  Diagnostics: {len(spec.diagnostics.get('errors', []))} errors, {len(spec.diagnostics.get('warnings', []))} warnings, {len(spec.diagnostics.get('info', []))} info")

    return 0


if __name__ == "__main__":
    exit(main())
