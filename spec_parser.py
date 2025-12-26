"""Parse specification.md into structured data for LSP features.

This module extracts TDOM syntax rules, special attributes, and examples
from the specification document and provides them in a structured format
suitable for use in language server features like completions and hover.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SpecialAttributeInfo:
    """Information about a special attribute (class, style, data, aria)."""

    name: str
    description: str
    type_hint: str
    examples: list[dict] = field(default_factory=list)
    special_handling: str | None = None


@dataclass
class TDOMSpec:
    """Complete TDOM specification data."""

    special_attributes: dict[str, SpecialAttributeInfo]
    void_elements: list[str]
    content_elements: list[str]
    format_specifiers: dict[str, str]
    component_syntax: dict[str, str]
    attribute_patterns: dict[str, dict]
    boolean_attributes: dict[str, list[dict]] | None = None
    text_content: dict[str, list[dict]] | None = None
    comments: dict[str, list[dict]] | None = None
    doctype: dict[str, list[dict]] | None = None
    kebab_case_conversion: dict[str, str] | None = None
    short_circuit_evaluation: dict[str, list[dict]] | None = None
    component_examples: dict[str, dict] | None = None
    diagnostics: dict[str, dict] | None = None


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
            attribute_patterns=self._extract_attribute_patterns(),
            boolean_attributes=self._extract_boolean_attributes(),
            text_content=self._extract_text_content(),
            comments=self._extract_comments(),
            doctype=self._extract_doctype(),
            kebab_case_conversion=self._extract_kebab_case_conversion(),
            short_circuit_evaluation=self._extract_short_circuit_evaluation(),
            component_examples=self._extract_component_examples(),
            diagnostics=self._extract_diagnostics(),
        )

    def _parse_special_attributes(self) -> dict[str, SpecialAttributeInfo]:
        """Extract special attribute information from specification."""
        special_attrs = {}

        # Find "Special Attribute:" sections (singular)
        pattern = r"### Special Attribute: `(\w+)`\n\n(.*?)(?=\n###|\n##|\Z)"
        matches = re.findall(pattern, self.content, re.DOTALL)

        # Also find "Special Attributes:" sections (plural, for data and aria)
        plural_pattern = r"### Special Attributes: `(\w+)` and `(\w+)`\n\n(.*?)(?=\n###|\n##|\Z)"
        plural_matches = re.findall(plural_pattern, self.content, re.DOTALL)

        for attr_name, section_content in matches:
            # Extract description (first paragraph before code blocks)
            desc_lines = []
            for line in section_content.split("\n"):
                if line.startswith("```") or line.startswith("**"):
                    break
                if line.strip():
                    desc_lines.append(line.strip())
            description = " ".join(desc_lines)

            # Extract examples from code blocks
            examples = self._extract_examples(section_content)

            # Determine type hint based on attribute name and content
            type_hints = {
                "class": "list[str] | dict[str, bool] | str",
                "style": "dict[str, str] | str",
                "data": "dict[str, Any]",
                "aria": "dict[str, Any]",
            }

            # Extract special handling notes
            special_handling = None
            if "Note" in section_content or "boolean" in section_content.lower():
                if attr_name == "aria":
                    special_handling = (
                        "Boolean values converted to strings 'true'/'false'"
                    )
                elif attr_name == "class":
                    special_handling = "Multiple interpolations treated as strings"

            special_attrs[attr_name] = SpecialAttributeInfo(
                name=attr_name,
                description=description,
                type_hint=type_hints.get(attr_name, "Any"),
                examples=examples,
                special_handling=special_handling,
            )

        # Handle plural sections (like "data and aria")
        for attr1, attr2, section_content in plural_matches:
            # Process each attribute in the combined section
            for attr_name in [attr1, attr2]:
                # Extract description specific to this attribute
                desc_lines = []
                for line in section_content.split("\n"):
                    if line.startswith("```") or (line.startswith("**") and attr_name not in line.lower()):
                        break
                    if line.strip() and (not line.startswith("**") or attr_name in line.lower()):
                        desc_lines.append(line.strip())

                # Get first non-empty description line
                description = next((line for line in desc_lines if line and not line.startswith("**")), "")

                # Extract examples that mention this attribute
                examples = []
                code_blocks = re.finditer(r"```python\n(.*?)\n```", section_content, re.DOTALL)

                for match in code_blocks:
                    code_text = match.group(1)
                    # Only include if this attribute is mentioned
                    if f"{attr_name}=" in code_text or f"{attr_name}_" in code_text:
                        lines = code_text.split("\n")
                        code_lines = []
                        output = None

                        for line in lines:
                            if line.strip().startswith("# Output:"):
                                output = line.split("# Output:")[-1].strip()
                            elif line.strip().startswith("#") and not output:
                                continue
                            else:
                                code_lines.append(line)

                        code = "\n".join(code_lines).strip()
                        if code and output:
                            examples.append({"code": code, "output": output})

                # Determine special handling
                special_handling = None
                if attr_name == "aria" and "boolean" in section_content.lower():
                    special_handling = "Boolean values converted to strings 'true'/'false'"

                special_attrs[attr_name] = SpecialAttributeInfo(
                    name=attr_name,
                    description=description,
                    type_hint=type_hints.get(attr_name, "Any"),
                    examples=examples,
                    special_handling=special_handling,
                )

        return special_attrs

    def _extract_examples(self, content: str) -> list[dict]:
        """Extract code examples with their outputs from content."""
        examples = []

        # Pattern: code block followed by # Output: comment
        code_blocks = re.finditer(r"```python\n(.*?)\n```", content, re.DOTALL)

        for match in code_blocks:
            code_text = match.group(1)

            # Look for output comment in the code or after
            lines = code_text.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif line.strip().startswith("#") and not output:
                    continue
                else:
                    code_lines.append(line)

            code = "\n".join(code_lines).strip()

            if code and output:
                examples.append({"code": code, "output": output})

        return examples

    def _extract_void_elements(self) -> list[str]:
        """Extract list of void HTML elements from specification."""
        # Look for void elements section or use known HTML5 void elements
        void_section = re.search(
            r"\*\*Void Elements:\*\*(.*?)(?=\n\*\*|\n##|\Z)", self.content, re.DOTALL
        )

        if void_section:
            # Extract element names from the section
            elements = re.findall(r"\b(br|hr|img|input|meta|link|area|base|col|embed|param|source|track|wbr)\b", void_section.group(1))
            return list(set(elements))

        # Default list of HTML5 void elements
        return [
            "br",
            "hr",
            "img",
            "input",
            "meta",
            "link",
            "area",
            "base",
            "col",
            "embed",
            "param",
            "source",
            "track",
            "wbr",
        ]

    def _extract_content_elements(self) -> list[str]:
        """Extract list of content elements that need special escaping."""
        # Look for content elements section
        content_section = re.search(
            r"Content Tag Escaping|content elements", self.content, re.IGNORECASE
        )

        if content_section:
            # Look for script, style, title, textarea mentions nearby
            nearby = self.content[
                content_section.start() : content_section.start() + 500
            ]
            elements = re.findall(r"\b(script|style|title|textarea)\b", nearby)
            return list(set(elements))

        # Default list
        return ["script", "style", "title", "textarea"]

    def _extract_format_specifiers(self) -> dict[str, str]:
        """Extract format specifiers and their meanings."""
        specifiers = {}

        # Look for :safe, :unsafe, :safetree mentions
        patterns = {
            ":safe": r":safe.*?(?:Mark|Prevent|no escaping)",
            ":unsafe": r":unsafe.*?(?:Force|escaping)",
            ":safetree": r":safetree.*?(?:Parse|Element tree)",
        }

        for spec, pattern in patterns.items():
            match = re.search(pattern, self.content, re.IGNORECASE)
            if match:
                # Extract description from surrounding context
                start = max(0, match.start() - 50)
                end = min(len(self.content), match.end() + 100)
                context = self.content[start:end]

                # Clean up the description
                desc_match = re.search(
                    r"(Mark.*?HTML|Prevent.*?escaping|Force.*?escaping|Parse.*?tree)",
                    context,
                    re.IGNORECASE,
                )
                if desc_match:
                    specifiers[spec] = desc_match.group(1)

        # Ensure we have at least basic descriptions
        if ":safe" not in specifiers:
            specifiers[":safe"] = "Mark string as safe HTML (no escaping)"
        if ":unsafe" not in specifiers:
            specifiers[":unsafe"] = "Force escaping even for Markup objects"
        if ":safetree" not in specifiers:
            specifiers[":safetree"] = "Parse HTML string into Element tree (proposed)"

        return specifiers

    def _extract_component_syntax(self) -> dict[str, str]:
        """Extract component invocation syntax patterns."""
        syntax = {}

        # Look for component syntax section
        comp_section = re.search(
            r"## Component Syntax|### Component Definition", self.content, re.IGNORECASE
        )

        if comp_section:
            section_text = self.content[comp_section.start() : comp_section.start() + 2000]

            # Extract self-closing pattern
            if self_closing := re.search(
                r"<\{(\w+)\}.*?/>", section_text
            ):
                syntax["self_closing"] = self_closing.group(0)
            else:
                syntax["self_closing"] = "<{ComponentName} prop={value} />"

            # Extract with children pattern
            if with_children := re.search(
                r"<\{(\w+)\}>.*?</\{\1\}>", section_text
            ):
                syntax["with_children"] = with_children.group(0)
            else:
                syntax["with_children"] = (
                    "<{ComponentName}>children</{ComponentName}>"
                )

            # Look for hyphen conversion rule
            if re.search(r"hyphen.*underscore|data-.*data_", section_text, re.IGNORECASE):
                syntax["attribute_conversion"] = (
                    "Hyphens in attributes become underscores in parameters"
                )

            # Look for children optional rule
            if re.search(r"children.*optional|empty tuple", section_text, re.IGNORECASE):
                syntax["children_optional"] = (
                    "children parameter receives empty tuple if not provided"
                )

        # Ensure we have defaults
        if "self_closing" not in syntax:
            syntax["self_closing"] = "<{ComponentName} prop={value} />"
        if "with_children" not in syntax:
            syntax["with_children"] = "<{ComponentName}>children</{ComponentName}>"
        if "attribute_conversion" not in syntax:
            syntax["attribute_conversion"] = (
                "Hyphens in attributes become underscores in parameters"
            )

        return syntax

    def _extract_attribute_patterns(self) -> dict[str, dict]:
        """Extract attribute syntax patterns."""
        patterns = {
            "quoted_string": {
                "pattern": 'attr="value"',
                "description": "Static string attribute",
            },
            "interpolated": {
                "pattern": "attr={value}",
                "description": "Dynamic interpolated value",
            },
            "multiple_interpolations": {
                "pattern": 'attr="{val1}-{val2}"',
                "description": "Mixed static and dynamic",
            },
            "spread": {"pattern": "{attrs}", "description": "Spread dict into attributes"},
        }

        # Try to find the "Mixed Static and Dynamic" example from spec
        mixed_pattern = r"\*\*Mixed Static and Dynamic:\*\*\n\n```python\n(.*?)\n```"
        mixed_match = re.search(mixed_pattern, self.content, re.DOTALL)

        if mixed_match:
            code_text = mixed_match.group(1)
            lines = code_text.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif not line.strip().startswith("#") or not output:
                    code_lines.append(line)

            code = "\n".join(code_lines).strip()
            if code and output:
                patterns["multiple_interpolations"]["example"] = {
                    "code": code,
                    "output": output
                }

        return patterns

    def _extract_boolean_attributes(self) -> dict[str, list[dict]]:
        """Extract boolean attribute examples from specification."""
        # Find the Boolean Attributes section
        pattern = r"### Boolean Attributes\n\n(.*?)(?=\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)
        examples = self._extract_examples(section_content)

        if not examples:
            return {}

        return {
            "description": "Boolean attributes can have True, False, or be bare attributes",
            "examples": examples,
        }

    def _extract_text_content(self) -> dict[str, list[dict]]:
        """Extract text content examples from specification."""
        # Find the Text Content section
        pattern = r"### Text Content\n\n(.*?)(?=\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)
        examples = self._extract_examples(section_content)

        if not examples:
            return {}

        return {
            "description": "Text content handling including plain text, automatic escaping, and HTML entities",
            "examples": examples,
        }

    def _extract_comments(self) -> dict[str, list[dict]]:
        """Extract HTML comment examples from specification."""
        # Find the Comments section
        pattern = r"### Comments\n\n(.*?)(?=\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)
        examples = self._extract_examples(section_content)

        if not examples:
            return {}

        return {
            "description": "HTML comments in templates",
            "examples": examples,
        }

    def _extract_doctype(self) -> dict[str, list[dict]]:
        """Extract DOCTYPE examples from specification."""
        # Find the DOCTYPE section
        pattern = r"### DOCTYPE\n\n(.*?)(?=\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)
        examples = self._extract_examples(section_content)

        if not examples:
            return {}

        return {
            "description": "DOCTYPE declarations in templates",
            "examples": examples,
        }

    def _extract_kebab_case_conversion(self) -> dict[str, str]:
        """Extract kebab-case to snake_case conversion rules."""
        # Look for Issue #58 or kebab case documentation
        pattern = r"(Issue #58: Kebab Case Attributes|kebab.*case.*snake.*case)(.*?)(?=\n####|\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL | re.IGNORECASE)

        if not match:
            return {}

        section_content = match.group(2)

        # Extract example if present
        example_match = re.search(r"```python\n(.*?)\n```", section_content, re.DOTALL)
        example_code = ""
        if example_match:
            example_code = example_match.group(1)

        return {
            "description": "Hyphens in attribute names are converted to underscores in component parameters",
            "rule": "kebab-case → snake_case",
            "example": example_code if example_code else "# Invocation: data-user-id={123}\n# Parameter: data_user_id: int",
        }

    def _extract_short_circuit_evaluation(self) -> dict[str, list[dict]]:
        """Extract short-circuit evaluation examples from specification."""
        # Find the Short-Circuit Evaluation section
        pattern = r"\*\*Short-Circuit Evaluation:\*\*(.*?)(?=\n###|\n##|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)

        # Extract all examples from the entire short-circuit section
        examples = []

        # Get all code blocks in this section
        code_blocks = re.finditer(r"```python\n(.*?)\n```", section_content, re.DOTALL)

        for match in code_blocks:
            code_text = match.group(1)
            lines = code_text.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif line.strip().startswith("#") and not output:
                    continue
                else:
                    code_lines.append(line)

            code = "\n".join(code_lines).strip()
            if code and output:
                examples.append({"code": code, "output": output})

        if not examples:
            return {}

        return {
            "description": "Python's and/or operators with short-circuit evaluation for conditional rendering",
            "examples": examples,
        }

    def _extract_component_examples(self) -> dict[str, dict]:
        """Extract component examples from specification."""
        component_types = {}

        # Helper to extract output from code if present
        def extract_output_from_code(code: str) -> tuple[str, str | None]:
            """Extract output from assert or # Output: comment."""
            lines = code.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif "assert str(" in line and "==" in line:
                    # Extract from assertion: assert str(result) == '<expected>'
                    match = re.search(r"==\s*['\"](.+?)['\"]", line)
                    if match:
                        output = match.group(1)
                elif not line.strip().startswith("#") or "Output:" in line:
                    code_lines.append(line)

            return "\n".join(code_lines).strip(), output

        # Extract basic function component
        basic_pattern = r"\*\*Basic Function Component:\*\*\n\n```python\n(.*?)\n```"
        if match := re.search(basic_pattern, self.content, re.DOTALL):
            code, output = extract_output_from_code(match.group(1))
            component_types["basic_function"] = {
                "description": "Simple function component returning a Template",
                "example": code
            }
            if output:
                component_types["basic_function"]["output"] = output

        # Extract component with props
        props_pattern = r"\*\*Component with Props:\*\*\n\n```python\n(.*?)\n```"
        if match := re.search(props_pattern, self.content, re.DOTALL):
            code, output = extract_output_from_code(match.group(1))
            component_types["with_props"] = {
                "description": "Component accepting props as function arguments",
                "example": code
            }
            if output:
                component_types["with_props"]["output"] = output

        # Extract component with children
        children_pattern = r"\*\*Component with Children:\*\*\n\n```python\n(.*?)\n```"
        if match := re.search(children_pattern, self.content, re.DOTALL):
            code, output = extract_output_from_code(match.group(1))
            component_types["with_children"] = {
                "description": "Component accepting children as iterable",
                "example": code
            }
            if output:
                component_types["with_children"]["output"] = output

        # Extract Generator Components
        gen_pattern = r"### Generator Components\n\n.*?\n\n```python\n(.*?)\n```"
        if match := re.search(gen_pattern, self.content, re.DOTALL):
            code_text = match.group(1)
            lines = code_text.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif line.strip().startswith("#") and not output:
                    continue
                else:
                    code_lines.append(line)

            code = "\n".join(code_lines).strip()
            component_types["generator"] = {
                "description": "Generator component yielding templates",
                "example": code,
                "output": output if output else None
            }

        # Extract Class-Based Components
        class_pattern = r"### Class-Based Components\n\n.*?\n\n```python\n(.*?)\n```"
        if match := re.search(class_pattern, self.content, re.DOTALL):
            code, output = extract_output_from_code(match.group(1))
            component_types["class_based"] = {
                "description": "Dataclass component with __call__ method",
                "example": code
            }
            if output:
                component_types["class_based"]["output"] = output

        # Extract Passing Components as Props
        props_comp_pattern = r"### Passing Components as Props\n\n.*?\n\n```python\n(.*?)\n```"
        if match := re.search(props_comp_pattern, self.content, re.DOTALL):
            code_text = match.group(1)
            lines = code_text.split("\n")
            code_lines = []
            output = None

            for line in lines:
                if line.strip().startswith("# Output:"):
                    output = line.split("# Output:")[-1].strip()
                elif line.strip().startswith("#") and not output:
                    continue
                else:
                    code_lines.append(line)

            code = "\n".join(code_lines).strip()
            component_types["component_as_prop"] = {
                "description": "Passing a component as a prop to another component",
                "example": code,
                "output": output if output else None
            }

        return component_types if component_types else {}

    def _extract_diagnostics(self) -> dict[str, dict]:
        """Extract diagnostic rules from specification."""
        diagnostics = {"errors": [], "warnings": [], "info": []}

        # Find the Static Analysis & Diagnostics section
        pattern = r"## Static Analysis & Diagnostics\n\n(.*?)(?=\n## [^#]|\Z)"
        match = re.search(pattern, self.content, re.DOTALL)

        if not match:
            return {}

        section_content = match.group(1)

        def extract_rule(item_match, severity: str, rule_id_prefix: str, start_id: int):
            """Extract a single diagnostic rule with enhanced structure."""
            title = item_match.group(1).strip()
            description_and_message = item_match.group(2).strip()
            example_code = item_match.group(3).strip()

            # Generate a rule_id from title
            rule_id = f"{rule_id_prefix}{start_id:03d}"

            # Try to extract **Message:** line from description
            message = None
            description = description_and_message

            # Look for **Message:** `template` pattern
            message_match = re.search(r"\*\*Message:\*\* `(.*?)`", description_and_message)
            if message_match:
                message = message_match.group(1)
                # Remove the message line from description
                description = re.sub(r"\n\n\*\*Message:\*\* `.*?`", "", description_and_message).strip()
            else:
                # Fallback: try to extract from description or use title
                if "cannot" in description.lower():
                    message = description.split(".")[0]
                elif "should" in description.lower():
                    message = description.split(".")[0]
                else:
                    message = title

            # Parse example code to separate bad/good examples
            lines = example_code.split("\n")
            bad_examples = []
            good_examples = []
            current_example = []
            is_good = False

            for line in lines:
                if line.strip().startswith("# ❌") or line.strip().startswith("# ⚠️") or line.strip().startswith("# ℹ️"):
                    # Start of bad example
                    if current_example and not is_good:
                        bad_examples.append("\n".join(current_example).strip())
                    current_example = []
                    is_good = False
                elif line.strip().startswith("# ✓"):
                    # Start of good example
                    if current_example and is_good:
                        good_examples.append("\n".join(current_example).strip())
                    current_example = []
                    is_good = True
                elif line.strip() and not line.strip().startswith("#"):
                    current_example.append(line)

            # Add last example
            if current_example:
                if is_good:
                    good_examples.append("\n".join(current_example).strip())
                else:
                    bad_examples.append("\n".join(current_example).strip())

            rule = {
                "rule_id": rule_id,
                "title": title,
                "severity": severity,
                "message": message,
                "description": description,
                "category": categorize_rule(title),
            }

            if bad_examples:
                rule["bad_examples"] = bad_examples
            if good_examples:
                rule["good_examples"] = good_examples

            # Add raw example for backward compatibility
            rule["example"] = example_code

            return rule

        def categorize_rule(title: str) -> str:
            """Categorize rule by type for better organization."""
            title_lower = title.lower()
            if "element" in title_lower or "tag" in title_lower:
                return "html_structure"
            elif "component" in title_lower:
                return "component_usage"
            elif "safe" in title_lower or "escap" in title_lower or "xss" in title_lower:
                return "security"
            elif "attribute" in title_lower:
                return "attributes"
            else:
                return "general"

        # Extract Errors
        errors_pattern = r"### Errors \(Must Fix\)\n\n(.*?)(?=\n###|\n##|\Z)"
        if errors_match := re.search(errors_pattern, section_content, re.DOTALL):
            errors_content = errors_match.group(1)
            error_items = re.finditer(r"\*\*(.*?):\*\*\n\n(.*?)\n\n```python\n(.*?)\n```", errors_content, re.DOTALL)
            for idx, item in enumerate(error_items):
                diagnostics["errors"].append(extract_rule(item, "error", "E", idx + 1))

        # Extract Warnings
        warnings_pattern = r"### Warnings \(Should Review\)\n\n(.*?)(?=\n###|\n##|\Z)"
        if warnings_match := re.search(warnings_pattern, section_content, re.DOTALL):
            warnings_content = warnings_match.group(1)
            warning_items = re.finditer(r"\*\*(.*?):\*\*\n\n(.*?)\n\n```python\n(.*?)\n```", warnings_content, re.DOTALL)
            for idx, item in enumerate(warning_items):
                diagnostics["warnings"].append(extract_rule(item, "warning", "W", idx + 1))

        # Extract Informational
        info_pattern = r"### Informational \(Best Practices\)\n\n(.*?)(?=\n###|\n##|\Z)"
        if info_match := re.search(info_pattern, section_content, re.DOTALL):
            info_content = info_match.group(1)
            info_items = re.finditer(r"\*\*(.*?):\*\*\n\n(.*?)\n\n```python\n(.*?)\n```", info_content, re.DOTALL)
            for idx, item in enumerate(info_items):
                diagnostics["info"].append(extract_rule(item, "info", "I", idx + 1))

        return diagnostics if any(diagnostics.values()) else {}


