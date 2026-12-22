-- does a spider's way cross water? ARGS X,Y X,Y ... on Nauvis (or surface=S): the first and last wet tile of each stretch, and how wide the water is there; and enemy bases within 60 of the last point
local s = game.surfaces[ARGS.kv.surface or "nauvis"]
local p = {} for _, w in ipairs(ARGS.words) do local x, y = w:match("^(-?%d+),(-?%d+)$") p[#p + 1] = {tonumber(x), tonumber(y)} end
for i = 1, #p - 1 do
  local a, b = p[i], p[i + 1]
  local n = math.ceil(math.max(math.abs(b[1] - a[1]), math.abs(b[2] - a[2])))
  s.request_to_generate_chunks(a, 3) s.request_to_generate_chunks(b, 3) s.force_generate_chunk_requests()
  local wet, runs = nil, {}
  for k = 0, n do
    local x, y = a[1] + (b[1] - a[1]) * k / n, a[2] + (b[2] - a[2]) * k / n
    local t = s.get_tile(x, y)
    local w = not t.valid or t.name:find("water") or t.name:find("lava")
    if w and not wet then wet = k elseif not w and wet then runs[#runs + 1] = string.format("%d,%d %d wide", a[1] + (b[1] - a[1]) * wet / n, a[2] + (b[2] - a[2]) * wet / n, k - wet) wet = nil end
  end
  rcon.print(string.format("%d,%d -> %d,%d: ", a[1], a[2], b[1], b[2]) .. (#runs > 0 and table.concat(runs, "; ") or "dry"))
end
local e = p[#p]
local o = {} for _, q in pairs(s.find_entities_filtered{position = e, radius = 60, type = {"unit-spawner", "turret"}, force = "enemy"}) do o[q.name] = (o[q.name] or 0) + 1 end
rcon.print("bases by the last: " .. serpent.line(o))
