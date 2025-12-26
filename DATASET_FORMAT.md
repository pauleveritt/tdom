# TDOM Specification Dataset Format

This document describes the format of `tdom_spec.json`, the structured dataset
extracted from `specification.md` for use in the TDOM LSP server.

## Overview

The `tdom_spec.json` file contains structured information about TDOM syntax,
special attributes, HTML elements, and component patterns. It is automatically
generated from `specification.md` using the `spec_parser.py` module.

## Regenerating the Dataset

To regenerate `tdom_spec.json` from `specification.md`:

```bash
python generate_spec_json.py
```

This will parse the specification and output:

- ✅ All special attributes (class, style, data, aria)
- ✅ Examples with code and expected output
- ✅ Component syntax rules
- ✅ Attribute patterns
- ✅ Element lists (void, content)

## JSON Structure

### Top-Level Keys

```json
{
  "special_attributes": { [key: string]: SpecialAttributeInfo },
  "void_elements": string[],
  "content_elements": string[],
  "format_specifiers": { [key: string]: string },
  "component_syntax": { [key: string]: string },
  "attribute_patterns": { [key: string]: AttributePattern }
}
```

## Data Types

### SpecialAttributeInfo

Information about special attributes that have custom handling in TDOM.

```typescript
{
  "name": string,              // Attribute name (class, style, data, aria)
  "description": string,       // Human-readable description
  "type_hint": string,         // Python type hint (e.g., "list[str] | dict[str, bool]")
  "examples": Example[],       // Code examples with outputs
  "special_handling": string | null  // Notes about special behavior
}
```

**Example:**

```json
{
  "class": {
    "name": "class",
    "description": "The `class` attribute has special handling for flexible composition.",
    "type_hint": "list[str] | dict[str, bool] | str",
    "examples": [
      {
        "code": "classes = [\"btn\", \"btn-primary\"]\nhtml(t'<button class={classes}>Click</button>')",
        "output": "<button class=\"btn btn-primary\">Click</button>"
      }
    ],
    "special_handling": "Multiple interpolations treated as strings"
  }
}
```

### Example

Code example with expected output.

```typescript
{
  "code": string,     // Python code snippet (display only, not executed)
  "output": string    // Expected HTML output
}
```

**Important: Code Examples Are Display-Only**

The `code` field contains **complete, executable Python code snippets** stored as JSON strings. However, these code examples are **never executed** by the LSP or other consumers of this dataset. They are purely for **documentation and display purposes**.

**What the code field contains:**

```json
{
  "code": "classes = [\"btn\", \"active\"]\nhtml(t'<button class={classes}>Click</button>')",
  "output": "<button class=\"btn active\">Click</button>"
}
```

The code string includes:
- Variable setup/context (e.g., `classes = [...]`)
- The actual tdom template call (e.g., `html(t'...')`)
- Newlines represented as `\n` for multi-line snippets

**How it's used (NOT executed):**

1. **Display in documentation** - Shown to users as syntax-highlighted examples
2. **Hover tooltips** - LSP displays code in markdown code blocks
3. **Completion examples** - Pattern extraction for snippet suggestions
4. **Testing reference** - Humans can verify behavior matches docs

The LSP reads these code strings and displays them like this:

```python
# Hover tooltip shows:
**Examples:**
```python
classes = ["btn", "active"]
html(t'<button class={classes}>Click</button>')
```
*Output:* `<button class="btn active">Click</button>`
```

**Security note:** Since code examples are never passed to `eval()`, `exec()`, or `compile()`, there are no security concerns. The strings are treated as static text/documentation, similar to how tools like Sphinx or MkDocs handle code examples in documentation.

### AttributePattern

Pattern for attribute syntax.

```typescript
{
  "pattern": string,      // Syntax pattern (e.g., 'attr="value"')
  "description": string   // Description of the pattern
}
```

## Field Descriptions

### special_attributes

Object containing information about the four special attributes in TDOM:

- **`class`**: Accepts lists, dicts, or strings for flexible class composition
- **`style`**: Accepts dicts (CSS properties) or strings
- **`data`**: Expands dict keys to `data-*` attributes
- **`aria`**: Expands dict keys to `aria-*` attributes with special boolean
  handling

Each special attribute includes:

- Type hints for LSP completions
- Multiple code examples
- Notes about special behavior

### void_elements

Array of HTML void elements that don't require closing tags:

```json
["br", "hr", "img", "input", "meta", "link", ...]
```

**LSP Usage:**

- Auto-complete void elements with self-closing syntax
- Don't suggest closing tags for void elements
- Validate that void elements don't have children

### content_elements

Array of HTML elements where content needs special escaping:

```json
["script", "style", "title", "textarea"]
```

**LSP Usage:**

- Warn about interpolated content in these elements
- Suggest using `:safe` format specifier
- Provide security guidance in hover docs

### format_specifiers

Object mapping format specifiers to their descriptions:

