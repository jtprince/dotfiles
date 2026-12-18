"""Kitty watcher: persistent per-window attention highlight for AI agents.

Set:   `agent-state-hook` (bin/, Claude Code hooks) and `kitty-agent-attention`
       (bin/, Codex) set the `agent_attention` user var to `input` (the agent
       is waiting for an answer: red) or `done` (turn finished: amber). The
       legacy value `1` is treated as `input`.
Clear: focusing the window (on_focus_change unsets the var), typing a new
       command into it (on_cmd_startstop unsets the var), the hook unsetting
       it when the agent resumes work, or manually via `kitty-agent-clear`.

on_set_user_var is the single place that paints/restores the background, so
every clear path goes through one code path. It also self-clears immediately
if the window is already focused at the moment the alert is requested —
on_focus_change only fires on a focus *transition*, so a window that was
already focused when the agent finished would otherwise never get an edge to
clear on.

The background colour only tells you about windows you are not looking at.
The full state (including "still waiting" after you glanced at the window)
lives in ~/.cache/agent-state/ and is shown by the Hammerspoon agent switcher.

NORMAL_BG/NORMAL_FG mirror kitty.common.conf's `background`/`foreground` —
keep them in sync if the theme changes.
"""

from typing import Any

VAR = "agent_attention"
STATE_BG = {"input": "#5a0000", "1": "#5a0000", "done": "#3a2a00"}
NORMAL_BG = "#000000"
NORMAL_FG = "#dddddd"


def _clear(boss: Any, window: Any) -> None:
    boss.call_remote_control(window, ("set-user-vars", f"--match=id:{window.id}", VAR))


def on_set_user_var(boss: Any, window: Any, data: dict) -> None:
    bg = STATE_BG.get(window.user_vars.get(VAR, ""))
    if bg and window.is_focused:
        _clear(boss, window)
        return
    colors = (
        [f"background={bg}"]
        if bg
        else [f"background={NORMAL_BG}", f"foreground={NORMAL_FG}"]
    )
    boss.call_remote_control(window, ("set-colors", f"--match=id:{window.id}", *colors))


def on_focus_change(boss: Any, window: Any, data: dict) -> None:
    if data.get("focused") and window.user_vars.get(VAR):
        _clear(boss, window)


def on_cmd_startstop(boss: Any, window: Any, data: dict) -> None:
    if data.get("is_start") and window.user_vars.get(VAR):
        _clear(boss, window)
