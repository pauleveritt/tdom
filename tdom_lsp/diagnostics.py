"""Diagnostic provider for TDOM component validation."""

import re
from typing import Any

from .component_scanner import ComponentScanner


class DiagnosticProvider:
    """Provides diagnostics (errors and warnings) for TDOM code."""

    def __init__(self, spec_data: dict[str, Any], scanner: ComponentScanner):
        self.spec_data = spec_data
        self.scanner = scanner

    def validate_document(self, document_text: str) -> list[dict]:
        """Validate document and return diagnostics.

        Returns:
            List of diagnostic items with severity, message, and location
        """
        diagnostics = []

        lines = document_text.split("\n")

        for line_num, line in enumerate(lines):
            # Check for component invocations
            diagnostics.extend(self._check_component_usage(line, line_num))

            # Check for void elements with children
            diagnostics.extend(self._check_void_elements(line, line_num))

            # Check for unescaped content in dangerous elements
            diagnostics.extend(self._check_content_elements(line, line_num))

        return diagnostics

    def _check_component_usage(self, line: str, line_num: int) -> list[dict]:
        """Check for component usage issues."""
        diagnostics = []

        # Find component invocations: <{ComponentName}
        for match in re.finditer(r"<\{(\w+)\}", line):
            component_name = match.group(1)
            comp_info = self.scanner.get_component(component_name)

            if not comp_info:
                # Unknown component - could be imported from elsewhere
                continue

            # Extract attributes from the invocation
            # Simple regex to find attributes after component name
            rest_of_tag = line[match.end() :]
            tag_end = rest_of_tag.find(">")
            if tag_end == -1:
                continue

            tag_content = rest_of_tag[:tag_end]

            # Find provided attributes
            provided_attrs = set()
            for attr_match in re.finditer(r'(\w+(?:-\w+)*)=', tag_content):
                attr_name = attr_match.group(1)
                # Convert hyphens to underscores for comparison
                param_name = attr_name.replace("-", "_")
                provided_attrs.add(param_name)

            # Check for missing required parameters
            for param in comp_info.params:
                if param.is_required and param.name != "children":
                    if param.name not in provided_attrs:
                        diagnostics.append({
                            "severity": "error",
                            "message": f"Missing required attribute '{param.name}' for component '{component_name}'",
                            "line": line_num,
                            "column": match.start(),
                        })

        return diagnostics

    def _check_void_elements(self, line: str, line_num: int) -> list[dict]:
        """Check for void elements used incorrectly."""
        diagnostics = []

        void_elements = self.spec_data.get("void_elements", [])

        for void_el in void_elements:
            # Check for closing tag on void element
            pattern = rf"<{void_el}\b[^>]*>.*?</{void_el}>"
            for match in re.finditer(pattern, line, re.IGNORECASE):
                diagnostics.append({
                    "severity": "error",
                    "message": f"Void element '<{void_el}>' cannot have a closing tag",
                    "line": line_num,
                    "column": match.start(),
                })

        return diagnostics

    def _check_content_elements(self, line: str, line_num: int) -> list[dict]:
        """Check for potentially unsafe content in script/style/etc."""
        diagnostics = []

        content_elements = self.spec_data.get("content_elements", [])

        for content_el in content_elements:
            # Check for interpolations in content elements without :safe
            pattern = rf"<{content_el}\b[^>]*>.*?\{{(?!.*:safe).*?\}}.*?</{content_el}>"
            for match in re.finditer(pattern, line, re.IGNORECASE):
                # Make sure it's not using :safe
                if ":safe" not in match.group(0):
                    diagnostics.append({
                        "severity": "warning",
                        "message": f"Interpolated content in '<{content_el}>' should use :safe format specifier if trusted",
                        "line": line_num,
                        "column": match.start(),
                    })

        return diagnostics
