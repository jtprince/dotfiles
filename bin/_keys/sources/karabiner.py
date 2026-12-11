"""Karabiner-Elements: key remaps from the selected profile in karabiner.json.

These are not shortcuts but they change which physical key sends which
modifier, so they explain the rest of the macOS output.
"""

from __future__ import annotations

import json

from ..model import HOME, Binding, config_path, display_path

NAME = "karabiner"
PLATFORMS = {"mac"}
ORDER = 30

WORDS = {"command": "Cmd", "option": "Opt", "control": "Ctrl", "fn": "Fn"}


def _path():
    return config_path(
        [HOME / ".config/karabiner/karabiner.json"], "mac/karabiner/karabiner.json"
    )


def origin() -> str:
    return display_path(_path())


def available() -> bool:
    p = _path()
    return p is not None and p.exists()


def _key_name(spec: dict) -> str:
    for field in ("key_code", "apple_vendor_top_case_key_code", "consumer_key_code"):
        if field in spec:
            words = spec[field].replace("keyboard_", "").split("_")
            return " ".join(WORDS.get(w, w.capitalize()) for w in words)
    if "pointing_button" in spec:
        return {"button1": "Left click", "button2": "Right click"}.get(
            spec["pointing_button"], spec["pointing_button"]
        )
    if "shell_command" in spec:
        return f"run: {spec['shell_command']}"
    return json.dumps(spec)


def _targets(to) -> str:
    items = to if isinstance(to, list) else [to]
    return " + ".join(_key_name(t) for t in items)


def _device_text(identifiers: dict) -> str:
    if identifiers.get("is_built_in_keyboard"):
        return "built-in keyboard"
    if "vendor_id" in identifiers:
        kind = "mouse" if identifiers.get("is_pointing_device") else "device"
        return f"{kind} {identifiers['vendor_id']}:{identifiers.get('product_id', '?')}"
    if identifiers.get("is_keyboard"):
        return "all keyboards"
    return ""


def _conditions_text(conds: list[dict]) -> str:
    parts = []
    for c in conds:
        if c.get("type", "").startswith("device_"):
            devs = ", ".join(_device_text(i) for i in c.get("identifiers", []))
            if c["type"] == "device_unless" and devs == "built-in keyboard":
                parts.append("external keyboards")
            else:
                prefix = "not " if c["type"] == "device_unless" else ""
                parts.append(prefix + devs)
        elif c.get("type") == "frontmost_application_if":
            parts.append("in " + ", ".join(c.get("bundle_identifiers", [])))
    return "; ".join(parts)


def collect(full: bool) -> list[Binding]:
    data = json.loads(_path().read_text())
    profiles = data.get("profiles", [])
    profile = next((p for p in profiles if p.get("selected")), None)
    if profile is None and profiles:
        profile = profiles[0]
    if profile is None:
        return []

    def remap(frm, to, context, note=""):
        target = "→ " + _targets(to)
        return Binding(
            NAME,
            note or target,
            raw=_key_name(frm),
            description=target,
            context=context,
        )

    out = []
    for sm in profile.get("simple_modifications", []):
        out.append(remap(sm["from"], sm["to"], "all devices"))
    for dev in profile.get("devices", []):
        ctx = _device_text(dev.get("identifiers", {}))
        for sm in dev.get("simple_modifications", []):
            out.append(remap(sm["from"], sm["to"], ctx))
    for rule in profile.get("complex_modifications", {}).get("rules", []):
        for man in rule.get("manipulators", []):
            ctx = _conditions_text(man.get("conditions", []))
            note = rule.get("description", "")
            out.append(remap(man.get("from", {}), man.get("to", []), ctx, note))
    return out
