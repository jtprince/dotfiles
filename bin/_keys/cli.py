"""Command-line entry point for `keys`."""

from __future__ import annotations

import argparse
import sys

from . import render
from .model import render_keys
from .sources import discover


def detect_platform() -> str:
    if sys.platform == "darwin":
        return "mac"
    if sys.platform.startswith("linux"):
        return "linux"
    return sys.platform


def warn(msg: str):
    print(f"keys: {msg}", file=sys.stderr)


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog="keys",
        description=(
            "Show keyboard shortcuts read live from this machine's configs. "
            "Default: the bindings you defined plus curated OS essentials."
        ),
    )
    p.add_argument("sources", nargs="*", help="only these sources (see --sources)")
    p.add_argument(
        "-a", "--all", action="store_true", help="comprehensive: add full live dumps"
    )
    p.add_argument("-g", "--grep", metavar="TEXT", help="keep rows containing TEXT")
    p.add_argument(
        "--sources",
        dest="list_sources",
        action="store_true",
        help="list sources and what they read",
    )
    fmt = p.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="JSON output")
    fmt.add_argument(
        "--plain", action="store_true", help="tab-separated lines (for fzf, grep)"
    )
    p.add_argument(
        "--ascii", action="store_true", help="spell modifiers as words, not symbols"
    )
    p.add_argument(
        "--os",
        choices=("mac", "linux"),
        help="show another OS's sources (reads repo configs where not installed)",
    )
    return p.parse_args(argv)


def list_sources(modules, platform: str):
    rows = []
    for m in modules:
        plats = ",".join(sorted(m.PLATFORMS))
        here = platform in m.PLATFORMS
        try:
            ok = m.available()
        except Exception:  # noqa: BLE001
            ok = False
        state = "yes" if (here and ok) else ("no" if here else "-")
        rows.append((m.NAME, plats, state, m.origin() if ok else ""))
    w = max(len(r[0]) for r in rows)
    print(f"{'source':<{w}}  {'os':<9}  {'active':<6}  reads")
    for name, plats, state, origin in rows:
        print(f"{name:<{w}}  {plats:<9}  {state:<6}  {origin}")


def main(argv=None) -> int:
    args = parse_args(argv)
    platform = args.os or detect_platform()
    modules = discover()

    if args.list_sources:
        list_sources(modules, platform)
        return 0

    known = {m.NAME for m in modules}
    for name in args.sources:
        if name not in known:
            warn(f"unknown source '{name}' (known: {', '.join(sorted(known))})")
            return 2

    style = "ascii" if args.ascii else "symbols"
    needle = args.grep.lower() if args.grep else None
    groups = []
    for m in modules:
        if args.sources and m.NAME not in args.sources:
            continue
        if platform not in m.PLATFORMS:
            if args.sources:
                warn(f"{m.NAME}: not a {platform} source")
            continue
        try:
            if not m.available():
                if args.sources:
                    warn(f"{m.NAME}: not available on this machine")
                continue
            bindings = m.collect(args.all)
        except Exception as e:  # noqa: BLE001 - one broken source must not hide the rest
            warn(f"{m.NAME}: {type(e).__name__}: {e}")
            continue
        if not args.all:
            bindings = [b for b in bindings if b.core]
        if needle:
            bindings = [
                b
                for b in bindings
                if needle
                in " ".join(
                    (
                        render_keys(b, style, platform),
                        b.description,
                        b.action,
                        b.context,
                    )
                ).lower()
            ]
        if not bindings and args.sources:
            warn(f"{m.NAME}: no bindings found in {m.origin()}")
        groups.append((m.NAME, m.origin(), bindings))

    if args.json:
        render.as_json(groups, style, platform)
    elif args.plain:
        render.plain(groups, style, platform)
    else:
        render.table(groups, style, platform)
    return 0
