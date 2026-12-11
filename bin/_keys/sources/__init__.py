"""Shortcut sources. Every module in this folder is one source.

A source module defines:

    NAME: str                      name used on the command line
    PLATFORMS: set[str]            subset of {"mac", "linux"}
    ORDER: int                     position in the output (lower first)
    def origin() -> str            what was read, shown in the section header
    def available() -> bool        config or binary present
    def collect(full: bool) -> list[Binding]
        full=False may return only core bindings; the runner filters on
        Binding.core anyway, so returning everything is also fine.

To add a source, drop a new module here. No registration is needed.
"""

from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType

REQUIRED = ("NAME", "PLATFORMS", "ORDER", "origin", "available", "collect")


def discover() -> list[ModuleType]:
    mods = []
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        mod = importlib.import_module(f"{__name__}.{info.name}")
        if all(hasattr(mod, attr) for attr in REQUIRED):
            mods.append(mod)
    return sorted(mods, key=lambda m: (m.ORDER, m.NAME))
