# TDOM LSP Server Implementation Plan

## Research Summary

### How LSP Servers Are Commonly Built

#### Core Technology: pygls (Python Generic Language Server)

Most modern Python LSP servers use the `pygls` library:

- **pygls** ("pie glass") - Pythonic generic implementation of the Language Server Protocol
- Provides decorator-based feature registration
- Handles LSP protocol communication (STDIO, TCP, WebSocket)
- Supports async/sync operations
- Minimal boilerplate code required
- Examples: ruff-lsp, various custom language servers

**Basic pygls Example:**
```python
from pygls.server import LanguageServer
from lsprotocol import types

server = LanguageServer("tdom-lsp", "v0.1")

@server.feature(types.TEXT_DOCUMENT_COMPLETION)
def completions(params: types.CompletionParams):
    items = []
    # Add completion items based on context
    return types.CompletionList(is_incomplete=False, items=items)

server.start_io()
```

#### Common Architecture Patterns

1. **Language Server Core**: Uses pygls `LanguageServer` class as foundation
2. **Feature Registration**: Decorators like `@server.feature(TEXT_DOCUMENT_COMPLETION)`
3. **Document Tracking**: Automatic text document synchronization
4. **Analysis Engine**: Separate module for parsing/analyzing code
   - Python LSP servers often use Jedi for code intelligence
   - Custom parsers for domain-specific languages
   - AST-based analysis for Python code
5. **Data Layer**: Structured representation of language constructs
   - Symbol tables
   - Component registries
   - Type information

**Architecture Example (ruff-lsp pattern):**
```
Language Server (pygls)
    ↓
Feature Handlers (completions, hover, diagnostics)
    ↓
Analysis Engine (AST parser, component scanner)
    ↓
Data Layer (component registry, specification data)
```

#### Key LSP Features for TDOM

1. **Completions (Autocomplete)**
   - Suggest components when typing `<{`
   - Suggest attributes for components
   - Context-aware suggestions for special attributes (class, style, data, aria)
   - Snippet support for common patterns

2. **Hover Information**
   - Show component signatures and docstrings
   - Display attribute descriptions from specification
   - Show special attribute handling rules
   - Return markdown-formatted content

3. **Go-to-Definition**
   - Jump to component definition in source code
   - Navigate to attribute definitions
   - Quick navigation shortcuts

4. **Diagnostics (Error Checking)**
   - Validate component props are provided
   - Check prop types match component signature
   - Detect missing required attributes
   - Warn about incorrect special attribute usage
   - Real-time error feedback

5. **Signature Help**
   - Show parameter info while typing component attributes
   - Display required vs optional parameters
   - Show default values

### How to Turn specification.md Into Dataset

#### Parsing Strategy

The specification.md contains rich information about TDOM syntax, attributes, and components. We need to parse this into a structured format for the LSP server to use.

**1. Markdown Structure Analysis**

Parse sections using regex or a markdown parser to extract:
- Component syntax rules
- Attribute rules
- Special attributes (class, style, data, aria)
- Void elements list
- Content elements list (script, style, title, textarea)
- Format specifiers (:safe, :unsafe, :safetree)
- Edge cases and special behaviors

**2. Specification Data Model**

Create a structured representation:

```python
{
  "special_attributes": {
    "class": {
      "type": "list|dict|str",
      "description": "Special handling for flexible composition",
      "accepts": ["list of strings", "dict with boolean values", "mixed"],
      "examples": [
        {"code": 'class={["btn", "active"]}', "output": 'class="btn active"'},
        {"code": 'class={{"active": True}}', "output": 'class="active"'}
      ]
    },
    "style": {
      "type": "dict|str",
      "description": "CSS styles as dict or string",
      "accepts": ["dict of CSS properties", "string"],
      "examples": [
        {"code": 'style={{"color": "red"}}', "output": 'style="color: red"'}
      ]
    },
    "data": {
      "type": "dict",
      "description": "Expands dict to data-* attributes",
      "expansion": "data-{key}",
      "examples": [
        {"code": 'data={{"user-id": 123}}', "output": 'data-user-id="123"'}
      ]
    },
    "aria": {
      "type": "dict",
      "description": "Expands dict to aria-* attributes",
      "expansion": "aria-{key}",
      "boolean_handling": "converted to strings 'true'/'false'",
      "examples": [
        {"code": 'aria={{"hidden": True}}', "output": 'aria-hidden="true"'}
      ]
    }
  },
  "component_syntax": {
    "invocation_self_closing": "<{ComponentName} prop={value} />",
    "invocation_with_children": "<{ComponentName}>children</{ComponentName}>",
    "attribute_name_conversion": "data-user-id becomes data_user_id parameter",
    "children_parameter": "optional, defaults to empty tuple if not provided"
  },
  "void_elements": ["br", "hr", "img", "input", "meta", "link", "area",
                    "base", "col", "embed", "param", "source", "track", "wbr"],
  "content_elements": ["script", "style", "title", "textarea"],
  "format_specifiers": {
    ":safe": "Mark string as safe HTML (no escaping)",
    ":unsafe": "Force escaping even for Markup objects",
    ":safetree": "Parse HTML string into Element tree (proposed)"
  },
  "attribute_syntax": {
    "quoted_string": {"pattern": 'attr="value"', "description": "Static string"},
    "interpolated": {"pattern": "attr={value}", "description": "Dynamic value"},
    "multiple_interpolations": {"pattern": 'attr="{val1}-{val2}"', "description": "Mixed static/dynamic"},
    "spread": {"pattern": "<tag {attrs} />", "description": "Spread dict into attributes"}
  },
  "escaping_rules": {
    "text_content": "Automatically escaped to prevent XSS",
    "content_elements": "Interpolations escaped unless marked :safe",
    "attributes": "Values are escaped appropriately",
    "html_entities": "Static entities are converted"
  }
}
```

