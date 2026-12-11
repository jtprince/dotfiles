"""Amethyst: parse command bindings (`name:` with `mod:`/`key:`) from amethyst.yml.

Modifier groups mod1..mod4 are read from the same file. The comment block
directly above a command becomes its description.
"""

from __future__ import annotations

import re

from ..model import HOME, Binding, chord, config_path, display_path

NAME = "amethyst"
PLATFORMS = {"mac"}
ORDER = 20

TOP_KEY_RE = re.compile(r"^([\w-]+):\s*$")
COMMENTED_YAML_RE = re.compile(r"^#\s*([\w<>-]+:|-\s|\s+(mod|key):)")


def _path():
    return config_path(
        [HOME / ".config/amethyst/amethyst.yml", HOME / ".amethyst.yml"],
        "mac/amethyst/amethyst.yml",
    )


def origin() -> str:
    return display_path(_path())


def available() -> bool:
    p = _path()
    return p is not None and p.exists()


def _unquote(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        return s[1:-1]
    return s


def collect(full: bool) -> list[Binding]:
    lines = _path().read_text().splitlines()

    # Pass 1: modifier groups.
    mod_groups: dict[str, list[str]] = {}
    for i, line in enumerate(lines):
        m = re.match(r"^(mod\d):\s*$", line)
        if not m:
            continue
        items = []
        for nxt in lines[i + 1 :]:
            item = re.match(r"^\s+-\s*(\w+)", nxt)
            if not item:
                break
            items.append(item.group(1))
        mod_groups[m.group(1)] = items

    # Pass 2: commands.
    out: list[Binding] = []
    comments: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("#"):
            if set(stripped) <= {"#", " "} or COMMENTED_YAML_RE.match(stripped):
                comments = []  # section rule or commented-out config
            else:
                comments.append(stripped.lstrip("#").strip())
            i += 1
            continue
        m = TOP_KEY_RE.match(line)
        if not m:
            comments = []
            i += 1
            continue
        name = m.group(1)
        mod = key = None
        j = i + 1
        while j < len(lines) and lines[j].startswith((" ", "\t")):
            fm = re.match(r"\s*mod:\s*(\S+)", lines[j])
            fk = re.match(r"\s*key:\s*(.+)", lines[j])
            if fm:
                mod = fm.group(1)
            if fk:
                key = _unquote(fk.group(1))
            j += 1
        if mod and key and not name.startswith("mod"):
            mods = mod_groups.get(mod, [mod])
            out.append(
                Binding(
                    NAME,
                    " ".join(comments) or name,
                    [chord(mods, key)],
                    description=name,
                )
            )
        comments = []
        i = j
    return out
