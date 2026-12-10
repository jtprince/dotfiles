---
tags: [ macos, power ]
---

# Flags (combine freely; runs until Ctrl-C unless -t or a command is given)
-d    keep display awake
-i    keep system awake when idle (default if no flags)
-s    keep system awake, AC power only
-t N  stop after N seconds
-w P  stop when pid P exits

# Keep awake (display may sleep) until Ctrl-C
caffeinate -i

# Keep awake while a command runs
caffeinate -i make

# Keep display and system awake for 1 hour
caffeinate -di -t 3600

# LID CLOSED: caffeinate cannot stop lid-close sleep (unless external display).
# Use pmset instead; display still turns off. Remember to undo it.
sudo pmset -a disablesleep 1
sudo pmset -a disablesleep 0   # restore normal sleep
pmset -g | grep SleepDisabled  # check current state

# ~/bin/nosleep wraps the above, no sudo (after one-time `nosleep --setup`)
nosleep            # awake, lid closed OK, until Ctrl-C; then restores
nosleep make -j8   # awake while the command runs; then restores

# Keepresso (menu bar app) does the pmset toggle for you
Keep awake with lid closed  closed-display mode (pmset disablesleep 1)
Only while brewing          mode is on only during a keep-awake session
Pause on low battery        below N%, pauses session and lets lid sleep again
