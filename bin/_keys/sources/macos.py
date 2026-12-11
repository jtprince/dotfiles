"""macOS built-ins: the curated list in bin/_keys/data/macos.toml."""

from __future__ import annotations

import tomllib
from pathlib import Path

from ..model import Binding, display_path, parse_combo

NAME = "macos"
PLATFORMS = {"mac"}
ORDER = 40

DATA = Path(__file__).resolve().parent.parent / "data" / "macos.toml"


def origin() -> str:
    return display_path(DATA) + " (curated)"


def available() -> bool:
    return DATA.exists()


def collect(full: bool) -> list[Binding]:
    data = tomllib.loads(DATA.read_text())
    out = []
    for entry in data.get("binding", []):
        chords = [parse_combo(part) for part in entry["keys"].split()]
        out.append(
            Binding(
                NAME,
                entry["action"],
                chords,
                context=entry.get("context", ""),
                core=entry.get("tier", "core") == "core",
            )
        )
    return out
