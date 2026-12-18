-- Foundation under a paste on a space platform (X10, Z7): every cell the layout occupies that is
-- empty space gets foundation before the paste is built, as a tile ghost the platform's hub
-- builds from what it holds, or pasted at once where things are free (the planner, K13). A
-- platform pastes foundation only where it touches foundation already pasted, so a cell joined to
-- standing foundation by no chain of cells (sides, not corners) is an island: it gets nothing and
-- is reported. On a surface that is no platform nothing happens. Replies JSON {platform, had,
-- pasted, ghosts, island = [[x, y], ...]}. The cell list may stand in storage for the length of
-- this one command and is cleared before it ends (X15).
local s, f = game.get_surface(@SURFACE@), game.forces[@FORCE@]
local FREE = @FREE@
local TILE = 'space-platform-foundation'
local res = {platform = false, had = 0, pasted = 0, ghosts = 0, island = {}}
local runs = helpers.json_to_table(@RUNS@)
storage.fk_bp = nil
if not s or not f or not s.platform then rcon.print(helpers.table_to_json(res)) return end
res.platform = true
local function key(x, y) return x .. ',' .. y end
local new, order = {}, {}
for _, r in ipairs(runs) do
  local y = r[1]
  for x = r[2], r[3] do
    if s.get_tile(x, y).name == TILE then
      res.had = res.had + 1
    elseif not new[key(x, y)] then
      new[key(x, y)] = {x, y}
      order[#order + 1] = {x, y}
    end
  end
end
local SIDES = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}
local reached, queue = {}, {}
for _, c in ipairs(order) do
  for _, d in ipairs(SIDES) do
    if s.get_tile(c[1] + d[1], c[2] + d[2]).name == TILE then
      reached[key(c[1], c[2])] = true
      queue[#queue + 1] = c
      break
    end
  end
end
local i = 1
while i <= #queue do
  local c = queue[i]
  i = i + 1
  for _, d in ipairs(SIDES) do
    local k = key(c[1] + d[1], c[2] + d[2])
    if new[k] and not reached[k] then
      reached[k] = true
      queue[#queue + 1] = new[k]
    end
  end
end
local tiles = {}
for _, c in ipairs(order) do
  if reached[key(c[1], c[2])] then
    if FREE then
      tiles[#tiles + 1] = {name = TILE, position = c}
    elseif s.create_entity{name = 'tile-ghost', inner_name = TILE, position = c, force = f} then
      res.ghosts = res.ghosts + 1
    end
  else
    res.island[#res.island + 1] = c
  end
end
if #tiles > 0 then
  s.set_tiles(tiles, true, false)
  res.pasted = #tiles
end
rcon.print(helpers.table_to_json(res))
