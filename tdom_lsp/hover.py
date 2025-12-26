"""Hover provider for TDOM components and attributes."""

import re
from typing import Any

from .component_scanner import ComponentScanner


class HoverProvider:
    """Provides hover information for TDOM components and attributes."""

    def __init__(self, spec_data: dict[str, Any], scanner: ComponentScanner):
        self.spec_data = spec_data
        self.scanner = scanner

    def provide_hover(self, document_text: str, line: str, position: int) -> str | None:
        """Provide hover information at cursor position."""
        # Extract word at cursor
        word = self._get_word_at_position(line, position)

        if not word:
            return None

        # Check if it's a component name
        comp_info = self.scanner.get_component(word)
        if comp_info:
            return self._format_component_hover(comp_info)

        # Check if it's a special attribute
        if word in ["class", "style", "data", "aria"]:
            return self._format_special_attribute_hover(word)

        # Check if it's a format specifier
        if word.startswith(":"):
            return self._format_format_specifier_hover(word)

        return None

    def _get_word_at_position(self, line: str, position: int) -> str:
        """Extract the word at the given position."""
        # Find word boundaries
        start = position
        while start > 0 and (line[start - 1].isalnum() or line[start - 1] in "_:"):
            start -= 1

        end = position
        while end < len(line) and (line[end].isalnum() or line[end] in "_:"):
            end += 1

        return line[start:end]

    def _format_component_hover(self, comp_info) -> str:
        """Format hover information for a component."""
        # Build markdown hover content
        lines = [f"**{comp_info.name}**\n"]

        # Signature
        param_strs = []
        for param in comp_info.params:
            if param.default_value:
                param_strs.append(f"{param.name}: {param.type_annotation} = {param.default_value}")
            else:
                param_strs.append(f"{param.name}: {param.type_annotation}")

        lines.append(f"```python")
        lines.append(f"def {comp_info.name}({', '.join(param_strs)}) -> {comp_info.returns}")
        lines.append(f"```\n")

        # Docstring
        if comp_info.docstring:
            lines.append(comp_info.docstring)
            lines.append("")

        # Parameters
        lines.append("**Parameters:**")
        for param in comp_info.params:
            req = " *(required)*" if param.is_required else " *(optional)*"
            default = f" = `{param.default_value}`" if param.default_value else ""
            lines.append(f"- `{param.name}`: {param.type_annotation}{req}{default}")

        # File location
        lines.append(f"\n*Defined in {comp_info.file_path}:{comp_info.line_number}*")

        return "\n".join(lines)

    def _format_special_attribute_hover(self, attr_name: str) -> str:
        """Format hover information for special attributes."""
        if attr_name not in self.spec_data.get("special_attributes", {}):
            return None

        attr_info = self.spec_data["special_attributes"][attr_name]

        lines = [f"**{attr_name}**: {attr_info.get('type_hint', 'Any')}\n"]

        # Description
        if attr_info.get("description"):
            lines.append(attr_info["description"])
            lines.append("")

        # Examples
        if attr_info.get("examples"):
            lines.append("**Examples:**")
            for example in attr_info["examples"][:2]:  # Show first 2 examples
                lines.append("```python")
                lines.append(example.get("code", ""))
                lines.append("```")
                if example.get("output"):
                    lines.append(f"*Output:* `{example['output']}`")
                lines.append("")

        # Special handling
        if attr_info.get("special_handling"):
            lines.append(f"**Note:** {attr_info['special_handling']}")

        return "\n".join(lines)

    def _format_format_specifier_hover(self, specifier: str) -> str:
        """Format hover information for format specifiers."""
        if specifier not in self.spec_data.get("format_specifiers", {}):
            return None

        description = self.spec_data["format_specifiers"][specifier]

        return f"**{specifier}**\n\n{description}"
