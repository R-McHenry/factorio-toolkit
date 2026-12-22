-- game --file lab/onbelt.lua SURFACE X0,Y0,X1,Y1: what lies on each belt of a box, a letter an item (small: under four)
local a, b, c, d = ARGS.words[2]:match("^(-?%d+),(-?%d+),(-?%d+),(-?%d+)$")
a, b, c, d = tonumber(a), tonumber(b), tonumber(c), tonumber(d)
local key, n, at = {}, 0, {}
for _, e in pairs(game.surfaces[ARGS.words[1]].find_entities_filtered{type = {"transport-belt", "underground-belt", "splitter"}, area = {{a, b}, {c + 1, d + 1}}}) do
  local top, m, all = nil, 0, 0
  for i = 1, e.get_max_transport_line_index() do for _, k in pairs(e.get_transport_line(i).get_contents()) do all = all + k.count if k.count > m then top, m = k.name, k.count end end end
  local ch = "." if top then if not key[top] then n = n + 1 key[top] = string.char(64 + n) end ch = key[top] if all < 4 then ch = ch:lower() end end
  at[math.floor(e.position.x) .. "," .. math.floor(e.position.y)] = ch
end
for y = b, d do local r = {} for x = a, c do r[#r + 1] = at[x .. "," .. y] or " " end rcon.print(string.format("%5d ", y) .. table.concat(r)) end
local o = {} for k, v in pairs(key) do o[#o + 1] = v .. "=" .. k end rcon.print(table.concat(o, " "))