**3. Runtime Component Discovery**

Use Python AST to scan the user's codebase:

```python
import ast

class ComponentScanner:
    def scan_file(self, file_path: str) -> list[ComponentInfo]:
        """Extract component definitions from Python file"""
        with open(file_path) as f:
            tree = ast.parse(f.read())

        components = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Check if returns Node/Template/Iterable
                if self._is_component(node):
                    components.append(self._extract_info(node))

        return components

    def _extract_info(self, node: ast.FunctionDef) -> ComponentInfo:
        """Extract metadata from function definition"""
        params = []
        for arg in node.args.args:
            params.append({
                'name': arg.arg,
                'type': ast.unparse(arg.annotation) if arg.annotation else 'Any',
                'default': None
            })

        # Handle defaults (aligned to right side of params)
        defaults = node.args.defaults
        if defaults:
            for i, default in enumerate(defaults):
                param_idx = len(params) - len(defaults) + i
                params[param_idx]['default'] = ast.unparse(default)

        return ComponentInfo(
            name=node.name,
            params=params,
            returns=ast.unparse(node.returns) if node.returns else None,
            docstring=ast.get_docstring(node),
            file_path=...,
            line_number=node.lineno
        )
```

**Component Registry Structure:**
```python
{
  "MyComponent": {
    "name": "MyComponent",
    "file_path": "/path/to/components.py",
    "line_number": 15,
    "params": [
      {"name": "children", "type": "Iterable[Node]", "default": None},
      {"name": "title", "type": "str", "default": None},
      {"name": "subtitle", "type": "str | None", "default": "None"},
      {"name": "attrs", "type": "**kwargs", "default": None}
    ],
    "returns": "Node",
    "docstring": "A card component with title and optional subtitle.",
    "required_params": ["title"],
    "optional_params": ["children", "subtitle"],
    "accepts_kwargs": True,
    "is_generator": False
  }
}
```

## Implementation Plan

### Phase 1: Project Setup & Specification Parser

#### Create LSP Server Package Structure

```
tdom-lsp/
├── pyproject.toml                 # Dependencies: pygls, tdom
├── README.md
├── tdom_lsp/
│   ├── __init__.py
│   ├── server.py                  # Main LSP server entry point
│   ├── spec_parser.py             # Parse specification.md
│   ├── component_scanner.py       # AST-based component discovery
│   ├── completions.py             # Completion provider
│   ├── hover.py                   # Hover provider
│   ├── diagnostics.py             # Validation and error checking
│   ├── goto_definition.py         # Go-to-definition provider
│   ├── context.py                 # Detect t-string context
│   └── data/
│       └── tdom_spec.json         # Parsed specification
├── tests/
│   ├── test_spec_parser.py
│   ├── test_component_scanner.py
│   ├── test_completions.py
│   └── fixtures/
│       └── sample_components.py
└── clients/
    └── vscode/                    # VS Code extension (future)
```

#### pyproject.toml

```toml
[project]
name = "tdom-lsp"
version = "0.1.0"
description = "Language Server Protocol implementation for TDOM"
requires-python = ">=3.14"
dependencies = [
    "pygls>=1.3.0",
    "tdom>=0.1.13",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-lsp>=0.4.0",
]
```

#### Specification Parser (spec_parser.py)

