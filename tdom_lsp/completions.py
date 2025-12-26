"""Completion provider for TDOM components and attributes."""

import re
from typing import Any

from .component_scanner import ComponentScanner


class CompletionProvider:
    """Provides completions for TDOM components and attributes."""

    def __init__(self, spec_data: dict[str, Any], scanner: ComponentScanner):
        self.spec_data = spec_data
        self.scanner = scanner

    def provide_completions(self, document_text: str, line: str, position: int) -> list[dict]:
        """Provide completions based on context.

        Returns list of completion items in a simplified format for now.
        """
        # Detect context
        context = self._detect_context(line, position)

        if context == "component_name":
            return self._complete_component_names(line, position)
        elif context == "component_attribute":
            return self._complete_component_attributes(line, position)
        elif context == "special_attribute":
            return self._complete_special_attributes(line, position)

        return []

    def _detect_context(self, line: str, col: int) -> str:
        """Detect what kind of completion is needed."""
        before_cursor = line[:col]

        # Component name context: <{My|
        if re.search(r"<\{\w*$", before_cursor):
            return "component_name"

        # Component attribute context: <{Component} attr|
        if re.search(r"<\{\w+\}[^>]*$", before_cursor):
            component_match = re.search(r"<\{(\w+)\}", before_cursor)
            if component_match:
                return "component_attribute"

        # Special attribute context: class=|, style=|, etc.
        if re.search(r"(class|style|data|aria)=\{?$", before_cursor):
            return "special_attribute"

        return "unknown"

    def _complete_component_names(self, line: str, position: int) -> list[dict]:
        """Complete component names."""
        items = []

        for comp_info in self.scanner.get_all_components():
            # Build parameter snippet
            params = []
            for i, param in enumerate(comp_info.params, 1):
                if param.name.startswith("**"):
                    continue  # Skip **kwargs in snippet
                if param.name == "children":
                    continue  # Handle children separately

                if param.is_required:
                    params.append(f"{param.name}=${{i}}")

            param_text = " ".join(params) if params else ""

            # Decide on self-closing vs with children
            if comp_info.accepts_children:
                insert_text = f"{comp_info.name}}} {param_text}>$0</{{{comp_info.name}}}"
            else:
                insert_text = f"{comp_info.name}}} {param_text}/>$0"

            doc_text = f"**{comp_info.name}**\n\n"
            doc_text += f"Returns: `{comp_info.returns}`\n\n"
            if comp_info.docstring:
                doc_text += comp_info.docstring + "\n\n"
            doc_text += "**Parameters:**\n"
            for param in comp_info.params:
                if not param.name.startswith("**"):
                    req = " (required)" if param.is_required else ""
                    doc_text += f"- `{param.name}: {param.type_annotation}`{req}\n"

            items.append({
                "label": comp_info.name,
                "kind": "Function",
                "detail": f'({", ".join(p.name for p in comp_info.params if not p.name.startswith("**"))}) -> {comp_info.returns}',
                "documentation": doc_text,
                "insertText": insert_text,
            })

        return items

    def _complete_component_attributes(self, line: str, position: int) -> list[dict]:
        """Complete component attributes based on component signature."""
        # Extract component name
        match = re.search(r"<\{(\w+)\}", line[:position])
        if not match:
            return []

        component_name = match.group(1)
        comp_info = self.scanner.get_component(component_name)

        if not comp_info:
            return []

        items = []
        for param in comp_info.params:
            if param.name == "children" or param.name.startswith("**"):
                continue

            # Convert underscores to hyphens for attributes
            attr_name = param.name.replace("_", "-")

            req = " (required)" if param.is_required else " (optional)"
            default = f" = {param.default_value}" if param.default_value else ""

            items.append({
                "label": attr_name,
                "kind": "Property",
                "detail": f"{param.type_annotation}{req}{default}",
                "insertText": f"{attr_name}=$1",
            })

        return items

    def _complete_special_attributes(self, line: str, position: int) -> list[dict]:
        """Complete special attributes like class, style, data, aria."""
        # Detect which special attribute
        match = re.search(r"(class|style|data|aria)=\{?$", line[:position])
        if not match:
            return []

        attr_name = match.group(1)
        items = []

        # Get special attribute info from spec
        if attr_name in self.spec_data.get("special_attributes", {}):
            attr_info = self.spec_data["special_attributes"][attr_name]

            # Provide snippet examples
            for example in attr_info.get("examples", []):
                code = example.get("code", "")
                # Extract just the value part
                value_match = re.search(rf"{attr_name}=(.+?)[>)]", code)
                if value_match:
                    value = value_match.group(1)
                    items.append({
                        "label": f"{attr_name} example",
                        "kind": "Snippet",
                        "detail": example.get("output", ""),
                        "insertText": value,
                        "documentation": attr_info.get("description"),
                    })

        return items
