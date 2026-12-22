-- game --file lab/ores.lua [SURFACE]: every patch of ground ore charted, its box and what is left in it
local s = game.surfaces[ARGS and ARGS.words[1] or "nauvis"]
local cells, out = {}, {}
for _, e in pairs(s.find_entities_filtered{type = "resource"}) do
  local k = e.name .. ":" .. math.floor(e.position.x / 8) .. ":" .. math.floor(e.position.y / 8)
  local c = cells[k] or {n = e.name, x = math.floor(e.position.x / 8), y = math.floor(e.position.y / 8), a = 0}
  c.a = c.a + e.amount cells[k] = c
end
for k, c in pairs(cells) do if not c.seen then
  local todo, b = {c}, {c.x, c.y, c.x, c.y, 0} c.seen = true
  while #todo > 0 do
    local d = table.remove(todo)
    b = {math.min(b[1], d.x), math.min(b[2], d.y), math.max(b[3], d.x), math.max(b[4], d.y), b[5] + d.a}
    for i = -1, 1 do for j = -1, 1 do local e = cells[d.n .. ":" .. d.x + i .. ":" .. d.y + j] if e and not e.seen then e.seen = true todo[#todo + 1] = e end end end
  end
  out[#out + 1] = string.format("%s %d,%d..%d,%d %dk", c.n, b[1] * 8, b[2] * 8, b[3] * 8 + 7, b[4] * 8 + 7, b[5] / 1000)
end end
table.sort(out) rcon.print(table.concat(out, "\n"))