```json
{
  ":safe": "Mark string as safe HTML (no escaping)",
  ":unsafe": "Force escaping even for Markup objects",
  ":safetree": "Parse HTML string into Element tree (proposed)"
}
```

**LSP Usage:**

- Auto-complete format specifiers after `{var:`
- Show description in hover/completion docs
- Validate format specifier usage

### component_syntax

Object describing component invocation patterns:

```json
{
  "self_closing": "<{ComponentName} prop={value} />",
  "with_children": "<{ComponentName}>children</{ComponentName}>",
  "attribute_conversion": "Hyphens in attributes become underscores in parameters",
  "children_optional": "children parameter receives empty tuple if not provided"
}
```

**LSP Usage:**

- Provide snippet templates for component invocation
- Show syntax patterns in hover docs
- Validate component invocation syntax
- Convert hyphenated attributes to underscored parameters

### attribute_patterns

Object describing attribute syntax variations:

```json
{
  "quoted_string": {
    "pattern": "attr=\"value\"",
    "description": "Static string attribute"
  },
  "interpolated": {
    "pattern": "attr={value}",
    "description": "Dynamic interpolated value"
  },
  "multiple_interpolations": {
    "pattern": "attr=\"{val1}-{val2}\"",
    "description": "Mixed static and dynamic"
  },
  "spread": {
    "pattern": "{attrs}",
    "description": "Spread dict into attributes"
  }
}
```

**LSP Usage:**

- Provide completion snippets for different attribute patterns
- Show pattern examples in documentation
- Validate attribute syntax

## LSP Feature Usage

### Completions

**Component Attributes:** When user types `<{MyComponent} attr|`:

1. Look up component signature from workspace
2. Suggest attributes based on function parameters
3. Use `special_attributes` to provide enhanced completions for `class`,
   `style`, `data`, `aria`
4. Show examples from `attribute_patterns`

**Format Specifiers:** When user types `{value:|`:

1. Suggest format specifiers from `format_specifiers`
2. Show description for each specifier

**Special Attributes:** When user types `class=`, `style=`, `data=`, or `aria=`:

1. Look up attribute in `special_attributes`
2. Show type hints for expected values
3. Provide examples from `examples` array
4. Display `special_handling` notes if present

### Hover

**On Special Attribute:** When hovering over `class=`, `style=`, `data=`, or
`aria=`:

```markdown
**class**: list[str] | dict[str, bool] | str

The `class` attribute has special handling for flexible composition.

**Examples:** \`\`\`python classes = ["btn", "active"]
html(t'<button class={classes}>Click</button>')

# Output: <button class="btn active">Click</button>

\`\`\`

**Note:** Multiple interpolations treated as strings
```

**On Format Specifier:** When hovering over `:safe`:

```markdown
**:safe**

Mark string as safe HTML (no escaping)
```

### Diagnostics

**Void Element with Children:** Use `void_elements` to detect when a void
element incorrectly has children:

```python
# ❌ Error: void elements cannot have children
html(t"<br>text</br>")
```

**Content Element Without :safe:** Use `content_elements` to warn about
unescaped interpolations:

```python
# ⚠️  Warning: Consider using :safe if content is trusted
user_script = "<script>...</script>"
html(t"<script>{user_script}</script>")
```

### Signature Help

**Component Invocation:** Use `component_syntax` to show syntax patterns while
typing:

```
<{ComponentName} ■
                 │
                 └─ Syntax: prop={value} or prop="value"
                    Use hyphens for multi-word: data-user-id={123}
                    Parameter receives: data_user_id
```

## Testing

The dataset format is validated by `tests/test_spec_dataset.py`:

```bash
# Run tests
pytest tests/test_spec_dataset.py -v
```

Tests verify:

- ✅ All special attributes are parsed
- ✅ Type hints are present
- ✅ Examples have code and output
- ✅ Element lists are complete
- ✅ Format specifiers are documented
- ✅ Component syntax rules are present
- ✅ Dataset can be serialized to JSON
- ✅ JSON can be parsed back

## Version History

- **v1.0** (Initial): Basic dataset structure with special attributes, element
  lists, and patterns
  - 4 special attributes (class, style, data, aria)
  - 6 void elements
  - 4 content elements
  - 3 format specifiers
  - 4 component syntax rules
  - 4 attribute patterns

## Future Enhancements

Potential additions to the dataset:

1. **HTML Element Reference**
   - Complete list of valid HTML elements
   - Categorization (block, inline, etc.)
   - Valid attributes per element

2. **Component Examples**
   - Built-in component patterns
   - Common use cases
   - Anti-patterns to avoid

3. **Validation Rules**
   - Attribute value constraints
   - Required attribute combinations
   - Deprecated patterns

4. **Internationalization**
   - Multi-language descriptions
   - Localized examples

5. **Schema Versioning**
   - JSON schema definition
   - Version compatibility checks
   - Migration guides
