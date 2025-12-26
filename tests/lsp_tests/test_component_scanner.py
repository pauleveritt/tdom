"""Tests for component scanner that discovers TDOM components."""

from pathlib import Path
import pytest
from tdom_lsp.component_scanner import ComponentScanner, ComponentInfo


@pytest.fixture
def sample_file():
    """Path to sample components file."""
    return Path(__file__).parent / "fixtures" / "sample_components.py"


@pytest.fixture
def scanner():
    """Create a fresh component scanner."""
    return ComponentScanner()


def test_scan_file_finds_components(scanner, sample_file):
    """Test that scanner finds component functions in a file."""
    components = scanner.scan_file(sample_file)

    # Should find function components but not regular functions
    component_names = [c.name for c in components]
    assert "SimpleComponent" in component_names
    assert "HeadingComponent" in component_names
    assert "CardComponent" in component_names
    assert "ListComponent" in component_names
    assert "GeneratorComponent" in component_names
    assert "not_a_component" not in component_names


def test_simple_component_info(scanner, sample_file):
    """Test extraction of simple component metadata."""
    components = scanner.scan_file(sample_file)
    simple = next(c for c in components if c.name == "SimpleComponent")

    assert simple.name == "SimpleComponent"
    assert simple.returns == "Template"
    assert simple.docstring == "A simple component with no props."
    assert len(simple.params) == 0
    assert len(simple.required_params) == 0
    assert not simple.accepts_children
    assert not simple.accepts_kwargs


def test_heading_component_with_defaults(scanner, sample_file):
    """Test component with required and optional parameters."""
    components = scanner.scan_file(sample_file)
    heading = next(c for c in components if c.name == "HeadingComponent")

    assert heading.name == "HeadingComponent"
    assert heading.returns == "Node"
    assert len(heading.params) == 2

    # Check parameters
    title_param = next(p for p in heading.params if p.name == "title")
    assert title_param.type_annotation == "str"
    assert title_param.is_required
    assert title_param.default_value is None

    level_param = next(p for p in heading.params if p.name == "level")
    assert level_param.type_annotation == "int"
    assert not level_param.is_required
    assert level_param.default_value == "1"

    assert heading.required_params == ["title"]
    assert heading.optional_params == ["level"]


def test_card_component_with_children_and_kwargs(scanner, sample_file):
    """Test component with children and **kwargs."""
    components = scanner.scan_file(sample_file)
    card = next(c for c in components if c.name == "CardComponent")

    assert card.accepts_children
    assert card.accepts_kwargs
    assert len(card.params) == 4  # children, title, subtitle, **attrs

    # Check children parameter
    children_param = next(p for p in card.params if p.name == "children")
    assert "Iterable[Node]" in children_param.type_annotation
    assert children_param.is_required

    # Check kwargs
    kwargs_param = next(p for p in card.params if p.name.startswith("**"))
    assert kwargs_param.name == "**attrs"

    assert card.required_params == ["children", "title"]
    assert "subtitle" in card.optional_params


def test_list_component_no_children(scanner, sample_file):
    """Test component without children parameter."""
    components = scanner.scan_file(sample_file)
    list_comp = next(c for c in components if c.name == "ListComponent")

    assert not list_comp.accepts_children
    assert len(list_comp.params) == 1
    items_param = list_comp.params[0]
    assert items_param.name == "items"
    assert items_param.type_annotation == "list[str]"


def test_generator_component(scanner, sample_file):
    """Test detection of generator components."""
    components = scanner.scan_file(sample_file)
    gen = next(c for c in components if c.name == "GeneratorComponent")

    assert gen.is_generator
    assert "Iterable[Template]" in gen.returns


def test_scanner_component_registry(scanner, sample_file):
    """Test that scanner builds a component registry."""
    scanner.scan_file(sample_file)

    # Components should be in registry
    assert "SimpleComponent" in scanner.components
    assert "CardComponent" in scanner.components

    # Can get component by name
    card = scanner.get_component("CardComponent")
    assert card is not None
    assert card.name == "CardComponent"

    # Missing component returns None
    assert scanner.get_component("NonExistent") is None


def test_get_all_components(scanner, sample_file):
    """Test getting all discovered components."""
    scanner.scan_file(sample_file)
    all_comps = scanner.get_all_components()

    assert len(all_comps) >= 5
    names = [c.name for c in all_comps]
    assert "SimpleComponent" in names
    assert "HeadingComponent" in names


def test_scan_workspace(scanner, tmp_path):
    """Test scanning an entire workspace."""
    # Create test files
    file1 = tmp_path / "components1.py"
    file1.write_text("""
from tdom import Node

def Comp1() -> Node:
    return html(t"<div>1</div>")
""")

    file2 = tmp_path / "components2.py"
    file2.write_text("""
from tdom import Node

def Comp2() -> Node:
    return html(t"<div>2</div>")
""")

    components = scanner.scan_workspace(tmp_path)

    assert len(components) >= 2
    assert "Comp1" in components
    assert "Comp2" in components


def test_component_info_file_path(scanner, sample_file):
    """Test that component info includes file path and line number."""
    components = scanner.scan_file(sample_file)
    simple = next(c for c in components if c.name == "SimpleComponent")

    assert simple.file_path == str(sample_file)
    assert simple.line_number > 0


def test_docstring_extraction(scanner, sample_file):
    """Test that docstrings are properly extracted."""
    components = scanner.scan_file(sample_file)
    card = next(c for c in components if c.name == "CardComponent")

    assert card.docstring is not None
    assert "card component" in card.docstring.lower()
    assert "children" in card.docstring.lower()
