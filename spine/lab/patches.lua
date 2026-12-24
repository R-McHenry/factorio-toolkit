-- fk game --file lab/patches.lua [SURFACE]: every charted patch: what, where, how much is left, how many drills or pumps stand (or wait as ghosts) on it.
local s = game.surfaces[ARGS.words[1] or "nauvis"]
local cell, groups = {}, {}
for _, e in pairs(s.find_entities_filtered{type = "resource"}) do
  local k = e.name .. ":" .. math.floor(e.position.x / 16) .. ":" .. math.floor(e.position.y / 16)
  local c = cell[k] or {name = e.name, x = math.floor(e.position.x / 16), y = math.floor(e.position.y / 16), n = 0, a = 0} cell[k] = c
  c.n, c.a = c.n + 1, c.a + e.amount
end
for k, c in pairs(cell) do if not c.seen then
  local g = {name = c.name, n = 0, a = 0, x0 = c.x, x1 = c.x, y0 = c.y, y1 = c.y} groups[#groups + 1] = g
  local todo = {c} c.seen = true
  while #todo > 0 do
    local q = table.remove(todo) g.n, g.a = g.n + q.n, g.a + q.a
    g.x0, g.x1, g.y0, g.y1 = math.min(g.x0, q.x), math.max(g.x1, q.x), math.min(g.y0, q.y), math.max(g.y1, q.y)
    for dx = -1, 1 do for dy = -1, 1 do local o = cell[c.name .. ":" .. q.x + dx .. ":" .. q.y + dy] if o and not o.seen then o.seen = true todo[#todo + 1] = o end end end
  end
end end
table.sort(groups, function(a, b) return a.name < b.name or a.name == b.name and a.a > b.a end)
for _, g in pairs(groups) do
  local area = {{g.x0 * 16, g.y0 * 16}, {g.x1 * 16 + 16, g.y1 * 16 + 16}}
  local drills = 0
  for _, d in pairs(s.find_entities_filtered{area = area, type = "mining-drill"}) do if d.mining_target and d.mining_target.name == g.name then drills = drills + 1 end end
  local wait = #s.find_entities_filtered{area = area, ghost_type = "mining-drill"}
  rcon.print(("%s x %d..%d y %d..%d: %d cells, %s, drills %d, ghosts %d"):format(g.name, area[1][1], area[2][1], area[1][2], area[2][2], g.n,
    g.name == "crude-oil" and math.floor(g.a / 3000) .. "%" or ("%.2fM"):format(g.a / 1e6), drills, wait))
end
