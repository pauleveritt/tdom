# TDOM HTML Syntax Specification

This document describes the HTML syntax, special rules, attribute handling, and
component calling conventions in TDOM.

## Overview

TDOM is a Python 3.14+ templating system that uses t-strings (template strings)
to create HTML. It provides JSX-like syntax while remaining pure Python.

## Basic HTML Structure

### Elements

**Standard Elements:**

```python
html(t"<div>Hello World</div>")
# Output: <div>Hello World</div>
```

**Void Elements:** Void elements (br, hr, img, input, meta, link, etc.) can be
written with or without self-closing syntax:

```python
html(t"<br>")      # Output: <br />
html(t"<br />")    # Output: <br />
html(t"<img src='pic.png'>")  # Output: <img src="pic.png" />
```

**Nested Elements:**

```python
html(t"<div><span>Nested</span> content</div>")
# Output: <div><span>Nested</span> content</div>
```

### Text Content

**Plain Text:**

```python
html(t"Hello, world!")
# Output: Hello, world!
```

**Automatic Escaping:** All interpolated text is automatically escaped to
prevent XSS:

```python
user_input = "<script>alert('xss')</script>"
html(t"<p>{user_input}</p>")
# Output: <p>&lt;script&gt;alert('xss')&lt;/script&gt;</p>
```

**HTML Entities:** Entities in static strings are converted:

```python
html(t"Panini&apos;s")
# Output: Panini's
```

### Comments

```python
html(t"<!-- This is a comment -->")
# Output: <!--This is a comment-->
```

### DOCTYPE

```python
html(t"<!DOCTYPE html><div>Content</div>")
# Output: <!DOCTYPE html><div>Content</div>
```

## Attribute Syntax

### Basic Attributes

**String Attributes (Quoted):**

```python
html(t'<a href="https://example.com">Link</a>')
# Output: <a href="https://example.com">Link</a>
```

**Interpolated Attributes (Unquoted):**

```python
element_id = "my-button"
html(t"<button id={element_id}>Click</button>")
# Output: <button id="my-button">Click</button>
```

**Multiple Interpolations in One Attribute:**

```python
first = "Alice"
last = "Smith"
html(t'<button data-name="{first} {last}">Click</button>')
# Output: <button data-name="Alice Smith">Click</button>
```

**Mixed Static and Dynamic:**

```python
counter = 3
html(t'<div data-id="item-{counter}-suffix"></div>')
# Output: <div data-id="item-3-suffix"></div>
```

### Boolean Attributes

**True Value:** Renders attribute name without value:

```python
html(t"<button disabled={True}>Submit</button>")
# Output: <button disabled>Submit</button>
```

**False Value:** Attribute is omitted entirely:

```python
html(t"<button disabled={False}>Submit</button>")
# Output: <button>Submit</button>
```

**Bare Attributes:** Static boolean attributes work as expected:

```python
html(t"<input disabled>")
# Output: <input disabled />
```

### Special Attribute: `class`

The `class` attribute has special handling for flexible composition.

**List of Classes:**

```python
classes = ["btn", "btn-primary", "active"]
html(t'<button class={classes}>Click</button>')
# Output: <button class="btn btn-primary active">Click</button>
```

**Conditional Classes with Dictionaries:**

```python
classes = ["btn", {"active": True, "disabled": False}]
html(t'<button class={classes}>Click</button>')
# Output: <button class="btn active">Click</button>
```

**Mixed Lists and Dictionaries:**

```python
classes = ["btn", "btn-primary", {"active": True}, None, False and "disabled"]
html(t'<button class={classes}>Click</button>')
# Output: <button class="btn btn-primary active">Click</button>
```

**Note on Multiple Interpolations:** When using multiple interpolations in a
class attribute, they are NOT combined using classnames logic, but treated as
string concatenation:

```python
classes1 = ["btn", "btn-primary"]
classes2 = [{"active": True}]
html(t'<button class="{classes1} {classes2}">Click</button>')
# Output: <button class="['btn', 'btn-primary'] [{'active': True}]">Click</button>
```

### Special Attribute: `style`

**Dictionary Syntax:**

```python
styles = {"color": "red", "font-weight": "bold", "margin": "10px"}
html(t"<p style={styles}>Important</p>")
# Output: <p style="color: red; font-weight: bold; margin: 10px">Important</p>
```

**String Syntax:**

```python
html(t'<p style="color: red">Important</p>')
# Output: <p style="color: red">Important</p>
```

