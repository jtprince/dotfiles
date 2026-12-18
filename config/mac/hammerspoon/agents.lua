-- Agent attention hub: menu bar count, notifications and a switcher for the
-- coding agents running in kitty windows across Spaces.
--
-- Source of truth: ~/.cache/agent-state/<session>.json, written by
-- bin/agent-state-hook (Claude Code hooks) and bin/kitty-agent-attention
-- (Codex). States: input (waiting for the user), failed, done (turn
-- finished), working.
--
--   alt+A        choose an agent (waiting ones first) and jump to it
--   alt+shift+A  jump to the agent that has waited longest
--
-- Jumping switches to the agent's Space, raises its kitty OS window and
-- focuses the split it runs in.

local M = {}

local home = os.getenv("HOME")
local stateDir = home .. "/.cache/agent-state"
local kitty = "/Applications/kitty.app/Contents/MacOS/kitty"
local alertSound = "Glass"
local staleWithoutPid = 24 * 3600

local rank = { input = 1, failed = 2, done = 3, working = 4 }
local icon = { input = "●", failed = "✖", done = "◦", working = "…" }
local label = { input = "needs input", failed = "failed", done = "done", working = "working" }

M.agents = {}
local lastState = {}
local loaded = false

local function shq(s)
	return "'" .. tostring(s):gsub("'", "'\\''") .. "'"
end

local function age(since)
	local s = os.time() - (since or os.time())
	if s < 60 then
		return s .. "s"
	elseif s < 3600 then
		return math.floor(s / 60) .. "m"
	end
	return math.floor(s / 3600) .. "h"
end

local function name(a)
	if a.title and a.title ~= "" then
		return a.project .. " — " .. a.title
	end
	return a.project or a.id
end

local function readAgents()
	local out = {}
	local ok, iter, dirObj = pcall(hs.fs.dir, stateDir)
	if not ok or not iter then
		return out
	end
	for file in iter, dirObj do
		local id = file:match("^(.+)%.json$")
		if id then
			local f = io.open(stateDir .. "/" .. file, "r")
			if f then
				local ok2, rec = pcall(hs.json.decode, f:read("a"))
				f:close()
				if ok2 and type(rec) == "table" and rank[rec.state] then
					rec.id = id
					rec.path = stateDir .. "/" .. file
					out[id] = rec
				end
			end
		end
	end
	return out
end

local function sorted()
	local list = {}
	for _, a in pairs(M.agents) do
		table.insert(list, a)
	end
	table.sort(list, function(x, y)
		if rank[x.state] ~= rank[y.state] then
			return rank[x.state] < rank[y.state]
		end
		return (x.since or 0) < (y.since or 0)
	end)
	return list
end

----------------------------------------------------------------------
-- Jumping to an agent
----------------------------------------------------------------------

local function kittyRemote(a, args)
	if not a.kitty_listen_on or a.kitty_listen_on == "" then
		return nil, false
	end
	local out, ok = hs.execute(kitty .. " @ --to " .. shq(a.kitty_listen_on) .. " " .. args)
	return out, ok
end

function M.jump(a)
	if not a then
		return
	end
	if not a.kitty_window_id or a.kitty_window_id == "" then
		hs.alert.show(name(a) .. ": not in a kitty window (try `claude agents`)")
		return
	end
	local out, ok = kittyRemote(a, "ls --match id:" .. a.kitty_window_id)
	local osWins = ok and out and hs.json.decode(out)
	if not osWins or not osWins[1] then
		hs.alert.show(name(a) .. ": kitty window is gone")
		os.remove(a.path)
		return
	end
	local platformId = osWins[1].platform_window_id
	local delay = 0
	if platformId then
		local spaces = hs.spaces.windowSpaces(platformId)
		local target = spaces and spaces[1]
		if target then
			local visible = false
			for _, s in pairs(hs.spaces.activeSpaces()) do
				if s == target then
					visible = true
				end
			end
			if not visible then
				hs.spaces.gotoSpace(target)
				delay = 0.4
			end
		end
	end
	hs.timer.doAfter(delay, function()
		local win = platformId and hs.window.get(platformId)
		if win then
			win:focus()
		end
		kittyRemote(a, "focus-window --match id:" .. a.kitty_window_id)
	end)
end

function M.jumpOldestWaiting()
	local first = sorted()[1]
	if first and (first.state == "input" or first.state == "failed") then
		M.jump(first)
	else
		hs.alert.show("No agent is waiting for input")
	end
end

----------------------------------------------------------------------
-- Menu bar and notifications
----------------------------------------------------------------------

