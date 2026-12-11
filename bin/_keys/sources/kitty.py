"""kitty: `map` lines in kitty.conf and the files it includes.

`kitty_mod` is resolved, `a>b` sequences become multi-chord bindings, and a
later map for the same keys replaces an earlier one, as in kitty.
"""

from __future__ import annotations

import glob
import os
from pathlib import Path

from ..model import HOME, Binding, config_path, display_path, parse_combo

NAME = "kitty"
PLATFORMS = {"mac", "linux"}
ORDER = 50


def _path():
    base = Path(os.environ.get("KITTY_CONFIG_DIRECTORY", HOME / ".config/kitty"))
    return config_path([base / "kitty.conf"], "kitty/kitty.conf")


def origin() -> str:
    return display_path(_path())


def available() -> bool:
    p = _path()
    return p is not None and p.exists()


def _lines(path: Path, seen: set[Path]):
    """Yield config lines, expanding include/globinclude in place."""
    path = path.resolve()
    if path in seen or not path.exists():
        return
    seen.add(path)
    for line in path.read_text().splitlines():
        s = line.strip()
        if s.startswith(("include ", "globinclude ")):
            target = s.split(None, 1)[1].strip()
            target = os.path.expanduser(os.path.expandvars(target))
            if not os.path.isabs(target):
                target = str(path.parent / target)
            for match in sorted(glob.glob(target)):
                yield from _lines(Path(match), seen)
        else:
            yield s


def collect(full: bool) -> list[Binding]:
    kitty_mod = "ctrl+shift"
    maps: dict[tuple[str, str], Binding] = {}
    for s in _lines(_path(), set()):
        if not s or s.startswith("#"):
            continue
        parts = s.split()
        if parts[0] == "kitty_mod" and len(parts) > 1:
            kitty_mod = parts[1]
        elif parts[0] == "clear_all_shortcuts" and parts[1:2] == ["yes"]:
            maps.clear()
        elif parts[0] == "map" and len(parts) >= 2:
            args = parts[1:]
            mode = ""
            while args and args[0].startswith("--"):
                opt = args.pop(0)
                if "=" not in opt and args:
                    value = args.pop(0)
                else:
                    value = opt.split("=", 1)[1]
                if opt.startswith("--mode"):
                    mode = value
            if not args:
                continue
            keys, action = args[0], " ".join(args[1:])
            spec = keys.replace("kitty_mod", kitty_mod)
            chords = [parse_combo(c) for c in spec.split(">")]
            if action in ("", "no_op", "discard_event"):
                maps.pop((mode, spec), None)
                continue
            maps[(mode, spec)] = Binding(NAME, action, chords, context=mode)
    return list(maps.values())