### Special Attributes: `data` and `aria`

**Dictionary Expansion:** The `data` and `aria` attributes expand dictionaries
into individual attributes:

```python
data_attrs = {"user-id": 123, "role": "admin"}
html(t"<div data={data_attrs}>Content</div>")
# Output: <div data-user-id="123" data-role="admin">Content</div>
```

```python
aria_attrs = {"label": "Close dialog", "hidden": True}
html(t"<div aria={aria_attrs}>Content</div>")
# Output: <div aria-label="Close dialog" aria-hidden="true">Content</div>
```

**ARIA Boolean Handling:** Note that boolean values in `aria` attributes are
converted to strings `"true"` or `"false"` per the ARIA specification:

```python
aria_attrs = {"hidden": True}
html(t"<div aria={aria_attrs}>Content</div>")
# Output: <div aria-hidden="true">Content</div>
```

### Attribute Spreading

**Basic Spreading:** Use curly braces around a dictionary variable to spread its
attributes:

```python
attrs = {"href": "https://example.com", "target": "_blank"}
html(t"<a {attrs}>Link</a>")
# Output: <a href="https://example.com" target="_blank">Link</a>
```

**Combined Spreading:** You can combine spreading with individual attributes:

```python
base_attrs = {"id": "my-link"}
target = "_blank"
html(t'<a {base_attrs} target="{target}">Link</a>')
# Output: <a id="my-link" target="_blank">Link</a>
```

**Spreading with Special Attributes:** Special attributes like `class` behave
correctly when spread:

```python
classes = ["btn", {"active": True}]
attrs = {"class": classes, "id": "act_now", "data": {"wow": "such-attr"}}
html(t'<button {attrs}>Click</button>')
# Output: <button class="btn active" id="act_now" data-wow="such-attr">Click</button>
```

## Component Syntax

### Component Definition

A component is a Python callable (function or class) that returns HTML content.

**Basic Function Component:**

```python
def Heading() -> Template:
    return t"<h1>My Title</h1>"

html(t"<{Heading} />")
# Output: <h1>My Title</h1>
```

**Component with Props:**

```python
def Heading(title: str) -> Template:
    return t"<h1>{title}</h1>"

html(t'<{Heading} title="My Title" />')
# Output: <h1>My Title</h1>
```

**Component with Children:**

```python
from typing import Iterable
from tdom import Node

def Heading(children: Iterable[Node], title: str) -> Node:
    return html(t"<h1>{title}</h1><div>{children}</div>")

html(t'<{Heading} title="My Title">Child</{Heading}>')
# Output: <h1>My Title</h1><div>Child</div>
```

**Component with All Features:**

```python
def Card(children: Iterable[Node], title: str, subtitle: str | None = None, **attrs: Any) -> Node:
    return html(t"""
        <div {attrs}>
            <h2>{title}</h2>
            {subtitle and t'<h3>{subtitle}</h3>'}
            <div class="content">{children}</div>
        </div>
    """)
```

### Component Invocation

**Self-Closing Syntax (No Children):**

```python
html(t"<{Heading} />")
html(t'<{Heading} title="My Title" />')
```

**With Children (Closing Tag Required):**

```python
html(t'<{Heading} title="My Title">Content</{Heading}>')
```

**Attribute Syntax:**

- Static string attributes: `title="My Title"`
- Interpolated attributes: `count={42}`
- Hyphens in attribute names: `data-value={123}` (becomes `data_value`
  parameter)
- Spreading: `<{Component} {attrs} />`

### Component Rules

1. **Component name must be in curly braces:** `<{ComponentName}>` not
   `<ComponentName>`

2. **Hyphens converted to underscores:**

   ```python
   # Invocation: third-arg="comp1"
   # Function parameter: third_arg: str
   def MyComponent(third_arg: str):
       pass
   ```

3. **Children parameter is optional:**
   - If component accepts `children` parameter, it receives them if provided
   - If not provided, `children` is an empty tuple `()`
   - If component doesn't accept `children`, they are silently ignored

4. **Return types:** Components can return:
   - `Node` (Element, Text, Fragment, etc.)
   - `Template` (will be processed by html())
   - `Iterable[Template]` (for generators)
   - `Iterable[Node]`

