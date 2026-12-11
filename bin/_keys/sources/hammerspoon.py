"""Hammerspoon: parse hs.hotkey.bind calls in ~/.hammerspoon/init.lua.

The description of a bind is the comment block directly above it. A bind whose
only neighbour above is the `end)` of the previous bind inherits that bind's
description, so one comment can label a run of related binds.
"""

from __future__ import annotations

import re

from ..model import HOME, Binding, chord, config_path, display_path

NAME = "hammerspoon"
PLATFORMS = {"mac"}
ORDER = 10

# macOS virtual keycodes that appear as raw numbers in hs.hotkey.bind.
KEYCODES = {
    0x12: "1", 0x13: "2", 0x14: "3", 0x15: "4", 0x17: "5", 0x16: "6",
    0x1A: "7", 0x1C: "8", 0x19: "9", 0x1D: "0", 0x1B: "-", 0x18: "=",
    0x21: "[", 0x1E: "]", 0x2A: "\\", 0x29: ";", 0x27: "'", 0x2B: ",",
    0x2F: ".", 0x2C: "/", 0x32: "`", 0x24: "return", 0x30: "tab",
    0x31: "space", 0x33: "backspace", 0x35: "escape",
}  # fmt: skip

ALIAS_RE = re.compile(r"^\s*local\s+(\w+)\s*=\s*\{([^}]*)\}")
BIND_RE = re.compile(
    r"""^\s*hs\.hotkey\.bind\(\s*
        (?P<mods>\{[^}]*\}|\w+)\s*,\s*
        (?P<key>"[^"]*"|'[^']*'|0x[0-9A-Fa-f]+|\d+)\s*,\s*
        (?P<rest>.*)$""",
    re.VERBOSE,
)
STRING_RE = re.compile(r"""["']([^"']+)["']""")
RULE_RE = re.compile(r"^--[\s\-=#]*$")
KEY_NOTE_RE = re.compile(r"\s*\([^)]*\+[^)]*\)")  # "(Alt+T)" style notes


def _path():
    return config_path([HOME / ".hammerspoon/init.lua"], "mac/hammerspoon/init.lua")


def origin() -> str:
    return display_path(_path())


def available() -> bool:
    p = _path()
    return p is not None and p.exists()


def _clean_comment(line: str) -> str:
    text = line.strip().lstrip("-").strip()
    text = KEY_NOTE_RE.sub("", text)
    # Drop leading emoji or symbols used as section decoration.
    while text and not (text[0].isalnum() or text[0] in "(['\"`"):
        text = text[1:].lstrip()
    return text.rstrip(":").strip()


def _comment_above(lines: list[str], i: int) -> tuple[str | None, bool]:
    """Return (description, inherits) for the line at index i.

    inherits is True when the nearest code above is the `end)` of a bind.
    """
    j = i - 1
    while j >= 0 and not lines[j].strip():
        j -= 1
    block = []
    while j >= 0 and lines[j].strip().startswith("--"):
        s = lines[j].strip()
        if not RULE_RE.match(s):
            block.append(s)
        j -= 1
    if block:
        for line in reversed(block):  # first line of the block reads best
            text = _clean_comment(line)
            if text:
                return text, False
        return None, False
    if j >= 0 and lines[j].strip() == "end)":
        return None, True
    return None, False


def _humanize(ident: str) -> str:
    words = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", ident).replace("_", " ")
    return words[:1].upper() + words[1:].lower()


def _summarize(body: list[str], rest: str) -> str:
    """Describe what a bind does from its callback."""
    rest = rest.strip()
    if not rest.startswith("function"):
        ident = rest.rstrip(")").strip()
        return _humanize(ident) if re.fullmatch(r"[\w.]+", ident) else ident
    for line in body:
        s = line.strip()
        if not s or s.startswith("--"):
            continue
        m = re.search(r"\[\[(.*)\]\]", s)
        if m:
            return m.group(1)
        m = re.match(r"run_osascript\(\s*[\"']([^\"']+)", s)
        if m:
            return f"osascript {m.group(1)}"
        m = re.match(r"run_gvim\((.*)\)$", s)
        if m:
            return f"gvim {m.group(1)}"
        if s.startswith("local "):
            return f"lua function ({len(body)} lines)"
        return s
    return "lua function"


def _function_comment(lines: list[str], ident: str) -> str | None:
    pat = re.compile(rf"^\s*local\s+(function\s+{ident}\b|{ident}\s*=)")
    for i, line in enumerate(lines):
        if pat.match(line):
            return _comment_above(lines, i)[0]
    return None


def collect(full: bool) -> list[Binding]:
    lines = _path().read_text().splitlines()
    aliases: dict[str, list[str]] = {}
    for line in lines:
        m = ALIAS_RE.match(line)
        if m:
            aliases[m.group(1)] = STRING_RE.findall(m.group(2))

    out: list[Binding] = []
    prev_desc = None
    for i, line in enumerate(lines):
        m = BIND_RE.match(line)
        if not m:
            continue
        mods_text = m.group("mods")
        mods = (
            STRING_RE.findall(mods_text)
            if mods_text.startswith("{")
            else aliases.get(mods_text, [mods_text])
        )
        key_text = m.group("key")
        if key_text[0] in "\"'":
            key = key_text[1:-1]
        else:
            code = int(key_text, 0)
            key = KEYCODES.get(code, f"keycode {key_text}")

        rest = m.group("rest")
        body = []
        if rest.startswith("function"):
            j = i + 1
            while j < len(lines) and lines[j].rstrip() != "end)":
                body.append(lines[j])
                j += 1
        action = _summarize(body, rest)

        desc, inherits = _comment_above(lines, i)
        if desc is None and inherits:
            desc = prev_desc
        if desc is None and not rest.startswith("function"):
            desc = _function_comment(lines, rest.rstrip(")").strip())
        prev_desc = desc
        out.append(Binding(NAME, action, [chord(mods, key)], description=desc or ""))
    return out
