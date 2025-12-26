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

        # Could enhance this to extract patterns from the specification
        # For now, return the standard patterns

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
    else:
        print(f"Specification file not found: {spec_path}")