if __name__ == "__main__":
    # Example usage: parse specification and print results
    spec_path = Path(__file__).parent / "specification.md"

    if spec_path.exists():
        parser = SpecificationParser(spec_path)
        spec = parser.parse()

        print(f"Found {len(spec.special_attributes)} special attributes:")
        for name, info in spec.special_attributes.items():
            print(f"  - {name}: {len(info.examples)} examples")

        print(f"\nVoid elements: {', '.join(spec.void_elements)}")
        print(f"Content elements: {', '.join(spec.content_elements)}")
        print(f"Format specifiers: {', '.join(spec.format_specifiers.keys())}")

        if spec.boolean_attributes:
            print(f"Boolean attributes: {len(spec.boolean_attributes.get('examples', []))} examples")
        if spec.text_content:
            print(f"Text content: {len(spec.text_content.get('examples', []))} examples")
        if spec.comments:
            print(f"Comments: {len(spec.comments.get('examples', []))} examples")
        if spec.doctype:
            print(f"DOCTYPE: {len(spec.doctype.get('examples', []))} examples")
        if spec.kebab_case_conversion:
            print(f"Kebab-case conversion: {spec.kebab_case_conversion.get('rule', 'documented')}")
        if spec.short_circuit_evaluation:
            print(f"Short-circuit evaluation: {len(spec.short_circuit_evaluation.get('examples', []))} examples")
        if spec.component_examples:
            print(f"Component examples: {len(spec.component_examples)} types")
        if spec.diagnostics:
            print(f"Diagnostics: {len(spec.diagnostics.get('errors', []))} errors, {len(spec.diagnostics.get('warnings', []))} warnings, {len(spec.diagnostics.get('info', []))} info")
    else:
        print(f"Specification file not found: {spec_path}")
