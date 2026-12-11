"""GNOME: keybindings from dconf and gsettings.

Core reads `dconf dump /org/gnome/`, which lists only values you changed:
custom launchers (including the ones bin/gnome-keyboard-shortcuts writes) and
any built-in binding you rebound. --all adds every binding in the window
manager, shell, mutter and media-keys schemas from `gsettings`.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys

from ..model import Binding, chord, have, run

NAME = "gnome"
PLATFORMS = {"linux"}
ORDER = 10

SCHEMAS = (
    "org.gnome.desktop.wm.keybindings",
    "org.gnome.shell.keybindings",
    "org.gnome.mutter.keybindings",
    "org.gnome.mutter.wayland.keybindings",
    "org.gnome.settings-daemon.plugins.media-keys",
)
DCONF_SECTIONS = {s.replace(".", "/"): s for s in SCHEMAS}
CUSTOM_PREFIX = "org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/"
NOT_BINDINGS = {"custom-keybindings", "volume-step", "max-screencast-length"}
ACCEL_RE = re.compile(r"<([^>]+)>")


def origin() -> str:
    return "dconf dump /org/gnome/" + (" + gsettings" if have("gsettings") else "")


def available() -> bool:
    # Homebrew's glib ships gsettings on macOS; only a Linux session has GNOME.
    return sys.platform.startswith("linux") and (have("dconf") or have("gsettings"))


def parse_accel(accel: str):
    """'<Super><Shift>x' -> Chord. Returns None for empty or disabled."""
    if not accel or accel == "disabled":
        return None
    mods = ACCEL_RE.findall(accel)
    key = ACCEL_RE.sub("", accel)
    if len(key) == 1 and key.isalpha() and key.isupper():
        key = key.lower()  # GTK writes <Super>I for the I key, not shift+i
    return chord(mods, key)


def parse_value(text: str):
    """Parse a GVariant text value: 'x', ['a', 'b'], @as []."""
    text = text.strip()
    if text.startswith("@"):
        text = text.split(" ", 1)[1] if " " in text else ""
    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return text


def _context(schema: str) -> str:
    """org.gnome.desktop.wm.keybindings -> wm, ...media-keys -> media-keys."""
    for name in ("wm", "shell", "mutter", "media-keys"):
        if f".{name}." in schema + ".":
            return name
    return schema.rsplit(".", 1)[-1]


def _humanize(key: str) -> str:
    return key.replace("-", " ")


def parse_dconf(dump: str) -> list[Binding]:
    """Parse `dconf dump /org/gnome/` output into core bindings."""
    out = []
    section = ""
    custom: dict[str, dict] = {}
    for line in dump.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        path = "org/gnome/" + section if not section.startswith("org/") else section
        if path.startswith(CUSTOM_PREFIX):
            custom.setdefault(path, {})[key] = parse_value(value)
            continue
        if path not in DCONF_SECTIONS or key in NOT_BINDINGS:
            continue
        accels = parse_value(value)
        for accel in accels if isinstance(accels, list) else [accels]:
            c = parse_accel(accel) if isinstance(accel, str) else None
            if c:
                out.append(
                    Binding(
                        NAME,
                        _humanize(key),
                        [c],
                        context=_context(DCONF_SECTIONS[path]),
                    )
                )
    for path, entry in sorted(custom.items()):
        c = parse_accel(str(entry.get("binding", "")))
        if not c:
            continue
        name = str(entry.get("name", path.rstrip("/").split("/")[-1]))
        out.append(
            Binding(
                NAME,
                str(entry.get("command", "")),
                [c],
                description=name.removeprefix("JTP Launcher: "),
                context="custom",
            )
        )
    return out


def parse_gsettings(listing: str) -> list[Binding]:
    """Parse `gsettings list-recursively SCHEMA` lines."""
    out = []
    for line in listing.splitlines():
        parts = line.split(None, 2)
        if len(parts) < 3 or parts[1] in NOT_BINDINGS:
            continue
        schema, key, value = parts
        accels = parse_value(value)
        for accel in accels if isinstance(accels, list) else [accels]:
            c = parse_accel(accel) if isinstance(accel, str) else None
            if c:
                out.append(
                    Binding(
                        NAME,
                        _humanize(key),
                        [c],
                        context=_context(schema),
                        core=False,
                    )
                )
    return out


def collect(full: bool) -> list[Binding]:
    mine = parse_dconf(run(["dconf", "dump", "/org/gnome/"])) if have("dconf") else []
    if not (full and have("gsettings")):
        return mine
    seen = {(b.action, b.chords[0]) for b in mine}
    result = list(mine)
    for schema in SCHEMAS:
        try:
            listing = run(["gsettings", "list-recursively", schema])
        except subprocess.CalledProcessError:
            listing = ""  # schema not installed on this GNOME version
        for b in parse_gsettings(listing):
            if (b.action, b.chords[0]) not in seen:
                result.append(b)
    return result