```python
"""Parse specification.md into structured data for LSP features."""

import re
import json
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class SpecialAttributeInfo:
    name: str
    description: str
    type_hint: str
    examples: list[dict]
    special_handling: str | None = None


@dataclass
class TDOMSpec:
    special_attributes: dict[str, SpecialAttributeInfo]
    void_elements: list[str]
    content_elements: list[str]
    format_specifiers: dict[str, str]
    component_syntax: dict[str, str]
    attribute_patterns: dict[str, dict]


class SpecificationParser:
    """Parse specification.md into structured data."""

    def __init__(self, spec_path: Path):
        self.spec_path = spec_path
        self.content = spec_path.read_text()

    def parse(self) -> TDOMSpec:
        """Parse the specification and return structured data."""
        return TDOMSpec(
            special_attributes=self._parse_special_attributes(),
            void_elements=self._extract_void_elements(),
            content_elements=self._extract_content_elements(),
            format_specifiers=self._extract_format_specifiers(),
            component_syntax=self._extract_component_syntax(),
            attribute_patterns=self._extract_attribute_patterns()
        )

    def _parse_special_attributes(self) -> dict[str, SpecialAttributeInfo]:
        """Extract special attribute information."""
        special_attrs = {}

        # Find "Special Attribute:" sections
        pattern = r'### Special Attribute: `(\w+)`\n\n(.*?)(?=###|\n##|\Z)'
        matches = re.findall(pattern, self.content, re.DOTALL)

        for attr_name, section_content in matches:
            # Extract description (first paragraph)
            desc_match = re.search(r'^(.*?)\n\n', section_content)
            description = desc_match.group(1) if desc_match else ""

            # Extract examples
            examples = self._extract_examples(section_content)

            # Determine type hint based on attribute
            type_hints = {
                'class': 'list[str] | dict[str, bool] | str',
                'style': 'dict[str, str] | str',
                'data': 'dict[str, Any]',
                'aria': 'dict[str, Any]'
            }

            special_attrs[attr_name] = SpecialAttributeInfo(
                name=attr_name,
                description=description.strip(),
                type_hint=type_hints.get(attr_name, 'Any'),
                examples=examples
            )

        return special_attrs

    def _extract_examples(self, content: str) -> list[dict]:
        """Extract code examples from content."""
        examples = []
        # Find code blocks with comments
        pattern = r'```python\n(.*?)\n# Output: (.*?)\n```'
        matches = re.findall(pattern, content, re.DOTALL)

        for code, output in matches:
            examples.append({
                'code': code.strip(),
                'output': output.strip()
            })

        return examples

    def _extract_void_elements(self) -> list[str]:
        """Extract list of void HTML elements."""
        return ['br', 'hr', 'img', 'input', 'meta', 'link', 'area',
                'base', 'col', 'embed', 'param', 'source', 'track', 'wbr']

    def _extract_content_elements(self) -> list[str]:
        """Extract list of content elements that need special escaping."""
        return ['script', 'style', 'title', 'textarea']

    def _extract_format_specifiers(self) -> dict[str, str]:
        """Extract format specifiers and their meanings."""
        return {
            ':safe': 'Mark string as safe HTML (no escaping)',
            ':unsafe': 'Force escaping even for Markup objects',
            ':safetree': 'Parse HTML string into Element tree (proposed)'
        }

    def _extract_component_syntax(self) -> dict[str, str]:
        """Extract component invocation syntax patterns."""
        return {
            'self_closing': '<{ComponentName} prop={value} />',
            'with_children': '<{ComponentName}>children</{ComponentName}>',
            'attribute_conversion': 'Hyphens in attributes become underscores in parameters',
            'children_optional': 'children parameter receives empty tuple if not provided'
        }

    def _extract_attribute_patterns(self) -> dict[str, dict]:
        """Extract attribute syntax patterns."""
        return {
            'quoted_string': {
                'pattern': 'attr="value"',
                'description': 'Static string attribute'
            },
            'interpolated': {
                'pattern': 'attr={value}',
                'description': 'Dynamic interpolated value'
            },
            'multiple_interpolations': {
                'pattern': 'attr="{val1}-{val2}"',
                'description': 'Mixed static and dynamic'
            },
            'spread': {
                'pattern': '{attrs}',
                'description': 'Spread dict into multiple attributes'
            }
        }

    def save_json(self, output_path: Path):
        """Save parsed specification as JSON."""
        spec = self.parse()

        # Convert to dict for JSON serialization
        spec_dict = {
            'special_attributes': {
                name: asdict(info)
                for name, info in spec.special_attributes.items()
            },
            'void_elements': spec.void_elements,
            'content_elements': spec.content_elements,
            'format_specifiers': spec.format_specifiers,
            'component_syntax': spec.component_syntax,
            'attribute_patterns': spec.attribute_patterns
        }

        output_path.write_text(json.dumps(spec_dict, indent=2))


if __name__ == '__main__':
    # Parse specification.md and save as JSON
    spec_path = Path(__file__).parent.parent / 'specification.md'
    output_path = Path(__file__).parent / 'data' / 'tdom_spec.json'

    parser = SpecificationParser(spec_path)
    parser.save_json(output_path)
    print(f"Specification parsed and saved to {output_path}")
```

### Phase 2: Component Discovery System

#### Component Scanner (component_scanner.py)

```python
"""Scan Python files for TDOM component definitions using AST analysis."""

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ParamInfo:
    """Information about a component parameter."""
    name: str
    type_annotation: str
    default_value: str | None
    is_required: bool


@dataclass
class ComponentInfo:
    """Metadata about a TDOM component."""
    name: str
    file_path: str
    line_number: int
    params: list[ParamInfo]
    returns: str
    docstring: str | None
    is_generator: bool
    accepts_kwargs: bool
    accepts_children: bool
    required_params: list[str]
    optional_params: list[str]


