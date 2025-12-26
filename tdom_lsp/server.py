"""TDOM Language Server implementation.

This module provides the main LSP server implementation for TDOM.
Note: Full pygls integration requires installing pygls separately.
"""

import json
from pathlib import Path

from .spec_parser import SpecificationParser
from .component_scanner import ComponentScanner
from .completions import CompletionProvider
from .hover import HoverProvider


class TDOMLanguageServer:
    """TDOM Language Server.

    This server provides IDE features for TDOM components:
    - Component name completions
    - Component attribute completions
    - Hover documentation
    - Special attribute support (class, style, data, aria)
    """

    def __init__(self):
        """Initialize the language server."""
        # Load specification data
        spec_json_path = Path(__file__).parent / "data" / "tdom_spec.json"
        if spec_json_path.exists():
            self.spec_data = json.loads(spec_json_path.read_text())
        else:
            self.spec_data = {}

        # Initialize component scanner
        self.component_scanner = ComponentScanner()

        # Initialize providers
        self.completion_provider = CompletionProvider(
            self.spec_data, self.component_scanner
        )
        self.hover_provider = HoverProvider(self.spec_data, self.component_scanner)

    def initialize(self, workspace_path: Path) -> dict:
        """Initialize server with workspace path.

        Args:
            workspace_path: Path to the workspace root

        Returns:
            Initialization result with capabilities
        """
        # Scan workspace for components
        if workspace_path and workspace_path.exists():
            self.component_scanner.scan_workspace(workspace_path)
            print(
                f"Initialized TDOM LSP: found {len(self.component_scanner.components)} components"
            )

        return {
            "capabilities": {
                "completionProvider": True,
                "hoverProvider": True,
                "textDocumentSync": {"openClose": True, "change": 1},
            }
        }

    def get_completions(self, document_text: str, line: str, position: int) -> list[dict]:
        """Get completions at the given position.

        Args:
            document_text: Full document text
            line: Current line text
            position: Character position on line

        Returns:
            List of completion items
        """
        return self.completion_provider.provide_completions(
            document_text, line, position
        )

    def get_hover(self, document_text: str, line: str, position: int) -> str | None:
        """Get hover information at the given position.

        Args:
            document_text: Full document text
            line: Current line text
            position: Character position on line

        Returns:
            Hover markdown text or None
        """
        return self.hover_provider.provide_hover(document_text, line, position)


def main():
    """Main entry point for the language server."""
    import sys

    print("TDOM Language Server", file=sys.stderr)
    print("Note: Full LSP support requires pygls library", file=sys.stderr)
    print("Install with: pip install pygls", file=sys.stderr)

    # For now, just demonstrate the functionality
    server = TDOMLanguageServer()

    # Initialize with current directory
    workspace = Path.cwd()
    result = server.initialize(workspace)

    print(f"\nInitialization result: {result}", file=sys.stderr)
    print(
        f"Found components: {list(server.component_scanner.components.keys())}",
        file=sys.stderr,
    )

    # Example usage
    example_line = '<{MyComponent} title="Hello" />'
    print(f"\nExample line: {example_line}", file=sys.stderr)

    completions = server.get_completions("", example_line, 2)
    print(f"Completions at position 2: {len(completions)} items", file=sys.stderr)


if __name__ == "__main__":
    main()
