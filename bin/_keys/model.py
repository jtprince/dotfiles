"""Shared data model for `keys`: bindings, modifier names, and key rendering."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

HOME = Path.home()
REPO = Path(__file__).resolve().parents[2]
REPO_CONFIG = REPO / "config"

# Canonical modifier names, in display order.
MODS = ("fn", "ctrl", "alt", "shift", "super")

MOD_ALIASES = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "primary": "ctrl",
    "c": "ctrl",
    "alt": "alt",
    "option": "alt",
    "opt": "alt",
    "m": "alt",
    "meta": "alt",
    "shift": "shift",
    "s": "shift",
    "super": "super",
    "cmd": "super",
    "command": "super",
    "win": "super",
    "logo": "super",
    "fn": "fn",
    "globe": "fn",
    "⌃": "ctrl",
    "⌥": "alt",
    "⇧": "shift",
    "⌘": "super",
}

MAC_SYMBOLS = {"fn": "Fn-", "ctrl": "⌃", "alt": "⌥", "shift": "⇧", "super": "⌘"}
LINUX_NAMES = {
    "fn": "Fn",
    "ctrl": "Ctrl",
    "alt": "Alt",
    "shift": "Shift",
    "super": "Super",
}
ASCII_NAMES = {"mac": {"super": "cmd"}, "linux": {}}

# Display names for non-character keys. Lookup is by lowercased name.
KEY_NAMES = {
    "space": "Space",
    "enter": "Enter",
    "return": "Enter",
    "kp_enter": "KP-Enter",
    "escape": "Esc",
    "esc": "Esc",
    "tab": "Tab",
    "backspace": "Backspace",
    "bspace": "Backspace",
    "delete": "Delete",
    "dc": "Delete",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "page_up": "PgUp",
    "pageup": "PgUp",
    "page_down": "PgDn",
    "pagedown": "PgDn",
    "ppage": "PgUp",
    "npage": "PgDn",
    "prior": "PgUp",
    "next": "PgDn",
    "home": "Home",
    "end": "End",
    "insert": "Insert",
    "equal": "=",
    "minus": "-",
    "plus": "+",
    "comma": ",",
    "period": ".",
    "slash": "/",
    "backslash": "\\",
    "semicolon": ";",
    "apostrophe": "'",
    "grave": "`",
    "grave_accent": "`",
    "bracketleft": "[",
    "bracketright": "]",
    "left_bracket": "[",
    "right_bracket": "]",
    "print": "PrintScreen",
}


@dataclass(frozen=True)
class Chord:
    """One key press: a set of canonical modifiers plus a key name."""

    mods: frozenset[str]
    key: str


@dataclass
class Binding:
    source: str
    action: str
    chords: list[Chord] = field(default_factory=list)
    raw: str | None = None  # preformatted key text, used when chords is empty
    description: str = ""
    context: str = ""
    core: bool = True


def canon_mod(name: str) -> str | None:
    return MOD_ALIASES.get(name.strip().lower())


def chord(mods, key: str) -> Chord:
    """Build a Chord from modifier names in any supported spelling."""
    canon = {canon_mod(m) for m in mods}
    canon.discard(None)
    return Chord(frozenset(canon), key)


def parse_combo(text: str, sep: str = "+") -> Chord:
    """Parse 'ctrl+shift+x' style text. The last part is the key."""
    parts = [p for p in text.split(sep)]
    # A trailing separator means the key is the separator itself ("ctrl++").
    if text.endswith(sep + sep) or text == sep:
        return chord(parts[:-2], sep)
    return chord(parts[:-1], parts[-1])


def key_label(key: str, style: str) -> str:
    """Render a key name. Letters are upper case except in ascii style."""
    named = KEY_NAMES.get(key.lower())
    if named:
        return named.lower() if style == "ascii" else named
    if len(key) == 1:
        return key.lower() if style == "ascii" else key.upper()
    if key.lower().startswith("f") and key[1:].isdigit():
        return key.lower() if style == "ascii" else key.upper()
    return key


def render_chord(c: Chord, style: str, platform: str) -> str:
    mods = [m for m in MODS if m in c.mods]
    key = key_label(c.key, style)
    if style == "ascii":
        names = ASCII_NAMES.get(platform, {})
        return "+".join([names.get(m, m) for m in mods] + [key])
    if platform == "mac":
        return "".join(MAC_SYMBOLS[m] for m in mods) + key
    return "+".join([LINUX_NAMES[m] for m in mods] + [key])


def render_keys(b: Binding, style: str, platform: str) -> str:
    if b.chords:
        return " ".join(render_chord(c, style, platform) for c in b.chords)
    return b.raw or ""


def first_existing(*candidates: Path) -> Path | None:
    for p in candidates:
        if p.exists():
            return p
    return None


def config_path(installed: list[Path], repo_rel: str) -> Path | None:
    """Prefer the installed (live) config; fall back to the repo copy."""
    return first_existing(*installed, REPO_CONFIG / repo_rel)


def display_path(p: Path | None) -> str:
    if p is None:
        return ""
    s = str(p)
    home = str(HOME)
    return "~" + s[len(home) :] if s.startswith(home + os.sep) else s


def have(binary: str) -> bool:
    return shutil.which(binary) is not None


def run(cmd: list[str], timeout: float = 10, **kw) -> str:
    """Run a command and return stdout. Raises on failure."""
    proc = subprocess.run(
        cmd, capture_output=True, text=True, timeout=timeout, check=True, **kw
    )
    return proc.stdout
