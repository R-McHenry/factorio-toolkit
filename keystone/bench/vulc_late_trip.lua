-- the bench: the ship leaves with what it has (the hub emptied of the two goods, counted). ARGS "full": only when both
-- loads are complete (a ship that waits for them)
local mode = ARGS and ARGS.words and ARGS.words[1] or "clock"
local hub for _, q in pairs(game.forces.player.platforms) do hub = q.hub end
local inv = hub.get_inventory(defines.inventory.hub_main)
local c, k = inv.get_item_count("calcite"), inv.get_item_count("metallurgic-science-pack")
if mode == "full" and (c < 4500 or k < 1000) then return end
if c > 0 then inv.remove{name = "calcite", count = c} end
if k > 0 then inv.remove{name = "metallurgic-science-pack", count = k} end
rcon.print(string.format("trip t=%.1f mode %s calcite %d packs %d", game.tick / 3600, mode, c, k))
