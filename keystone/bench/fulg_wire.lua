-- the bench only (and the one line a segment's plan needs). ARGS: X,Y X2,Y2 : join the copper of the pole nearest each.
local s = game.planets.fulgora.surface
local function near(a)
  local x, y = a:match("(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  local best, bd
  for _, p in pairs(s.find_entities_filtered{type = "electric-pole", area = {{x - 12, y - 14}, {x + 12, y + 14}}}) do
    local d = (p.position.x - x) ^ 2 + (p.position.y - y) ^ 2
    if not bd or d < bd then best, bd = p, d end end
  return best
end
local a, b = near(ARGS.words[1]), ARGS.words[2] and near(ARGS.words[2])
if not b then rcon.print("one pole: " .. tostring(a and a.name)) return end
local ok = a.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(b.get_wire_connector(defines.wire_connector_id.pole_copper, true))
rcon.print("wired " .. tostring(ok) .. " " .. a.position.x .. "," .. a.position.y .. " - " .. b.position.x .. "," .. b.position.y)
