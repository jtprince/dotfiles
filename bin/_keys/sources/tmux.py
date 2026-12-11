"""tmux: `bind` lines in the tmux config tmux would load (core), and every
binding from a throwaway tmux server started with that config (--all).
"""

from __future__ import annotations

import os
import shlex
from pathlib import Path

from ..model import HOME, REPO_CONFIG, Binding, chord, display_path, have, run

NAME = "tmux"
PLATFORMS = {"mac", "linux"}
ORDER = 60

TMUX_KEYS = {
    "BSpace": "backspace",
    "PPage": "page_up",
    "PageUp": "page_up",
    "NPage": "page_down",
    "PageDown": "page_down",
    "DC": "delete",
    "IC": "insert",
}


def _path() -> tuple[Path | None, bool]:
    """Return (config path, installed). tmux loads the first that exists."""
    xdg = Path(os.environ.get("XDG_CONFIG_HOME", HOME / ".config"))
    for p in (
        HOME / ".tmux.conf",
        xdg / "tmux/tmux.conf",
        HOME / ".config/tmux/tmux.conf",
    ):
        if p.exists():
            return p, True
    repo = REPO_CONFIG / "tmux/tmux.conf"
    return (repo, False) if repo.exists() else (None, False)


def origin() -> str:
    p, installed = _path()
    return display_path(p) + ("" if installed else " (repo copy; not installed)")


def available() -> bool:
    return _path()[0] is not None


def _chord(key: str):
    mods = []
    while len(key) > 2 and key[1] == "-" and key[0] in "CMS":
        mods.append({"C": "ctrl", "M": "alt", "S": "shift"}[key[0]])
        key = key[2:]
    if key == "BTab":
        return chord(mods + ["shift"], "tab")
    if len(key) == 1 and key.isalpha() and key.isupper():
        return chord(mods + ["shift"], key.lower())
    return chord(mods, TMUX_KEYS.get(key, key))


def _split(line: str) -> list[str]:
    try:
        return shlex.split(line, comments=True)
    except ValueError:
        return line.split()


def _lines(path: Path, seen: set[Path]):
    """Yield token lists, following source-file."""
    path = path.resolve()
    if path in seen or not path.exists():
        return
    seen.add(path)
    for line in path.read_text().splitlines():
        tokens = _split(line)
        if tokens and tokens[0] in ("source-file", "source"):
            for t in tokens[1:]:
                if not t.startswith("-"):
                    yield from _lines(Path(os.path.expanduser(t)), seen)
        elif tokens:
            yield tokens


def _parse_bind(tokens: list[str]):
    """Parse `bind[-key] [-nr] [-T table] [-N note] key command...`."""
    args = tokens[1:]
    table, note = "prefix", ""
    while args and args[0].startswith("-") and len(args[0]) > 1:
        flag = args.pop(0)
        if "n" in flag:
            table = "root"
        if flag.endswith("T") and args:
            table = args.pop(0)
        elif flag.endswith("N") and args:
            note = args.pop(0)
    if not args:
        return None
    return table, args[0], " ".join(args[1:]), note


def _bindings(token_lines, prefix_default: str = "C-b"):
    prefix = prefix_default
    binds: dict[tuple[str, str], tuple[str, str]] = {}
    for tokens in token_lines:
        cmd = tokens[0]
        if cmd in ("set", "set-option") and "prefix" in tokens[1:-1]:
            prefix = tokens[-1]
        elif cmd in ("bind", "bind-key"):
            parsed = _parse_bind(tokens)
            if parsed:
                table, key, command, note = parsed
                binds[(table, key)] = (command, note)
        elif cmd in ("unbind", "unbind-key"):
            parsed = _parse_bind(tokens + ["x"]) if len(tokens) > 1 else None
            if parsed and "-a" in tokens:
                binds = {k: v for k, v in binds.items() if k[0] != parsed[0]}
            elif parsed:
                binds.pop((parsed[0], parsed[1]), None)
    return prefix, binds


def _to_binding(prefix: str, table: str, key: str, command: str, note: str, core: bool):
    if table == "prefix":
        chords, context = [_chord(prefix), _chord(key)], ""
    elif table == "root":
        chords, context = [_chord(key)], "no prefix"
    else:
        chords, context = [_chord(key)], table
    return Binding(NAME, command, chords, description=note, context=context, core=core)


def collect(full: bool) -> list[Binding]:
    path, _ = _path()
    prefix, mine = _bindings(_lines(path, set()))
    if not (full and have("tmux")):
        return [
            _to_binding(prefix, t, k, c, n, True) for (t, k), (c, n) in mine.items()
        ]

    socket = f"keys-probe-{os.getpid()}"
    out = run(
        ["tmux", "-L", socket, "-f", str(path), "start-server", ";",
         "show-options", "-g", "prefix", ";", "list-keys", ";", "kill-server"],
    )  # fmt: skip
    token_lines = []
    for line in out.splitlines():
        tokens = _split(line)
        if not tokens:
            continue
        if tokens[0] == "prefix" and len(tokens) == 2:
            prefix = tokens[1]
        elif tokens[0] == "bind-key":
            token_lines.append(tokens)
    _, everything = _bindings(token_lines, prefix)
    result = []
    for (table, key), (command, _note) in everything.items():
        if key.startswith(("Mouse", "Wheel", "Double", "Triple", "SecondClick")):
            continue
        note = mine.get((table, key), ("", ""))[1]
        result.append(
            _to_binding(prefix, table, key, command, note, (table, key) in mine)
        )
    return result
