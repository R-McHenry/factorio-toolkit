-- The hub's wire to the pole beside it, which tells a ship's hands what its hold has: ARGS surface=platform-N [x=-2 y=-5]. Drawn to the ghost as well: until it is there
-- the hands read nothing, take that for a hold without ore, and fill it, and a full hold takes no more parts of the ship.
local s = game.surfaces[ARGS.kv.surface]
local at = {(tonumber(ARGS.kv.x) or -2) + 0.5, (tonumber(ARGS.kv.y) or -5) + 0.5}
local pole = s.find_entity("medium-electric-pole", at) or s.find_entities_filtered{ghost_name = "medium-electric-pole", position = at}[1]
if not pole then rcon.print("no pole beside the hub of " .. s.name) return end
local id = defines.wire_connector_id.circuit_red
s.platform.hub.get_wire_connector(id, true).connect_to(pole.get_wire_connector(id, true), false)
rcon.print(s.platform.name .. ": the hold is read, by a " .. pole.name)
