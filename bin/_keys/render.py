"""Output formats for `keys`: grouped table, plain tab-separated lines, JSON."""

from __future__ import annotations

import json
import os
import shutil
import sys

from .model import Binding, render_keys

KEYS_COL_MAX = 26
DESC_COL_MAX = 40


def _color() -> bool:
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ


def _style(code: str, text: str, on: bool) -> str:
    return f"\033[{code}m{text}\033[0m" if on and text else text


def _clip(text: str, width: int) -> str:
    if width <= 1:
        return ""
    return text if len(text) <= width else text[: width - 1] + "…"


def table(groups: list[tuple[str, str, list[Binding]]], style: str, platform: str):
    """groups: (source name, origin text, bindings)."""
    color = _color()
    width = shutil.get_terminal_size((120, 24)).columns
    first = True
    for name, origin, bindings in groups:
        if not bindings:
            continue
        if not first:
            print()
        first = False
        header = _style("1;36", name, color)
        if origin:
            header += "  " + _style("2", origin, color)
        print(header)

        rows = [(render_keys(b, style, platform), b) for b in bindings]
        kw = min(max(len(k) for k, _ in rows), KEYS_COL_MAX)
        cw = max((len(b.context) for _, b in rows), default=0)
        mains = [b.description or b.action for _, b in rows]
        has_extra = any(b.description and b.action != b.description for _, b in rows)
        dw = min(max(len(t) for t in mains), DESC_COL_MAX) if has_extra else 0
        for (keys, b), text in zip(rows, mains):
            extra = b.action if b.description and b.action != b.description else ""
            line = "  " + _style("1", f"{keys:<{kw}}", color) + "  "
            used = 2 + max(len(keys), kw) + 2
            if cw:
                line += _style("33", f"{b.context:<{cw}}", color) + "  "
                used += cw + 2
            avail = width - used
            main = _clip(text, min(avail, dw) if extra and dw else avail)
            line += main
            if extra:
                pad = max(dw - len(main), 0)
                room = avail - len(main) - pad - 2
                if room > 6:
                    line += " " * pad + "  " + _style("2", _clip(extra, room), color)
            print(line.rstrip())


def plain(groups, style: str, platform: str):
    for name, _origin, bindings in groups:
        for b in bindings:
            fields = [
                name,
                render_keys(b, style, platform),
                b.description or b.action,
                b.action,
                b.context,
            ]
            print("\t".join(f.replace("\t", " ") for f in fields))


def as_json(groups, style: str, platform: str):
    out = []
    for name, origin, bindings in groups:
        for b in bindings:
            out.append(
                {
                    "source": name,
                    "origin": origin,
                    "keys": render_keys(b, style, platform),
                    "description": b.description,
                    "action": b.action,
                    "context": b.context,
                    "core": b.core,
                }
            )
    json.dump(out, sys.stdout, indent=2, ensure_ascii=False)
    print()
