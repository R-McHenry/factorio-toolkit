-- the bench only; everything here is given free. (X,Y is the port cell on a block's west edge: the thing stands west of it.)
-- ARGS: any of  belt:ITEM@X,Y (a full belt)  out:-@X,Y (a belt emptied)  pipe:FLUID@X,Y  drain:FLUID@X,Y
--   lane:A+B@X,Y (two items a lane, by hands, 2 a second a lane)  side:A+B@X,Y (two items a lane, full, by side loading)
--   power:X,Y (an endless source at X,Y wired to every pole in  X..X+120, Y..Y+16)
local s, F = game.planets.vulcanus.surface, game.forces.player
local function ent(t) t.force = F local e = s.create_entity(t) assert(e, t.name .. " " .. t.position[1] .. "," .. t.position[2]) return e end
local function chest(x, y, item)
  local c = ent{name = "infinity-chest", position = {x + 0.5, y + 0.5}}
  if item then c.set_infinity_container_filter(1, {name = item, count = 100, mode = "at-least"}) else c.remove_unfiltered_items = true end
  return c end
local function belt(x, y, d) ent{name = "fast-transport-belt", position = {x + 0.5, y + 0.5}, direction = d} end
for _, word in ipairs(ARGS.words) do
  local kind, rest = word:match("^(%a+):(.+)$")
  local item, at = rest:match("^([^@]*)@(.*)$")
  if not item then item, at = nil, rest end
  local x, y = at:match("^(-?%d+),(-?%d+)") x, y = tonumber(x), tonumber(y)
  if kind == "power" then
    local e = ent{name = "electric-energy-interface", position = {x, y}}
    local p = ent{name = "medium-electric-pole", position = {x + 2.5, y + 0.5}}
    local seen = {}
    for _, q in pairs(s.find_entities_filtered{area = {{x, y - 2}, {x + 100, y + 24}}, name = "medium-electric-pole"}) do
      if q ~= p and not seen[q.electric_network_id or 0] then seen[q.electric_network_id or 0] = true
        p.get_wire_connector(defines.wire_connector_id.pole_copper, true).connect_to(q.get_wire_connector(defines.wire_connector_id.pole_copper, true), false, defines.wire_origin.script) end
    end
  elseif kind == "pipe" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 1, mode = "at-least"}
  elseif kind == "drain" then
    ent{name = "infinity-pipe", position = {x - 0.5, y + 0.5}}.set_infinity_pipe_filter{name = item, percentage = 0, mode = "at-most"}
  elseif kind == "belt" or kind == "out" then
    local input = kind == "belt"
    local d = input and 4 or 12
    for k = 1, 2 do belt(x - k, y, d) end
    ent{name = "fast-loader", position = {x - 3, y + 0.5}, direction = d, type = input and "output" or "input"}
    chest(x - 5, y, input and item or nil)
  elseif kind == "ebelt" then
    -- the same from the east: the port cell is on a block's east edge
    for k = 1, 2 do belt(x + k, y, 12) end
    ent{name = "fast-loader", position = {x + 4, y + 0.5}, direction = 12, type = "output"}
    chest(x + 5, y, item)
  elseif kind == "side" then
    local a, b = item:match("^([^+]*)+(.*)$")
    for k = 1, 3 do belt(x - k, y, 4) end
    for _, side in ipairs{{a, -1, 8}, {b, 1, 0}} do
      local it, dy, d = side[1], side[2], side[3]
      belt(x - 3, y + dy, d)
      ent{name = "fast-loader", position = {x - 3 + 0.5, y + (dy < 0 and -2 or 3)}, direction = d, type = "output"}
      chest(x - 3, y + 4 * dy, it)
    end
  elseif kind == "lane" then
    local a, b = item:match("^([^+]*)+(.*)$")
    -- row 0 of a pair of rows stands at y even to the caller: the two hands of one port are told apart by 'top'
    local top = word:match("#top$") ~= nil
    local col = top and {x - 2, x - 4} or {x - 6, x - 8}
    for k = 1, 9 do if not (s.find_entities_filtered{position = {x - k + 0.5, y + 0.5}, type = "transport-belt"}[1]) then belt(x - k, y, 4) end end
    local function hand(hx, hy, name, d, cy, it) chest(hx, cy, it) ent{name = name, position = {hx + 0.5, hy + 0.5}, direction = d} end
    if top then
      ent{name = "medium-electric-pole", position = {x - 2.5, y - 2.5}} ent{name = "medium-electric-pole", position = {x - 6.5, y + 3.5}}
      -- lane B (right, south): from the north; lane A (left): long hand from two rows south
      hand(col[1], y - 1, "fast-inserter", 0, y - 2, b)
      hand(col[2], y + 2, "long-handed-inserter", 8, y + 4, a)
    else
      hand(col[1], y - 2, "long-handed-inserter", 0, y - 4, b)
      hand(col[2], y + 1, "fast-inserter", 8, y + 2, a)
    end
  end
end
rcon.print("fed " .. #ARGS.words)
