"""Scan Python files for TDOM component definitions using AST analysis."""

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ParamInfo:
    """Information about a component parameter."""

    name: str
    type_annotation: str
    default_value: str | None
    is_required: bool


@dataclass
class ComponentInfo:
    """Metadata about a TDOM component."""

    name: str
    file_path: str
    line_number: int
    params: list[ParamInfo]
    returns: str
    docstring: str | None
    is_generator: bool
    accepts_kwargs: bool
    accepts_children: bool
    required_params: list[str]
    optional_params: list[str]


class ComponentScanner:
    """Scan Python files for TDOM component definitions."""

    def __init__(self):
        self.components: dict[str, ComponentInfo] = {}

    def scan_workspace(self, root_path: Path) -> dict[str, ComponentInfo]:
        """Scan all Python files in workspace for components."""
        if not root_path.exists():
            return {}

        python_files = root_path.rglob("*.py")

        for file_path in python_files:
            # Skip virtual environments and hidden directories
            if any(
                part.startswith(".") or part == "__pycache__"
                for part in file_path.parts
            ):
                continue

            try:
                self.scan_file(file_path)
            except Exception as e:
                # Log error but continue scanning
                print(f"Error scanning {file_path}: {e}")

        return self.components

    def scan_file(self, file_path: Path) -> list[ComponentInfo]:
        """Scan a single Python file for component definitions."""
        try:
            content = file_path.read_text()
            tree = ast.parse(content)
        except (SyntaxError, FileNotFoundError):
            return []

        components = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                if self._is_component(node):
                    comp_info = self._extract_component_info(node, file_path)
                    components.append(comp_info)
                    self.components[comp_info.name] = comp_info

        return components

    def _is_component(self, node: ast.FunctionDef) -> bool:
        """Check if function is likely a TDOM component."""
        if not node.returns:
            return False

        return_type = ast.unparse(node.returns)

        # Check for common return types
        component_returns = [
            "Node",
            "Template",
            "Element",
            "Fragment",
            "Iterable[Node]",
            "Iterable[Template]",
            "Iterator[Node]",
            "Iterator[Template]",
        ]

        return any(ret in return_type for ret in component_returns)

    def _extract_component_info(
        self, node: ast.FunctionDef, file_path: Path
    ) -> ComponentInfo:
        """Extract detailed information from component function."""
        # Extract parameters
        params = []
        required_params = []
        optional_params = []
        accepts_kwargs = node.args.kwarg is not None
        accepts_children = False

        # Process regular arguments
        args = node.args.args
        defaults = node.args.defaults

        # Calculate which args have defaults
        num_defaults = len(defaults)
        num_required = len(args) - num_defaults

        for i, arg in enumerate(args):
            type_annotation = (
                ast.unparse(arg.annotation) if arg.annotation else "Any"
            )

            # Check if has default
            has_default = i >= num_required
            default_value = None
            if has_default:
                default_idx = i - num_required
                default_value = ast.unparse(defaults[default_idx])

            param = ParamInfo(
                name=arg.arg,
                type_annotation=type_annotation,
                default_value=default_value,
                is_required=not has_default,
            )
            params.append(param)

            # Track required/optional
            if has_default:
                optional_params.append(arg.arg)
            else:
                required_params.append(arg.arg)

            # Check for children parameter
            if arg.arg == "children":
                accepts_children = True

        # Add **kwargs if present
        if accepts_kwargs:
            kwarg_type = (
                ast.unparse(node.args.kwarg.annotation)
                if node.args.kwarg.annotation
                else "Any"
            )
            params.append(
                ParamInfo(
                    name=f"**{node.args.kwarg.arg}",
                    type_annotation=kwarg_type,
                    default_value=None,
                    is_required=False,
                )
            )

        # Determine if generator
        is_generator = any(
            isinstance(n, (ast.Yield, ast.YieldFrom)) for n in ast.walk(node)
        )

        return ComponentInfo(
            name=node.name,
            file_path=str(file_path),
            line_number=node.lineno,
            params=params,
            returns=ast.unparse(node.returns) if node.returns else "Any",
            docstring=ast.get_docstring(node),
            is_generator=is_generator,
            accepts_kwargs=accepts_kwargs,
            accepts_children=accepts_children,
            required_params=required_params,
            optional_params=optional_params,
        )

    def get_component(self, name: str) -> ComponentInfo | None:
        """Get component info by name."""
        return self.components.get(name)

    def get_all_components(self) -> list[ComponentInfo]:
        """Get all discovered components."""
        return list(self.components.values())
