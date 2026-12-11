"""zsh: `bindkey` lines in the zsh plugin files (core), and the live `bindkey`
table of an interactive zsh (--all).
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

from ..model import HOME, REPO_CONFIG, Binding, chord, display_path, have, run

NAME = "zsh"
PLATFORMS = {"mac", "linux"}
ORDER = 70

# Escape sequences sent by special keys (after the leading ESC).
SEQUENCES = {
    "[A": ([], "up"), "[B": ([], "down"), "[C": ([], "right"), "[D": ([], "left"),
    "OA": ([], "up"), "OB": ([], "down"), "OC": ([], "right"), "OD": ([], "left"),
    "[H": ([], "home"), "OH": ([], "home"), "[1~": ([], "home"), "[7~": ([], "home"),
    "[F": ([], "end"), "OF": ([], "end"), "[4~": ([], "end"), "[8~": ([], "end"),
    "[5~": ([], "page_up"), "[6~": ([], "page_down"),
    "[2~": ([], "insert"), "[3~": ([], "delete"), "[3;5~": (["ctrl"], "delete"),
    "[Z": (["shift"], "tab"),
    "[1;5C": (["ctrl"], "right"), "[1;5D": (["ctrl"], "left"),
    "[1;3C": (["alt"], "right"), "[1;3D": (["alt"], "left"),
    "Oc": (["ctrl"], "right"), "Od": (["ctrl"], "left"),
}  # fmt: skip
CONTROL = {"?": "backspace", "I": "tab", "M": "enter", "J": "enter", "[": "escape"}
IGNORED_WIDGETS = {"self-insert", "undefined-key", "self-insert-unmeta"}


def _dir() -> Path | None:
    for d in (HOME / ".config/zsh/plugins", REPO_CONFIG / "zsh/plugins"):
        if d.is_dir():
            return d
    return None


def origin() -> str:
    d = _dir()
    return display_path(d) + "/*.zsh" if d else ""


def available() -> bool:
    return _dir() is not None


def _normalize(seq: str) -> str:
    seq = seq.replace("\\e", "^[").replace("\\E", "^[").replace("\\M-", "^[")
    return re.sub(r"\\C-(.)", lambda m: "^" + m.group(1).upper(), seq)


def parse_sequence(seq: str):
    """Turn a bindkey string into chords, or None if it is not recognised."""
    seq = _normalize(seq)
    alt = False
    if seq.startswith("^[") and len(seq) > 2:
        rest = seq[2:]
        if rest in SEQUENCES:
            mods, key = SEQUENCES[rest]
            return [chord(mods, key)]
        if rest.startswith("^[") and rest[2:] in SEQUENCES:  # ESC + arrow = alt+arrow
            mods, key = SEQUENCES[rest[2:]]
            return [chord(mods + ["alt"], key)]
        alt, seq = True, rest
    mods = ["alt"] if alt else []
    if len(seq) == 2 and seq[0] == "^":
        c = seq[1]
        if c in CONTROL:
            return [chord(mods, CONTROL[c])]
        return [chord(mods + ["ctrl"], c.lower())]
    if seq == " ":
        return [chord(mods, "space")]
    if len(seq) == 1:
        if seq.isalpha() and seq.isupper():
            return [chord(mods + ["shift"], seq.lower())]
        return [chord(mods, seq)]
    if seq.startswith("^X") and len(seq) > 2:  # emacs ^X prefix sequences
        first = [chord(["ctrl"], "x")]
        tail = parse_sequence(seq[2:])
        return first + tail if tail else None
    return None


def _binding(seq: str, widget: str, macro: bool, core: bool) -> Binding:
    chords = parse_sequence(seq)
    action = f'types "{widget}"' if macro else widget
    return Binding(NAME, action, chords or [], raw=None if chords else seq, core=core)


def _parse_bindkey(line: str):
    """Parse one `bindkey ...` line into (sequence, widget, is_macro) or None."""
    try:
        tokens = shlex.split(line, comments=True, posix=True)
    except ValueError:
        return None
    if not tokens or tokens[0] != "bindkey":
        return None
    args = tokens[1:]
    macro = False
    while args and args[0].startswith("-") and len(args[0]) > 1:
        flag = args.pop(0)
        if flag == "-s":
            macro = True
        elif flag == "-M" and args:
            args.pop(0)
        elif flag in ("-R", "-e", "-v", "-a"):
            return None  # ranges and keymap selection
    if len(args) < 2:
        return None
    return _normalize(args[0]), args[1], macro


def _from_config() -> dict[str, tuple[str, bool]]:
    binds: dict[str, tuple[str, bool]] = {}
    for f in sorted(_dir().glob("*.zsh")):
        for line in f.read_text().splitlines():
            parsed = _parse_bindkey(line.strip())
            if parsed:
                binds[parsed[0]] = parsed[1:]
    return binds


def _dedupe(bindings: list[Binding]) -> list[Binding]:
    """Several escape sequences can mean the same key; the last one wins."""
    by_keys: dict = {}
    for b in bindings:
        k = tuple(b.chords) if b.chords else b.raw
        by_keys.pop(k, None)
        by_keys[k] = b
    return list(by_keys.values())


def collect(full: bool) -> list[Binding]:
    mine = _from_config()
    if not (full and have("zsh")):
        return _dedupe([_binding(s, w, m, True) for s, (w, m) in mine.items()])

    out = run(["zsh", "-ic", "bindkey -L"], timeout=20)
    result = []
    for line in out.splitlines():
        parsed = _parse_bindkey(line.strip())
        if not parsed or parsed[1] in IGNORED_WIDGETS:
            continue
        seq, widget, macro = parsed
        result.append(_binding(seq, widget, macro, seq in mine))
    return _dedupe(result)