class ComponentScanner:
    """Scan Python files for TDOM component definitions."""

    def __init__(self):
        self.components: dict[str, ComponentInfo] = {}

    def scan_workspace(self, root_path: Path) -> dict[str, ComponentInfo]:
        """Scan all Python files in workspace for components."""
        python_files = root_path.rglob('*.py')

        for file_path in python_files:
            # Skip virtual environments and hidden directories
            if any(part.startswith('.') or part == '__pycache__'
                   for part in file_path.parts):
                continue

            try:
                self.scan_file(file_path)
            except Exception as e:
                print(f"Error scanning {file_path}: {e}")

        return self.components

    def scan_file(self, file_path: Path) -> list[ComponentInfo]:
        """Scan a single Python file for component definitions."""
        try:
            content = file_path.read_text()
            tree = ast.parse(content)
        except SyntaxError:
            return []

        components = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if self._is_component(node):
                    comp_info = self._extract_component_info(node, file_path)
                    components.append(comp_info)
                    self.components[comp_info.name] = comp_info

        return components

    def _is_component(self, node: ast.FunctionDef) -> bool:
        """Check if function is likely a TDOM component."""
        if not node.returns:
            return False

        return_type = ast.unparse(node.returns)

        # Check for common return types
        component_returns = [
            'Node', 'Template', 'Element', 'Fragment',
            'Iterable[Node]', 'Iterable[Template]',
            'Iterator[Node]', 'Iterator[Template]'
        ]

        return any(ret in return_type for ret in component_returns)

    def _extract_component_info(
        self,
        node: ast.FunctionDef,
        file_path: Path
    ) -> ComponentInfo:
        """Extract detailed information from component function."""
        # Extract parameters
        params = []
        required_params = []
        optional_params = []
        accepts_kwargs = node.args.kwarg is not None
        accepts_children = False

        # Process regular arguments
        args = node.args.args
        defaults = node.args.defaults

        # Calculate which args have defaults
        num_defaults = len(defaults)
        num_required = len(args) - num_defaults

        for i, arg in enumerate(args):
            type_annotation = (
                ast.unparse(arg.annotation)
                if arg.annotation
                else 'Any'
            )

            # Check if has default
            has_default = i >= num_required
            default_value = None
            if has_default:
                default_idx = i - num_required
                default_value = ast.unparse(defaults[default_idx])

            param = ParamInfo(
                name=arg.arg,
                type_annotation=type_annotation,
                default_value=default_value,
                is_required=not has_default
            )
            params.append(param)

            # Track required/optional
            if has_default:
                optional_params.append(arg.arg)
            else:
                required_params.append(arg.arg)

            # Check for children parameter
            if arg.arg == 'children':
                accepts_children = True

        # Add **kwargs if present
        if accepts_kwargs:
            kwarg_type = (
                ast.unparse(node.args.kwarg.annotation)
                if node.args.kwarg.annotation
                else 'Any'
            )
            params.append(ParamInfo(
                name=f'**{node.args.kwarg.arg}',
                type_annotation=kwarg_type,
                default_value=None,
                is_required=False
            ))

        # Determine if generator
        is_generator = any(
            isinstance(n, (ast.Yield, ast.YieldFrom))
            for n in ast.walk(node)
        )

        return ComponentInfo(
            name=node.name,
            file_path=str(file_path),
            line_number=node.lineno,
            params=params,
            returns=ast.unparse(node.returns) if node.returns else 'Any',
            docstring=ast.get_docstring(node),
            is_generator=is_generator,
            accepts_kwargs=accepts_kwargs,
            accepts_children=accepts_children,
            required_params=required_params,
            optional_params=optional_params
        )

    def get_component(self, name: str) -> ComponentInfo | None:
        """Get component info by name."""
        return self.components.get(name)

    def get_all_components(self) -> list[ComponentInfo]:
        """Get all discovered components."""
        return list(self.components.values())


# Example usage
if __name__ == '__main__':
    scanner = ComponentScanner()
    root = Path.cwd()

    components = scanner.scan_workspace(root)

    print(f"Found {len(components)} components:")
    for name, info in components.items():
        print(f"\n{name}:")
        print(f"  File: {info.file_path}:{info.line_number}")
        print(f"  Returns: {info.returns}")
        print(f"  Required: {info.required_params}")
        print(f"  Optional: {info.optional_params}")
        if info.docstring:
            print(f"  Doc: {info.docstring[:60]}...")
```

### Phase 3: LSP Features Implementation

#### Main Server (server.py)

```python
"""TDOM Language Server Protocol implementation."""

import logging
from pathlib import Path
from pygls.server import LanguageServer
from lsprotocol import types as lsp

