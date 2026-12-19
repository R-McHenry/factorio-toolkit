-- A probe (K34): what a plan's conditions ask of single places, in one call. For each cell of
-- ASK.cells, the crafts finished by the crafting machine standing on it (a cell is the game's
-- tile of the same numbers, G7); for each name of ASK.spiders, whether the force's spidertron
-- of that name, on any surface, stands with no destination left. Replies JSON
-- {tick, finished = {"X,Y" = N}, arrived = {NAME = bool}}. Reads only; registers nothing; keeps
-- nothing in storage (X15).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
if not s or not f then rcon.print('no surface or force') return end
local ask = helpers.json_to_table(@ASK@)
local out = {tick = game.tick, finished = {}, arrived = {}}
for _, c in pairs(ask.cells or {}) do
  local e = s.find_entities_filtered{position = {c[1] + 0.5, c[2] + 0.5}, force = f,
    type = {'assembling-machine', 'furnace', 'rocket-silo'}, limit = 1}[1]
  if e then out.finished[c[1] .. ',' .. c[2]] = e.products_finished end
end
local want, any = {}, false
for _, n in pairs(ask.spiders or {}) do want[n] = true any = true end
if any then
  for _, sf in pairs(game.surfaces) do
    for _, e in pairs(sf.find_entities_filtered{type = 'spider-vehicle', force = f}) do
      local n = e.entity_label
      if not n or n == '' then n = 'spider-' .. e.unit_number end
      if want[n] then out.arrived[n] = #(e.autopilot_destinations or {}) == 0 end
    end
  end
end
rcon.print(helpers.table_to_json(out))
