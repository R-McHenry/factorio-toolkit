-- the hands of a box: where, state, what they hold: ARGS surface x0 y0 x1 y1
local w = ARGS.words
local st = {} for k, v in pairs(defines.entity_status) do st[v] = k end
for _, e in pairs(game.surfaces[w[1]].find_entities_filtered{type = "inserter", area = {{tonumber(w[2]), tonumber(w[3])}, {tonumber(w[4]) + 1, tonumber(w[5]) + 1}}}) do
  local p, d, h = e.pickup_target, e.drop_target, e.held_stack
  rcon.print(string.format("%d,%d %s %s -> %s %s", math.floor(e.position.x), math.floor(e.position.y), st[e.status], p and p.name or "-", d and d.name or "-", h.valid_for_read and h.name .. " " .. h.count or ""))
end
