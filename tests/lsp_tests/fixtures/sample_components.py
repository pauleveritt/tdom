"""Sample TDOM components for testing the component scanner."""

from typing import Iterable, Any
from tdom import html, Node
from string.templatelib import Template


def SimpleComponent() -> Template:
    """A simple component with no props."""
    return t"<div>Simple</div>"


def HeadingComponent(title: str, level: int = 1) -> Node:
    """A heading component with required and optional props."""
    return html(t"<h{level}>{title}</h{level}>")


def CardComponent(children: Iterable[Node], title: str, subtitle: str | None = None, **attrs: Any) -> Node:
    """A card component with children, props, and kwargs.

    Args:
        children: Child nodes to render in card body
        title: Card title (required)
        subtitle: Optional subtitle
        **attrs: Additional HTML attributes
    """
    return html(t"""
        <div class="card" {attrs}>
            <h2>{title}</h2>
            {subtitle and t'<h3>{subtitle}</h3>'}
            <div class="card-body">{children}</div>
        </div>
    """)


def ListComponent(items: list[str]) -> Node:
    """A list component that doesn't accept children."""
    return html(t"<ul>{[t'<li>{item}</li>' for item in items]}</ul>")


def GeneratorComponent() -> Iterable[Template]:
    """A generator component."""
    for i in range(3):
        yield t"<div>Item {i}</div>"


def not_a_component(x: int) -> int:
    """This is not a component - wrong return type."""
    return x * 2


class ButtonComponent:
    """A class-based component using dataclass pattern."""

    def __init__(self, children: Iterable[Node], variant: str = "primary", **attrs: Any):
        self.children = children
        self.variant = variant
        self.attrs = attrs

    def __call__(self) -> Node:
        return html(t'<button class="btn-{self.variant}" {self.attrs}>{self.children}</button>')