5. **Closing tag matching:** When using closing tag syntax, the closing tag must
   reference the same component:

   ```python
   # Correct:
   html(t'<{Heading} title="Hi">Content</{Heading}>')

   # Error: mismatched closing tag
   html(t'<{Heading} title="Hi">Content</{OtherComponent}>')
   ```

### Generator Components

Components can be generators for memory efficiency:

```python
def Todos() -> Iterable[Template]:
    for todo in ["first", "second", "third"]:
        yield t"<li>{todo}</li>"

html(t"<ul><{Todos} /></ul>")
# Output: <ul><li>first</li><li>second</li><li>third</li></ul>
```

### Class-Based Components

Components can be classes using dataclasses:

```python
from dataclasses import dataclass

@dataclass
class Card:
    children: Iterable[Node]
    title: str
    subtitle: str | None = None

    def __call__(self) -> Node:
        return html(t"""
            <div class='card'>
                <h2>{self.title}</h2>
                {self.subtitle and t'<h3>{self.subtitle}</h3>'}
                <div class="content">{self.children}</div>
            </div>
        """)

html(t"<{Card} title='My Card' subtitle='Subtitle'><p>Content</p></{Card}>")
# Output: <div class='card'><h2>My Card</h2><h3>Subtitle</h3><div class="content"><p>Content</p></div></div>
```

### Passing Components as Props

Components can be passed as props to other components:

```python
def DefaultHeading() -> Template:
    return t"<h1>Default</h1>"

def Body(heading: Callable) -> Template:
    return t"<body><{heading} /></body>"

html(t"<{Body} heading={DefaultHeading} />")
# Output: <body><h1>Default</h1></body>
```

## Interpolation and Expressions

### Variable Interpolation

**Simple Variables:**

```python
name = "Alice"
html(t"<p>Hello, {name}!</p>")
# Output: <p>Hello, Alice!</p>
```

### Expressions

**Arithmetic:**

```python
html(t"<div>{1 + 3}</div>")
# Output: <div>4</div>
```

**Function Calls:**

```python
def make_big(s: str) -> str:
    return f"SO VERY BIG: {s.upper()}"

html(t"<div>{make_big('hello')}</div>")
# Output: <div>SO VERY BIG: HELLO</div>
```

**String Operations:**

```python
html(t"<div>{','.join(['a', 'b', 'c'])}</div>")
# Output: <div>a,b,c</div>
```

### Conditionals

**Ternary Operator:**

```python
show_message = True
html(t'{message if show_message else not_message}')
```

**Short-Circuit Evaluation:**

Python's `and` and `or` operators use short-circuit evaluation. The `and` operator
returns the first falsy value encountered, or the last value if all are truthy:

```python
show_warning = False
warning = t'<div class="alert">Warning</div>'
html(t"<main>{show_warning and warning}</main>")
# Output: <main></main>
```

**Chaining with `and`:**

```python
show_warning = t'<b>True</b>'
warning = t'<div class="alert">Warning message</div>'
html(t"<main>{show_warning and show_warning and warning}</main>")
# Output: <main><div class="alert">Warning message</div></main>
```

**Using `or` for Fallbacks:**

The `or` operator returns the first truthy value, or the last value if all are falsy:

```python
user_name = ""
default_name = "Guest"
html(t"<p>Hello, {user_name or default_name}!</p>")
# Output: <p>Hello, Guest!</p>
```

**Falsy Values in TDOM:**

TDOM follows standard Python truthiness rules. Falsy values include:
- `False`, `None`
- `0`, `0.0`
- Empty sequences: `""`, `[]`, `{}`

When a falsy value is returned by short-circuit evaluation, TDOM omits it from
the output:

```python
counter = 0
html(t"<div>Count: {counter and t'<span>{counter}</span>'}</div>")
# Output: <div>Count: </div>
```

### Looping

**List Comprehensions:**

```python
names = ["World", "Universe"]
html(t"""
    <ul>
        {[t'<li>{name}</li>' for name in names]}
    </ul>
""")
# Output: <ul><li>World</li><li>Universe</li></ul>
```

**Pre-rendered Loops:**

```python
items = [html(t"<li>{label}</li>") for label in names]
html(t"<ul>{items}</ul>")
# Output: <ul><li>World</li><li>Universe</li></ul>
```

## Format Specifiers

### Conversion Specifiers

Python's standard conversion specifiers work:

```python
class Convertible:
    def __str__(self):
        return "string"
    def __repr__(self):
        return "repr"

c = Convertible()
html(t"<li>{c!s}</li><li>{c!r}</li><li>{'😊'!a}</li>")
# Output: <li>string</li><li>repr</li><li>'\U0001f60a'</li>
```

