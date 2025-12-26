# TDOM Language Server

Language Server Protocol (LSP) implementation for TDOM components, providing intelligent IDE features for Python 3.14+ t-string templates.

## Features

### ✅ Component Completions

Auto-complete TDOM components when typing `<{`:

```python
html(t"<{MyC|")  # → Suggests MyComponent, MyCard, etc.
```

Includes:
- Component signature
- Parameter types and defaults
- Docstring documentation
- Required vs optional parameters

### ✅ Attribute Completions

Auto-complete component attributes based on function signature:

```python
html(t'<{Card} ti|')  # → Suggests title, subtitle based on Card params
```

Features:
- Converts hyphens to underscores (data-user-id → data_user_id)
- Shows parameter types
- Indicates required vs optional
- Shows default values

### ✅ Special Attribute Support

Enhanced completions for special attributes:
- `class`: Lists, dicts, conditional classes
- `style`: Dict or string syntax
- `data`: Expands to data-* attributes
- `aria`: Expands to aria-* attributes with boolean handling

### ✅ Hover Documentation

Hover over components or attributes for inline documentation:

**Component hover:**
```markdown
**CardComponent**

def CardComponent(children: Iterable[Node], title: str, subtitle: str | None = None, **attrs: Any) -> Node

A card component with title and optional subtitle.

Parameters:
- children: Iterable[Node] (required)
- title: str (required)
- subtitle: str | None (optional) = None
```

**Special attribute hover:**
```markdown
**class**: list[str] | dict[str, bool] | str

The `class` attribute has special handling for flexible composition.

Examples:
[code examples with outputs]
```

### ✅ Diagnostics

Real-time validation:
- ❌ Missing required component attributes
- ❌ Void elements with closing tags
- ⚠️  Unescaped content in script/style/title/textarea

### ✅ Context Detection

Intelligent context awareness:
- Detects when cursor is in t-string
- Identifies component invocations
- Understands attribute vs content positions

## Installation

### Basic Installation

```bash
# From the tdom project root
pip install -e .
```

### With LSP Support (Future)

```bash
pip install tdom[lsp]  # Installs pygls and dependencies
```

## Architecture

```
tdom_lsp/
├── __init__.py              # Package initialization
├── server.py                # Main LSP server
├── spec_parser.py           # Specification parser
├── component_scanner.py     # AST-based component discovery
├── completions.py           # Completion provider
├── hover.py                 # Hover provider
├── diagnostics.py           # Diagnostic provider
├── context.py               # T-string context detection
└── data/
    └── tdom_spec.json       # Parsed specification data
```

## How It Works

### 1. Specification Parsing

The LSP server loads `tdom_spec.json` containing:
- Special attribute rules (class, style, data, aria)
- Void element list (br, hr, img, etc.)
- Content element list (script, style, etc.)
- Format specifiers (:safe, :unsafe, :safetree)
- Component syntax patterns

### 2. Component Discovery

The component scanner uses Python's AST to find components:

```python
def MyComponent(title: str, **attrs) -> Node:
    return html(t"<div {attrs}><h1>{title}</h1></div>")
```

Extracted metadata:
- Function name, parameters, types
- Required vs optional parameters
- Docstrings
- File location and line number
- Whether it accepts children
- Whether it's a generator

### 3. Completion Generation

When user types `<{My`:
1. Detect context (component name position)
2. Query component registry for matches
3. Build completion items with:
   - Snippet for invocation
   - Parameter details
   - Documentation
4. Return to editor

### 4. Hover Information

When hovering over component:
1. Extract symbol at cursor
2. Look up in component registry
3. Format markdown documentation
4. Show signature, params, docstring
5. Include file location

### 5. Diagnostics

On document change:
1. Parse document for components
2. Extract attributes from invocations
3. Validate required params present
4. Check void element usage
5. Warn about unsafe content
6. Publish diagnostics to editor

## Component Scanner

The component scanner identifies TDOM components by:

**Detection Criteria:**
- Function returns: `Node`, `Template`, `Element`, `Fragment`
- Iterable returns: `Iterable[Node]`, `Iterable[Template]`
- Generator functions with yield statements