M.menubar = hs.menubar.new()

local function updateMenubar()
	local counts = { input = 0, failed = 0, done = 0, working = 0 }
	local total = 0
	for _, a in pairs(M.agents) do
		counts[a.state] = counts[a.state] + 1
		total = total + 1
	end
	if total == 0 then
		M.menubar:setTitle("")
		M.menubar:removeFromMenuBar()
		return
	end
	M.menubar:returnToMenuBar()
	local waiting = counts.input + counts.failed
	local title = hs.styledtext.new("")
	if waiting > 0 then
		title = title .. hs.styledtext.new("●" .. waiting, { color = { red = 1, green = 0.25, blue = 0.25 } })
	end
	if counts.done > 0 then
		title = title .. hs.styledtext.new((waiting > 0 and " " or "") .. "◦" .. counts.done)
	end
	if waiting == 0 and counts.done == 0 then
		title = hs.styledtext.new("…" .. counts.working)
	end
	M.menubar:setTitle(title)
end

M.menubar:setMenu(function()
	local items = {}
	for _, a in ipairs(sorted()) do
		local text = string.format("%s %s  (%s, %s)", icon[a.state], name(a), label[a.state], age(a.since))
		table.insert(items, {
			title = text,
			fn = function()
				M.jump(a)
			end,
		})
	end
	return items
end)

local function notify(a)
	local title = (a.state == "failed" and "Agent failed: " or "Agent needs input: ") .. name(a)
	hs.notify
		.new(function()
			M.jump(M.agents[a.id] or a)
		end, {
			title = title,
			informativeText = a.message or "",
			soundName = alertSound,
			withdrawAfter = 0,
		})
		:send()
end

function M.refresh()
	M.agents = readAgents()
	for id, a in pairs(M.agents) do
		local entered = a.state ~= lastState[id]
		if loaded and entered and (a.state == "input" or a.state == "failed") then
			notify(a)
		end
		lastState[id] = a.state
	end
	for id in pairs(lastState) do
		if not M.agents[id] then
			lastState[id] = nil
		end
	end
	loaded = true
	updateMenubar()
end

-- Remove state files whose agent process is gone (killed without SessionEnd).
function M.prune()
	M.refresh()
	if next(M.agents) == nil then
		return
	end
	-- List every PID once: `ps -p a,b` prints nothing at all if any one PID
	-- is invalid, which would make every agent look dead.
	local out = hs.execute("/bin/ps -A -o pid=")
	if not out or out == "" then
		return
	end
	local alive = {}
	for pid in out:gmatch("%d+") do
		alive[pid] = true
	end
	local removed = false
	for _, a in pairs(M.agents) do
		local dead
		local socket = (a.kitty_listen_on or ""):match("^unix:(/.+)$")
		if a.pid then
			dead = not alive[tostring(math.floor(a.pid))]
		elseif socket and not hs.fs.attributes(socket) then
			dead = true -- its kitty process has exited
		else
			dead = os.time() - (a.updated or 0) > staleWithoutPid
		end
		if dead then
			os.remove(a.path)
			removed = true
		end
	end
	if removed then
		M.refresh()
	end
end

----------------------------------------------------------------------
-- Chooser and hotkeys
----------------------------------------------------------------------

M.chooser = hs.chooser.new(function(choice)
	if choice then
		M.jump(M.agents[choice.id])
	end
end)
M.chooser:placeholderText("Jump to agent…")

function M.showChooser()
	local choices = {}
	for _, a in ipairs(sorted()) do
		local sub = label[a.state] .. " · " .. age(a.since)
		if a.message and a.message ~= "" then
			sub = sub .. " · " .. a.message
		end
		table.insert(choices, { text = icon[a.state] .. " " .. name(a), subText = sub, id = a.id })
	end
	if #choices == 0 then
		hs.alert.show("No agents running")
		return
	end
	M.chooser:choices(choices)
	M.chooser:show()
end

hs.hotkey.bind({ "alt" }, "A", M.showChooser)
hs.hotkey.bind({ "alt", "shift" }, "A", M.jumpOldestWaiting)

----------------------------------------------------------------------
-- Watchers
----------------------------------------------------------------------

hs.fs.mkdir(home .. "/.cache")
hs.fs.mkdir(stateDir)

local pending = nil
M.watcher = hs.pathwatcher
	.new(stateDir, function()
		if pending then
			pending:stop()
		end
		pending = hs.timer.doAfter(0.2, M.refresh)
	end)
	:start()

M.pruneTimer = hs.timer.doEvery(60, M.prune)

M.refresh()
M.prune()

return M
