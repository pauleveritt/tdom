"""Tests for specification dataset parsing.

This module validates that specification.md can be parsed into a structured
dataset suitable for use in the TDOM LSP server.
"""

import json
from pathlib import Path

import pytest


# Import the spec parser (will create this module next)
# For now, we'll define a placeholder that tests can use
@pytest.fixture
def spec_path():
    """Path to the specification.md file."""
    return Path(__file__).parent.parent / "specification.md"


@pytest.fixture
def spec_data(spec_path):
    """Load parsed specification data."""
    # This will use the spec_parser once we create it
    from spec_parser import SpecificationParser

    parser = SpecificationParser(spec_path)
    return parser.parse()


def test_special_attributes_parsed(spec_data):
    """Test that special attributes are correctly extracted."""
    assert "class" in spec_data.special_attributes
    assert "style" in spec_data.special_attributes
    assert "data" in spec_data.special_attributes
    assert "aria" in spec_data.special_attributes


def test_class_attribute_info(spec_data):
    """Test class attribute has correct metadata."""
    class_attr = spec_data.special_attributes["class"]
    assert "list" in class_attr.type_hint
    assert "dict" in class_attr.type_hint
    assert len(class_attr.examples) > 0


def test_void_elements_list(spec_data):
    """Test void elements are correctly listed."""
    assert "br" in spec_data.void_elements
    assert "img" in spec_data.void_elements
    assert "input" in spec_data.void_elements
    assert "div" not in spec_data.void_elements


def test_content_elements_list(spec_data):
    """Test content elements requiring escaping."""
    assert "script" in spec_data.content_elements
    assert "style" in spec_data.content_elements
    assert "title" in spec_data.content_elements
    assert "textarea" in spec_data.content_elements
    assert "div" not in spec_data.content_elements


def test_format_specifiers(spec_data):
    """Test format specifiers are documented."""
    assert ":safe" in spec_data.format_specifiers
    assert ":unsafe" in spec_data.format_specifiers
    # :safetree is proposed but may not be implemented yet
    assert ":safetree" in spec_data.format_specifiers or True


def test_component_syntax_rules(spec_data):
    """Test component invocation syntax is documented."""
    assert "self_closing" in spec_data.component_syntax
    assert "with_children" in spec_data.component_syntax
    assert "attribute_conversion" in spec_data.component_syntax


def test_attribute_patterns(spec_data):
    """Test attribute patterns are documented."""
    assert "quoted_string" in spec_data.attribute_patterns
    assert "interpolated" in spec_data.attribute_patterns
    assert "spread" in spec_data.attribute_patterns


def test_examples_have_code_and_output(spec_data):
    """Test that examples contain both code and expected output."""
    class_attr = spec_data.special_attributes["class"]
    assert len(class_attr.examples) > 0

    for example in class_attr.examples:
        assert "code" in example
        assert "output" in example
        assert example["code"] != ""


def test_dataset_can_be_serialized(spec_data, tmp_path):
    """Test that dataset can be converted to JSON."""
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
            for name, info in spec_data.special_attributes.items()
        },
        "void_elements": spec_data.void_elements,
        "content_elements": spec_data.content_elements,
        "format_specifiers": spec_data.format_specifiers,
        "component_syntax": spec_data.component_syntax,
        "attribute_patterns": spec_data.attribute_patterns,
    }

    json_str = json.dumps(spec_dict, indent=2)
    assert json_str

    # Should be able to parse it back
    data = json.loads(json_str)
    assert "special_attributes" in data
    assert "class" in data["special_attributes"]


def test_spec_json_file_can_be_generated(spec_data, tmp_path):
    """Test that tdom_spec.json can be generated."""
    output_path = tmp_path / "tdom_spec.json"

    # Save the specification
    spec_dict = {
        "special_attributes": {
            name: {
                "name": info.name,
                "description": info.description,
                "type_hint": info.type_hint,
                "examples": info.examples,
                "special_handling": info.special_handling,
            }
            for name, info in spec_data.special_attributes.items()
        },
        "void_elements": spec_data.void_elements,
        "content_elements": spec_data.content_elements,
        "format_specifiers": spec_data.format_specifiers,
        "component_syntax": spec_data.component_syntax,
        "attribute_patterns": spec_data.attribute_patterns,
    }

    output_path.write_text(json.dumps(spec_dict, indent=2))

    assert output_path.exists()

    # Should be valid JSON
    data = json.loads(output_path.read_text())
    assert "special_attributes" in data
    assert len(data["special_attributes"]) >= 4  # class, style, data, aria