from .spec_parser import SpecificationParser
from .component_scanner import ComponentScanner
from .completions import CompletionProvider
from .hover import HoverProvider
from .diagnostics import DiagnosticProvider

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TDOMLanguageServer(LanguageServer):
    """TDOM Language Server."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Initialize data
        self.spec_data = None
        self.component_scanner = ComponentScanner()

        # Initialize providers
        self.completion_provider = None
        self.hover_provider = None
        self.diagnostic_provider = None


# Create server instance
server = TDOMLanguageServer("tdom-lsp", "v0.1.0")


@server.feature(lsp.INITIALIZE)
async def initialize(params: lsp.InitializeParams):
    """Initialize the language server."""
    logger.info("Initializing TDOM Language Server")

    # Parse specification
    spec_path = Path(__file__).parent / 'data' / 'tdom_spec.json'
    if spec_path.exists():
        import json
        server.spec_data = json.loads(spec_path.read_text())
        logger.info("Loaded TDOM specification")

    # Scan workspace for components
    if params.root_uri:
        workspace_path = Path(params.root_uri.replace('file://', ''))
        server.component_scanner.scan_workspace(workspace_path)
        logger.info(f"Scanned workspace: found {len(server.component_scanner.components)} components")

    # Initialize providers
    server.completion_provider = CompletionProvider(
        server.spec_data,
        server.component_scanner
    )
    server.hover_provider = HoverProvider(
        server.spec_data,
        server.component_scanner
    )
    server.diagnostic_provider = DiagnosticProvider(
        server.spec_data,
        server.component_scanner
    )

    return lsp.InitializeResult(
        capabilities=lsp.ServerCapabilities(
            text_document_sync=lsp.TextDocumentSyncOptions(
                open_close=True,
                change=lsp.TextDocumentSyncKind.Full,
            ),
            completion_provider=lsp.CompletionOptions(
                trigger_characters=["{", "<", " ", "="]
            ),
            hover_provider=True,
            definition_provider=True,
        )
    )


@server.feature(lsp.TEXT_DOCUMENT_COMPLETION)
def completions(params: lsp.CompletionParams) -> lsp.CompletionList:
    """Provide completions at cursor position."""
    if not server.completion_provider:
        return lsp.CompletionList(is_incomplete=False, items=[])

    document = server.workspace.get_document(params.text_document.uri)

    return server.completion_provider.provide_completions(
        document,
        params.position
    )


@server.feature(lsp.TEXT_DOCUMENT_HOVER)
def hover(params: lsp.HoverParams) -> lsp.Hover | None:
    """Provide hover information."""
    if not server.hover_provider:
        return None

    document = server.workspace.get_document(params.text_document.uri)

    return server.hover_provider.provide_hover(
        document,
        params.position
    )


@server.feature(lsp.TEXT_DOCUMENT_DID_CHANGE)
def did_change(params: lsp.DidChangeTextDocumentParams):
    """Handle document changes and publish diagnostics."""
    if not server.diagnostic_provider:
        return

    document = server.workspace.get_document(params.text_document.uri)

    diagnostics = server.diagnostic_provider.validate_document(document)

    server.publish_diagnostics(
        params.text_document.uri,
        diagnostics
    )


@server.feature(lsp.TEXT_DOCUMENT_DEFINITION)
def goto_definition(params: lsp.DefinitionParams) -> list[lsp.Location] | None:
    """Go to component definition."""
    document = server.workspace.get_document(params.text_document.uri)

    # Extract symbol at position
    line = document.lines[params.position.line]
    # TODO: Implement symbol extraction and lookup

    return None


def start():
    """Start the language server."""
    server.start_io()


if __name__ == '__main__':
    start()
```

#### Completions Provider (completions.py)

```python
"""Completion provider for TDOM components and attributes."""

import re
from lsprotocol import types as lsp
from pygls.workspace import Document

from .component_scanner import ComponentScanner


class CompletionProvider:
    """Provides completions for TDOM components and attributes."""

    def __init__(self, spec_data: dict, scanner: ComponentScanner):
        self.spec_data = spec_data
        self.scanner = scanner

    def provide_completions(
        self,
        document: Document,
        position: lsp.Position
    ) -> lsp.CompletionList:
        """Provide completions based on context."""
        line = document.lines[position.line]

        # Detect context
        context = self._detect_context(line, position.character)

        if context == 'component_name':
            return self._complete_component_names(line, position)
        elif context == 'component_attribute':
            return self._complete_component_attributes(line, position)
        elif context == 'special_attribute':
            return self._complete_special_attributes(line, position)

        return lsp.CompletionList(is_incomplete=False, items=[])

    def _detect_context(self, line: str, col: int) -> str:
        """Detect what kind of completion is needed."""
        # Check if we're after <{
        before_cursor = line[:col]

        # Component name context: <{My|
        if re.search(r'<\{\w*$', before_cursor):
            return 'component_name'

        # Component attribute context: <{Component} attr|
        if re.search(r'<\{\w+\}[^>]*$', before_cursor):
            component_match = re.search(r'<\{(\w+)\}', before_cursor)
            if component_match:
                return 'component_attribute'

        # Special attribute context: class=|, style=|, etc.
        if re.search(r'(class|style|data|aria)=\{?$', before_cursor):
            return 'special_attribute'

        return 'unknown'

    def _complete_component_names(
        self,
        line: str,
        position: lsp.Position
    ) -> lsp.CompletionList:
        """Complete component names."""
        items = []

        for comp_info in self.scanner.get_all_components():
            # Build parameter snippet
            params = []
            for i, param in enumerate(comp_info.params, 1):
                if param.name.startswith('**'):
                    continue  # Skip **kwargs in snippet
                if param.name == 'children':
                    continue  # Handle children separately

                if param.is_required:
                    params.append(f'{param.name}=${i}')

            param_text = ' '.join(params) if params else ''

            # Decide on self-closing vs with children
            if comp_info.accepts_children:
                insert_text = f'{comp_info.name}} {param_text}>$0</{{{comp_info.name}}}'
            else:
                insert_text = f'{comp_info.name}} {param_text}/>$0'

            doc_text = f"**{comp_info.name}**\n\n"
            doc_text += f"Returns: `{comp_info.returns}`\n\n"
            if comp_info.docstring:
                doc_text += comp_info.docstring + "\n\n"
            doc_text += "**Parameters:**\n"
            for param in comp_info.params:
                req = " (required)" if param.is_required else ""
                doc_text += f"- `{param.name}: {param.type_annotation}`{req}\n"

            items.append(lsp.CompletionItem(
                label=comp_info.name,
                kind=lsp.CompletionItemKind.Function,
                detail=f'({", ".join(p.name for p in comp_info.params if not p.name.startswith("**"))}) -> {comp_info.returns}',
                documentation=lsp.MarkupContent(
                    kind=lsp.MarkupKind.Markdown,
                    value=doc_text
                ),
                insert_text=insert_text,
                insert_text_format=lsp.InsertTextFormat.Snippet
            ))

        return lsp.CompletionList(
            is_incomplete=False,
            items=items
        )

    def _complete_component_attributes(
        self,
        line: str,
        position: lsp.Position
    ) -> lsp.CompletionList:
        """Complete component attributes based on component signature."""
        # Extract component name
        match = re.search(r'<\{(\w+)\}', line[:position.character])
        if not match:
            return lsp.CompletionList(is_incomplete=False, items=[])

        component_name = match.group(1)
        comp_info = self.scanner.get_component(component_name)

        if not comp_info:
            return lsp.CompletionList(is_incomplete=False, items=[])

        items = []
        for param in comp_info.params:
            if param.name == 'children' or param.name.startswith('**'):
                continue

            # Convert underscores to hyphens for attributes
            attr_name = param.name.replace('_', '-')

            req = " (required)" if param.is_required else " (optional)"
            default = f" = {param.default_value}" if param.default_value else ""

            items.append(lsp.CompletionItem(
                label=attr_name,
                kind=lsp.CompletionItemKind.Property,
                detail=f'{param.type_annotation}{req}{default}',
                insert_text=f'{attr_name}=$1',
                insert_text_format=lsp.InsertTextFormat.Snippet
            ))

        return lsp.CompletionList(
            is_incomplete=False,
            items=items
        )

    def _complete_special_attributes(
        self,
        line: str,
        position: lsp.Position
    ) -> lsp.CompletionList:
        """Complete special attributes like class, style, data, aria."""
        # Detect which special attribute
        match = re.search(r'(class|style|data|aria)=\{?$', line[:position.character])
        if not match:
            return lsp.CompletionList(is_incomplete=False, items=[])

        attr_name = match.group(1)
        items = []

        # Get special attribute info from spec
        if attr_name in self.spec_data.get('special_attributes', {}):
            attr_info = self.spec_data['special_attributes'][attr_name]

            # Provide snippet examples
            for example in attr_info.get('examples', []):
                code = example.get('code', '')
                # Extract just the value part
                value_match = re.search(rf'{attr_name}=(.+?)[>)]', code)
                if value_match:
                    value = value_match.group(1)
                    items.append(lsp.CompletionItem(
                        label=f'{attr_name} example',
                        kind=lsp.CompletionItemKind.Snippet,
                        detail=example.get('output', ''),
                        insert_text=value,
                        documentation=attr_info.get('description')
                    ))

        return lsp.CompletionList(
            is_incomplete=False,
            items=items
        )
```

### Phase 4: T-String Context Detection

#### Context Detection (context.py)

```python
"""Detect t-string context in Python code."""

import ast
from dataclasses import dataclass
from lsprotocol import types as lsp
from pygls.workspace import Document


@dataclass
class TStringContext:
    """Information about t-string at cursor position."""
    in_tstring: bool
    tstring_content: str | None
    cursor_offset: int  # Position within t-string
    component_name: str | None
    in_component_tag: bool
    in_attribute: bool


class ContextDetector:
    """Detect t-string and component context in Python code."""

    def detect_context(
        self,
        document: Document,
        position: lsp.Position
    ) -> TStringContext:
        """Detect if cursor is in a t-string and what context."""
        try:
            tree = ast.parse(document.source)
        except SyntaxError:
            return TStringContext(
                in_tstring=False,
                tstring_content=None,
                cursor_offset=0,
                component_name=None,
                in_component_tag=False,
                in_attribute=False
            )

        # Calculate absolute position in document
        line_offset = sum(len(line) + 1 for line in document.lines[:position.line])
        abs_position = line_offset + position.character

        # Walk AST to find TemplateStr nodes
        for node in ast.walk(tree):
            if isinstance(node, ast.TemplateStr):
                # Check if cursor is within this t-string
                if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
                    # Rough position check
                    if node.lineno <= position.line + 1 <= node.end_lineno:
                        return self._analyze_tstring(node, position, document)

        return TStringContext(
            in_tstring=False,
            tstring_content=None,
            cursor_offset=0,
            component_name=None,
            in_component_tag=False,
            in_attribute=False
        )

    def _analyze_tstring(
        self,
        node: ast.TemplateStr,
        position: lsp.Position,
        document: Document
    ) -> TStringContext:
        """Analyze t-string content for component context."""
        # Reconstruct t-string content
        content_parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                content_parts.append(value.value)
            else:
                # Interpolation - use placeholder
                content_parts.append('{...}')

        content = ''.join(content_parts)

        # Determine cursor offset within t-string
        # This is approximate - would need more precise position tracking
        line = document.lines[position.line]
        cursor_offset = position.character

        # Check if in component tag
        before_cursor = content[:cursor_offset]

        # Find component name if in component tag
        component_match = None
        if '<{' in before_cursor and '}' in before_cursor:
            import re
            match = re.search(r'<\{(\w+)\}', before_cursor)
            if match:
                component_match = match.group(1)

        in_component_tag = '<{' in before_cursor and '>' not in before_cursor
        in_attribute = component_match is not None and '=' in before_cursor.split(component_match)[-1]

        return TStringContext(
            in_tstring=True,
            tstring_content=content,
            cursor_offset=cursor_offset,
            component_name=component_match,
            in_component_tag=in_component_tag,
            in_attribute=in_attribute
        )
```

### Phase 5: Configuration & Client Integration

#### Configuration

Add workspace configuration support:

```python
@server.feature(lsp.WORKSPACE_DID_CHANGE_CONFIGURATION)
def did_change_configuration(params: lsp.DidChangeConfigurationParams):
    """Handle configuration changes."""
    settings = params.settings.get('tdomLsp', {})

    # Update component scanner patterns
    include_patterns = settings.get('includePatterns', ['**/*.py'])
    exclude_patterns = settings.get('excludePatterns', ['**/.venv/**', '**/node_modules/**'])

    # Re-scan workspace if needed
    # ...
```

#### VS Code Extension (Future)

Create a simple VS Code extension to integrate the LSP server:

```typescript
// clients/vscode/src/extension.ts
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';

export function activate(context: vscode.ExtensionContext) {
    const serverOptions = {
        command: 'tdom-lsp',
        args: []
    };

    const clientOptions = {
        documentSelector: [{ scheme: 'file', language: 'python' }]
    };

    const client = new LanguageClient(
        'tdomLsp',
        'TDOM Language Server',
        serverOptions,
        clientOptions
    );

    client.start();
}
```

## Data Flow Example

### Scenario: User Types `html(t"<{My|")`

**Step 1: Completion Request**
- User types in editor
- Editor sends `textDocument/completion` request to LSP server
- Position: line 10, character 15

**Step 2: Context Detection**
```python
# Server receives request
document = workspace.get_document(uri)
line = document.lines[10]  # 'result = html(t"<{My")'

# Detect context
before_cursor = line[:15]  # 'result = html(t"<{My'
context = detect_context(before_cursor)
# Returns: 'component_name'
```

**Step 3: Component Lookup**
```python
# Query component registry
prefix = 'My'
matches = [
    comp for comp in scanner.get_all_components()
    if comp.name.startswith(prefix)
]
# Found: MyComponent, MyCard, MyHeader
```

**Step 4: Build Completion Items**
```python
items = []
for comp in matches:
    # Build snippet
    params = [f'{p.name}=${i+1}' for i, p in enumerate(comp.params)
              if p.is_required and p.name != 'children']

    if comp.accepts_children:
        snippet = f'{comp.name}} {" ".join(params)}>$0</{{{comp.name}}}'
    else:
        snippet = f'{comp.name}} {" ".join(params)}/>$0'

    items.append(CompletionItem(
        label=comp.name,
        kind=Function,
        detail=comp.signature,
        documentation=comp.docstring,
        insertText=snippet,
        insertTextFormat=Snippet
    ))
```

**Step 5: Return to Editor**
```python
return CompletionList(
    is_incomplete=False,
    items=items
)
```

**Step 6: User Sees Completions**
```
MyComponent   (title: str, **attrs) -> Node
              A reusable component...

MyCard        (children: Iterable[Node], title: str) -> Node
              Card component with title

MyHeader      (level: int = 1) -> Node
              Header component
```

## Key Technical Decisions

1. **Use pygls** - Standard, well-maintained, editor-agnostic LSP library
2. **Hybrid Parsing** - Python AST for component discovery, TDOM parser for validation
3. **Specification as JSON** - Pre-parse specification.md once on initialization
4. **Workspace Scanning** - Index all components on startup + incremental updates
5. **Incremental Updates** - Re-scan only changed files when documents change
6. **Cache Strategy** - LRU cache for parsed documents and AST trees
7. **Error Tolerance** - Continue working even with syntax errors in some files
8. **Type Hints** - Leverage Python 3.14 type annotations for better completions

## Benefits

### Developer Experience

1. **Autocomplete Everywhere**
   - Components discovered automatically
   - No manual configuration needed
   - Correct prop suggestions based on signatures

2. **Type Safety**
   - Validate prop types against component signatures
   - Catch errors before runtime
   - Required vs optional props clearly marked

3. **Documentation at Your Fingertips**
   - Inline component documentation from docstrings
   - Hover to see parameter types and defaults
   - Examples from specification

4. **Smart Navigation**
   - Jump to component definition with F12
   - Quick peek at implementation
   - Find all usages

5. **Special Attribute Support**
   - Context-aware suggestions for class, style, data, aria
   - Snippet examples for common patterns
   - Validation of special attribute syntax

6. **Error Prevention**
   - Catch missing required props
   - Detect wrong prop types
   - Warn about incorrect component usage
   - Real-time feedback as you type

### Team Benefits

1. **Consistency** - Shared understanding of component APIs
2. **Onboarding** - New developers discover components easily
3. **Refactoring** - Rename components with confidence
4. **Documentation** - Docs stay in sync with code

## Next Steps

### Phase 0: Test-Driven Specification Dataset (START HERE)

**Goal**: Validate that the specification can be parsed and used as a dataset before building the LSP server.

1. ⬜ **Create test structure**
   ```
   tests/
   ├── test_spec_dataset.py          # Tests for specification data
   ├── fixtures/
   │   └── sample_spec_section.md    # Small spec excerpts for testing
   ```

2. ⬜ **Write tests for specification dataset** (`tests/test_spec_dataset.py`):
   ```python
   def test_special_attributes_parsed():
       """Test that special attributes are correctly extracted."""
       spec = parse_specification()
       assert 'class' in spec.special_attributes
       assert 'style' in spec.special_attributes
       assert 'data' in spec.special_attributes
       assert 'aria' in spec.special_attributes

   def test_class_attribute_info():
       """Test class attribute has correct metadata."""
       spec = parse_specification()
       class_attr = spec.special_attributes['class']
       assert 'list' in class_attr.type_hint
       assert 'dict' in class_attr.type_hint
       assert len(class_attr.examples) > 0

   def test_void_elements_list():
       """Test void elements are correctly listed."""
       spec = parse_specification()
       assert 'br' in spec.void_elements
       assert 'img' in spec.void_elements
       assert 'div' not in spec.void_elements

   def test_content_elements_list():
       """Test content elements requiring escaping."""
       spec = parse_specification()
       assert 'script' in spec.content_elements
       assert 'style' in spec.content_elements
       assert 'div' not in spec.content_elements

   def test_format_specifiers():
       """Test format specifiers are documented."""
       spec = parse_specification()
       assert ':safe' in spec.format_specifiers
       assert ':unsafe' in spec.format_specifiers

   def test_component_syntax_rules():
       """Test component invocation syntax is documented."""
       spec = parse_specification()
       assert 'self_closing' in spec.component_syntax
       assert 'with_children' in spec.component_syntax
       assert 'attribute_conversion' in spec.component_syntax

   def test_attribute_patterns():
       """Test attribute patterns are documented."""
       spec = parse_specification()
       assert 'quoted_string' in spec.attribute_patterns
       assert 'interpolated' in spec.attribute_patterns
       assert 'spread' in spec.attribute_patterns

   def test_examples_have_code_and_output():
       """Test that examples contain both code and expected output."""
       spec = parse_specification()
       class_attr = spec.special_attributes['class']
       for example in class_attr.examples:
           assert 'code' in example
           assert 'output' in example
           assert example['code'] != ''

   def test_dataset_can_be_serialized():
       """Test that dataset can be converted to JSON."""
       spec = parse_specification()
       import json
       json_str = json.dumps(spec.to_dict(), indent=2)
       assert json_str

       # Should be able to parse it back
       data = json.loads(json_str)
       assert data['special_attributes']['class']

   def test_spec_json_file_exists():
       """Test that tdom_spec.json can be generated."""
       from pathlib import Path
       spec = parse_specification()
       output_path = Path('tdom_spec.json')
       spec.save_json(output_path)

       assert output_path.exists()

       # Should be valid JSON
       import json
       data = json.loads(output_path.read_text())
       assert 'special_attributes' in data
   ```

3. ⬜ **Write minimal spec_parser.py to make tests pass**
   - Start with simple regex-based parsing
   - Extract special attributes section by section
   - Build structured data model
   - Iterate until all tests pass

4. ⬜ **Validate generated dataset**
   - Manually inspect `tdom_spec.json`
   - Verify all special attributes are present
   - Check that examples are correctly extracted
   - Ensure data structure is LSP-friendly

5. ⬜ **Document the dataset format**
   - Add JSON schema or TypedDict definitions
   - Document what each field means
   - Provide examples of how LSP features will use the data

**Success Criteria for Phase 0:**
- ✅ All tests pass
- ✅ `tdom_spec.json` generated and validated
- ✅ Dataset structure documented
- ✅ Clear path to using dataset in LSP features

### Immediate (Phase 1)

6. ⬜ Create `tdom-lsp` package structure
7. ⬜ Implement full `spec_parser.py` based on validated approach
8. ⬜ Add comprehensive tests for edge cases
9. ⬜ Integrate spec parser into LSP server initialization

### Short Term (Phase 2-3)

10. ⬜ **Write component scanner tests first** with fixture files
11. ⬜ Implement `component_scanner.py` for AST-based component discovery
12. ⬜ Build basic LSP server with pygls
13. ⬜ Implement completion provider for component names
14. ⬜ Implement completion provider for component attributes

### Medium Term (Phase 4)

15. ⬜ Add t-string context detection
16. ⬜ Implement hover provider with documentation
17. ⬜ Add go-to-definition support
18. ⬜ Implement diagnostics for validation
19. ⬜ Add special attribute handling (class, style, data, aria)

### Long Term (Phase 5)

20. ⬜ Create VS Code extension for easy installation
21. ⬜ Add configuration options
22. ⬜ Support for incremental updates
23. ⬜ Performance optimization with caching
24. ⬜ Neovim plugin
25. ⬜ Documentation and examples
26. ⬜ Publish to PyPI

## Success Metrics

- **Adoption**: Number of projects using the LSP server
- **Completions**: Accuracy of component suggestions
- **Performance**: Response time < 100ms for completions
- **Coverage**: % of components discoverable by scanner
- **Errors Caught**: Validation catches real issues

## Future Enhancements

1. **Refactoring Support**
   - Rename component across all usages
   - Extract component from selection
   - Inline component

2. **Code Actions**
   - Add missing required props
   - Convert to different component style
   - Extract inline styles to dict

3. **Semantic Tokens**
   - Syntax highlighting for t-strings
   - Different colors for components vs HTML tags

4. **Workspace Symbols**
   - Search for components by name
   - List all components in workspace

5. **Call Hierarchy**
   - Show component usage tree
   - Find all callers of component

6. **Template Validation**
   - Validate HTML structure in t-strings
   - Check for unclosed tags
   - Validate special attribute usage

7. **Integration with Ruff/Pyright**
   - Coordinate with other Python LSP servers
   - Share type information
   - Combined diagnostics

## Conclusion

This plan provides a comprehensive roadmap for building a TDOM LSP server that will significantly improve the developer experience when working with TDOM components. By leveraging Python's AST, the TDOM specification, and the pygls library, we can create an intelligent language server that provides autocomplete, validation, documentation, and navigation features that make working with TDOM components feel as natural as working with native Python code.

The phased approach allows for incremental development and testing, with clear milestones and success criteria at each stage. The end result will be a powerful tool that helps developers write better TDOM code faster and with more confidence.