**Extracted Information:**
- Name and signature
- Parameter names, types, defaults
- Required vs optional parameters
- Docstring documentation
- File path and line number
- Children support detection
- **kwargs support

**Example:**

```python
def Card(children: Iterable[Node], title: str, subtitle: str | None = None, **attrs: Any) -> Node:
    """A card component with title and optional subtitle."""
    return html(t'<div class="card" {attrs}>...')
```

Extracted:
```python
ComponentInfo(
    name="Card",
    params=[
        ParamInfo(name="children", type="Iterable[Node]", required=True),
        ParamInfo(name="title", type="str", required=True),
        ParamInfo(name="subtitle", type="str | None", required=False, default="None"),
    ],
    accepts_children=True,
    accepts_kwargs=True,
    docstring="A card component with title and optional subtitle.",
    ...
)
```

## Testing

```bash
# Run all LSP tests
pytest tests/lsp_tests/ -v

# Run component scanner tests
pytest tests/lsp_tests/test_component_scanner.py -v

# Run specification dataset tests
pytest tests/test_spec_dataset.py -v
```

## Usage

### Programmatic Usage

```python
from pathlib import Path
from tdom_lsp.server import TDOMLanguageServer

# Create server
server = TDOMLanguageServer()

# Initialize with workspace
workspace = Path("/path/to/project")
server.initialize(workspace)

# Get completions
line = '<{MyC'
completions = server.get_completions("", line, len(line))

# Get hover info
hover = server.get_hover("", line, 3)
```

### Command Line

```bash
# Run server (demo mode)
python -m tdom_lsp.server
```

## Future Enhancements

### Phase 6: Full LSP Integration

- [ ] Complete pygls integration
- [ ] JSON-RPC communication
- [ ] Incremental document sync
- [ ] Performance optimizations

### Phase 7: Advanced Features

- [ ] Go-to-definition
- [ ] Find references
- [ ] Rename refactoring
- [ ] Code actions (add missing props)
- [ ] Signature help
- [ ] Workspace symbols

### Phase 8: Editor Integration

- [ ] VS Code extension
- [ ] Neovim plugin configuration
- [ ] PyCharm plugin
- [ ] Sublime Text LSP config

## Development

### Project Structure

```
tdom/
├── tdom/                    # Main tdom package
├── tdom_lsp/               # LSP server package
│   ├── __init__.py
│   ├── server.py
│   ├── component_scanner.py
│   ├── completions.py
│   ├── hover.py
│   ├── diagnostics.py
│   ├── context.py
│   ├── spec_parser.py
│   └── data/
│       └── tdom_spec.json
├── tests/
│   ├── test_spec_dataset.py
│   └── lsp_tests/
│       ├── test_component_scanner.py
│       └── fixtures/
│           └── sample_components.py
├── specification.md         # TDOM syntax specification
├── tdom_spec.json          # Parsed specification
├── DATASET_FORMAT.md       # Dataset documentation
└── plan.md                 # Implementation plan
```

### Adding New Features

1. **Add tests first** in `tests/lsp_tests/`
2. **Implement feature** in appropriate module
3. **Update documentation** in this README
4. **Run tests** to validate

### Regenerating Specification Data

```bash
python generate_spec_json.py
```

## Contributing

Contributions welcome! Please:
1. Write tests for new features
2. Follow existing code style
3. Update documentation
4. Ensure all tests pass

## License

MIT License - See LICENSE file

## Related Projects

- [pygls](https://github.com/openlawlibrary/pygls) - Python Language Server Protocol
- [tdom](https://github.com/t-strings/tdom) - TDOM HTML templating

## Status

**Current Phase: 4 (Core Features Complete)**

✅ Phase 0: Specification dataset validation
✅ Phase 1: Package structure
✅ Phase 2: Component scanner
✅ Phase 3: Completion and hover providers
✅ Phase 4: Diagnostics and context detection
⏳ Phase 5: Documentation and examples
⬜ Phase 6: Full pygls integration
⬜ Phase 7: Advanced LSP features
⬜ Phase 8: Editor plugins