### Safe/Unsafe Format Specifiers

**:safe - Mark as Safe HTML:** Prevents escaping of trusted HTML:

```python
trusted_html = "<em>Emphasized</em>"
html(t"<p>{trusted_html:safe}</p>")
# Output: <p><em>Emphasized</em></p>
```

**:unsafe - Force Escaping:** Forces escaping even for Markup objects:

```python
from tdom import Markup
trusted = Markup("<strong>Bold</strong>")
html(t"<div>{trusted:unsafe}</div>")
# Output: <div>&lt;strong&gt;Bold&lt;/strong&gt;</div>
```

### Markup and **html** Protocol

**MarkupSafe Integration:**

```python
from tdom import Markup

trusted_html = Markup("<strong>Safe HTML</strong>")
html(t"<div>{trusted_html}</div>")
# Output: <div><strong>Safe HTML</strong></div>
```

\***\*html** Protocol:\*\* Any object implementing `__html__()` is treated as
safe:

```python
class SafeWidget:
    def __html__(self):
        return "<button>Widget</button>"

html(t"<div>{SafeWidget()}</div>")
# Output: <div><button>Widget</button></div>
```

## Content Tag Escaping

Special content tags (script, style, title, textarea) have their interpolated
content escaped to prevent XSS:

```python
evil = "</style><script>alert('xss');</script><style>"
html(t"<style>{evil}</style>")
# Output: <style>&lt;/style><script>alert('xss');</script><style></style>
```

Static content in these tags is not escaped:

```python
html(t"<script>if (a < b && c > d) { alert('ok'); }</script>")
# Output: <script>if (a < b && c > d) { alert('ok'); }</script>
```

## Multiple Root Elements

When a template has multiple root elements, TDOM automatically wraps them in a
`Fragment`:

```python
node = html(t"<h1>Title</h1><p>Paragraph</p>")
# Returns: Fragment(children=[Element("h1", ...), Element("p", ...)])
# Output: <h1>Title</h1><p>Paragraph</p>
```

## Recent Changes

### Removed: Anonymous Fragment Syntax (Dec 19, 2025)

The explicit anonymous fragment syntax `<>...</>` has been removed from TDOM.

**Previously Allowed (now removed):**

```python
# This no longer works:
html(t'<><li>first</li><li>second</li></>')
```

**Current Approach:** Return multiple elements directly (they will be wrapped in
a Fragment automatically):

```python
def Items() -> Iterable[Template]:
    return [t"<li>first</li>", t"<li>second</li>"]

html(t"<ul><{Items} /></ul>")
# Output: <ul><li>first</li><li>second</li></ul>
```

## SVG Support

SVG elements work seamlessly with the same syntax:

```python
html(t"""
    <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="10" stroke="currentColor" stroke-width="2"/>
        <path d="M12 6v6l4 2" stroke="currentColor" stroke-width="2"/>
    </svg>
""")
```

All interpolation, attribute handling, and component features work with SVG
elements.

## Template Composition

Templates can be nested and composed:

```python
content = t"<h1>My Site</h1>"
page = html(t"<div>{content}</div>")
# Output: <div><h1>My Site</h1></div>
```

Both raw templates and processed nodes can be interpolated:

```python
content = html(t"<h1>My Site</h1>")
page = html(t"<div>{content}</div>")
# Output: <div><h1>My Site</h1></div>
```

## Node Types

TDOM has the following node types (from `tdom.nodes`):

- `Element` - HTML elements (`<div>`, `<span>`, etc.)
- `Text` - Text content
- `Fragment` - Container for multiple nodes
- `Comment` - HTML comments
- `DocumentType` - DOCTYPE declarations

All nodes implement `__html__()` and can be converted to strings with `str()`.

## Edge Cases and Notes

