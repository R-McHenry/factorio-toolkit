-- The landing pad's own switch "trash unrequested": what it no longer asks for goes to its trash slots, and the robots carry it to the storage chests. ARGS X,Y on=SURFACE [off=yes].
local x, y = ARGS.words[1]:gsub('"', ""):match("^(-?%d+),(-?%d+)$")
local pad = game.surfaces[ARGS.kv.on or "nauvis"].find_entities_filtered{name = "cargo-landing-pad", position = {tonumber(x), tonumber(y)}, radius = 5}[1]
if not pad then rcon.print("no pad at " .. x .. "," .. y) return end
local n = 0
for _, p in pairs(pad.get_logistic_point()) do if p.mode == defines.logistic_mode.requester or p.mode == defines.logistic_mode.buffer then p.trash_not_requested = ARGS.kv.off == nil; n = n + 1 end end
rcon.print("pad " .. x .. "," .. y .. ": trash unrequested on " .. n .. " points, " .. pad.get_inventory(1).count_empty_stacks() .. " slots free")
