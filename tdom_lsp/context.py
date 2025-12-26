"""Context detection for t-strings in Python code."""

import ast
from dataclasses import dataclass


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

    def detect_context(self, document_text: str, line_num: int, col: int) -> TStringContext:
        """Detect if cursor is in a t-string and what context.

        Args:
            document_text: Full document text
            line_num: Line number (0-indexed)
            col: Column number

        Returns:
            TStringContext with information about the cursor location
        """
        try:
            tree = ast.parse(document_text)
        except SyntaxError:
            return self._empty_context()

        # Walk AST to find TemplateStr nodes
        for node in ast.walk(tree):
            if isinstance(node, ast.TemplateStr):
                # Check if cursor is within this t-string
                if hasattr(node, "lineno") and hasattr(node, "end_lineno"):
                    if node.lineno <= line_num + 1 <= node.end_lineno:
                        # Cursor might be in this t-string
                        return self._analyze_tstring(node, line_num, col, document_text)

        return self._empty_context()

    def _empty_context(self) -> TStringContext:
        """Return empty context."""
        return TStringContext(
            in_tstring=False,
            tstring_content=None,
            cursor_offset=0,
            component_name=None,
            in_component_tag=False,
            in_attribute=False,
        )

    def _analyze_tstring(
        self, node: ast.TemplateStr, line_num: int, col: int, document_text: str
    ) -> TStringContext:
        """Analyze t-string content for component context."""
        # Reconstruct t-string content
        content_parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                content_parts.append(value.value)
            else:
                # Interpolation - use placeholder
                content_parts.append("{...}")

        content = "".join(content_parts)

        # Determine cursor offset within t-string
        # This is approximate - would need more precise position tracking
        cursor_offset = col

        # Check if in component tag
        before_cursor = content[:cursor_offset] if cursor_offset < len(content) else content

        # Find component name if in component tag
        component_match = None
        if "<{" in before_cursor and "}" in before_cursor:
            import re

            match = re.search(r"<\{(\w+)\}", before_cursor)
            if match:
                component_match = match.group(1)

        in_component_tag = "<{" in before_cursor and ">" not in before_cursor.split("<{")[-1]
        in_attribute = (
            component_match is not None and "=" in before_cursor.split(component_match)[-1]
        )

        return TStringContext(
            in_tstring=True,
            tstring_content=content,
            cursor_offset=cursor_offset,
            component_name=component_match,
            in_component_tag=in_component_tag,
            in_attribute=in_attribute,
        )
