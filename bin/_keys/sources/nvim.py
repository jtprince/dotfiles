"""Neovim: global mappings from a headless nvim that loads the full config.

nvim runs with -V1 so it records which script defined each mapping. Core is
the mappings defined in files under stdpath('config'); --all adds every other
mapping (built-in defaults and plugins). The dump runs after VimEnter so the
plugins the config loads there are included. Buffer-local maps (ftplugin, LSP
attach) and plugins loaded on InsertEnter or FileType are not, because no
buffer is open.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from ..model import Binding, display_path, have, run

NAME = "nvim"
PLATFORMS = {"mac", "linux"}
ORDER = 80

MODE_NAMES = {
    "n": "normal",
    " ": "n/v/o",
    "v": "visual",
    "x": "visual",
    "s": "select",
    "o": "operator",
    "i": "insert",
    "c": "cmdline",
    "t": "terminal",
    "!": "insert/cmd",
}

LUA = r"""
local function dump()
local out = { config = vim.fn.stdpath("config"), maps = {} }
local seen = {}
for _, mode in ipairs({ "n", "x", "s", "o", "i", "c", "t" }) do
  for _, m in ipairs(vim.api.nvim_get_keymap(mode)) do
    local id = m.mode .. "\0" .. m.lhs
    if not seen[id] then
      seen[id] = true
      local script = ""
      if m.sid and m.sid > 0 then
        local info = vim.fn.getscriptinfo({ sid = m.sid })
        if info[1] then script = info[1].name end
      end
      table.insert(out.maps, {
        mode = m.mode, lhs = m.lhs, rhs = m.rhs or "", desc = m.desc or "",
        script = script, lua = m.callback ~= nil,
      })
    end
  end
end
vim.fn.writefile({ vim.json.encode(out) }, os.getenv("KEYS_NVIM_OUT"))
end

-- The config defers some plugins to VimEnter + vim.schedule; dump after them.
vim.api.nvim_create_autocmd("VimEnter", {
  once = true,
  callback = function()
    vim.defer_fn(function()
      pcall(dump)
      vim.cmd("qa!")
    end, 50)
  end,
})
"""


def origin() -> str:
    return "nvim --headless (global maps)"


def available() -> bool:
    return have("nvim")


def _under(path: str, root: Path) -> bool:
    if not path:
        return False
    try:
        Path(os.path.expanduser(path)).resolve().relative_to(root)
        return True
    except (ValueError, OSError):
        return False


def collect(full: bool) -> list[Binding]:
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp, "dump.lua")
        result = Path(tmp, "out.json")
        script.write_text(LUA)
        run(
            ["nvim", "--headless", "-V1", "-c", f"luafile {script}"],
            timeout=30,
            env={**os.environ, "KEYS_NVIM_OUT": str(result)},
        )
        data = json.loads(result.read_text())

    root = Path(data["config"]).expanduser().resolve()
    out = []
    for m in data["maps"]:
        lhs = m["lhs"]
        if lhs.startswith(("<Plug>", "<SNR>")) or "<Plug>" in lhs:
            continue
        core = _under(m["script"], root)
        if not core and not full:
            continue
        action = m["desc"] or m["rhs"] or ("lua function" if m["lua"] else "")
        source = m["script"]
        where = display_path(Path(source)) if core and source.startswith("/") else ""
        out.append(
            Binding(
                NAME,
                where or action,
                raw=lhs,
                description=action,
                context=MODE_NAMES.get(m["mode"], m["mode"]),
                core=core,
            )
        )
    out.sort(key=lambda b: (not b.core, b.context, b.raw.lower()))
    return out
