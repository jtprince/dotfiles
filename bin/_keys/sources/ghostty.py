"""Ghostty: `keybind =` lines in the Ghostty config (core), and
`ghostty +list-keybinds` when the binary is on PATH (--all).

On this Mac, Ghostty is the terminal layer inside cmux.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from ..model import HOME, Binding, config_path, display_path, have, parse_combo, run

NAME = "ghostty"
PLATFORMS = {"mac", "linux"}
ORDER = 55

PREFIXES = ("global:", "all:", "unconsumed:", "performable:")


def _path():
    xdg = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
    candidates = [xdg / "ghostty/config", xdg / "ghostty/config.ghostty"]
    if sys.platform == "darwin":
        app = HOME / "Library/Application Support/com.mitchellh.ghostty"
        candidates += [app / "config", app / "config.ghostty"]
    return config_path(candidates, "ghostty/config")


def origin() -> str:
    return display_path(_path())


def available() -> bool:
    p = _path()
    return p is not None and p.exists()


def _parse(value: str, core: bool) -> Binding | None:
    """Parse `trigger=action  # note`."""
    note = ""
    if " #" in value:
        value, note = value.split(" #", 1)
    trigger, sep, action = value.strip().partition("=")
    if not sep:
        return None
    flags = []
    while trigger.startswith(PREFIXES):
        flag, trigger = trigger.split(":", 1)
        flags.append(flag)
    chords = [parse_combo(c) for c in trigger.split(">")]
    return Binding(
        NAME,
        action.strip(),
        chords,
        description=note.strip(),
        context=",".join(flags),
        core=core,
    )


def collect(full: bool) -> list[Binding]:
    mine: dict[str, Binding] = {}
    for line in _path().read_text().splitlines():
        key, sep, value = line.partition("=")
        if not sep or key.strip() != "keybind":
            continue
        value = value.strip()
        if value == "clear":
            mine.clear()
            continue
        b = _parse(value, True)
        if b:
            mine[value.split("=", 1)[0].strip()] = b
    if not (full and have("ghostty")):
        return list(mine.values())

    result = list(mine.values())
    for line in run(["ghostty", "+list-keybinds", "--plain"]).splitlines():
        line = line.strip()
        if line.startswith("keybind ="):
            line = line.split("=", 1)[1].strip()
        trigger = line.split("=", 1)[0].strip()
        if not line or trigger in mine:
            continue
        b = _parse(line, False)
        if b:
            result.append(b)
    return result
