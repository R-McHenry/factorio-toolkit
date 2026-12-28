-- the bench only. ARGS: X0 Y0 X1 Y1 shut|open WHAT [X Y]: the drain at port cell X Y stops taking (its loader is switched off) or
-- takes again; without a cell WHAT is a fluid and its infinity pipe stops or starts taking.
local s, w = game.planets.aquilo.surface, ARGS.words
local area = {{tonumber(w[1]), tonumber(w[2])}, {tonumber(w[3]), tonumber(w[4])}}
storage.gate = storage.gate or {}
local what, n = w[6], 0
if w[5] == "full" or w[5] == "empty" then      -- the drain's chest becomes a steel chest of one slot, filled: and back
  local x, y = tonumber(w[7]), tonumber(w[8])
  for _, c in pairs(s.find_entities_filtered{area = {{x - 5, y - 5}, {x + 6, y + 6}}, name = w[5] == "full" and "infinity-chest" or "steel-chest"}) do
    local pos = c.position c.destroy()
    local d = s.create_entity{name = w[5] == "full" and "steel-chest" or "infinity-chest", position = pos, force = game.forces.player}
    if w[5] == "full" then d.get_inventory(defines.inventory.chest).set_bar(2) d.insert{name = what, count = 1000} else d.remove_unfiltered_items = true end
    n = n + 1
  end
elseif w[7] then
  local x, y = tonumber(w[7]), tonumber(w[8])
  for _, l in pairs(s.find_entities_filtered{area = {{x - 3, y - 3}, {x + 4, y + 4}}, name = "loader"}) do
    if l.loader_type == "input" then l.disabled_by_script = w[5] == "shut" n = n + 1 end
  end
else
  if w[5] == "shut" then          -- a sink with its filter cleared still swallows: it has to go
    for _, p in pairs(s.find_entities_filtered{area = area, name = "infinity-pipe"}) do
      local f = p.get_infinity_pipe_filter()
      if f and f.name == what then storage.gate[what] = {f = f, pos = p.position} p.destroy() n = n + 1 end
    end
  elseif storage.gate[what] then
    local g = storage.gate[what] local p = s.create_entity{name = "infinity-pipe", position = g.pos, force = game.forces.player} p.set_infinity_pipe_filter(g.f) n = n + 1
  end
end
assert(n == 1, "gate " .. what .. " found " .. n .. " " .. w[5])
rcon.print(w[5] .. " " .. what)
