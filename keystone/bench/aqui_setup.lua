-- the bench only, on Aquilo. ARGS: flat X0 Y0 X1 Y1 | feed X Y DIR ITEM N | pipe X Y FLUID | drain X Y DIR | chest X Y ITEM N
local s = game.planets.aquilo.surface or game.planets.aquilo.create_surface()
local F, w = game.forces.player, ARGS.words
local D = {N = 0, E = 4, S = 8, W = 12}
local VEC = {N = {0, -1}, E = {1, 0}, S = {0, 1}, W = {-1, 0}}
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
if w[1] == "flat" then
  local a = {tonumber(w[2]), tonumber(w[3]), tonumber(w[4]), tonumber(w[5])}
  s.request_to_generate_chunks({(a[1] + a[3]) / 2, (a[2] + a[4]) / 2}, math.ceil(math.max(a[3] - a[1], a[4] - a[2]) / 64) + 1) s.force_generate_chunk_requests()
  for _, e in pairs(s.find_entities_filtered{area = {{a[1], a[2]}, {a[3] + 1, a[4] + 1}}}) do e.destroy() end
  s.destroy_decoratives{area = {{a[1], a[2]}, {a[3] + 1, a[4] + 1}}}
  local t = {} for x = a[1], a[3] do for y = a[2], a[4] do t[#t + 1] = {name = "snow-flat", position = {x, y}} end end
  s.set_tiles(t, true, false)
  F.enable_all_recipes()
elseif w[1] == "feed" or w[1] == "drain" then
  -- X Y is the port's cell; DIR the way the belt runs there. The chest stands three cells up (feed) or down (drain) the belt.
  local x, y, d = tonumber(w[2]), tonumber(w[3]), w[4]
  local v, sign = VEC[d], w[1] == "feed" and -1 or 1
  local function at(k) return {x + v[1] * k * sign + 0.5, y + v[2] * k * sign + 0.5} end
  -- the loader stands against the port's belt: the bench lays no belt of its own, which would freeze
  if w[1] == "feed" then
    ent{name = "loader", position = {x - v[1] * 1.5 + 0.5, y - v[2] * 1.5 + 0.5}, direction = D[d], type = "output"}
    local c = ent{name = "steel-chest", position = {x - v[1] * 3 + 0.5, y - v[2] * 3 + 0.5}}
    if w[6] == "inf" then c.destroy() c = ent{name = "infinity-chest", position = {x - v[1] * 3 + 0.5, y - v[2] * 3 + 0.5}} c.set_infinity_container_filter(1, {name = w[5], count = 100, mode = "exactly"})
    else c.insert{name = w[5], count = tonumber(w[6])} end
  else
    ent{name = "loader", position = {x + v[1] * 1.5 + 0.5, y + v[2] * 1.5 + 0.5}, direction = D[d], type = "input"}
    local c = ent{name = "infinity-chest", position = {x + v[1] * 3 + 0.5, y + v[2] * 3 + 0.5}} c.remove_unfiltered_items = true
  end
elseif w[1] == "water" then
  local t = {} for x = tonumber(w[2]), tonumber(w[4]) do for y = tonumber(w[3]), tonumber(w[5]) do t[#t + 1] = {name = "ammoniacal-ocean", position = {x, y}} end end
  s.set_tiles(t, true, false)
elseif w[1] == "tower" then
  -- the bench's own heat: a heat interface held at 200 degrees or over, on the cell beside the block's root pipe
  local h = ent{name = "heat-interface", position = {tonumber(w[2]) + 0.5, tonumber(w[3]) + 0.5}}
  h.set_heat_setting{temperature = 200, mode = "at-least"}
elseif w[1] == "power" then
  -- free power, on the block's poles: beside the first pole with room
  local done
  for _, p in pairs(s.find_entities_filtered{area = {{tonumber(w[2]), tonumber(w[3])}, {tonumber(w[4]), tonumber(w[5])}}, name = "medium-electric-pole"}) do
    for _, d in pairs({{2, 0}, {0, 2}, {-2, 0}, {0, -2}, {3, 0}, {0, 3}}) do
      local at = {p.position.x + d[1], p.position.y + d[2]}
      if not done and s.can_place_entity{name = "electric-energy-interface", position = at, force = F} then done = ent{name = "electric-energy-interface", position = at} end
    end
  end
  assert(done and done.is_connected_to_electric_network())
elseif w[1] == "pipe" then
  local e = ent{name = "infinity-pipe", position = {tonumber(w[2]) + 0.5, tonumber(w[3]) + 0.5}}
  e.set_infinity_pipe_filter{name = w[4], percentage = w[5] == "at-most" and 0 or 1, mode = w[5] or "at-least"}
end
rcon.print(table.concat(w, " ") .. " ok")