1. **Empty templates** return an empty `Fragment`
2. **Attribute order** is preserved in the order they were last updated (PR #73)
3. **Duplicate attributes** are allowed - later specifications update the
   position
4. **Case handling**: Element tags are lowercased, attributes preserve case
5. **False/None in content** are omitted from output
6. **Empty attribute values** (`data-id=""`) are preserved
7. **Placeholder collisions** are automatically avoided by the parser using
   prefix AND suffix markers

## Static Analysis & Diagnostics

This section documents validation rules and diagnostics that LSP servers and
static analysis tools should implement to catch common errors and provide
helpful warnings.

### Errors (Must Fix)

**Void Element with Children:**

Void elements (br, hr, img, input, meta, link) cannot have children.

**Message:** `Void element '<{tag}>' cannot have children`

```python
# ❌ Error: void elements cannot have children
html(t"<br>text</br>")
html(t"<img>content</img>")
```

**Mismatched Component Closing Tags:**

Component closing tags must match the opening component.

**Message:** `Mismatched closing tag '</{closing_tag}>' for component '<{opening_component}>'`

```python
# ❌ Error: mismatched closing tag
html(t'<{Heading} title="Hi">Content</{OtherComponent}>')
```

**Missing Component Braces:**

Components must be invoked with curly braces.

**Message:** `Component name must be in curly braces: '<{component}>' should be '<{{{component}}}>'`

```python
# ❌ Error: component name must be in curly braces
html(t'<Heading>Content</Heading>')

# ✓ Correct:
html(t'<{Heading}>Content</{Heading}>')
```

### Warnings (Should Review)

**Content Element Without :safe:**

Interpolated content in script, style, textarea, and title tags should use
`:safe` if the content is trusted, or be avoided entirely.

**Message:** `Interpolated content in '<{tag}>' should use :safe if content is trusted`

```python
# ⚠️  Warning: Consider using :safe if content is trusted
user_script = "<script>...</script>"
html(t"<script>{user_script}</script>")

# ✓ Better: Use :safe for trusted content
trusted_js = "console.log('hello');"
html(t"<script>{trusted_js:safe}</script>")

# ✓ Best: Use external scripts with data attributes
html(t'<div data-config={json_data}></div><script src="app.js"></script>')
```

**Unescaped User Input:**

Interpolated values that might contain user input should be reviewed for XSS
vulnerabilities.

**Message:** `Interpolated value '{variable}' may contain user input - review for XSS vulnerabilities`

```python
# ⚠️  Warning: Ensure user_input is trusted or properly escaped
html(t"<div>{user_input}</div>")

# ✓ Automatic escaping handles this, but review the data source
```

**Component Missing children Parameter:**

If children are provided but the component doesn't accept them, they are
silently ignored.

**Message:** `Component '{component}' doesn't accept 'children' parameter, content will be ignored`

```python
# ⚠️  Warning: Heading doesn't accept children parameter
def Heading(title: str) -> Template:
    return t"<h1>{title}</h1>"

html(t'<{Heading} title="Hi">Ignored content</{Heading}>')
```

### Informational (Best Practices)

**Boolean Attribute Values:**

Boolean attributes should use `{True}` or `{False}` rather than string values.

**Message:** `Attribute '{attribute}' should use boolean value instead of string "{value}"`

```python
# ℹ️  Info: Use boolean values for boolean attributes
html(t'<button disabled="true">Submit</button>')  # Suboptimal

# ✓ Better:
html(t'<button disabled={True}>Submit</button>')
```

**Empty Fragments:**

Empty templates return empty Fragments, which is valid but may be unintentional.

**Message:** `Empty template returns empty Fragment - this may be unintentional`

```python
# ℹ️  Info: Empty template returns empty Fragment
result = html(t"")
```

## GitHub Issues and Discussions - Design Decisions

### Closed Issues - Resolved Problems

#### Issue #68: Content Element Escaping (RESOLVED)

**Problem:** Script, style, textarea, and title tags did not escape interpolated
content, creating security vulnerabilities.

**Solution:** Content in these tags is now automatically escaped unless
explicitly marked with `:safe`:

```python
my_trusted_js = "if (a < b && c > d) { alert('hello'); }"
html(t"<script>{my_trusted_js:safe}</script>")
```

#### Issue #91: HTML Script Escaping (RESOLVED)

**Problem:** Dynamic content insertion into script tags remained problematic
even after initial fixes.

**Solution:** Recommended approach is to use JSON in HTML attributes instead:

```python
# Don't do this:
# html(t"<script>const data = {dynamic_data};</script>")

# Do this instead:
html(t'<div data-config={json_data}></div><script src="app.js"></script>')
```

#### Issue #60: Multiple Substitutions in Single Attribute (RESOLVED)

**Problem:** Regex failed when static content (especially digits) immediately
followed an interpolation.

**Solution:** Implemented placeholder system with both prefix AND suffix to
avoid collisions:

```python
# Now works correctly:
start = "item"
end = "12"
html(t'<div data-id="{start}5-and-{end}12"></div>')
# Output: <div data-id="item5-and-end1212"></div>
```

#### Issue #53: Class-Based Components (RESOLVED)

**Problem:** Only function components were supported.

**Solution:** Components can now be classes with `__call__` method. Dataclasses
work well:

```python
@dataclass
class Card:
    children: Iterable[Node]
    title: str

    def __call__(self) -> Node:
        return html(t'<div class="card"><h2>{self.title}</h2>{self.children}</div>')
```

#### Issue #66: HTML Comment Interpolation (RESOLVED)

**Problem:** Placeholders in HTML comments weren't being replaced correctly.

**Solution:** Comment interpolation now works, but escaping in comments has
special handling due to HTML comment constraints.

#### Issue #49: Component as Prop Escaping (RESOLVED)

**Problem:** When passing a component as a prop, it was converted to string
representation instead of being invoked.

**Solution:** Use component invocation syntax `<{component} />` inside the
receiving component:

```python
def Body(heading: Callable) -> Template:
    return t"<body><{heading} /></body>"
```

#### Issue #48: Generator Components (RESOLVED)

**Problem:** Components couldn't return generators.

**Solution:** Components can now yield multiple elements (implicitly creates a
Fragment):

```python
def Items() -> Iterable[Template]:
    for item in ["a", "b", "c"]:
        yield t"<li>{item}</li>"
```

#### Issue #47: Self-Closing Component Syntax (DECIDED: NOT SUPPORTED)

**Problem:** Should `<{Component} />` be allowed in addition to
`<{Component}></{Component}>`?

**Decision:** Both syntaxes ARE supported:

- Self-closing: `<{Component} />` (no children)
- Full tags: `<{Component}>children</{Component}>` (with children)

### Open Issues - Under Consideration

#### Issue #94: Default Return Type (T?Fragment | T?Element | TComponent)

**Discussion:** Whether to default components to returning containers, primarily
Element/TElement, Fragment/TFragment, or TComponent.

**Considerations:**

- Parser's return value
- Processor's return value
- Recursive template inclusion
- Component return value
- Metadata attachment to fragments

#### Issue #89: Attribute Resolution

**Discussion:** How to handle complex attribute scenarios.

**Proposals:**

- Attributes accumulate left to right
- Special attributes get parallel processing
- Support for conditional class addition/removal
- Mimic browser DOM behavior
- Keep implementation pythonic and simple

#### Issue #90: Component Invocation

**Discussion:** Simplifying component invocation code.

**Considerations:**

- Whether components should return `Node` or `TNode`
- Type checking complexity
- Maintaining JSX-like familiarity

#### Issue #58: Kebab Case Attributes

**Status:** Documentation needed for how hyphens in attribute names convert to
underscores in component parameters:

```python
# Invocation: data-user-id={123}
# Parameter: data_user_id: int
```

#### Issue #37: :safetree Format Specifier

**Proposal:** Add format specifier to parse HTML strings into Element trees:

```python
body = '<p>hi</p>'
result = html(t'<div>{body:safetree}</div>')
# result.children[0] is Element("p", ...), not Text
```

**Use Case:** Inserting pre-existing HTML fragments that should be parsed, not
treated as text.

#### Issue #35: Context Mechanism

**Proposal:** Add support for context passing through component hierarchies.

**Design Goals:**

- Dict-like, but user-defined typing
- Support nested/layered contexts (system, site, request)
- Components can request context optionally
- Immutability at system level
- Support for dependency injection

**Proposed API:**

```python
# Components ask for context:
def MyComponent(context: AppContext, **props):
    theme = context.theme
    return html(t'<div class={theme.primary}>Content</div>')
```

#### Issue #41: Immutable Node Hierarchy

**Proposal:** Make Node/Element types immutable using `@dataclass(frozen=True)`.

**Benefits:**

- More predictable state
- Easier debugging
- Functional programming style
- Prevent unexpected mutations

**Approach:** Provide convenience methods that return new instances:

```python
# Instead of: element.append(child)
# Would be: new_element = element.append(child)
```

#### Issue #54: Whitespace Management

**Proposal:** Add `render()` method to Node hierarchy with three modes:

1. **Compact mode:** Remove non-significant whitespace
2. **Pretty mode:** Multiline and indented (for debugging)
3. **Exact mode:** Preserve spacing (for `<pre>` tags)

**API:**

```python
node.render(mode="pretty")  # or "compact" or "exact"
str(node)  # calls render() with default mode
```

#### Issue #88: Fast Path Rendering

**Proposal:** Implement optimization for rendering that skips type checks when
safe.

**Goal:** Performance improvement for production rendering.

#### Issue #93: Free Threading Support

**Proposal:** Replace `random.choices` usage to support Python's free-threaded
mode.

**Context:** Current placeholder generation uses random which may have threading
implications.

### Key Architecture Changes (From Pull Requests)

#### PR #82: TNodes/TAttributes Intermediate Representation

**Major architectural change** introducing template-specific node types:

**New Types:**

- `TElement`, `TFragment`, `TComponent`, `TText`, `TComment` - template
  representations
- `TLiteralAttribute` - static attributes
- `TSpreadAttribute` - spread dict attributes
- `TInterpolatedAttribute` - single interpolation attributes
- `TTemplatedAttribute` - multiple interpolations in one attribute

**Benefits:**

- Parser considers entire Template objects, not chunks
- More immutable node construction via `OpenTag` concept
- Better placeholder handling
- Cacheable intermediate representation
- Clearer separation between parsing and rendering

#### PR #75: Attribute Interpolation Pipeline

**Clarified when type coercion happens:**

**Rules:**

1. Spread attributes: NOT coerced until final HTML rendering
2. Data attributes with `True`: NOT coerced until final HTML rendering
3. Special attributes (`class`, `style`, `data`, `aria`): Only processed from
   interpolations, once
4. Static special attributes: Passed through without modification
5. Bare attributes: Imported with value `True` internally
6. Type restrictions: Relaxed within pipeline, enforced at rendering

**Principle:** Defer type decisions until rendering for cleaner intermediate
processing.

#### PR #73: Attribute Order Preservation

**Changed from simple replacement to order tracking:**

**Behavior:**

- Attributes stored in order they were last updated/specified
- Duplicate attributes move to latest position when re-specified
- Enables predictable attribute merging and resolution
- Important for class merging and attribute spreading

**Example:**

```python
# Earlier specification of 'class' is updated and moved to latest position
html(t'<div class="old" id="x" class="new"></div>')
# Internally: [('id', 'x'), ('class', 'new')]
```

#### PR #59: Multiple Placeholders in Single Attribute

**Implementation details:**

**Technique:** Prefix AND suffix markers on placeholders to avoid collisions

```python
# Placeholder format: "t🐍xx-{index}-yy🐍t"
# Prevents issues when static content follows interpolation
```

**Handles complex cases:**

```python
id = "user"
html(t'<div data-id="{id}123"></div>')  # Static "123" after placeholder
html(t'<div data-range="{start}5-and-{end}12"></div>')  # Multiple with static
```

### Discussion Topics

#### "Attribute Resolution Rules" (Discussion)

**Topic:** Complex attribute handling scenarios

**Areas of exploration:**

- How attributes replace, merge, or omit
- Left-to-right accumulation
- Special attribute handling
- Browser DOM-like behavior

#### "Layer Changes / T-String All The Things" (Discussion)

**Topic:** Architectural considerations for expanding t-string usage throughout
the system

**Context:** Major architecture discussions about template representation layers

## Implementation Notes

### Placeholder System

TDOM uses a sophisticated placeholder system to track interpolations during
parsing:

- Format: `t🐍{random}-{index}-{random}🐍t`
- Both prefix and suffix to prevent collisions
- Randomly generated per-session to avoid conflicts
- Removed and resolved during parsing

### Attribute Processing Pipeline

Attributes go through multiple stages:

1. **Parse stage:** Identify literal, interpolated, templated, spread attributes
2. **Collection stage:** Gather all attributes (with order tracking)
3. **Special processing stage:** Handle class, style, data, aria (once, from
   interpolations only)
4. **Type coercion stage:** Convert to final HTML attribute format
5. **Rendering stage:** Output to HTML string

### Component Invocation Details

When a component is invoked:

1. Parser identifies `<{expr}>` as component invocation
2. Attributes collected and hyphens converted to underscores
3. Component callable is invoked with keyword arguments
4. Return value processed (Node, Template, Iterable, generator)
5. Result inserted into parent's children

### Caching Strategy

- Template parsing is cached (LRU cache)
- TNode representation is cacheable
- Enables performance optimization for repeated template usage
