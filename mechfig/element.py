"""Base class of the drawable elements and the registry that adds a method
to Figure for each of them (``fig.bar(...)`` is ``fig.add(Bar(...))``)."""

from __future__ import annotations

import functools

REGISTRY: dict[str, type] = {}


class Element:
    """Something drawn in a figure. Subclasses implement ``build(ctx)``,
    which adds primitives (paths and labels) to the rendering context."""

    def build(self, ctx):   # pragma: no cover - interface
        raise NotImplementedError

    def pinned_points(self):
        """Points (model units) where this element has a revolute joint
        with the links that end there, which are then drawn over it (a
        slider block with its pin)."""
        return ()

    def link_ends(self):
        """Ends of this link as (end, next point, width in mm or None), so
        that a slider rigidly joined at an end can weld it (model units)."""
        return ()


def register(name: str):
    def deco(cls):
        REGISTRY[name] = cls
        return cls
    return deco


def install(figure_cls):
    """Adds one method per registered element to the Figure class."""
    for name, cls in REGISTRY.items():
        def method(self, *args, _cls=cls, **kwargs):
            return self.add(_cls(*args, **kwargs))
        functools.update_wrapper(method, cls.__init__)
        method.__name__ = name
        method.__qualname__ = f"Figure.{name}"
        method.__doc__ = cls.__doc__
        setattr(figure_cls, name, method)
